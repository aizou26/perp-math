import math
import unittest

from perp_math import (
    VENUE_FEES,
    OptionStrikeOI,
    ahr999_index,
    funding_rate_arbitrage,
    inverse_etf_volatility_decay,
    isolated_liquidation_price,
    mayer_multiple,
    options_max_pain,
    risk_position_size,
    simulate_martingale_grid,
    whipsaw_leveraged_etf_return,
)


class TestPerpMath(unittest.TestCase):
    def test_isolated_liquidation_price_long_and_short(self) -> None:
        # 10x long @ 100,000 with 0.4% MMR -> 100000 * (1 - 0.1 + 0.004) = 90,400
        self.assertAlmostEqual(
            isolated_liquidation_price(100_000, 10, "long", 0.004),
            90_400.0,
            places=6,
        )
        # 10x short @ 100,000 with 0.4% MMR -> 100000 * (1 + 0.1 - 0.004) = 109,600
        self.assertAlmostEqual(
            isolated_liquidation_price(100_000, 10, "short", 0.004),
            109_600.0,
            places=6,
        )
        # 1x long floors safely at >= 0
        self.assertAlmostEqual(
            isolated_liquidation_price(50_000, 1, "long", 0.004),
            200.0,
            places=6,
        )
        with self.assertRaises(ValueError):
            isolated_liquidation_price(100_000, 0.5)
        with self.assertRaises(ValueError):
            isolated_liquidation_price(100_000, 5, "long", 0.6)

    def test_risk_position_size(self) -> None:
        # $10,000 wallet, 2% max risk ($200), 4% stop + 0.10% round-trip taker fee = 4.10%
        res = risk_position_size(10_000, 2.0, 4.0, taker_fee_rate=0.0005)
        self.assertEqual(res.max_loss_usd, 200.0)
        self.assertAlmostEqual(res.safe_notional_usd, 4878.05, places=2)
        self.assertAlmostEqual(res.effective_leverage, 0.4878, places=4)
        self.assertAlmostEqual(res.round_trip_fee_usd, 4.88, places=2)
        with self.assertRaises(ValueError):
            risk_position_size(-100, 2.0, 4.0)

    def test_funding_rate_arbitrage(self) -> None:
        # Short venue +0.03%/8h vs long venue +0.01%/8h -> 0.02%/8h = 0.06%/day = 21.90% gross APR
        res = funding_rate_arbitrage(
            short_venue_8h_rate=0.0003,
            long_venue_8h_rate=0.0001,
            notional_per_leg_usd=10_000,
            short_taker_fee=0.0005,
            long_taker_fee=0.00045,
            slippage_per_leg=0.0002,
            hold_days=14,
        )
        # 4-leg cost = 2*(0.0005+0.00045) + 4*0.0002 = 0.0019 + 0.0008 = 0.0027 (0.27%)
        self.assertEqual(res.gross_apr_pct, 21.9)
        self.assertEqual(res.four_leg_cost_pct, 0.27)
        self.assertEqual(res.breakeven_days, 4.5)
        self.assertEqual(res.net_apr_pct, 14.86)
        self.assertEqual(res.expected_net_profit_usd, 57.0)

        # Negative spread -> never breaks even
        neg = funding_rate_arbitrage(0.0001, 0.0002, 10_000)
        self.assertTrue(math.isinf(neg.breakeven_days))
        self.assertLess(neg.expected_net_profit_usd, 0.0)

    def test_inverse_etf_volatility_decay(self) -> None:
        # -3x ETF (e.g. SQQQ / TSLQ-like decay math), 2% daily vol, 21 trading days, 0.95% ER
        # -0.5 * (-3) * (-4) * (0.02)^2 * 21 = -0.0504 -> exp(-0.0504) * (1 - 0.0095*21/252) - 1 = -4.99%
        drag = inverse_etf_volatility_decay(0.02, -3.0, 21, 0.0095)
        self.assertEqual(drag, -4.99)
        # 1x unleveraged has zero variance drag, only expense ratio
        unlev = inverse_etf_volatility_decay(0.03, 1.0, 252, 0.01)
        self.assertEqual(unlev, -1.0)
        with self.assertRaises(ValueError):
            inverse_etf_volatility_decay(-0.01)

    def test_simulate_martingale_grid(self) -> None:
        layers = simulate_martingale_grid(
            wallet_usd=1_000,
            entry_price=100.0,
            base_notional_usd=200.0,
            multiplier=2.0,
            step_pct=5.0,
            safety_orders=4,
            side="long",
            taker_fee_rate=0.0005,
            mmr=0.005,
        )
        self.assertEqual(len(layers), 5)
        # Layer 0: 200 notional, 0.2x leverage, zero liq risk
        self.assertEqual(layers[0].cum_notional_usd, 200.0)
        self.assertEqual(layers[0].liq_price, 0.0)
        self.assertFalse(layers[0].liquidated_before_fill)
        # Layer 4: 200*(1+2+4+8+16) = 6,200 notional (6.2x effective leverage)
        self.assertEqual(layers[4].cum_notional_usd, 6200.0)
        self.assertEqual(layers[4].effective_leverage, 6.2)
        self.assertLess(layers[4].avg_entry_price, 100.0)
        self.assertGreater(layers[4].liq_price, 60.0)

        # Aggressive Martingale should detect liquidation before deep safety orders fill
        blown = simulate_martingale_grid(
            wallet_usd=500,
            entry_price=100.0,
            base_notional_usd=500.0,
            multiplier=2.0,
            step_pct=10.0,
            safety_orders=5,
            side="long",
        )
        self.assertTrue(any(layer.liquidated_before_fill for layer in blown))

    def test_ahr999_index_and_venues(self) -> None:
        closes = [60_000.0] * 200
        res = ahr999_index(btc_price=45_000.0, daily_closes_200d=closes, days_since_genesis=6200)
        self.assertEqual(res["geo200d"], 60_000.0)
        self.assertIn(res["zone"], ("bottom", "dca", "wait"))
        self.assertGreater(res["ahr999"], 0.0)
        self.assertEqual(set(VENUE_FEES.keys()), {"okx", "binance", "bybit", "bitget", "hyperliquid"})

    def test_mayer_multiple_max_pain_and_whipsaw(self) -> None:
        mm = mayer_multiple(44_000, 60_000)
        self.assertEqual(mm["mayer_multiple"], 0.7333)
        self.assertEqual(mm["zone"], "deep_value")

        mp = options_max_pain(
            [
                OptionStrikeOI(80_000, call_oi=10, put_oi=120),
                OptionStrikeOI(90_000, call_oi=80, put_oi=90),
                OptionStrikeOI(100_000, call_oi=150, put_oi=20),
            ]
        )
        self.assertEqual(mp.max_pain_strike, 90_000)
        self.assertAlmostEqual(mp.put_call_ratio, 230 / 240, places=4)

        whip = whipsaw_leveraged_etf_return([0.10, -1.0 / 11.0], leverage_multiple=-2.0)
        self.assertEqual(whip["underlying_return_pct"], 0.0)
        self.assertEqual(whip["etf_return_pct"], -5.45)
        self.assertEqual(whip["tracking_gap_pct"], -5.45)


if __name__ == "__main__":
    unittest.main()
