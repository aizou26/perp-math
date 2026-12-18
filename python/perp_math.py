"""perp-math: Zero-dependency perpetual futures & derivatives math formulas (Python 3.10+).

Public, auditable formulas covering:
- Isolated & cross-wallet linear USDT perpetual liquidation prices
- Fixed-fractional (2% risk) position sizing with fee adjustment
- Cross-exchange funding rate arbitrage net APR & break-even days (4-leg fees + slippage)
- Leveraged / inverse ETF geometric volatility decay vs. perpetual funding cost
- Layer-by-layer futures Martingale & Grid scaling and liquidation stress-testing
- Bitcoin AHR999 valuation index

Interactive web calculators: https://perptool.com/en
License: MIT
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

Side = Literal["long", "short"]

# Public VIP0 taker/maker schedules & base MMR (verify against exchange docs before trading)
VENUE_FEES: dict[str, dict[str, float]] = {
    "okx": {"maker": 0.0002, "taker": 0.0005, "base_mmr": 0.004},
    "binance": {"maker": 0.0002, "taker": 0.0005, "base_mmr": 0.004},
    "bybit": {"maker": 0.0002, "taker": 0.00055, "base_mmr": 0.005},
    "bitget": {"maker": 0.0002, "taker": 0.0006, "base_mmr": 0.004},
    "hyperliquid": {"maker": 0.00015, "taker": 0.00045, "base_mmr": 0.005},
}


def isolated_liquidation_price(
    entry_price: float,
    leverage: float,
    side: Side = "long",
    mmr: float = 0.004,
) -> float:
    """Estimated isolated-margin liquidation price for a linear USDT-margined perpetual."""
    if entry_price <= 0 or leverage < 1.0:
        raise ValueError("entry_price must be > 0 and leverage >= 1.0")
    if not (0.0 <= mmr < 0.5):
        raise ValueError("mmr must be in [0, 0.5)")
    imr = 1.0 / leverage
    if side == "long":
        liq = entry_price * (1.0 - imr + mmr)
        return max(0.0, liq)
    return entry_price * (1.0 + imr - mmr)


@dataclass(frozen=True)
class RiskSizingResult:
    max_loss_usd: float
    safe_notional_usd: float
    effective_leverage: float
    stop_distance_pct: float
    round_trip_fee_usd: float


def risk_position_size(
    wallet_usd: float,
    risk_pct: float,
    stop_loss_pct: float,
    taker_fee_rate: float = 0.0005,
) -> RiskSizingResult:
    """Back-solve safe notional position size from a fixed account risk cap (e.g. 2% rule)."""
    if wallet_usd <= 0 or risk_pct <= 0 or stop_loss_pct <= 0:
        raise ValueError("wallet_usd, risk_pct, and stop_loss_pct must be > 0")
    max_loss_usd = wallet_usd * (risk_pct / 100.0)
    total_loss_ratio = (stop_loss_pct / 100.0) + (2.0 * taker_fee_rate)
    safe_notional = max_loss_usd / total_loss_ratio
    return RiskSizingResult(
        max_loss_usd=round(max_loss_usd, 2),
        safe_notional_usd=round(safe_notional, 2),
        effective_leverage=round(safe_notional / wallet_usd, 4),
        stop_distance_pct=stop_loss_pct,
        round_trip_fee_usd=round(safe_notional * 2.0 * taker_fee_rate, 2),
    )


@dataclass(frozen=True)
class FundingArbResult:
    gross_apr_pct: float
    four_leg_cost_pct: float
    breakeven_days: float
    net_apr_pct: float
    expected_net_profit_usd: float


def funding_rate_arbitrage(
    short_venue_8h_rate: float,
    long_venue_8h_rate: float,
    notional_per_leg_usd: float,
    short_taker_fee: float = 0.0005,
    long_taker_fee: float = 0.00045,
    slippage_per_leg: float = 0.0002,
    hold_days: float = 14.0,
) -> FundingArbResult:
    """Compute cross-exchange delta-neutral funding arbitrage net APR after all 4 execution legs.

    Rates are decimals per 8h interval (e.g. 0.0001 = 0.01% per 8h = 10.95% APR).
    """
    if notional_per_leg_usd <= 0 or hold_days <= 0:
        raise ValueError("notional_per_leg_usd and hold_days must be > 0")
    spread_8h = short_venue_8h_rate - long_venue_8h_rate
    daily_yield = spread_8h * 3.0
    gross_apr = daily_yield * 365.0
    # 4 legs total: open+close short + open+close long, plus entry/exit slippage on both legs
    four_leg_cost = 2.0 * (short_taker_fee + long_taker_fee) + 4.0 * slippage_per_leg
    if daily_yield <= 0:
        breakeven_days = math.inf
    else:
        breakeven_days = four_leg_cost / daily_yield
    period_net_yield = (daily_yield * hold_days) - four_leg_cost
    net_apr = (period_net_yield / hold_days) * 365.0
    return FundingArbResult(
        gross_apr_pct=round(gross_apr * 100.0, 2),
        four_leg_cost_pct=round(four_leg_cost * 100.0, 4),
        breakeven_days=round(breakeven_days, 2) if math.isfinite(breakeven_days) else math.inf,
        net_apr_pct=round(net_apr * 100.0, 2),
        expected_net_profit_usd=round(notional_per_leg_usd * period_net_yield, 2),
    )


def inverse_etf_volatility_decay(
    daily_volatility: float,
    leverage_multiple: float = -3.0,
    trading_days: int = 21,
    annual_expense_ratio: float = 0.0095,
) -> float:
    """Estimate geometric volatility decay + expense drag (as % of principal) for a daily-reset leveraged/inverse ETF.

    In a flat-underlying sideways market, daily compounding drag approximates:
      decay_factor = exp(-0.5 * k * (k - 1) * sigma^2 * T) * (1 - ER * T / 252)
    Returns negative percentage drag (e.g. -2.85 means -2.85% principal erosion).
    """
    if daily_volatility < 0 or trading_days < 0:
        raise ValueError("daily_volatility and trading_days must be >= 0")
    k = leverage_multiple
    variance_drag = math.exp(-0.5 * k * (k - 1.0) * (daily_volatility ** 2) * trading_days)
    fee_factor = max(0.0, 1.0 - annual_expense_ratio * (trading_days / 252.0))
    return round((variance_drag * fee_factor - 1.0) * 100.0, 2)


@dataclass(frozen=True)
class MartingaleLayer:
    layer: int
    trigger_price: float
    order_notional_usd: float
    cum_notional_usd: float
    avg_entry_price: float
    effective_leverage: float
    liq_price: float
    liquidated_before_fill: bool


def simulate_martingale_grid(
    wallet_usd: float,
    entry_price: float,
    base_notional_usd: float,
    multiplier: float = 2.0,
    step_pct: float = 3.0,
    safety_orders: int = 5,
    side: Side = "long",
    taker_fee_rate: float = 0.0005,
    mmr: float = 0.005,
) -> list[MartingaleLayer]:
    """Simulate layer-by-layer notional scaling, blended entry, and cross-wallet liquidation price.

    Set multiplier=1.0 for an equal-sized futures grid, or multiplier=2.0 for classic Martingale.
    """
    if wallet_usd <= 0 or entry_price <= 0 or base_notional_usd <= 0:
        raise ValueError("wallet_usd, entry_price, and base_notional_usd must be > 0")
    layers: list[MartingaleLayer] = []
    cum_notional = 0.0
    cum_qty = 0.0
    cum_fee = 0.0
    prev_liq = 0.0 if side == "long" else math.inf

    for k in range(safety_orders + 1):
        move = (k * step_pct) / 100.0
        trig = max(entry_price * (1.0 - move), entry_price * 0.01) if side == "long" else entry_price * (1.0 + move)
        liq_before = k > 0 and ((side == "long" and trig <= prev_liq) or (side == "short" and trig >= prev_liq))
        order_notional = base_notional_usd * (multiplier ** k)
        order_qty = order_notional / trig
        cum_notional += order_notional
        cum_qty += order_qty
        cum_fee += order_notional * taker_fee_rate
        avg_px = cum_notional / cum_qty
        net_margin = wallet_usd - cum_fee
        if side == "long":
            liq_px = max(0.0, (avg_px * cum_qty - net_margin) / (cum_qty * (1.0 - mmr)))
        else:
            liq_px = max(0.0, (avg_px * cum_qty + net_margin) / (cum_qty * (1.0 + mmr)))
        layers.append(
            MartingaleLayer(
                layer=k,
                trigger_price=round(trig, 4),
                order_notional_usd=round(order_notional, 2),
                cum_notional_usd=round(cum_notional, 2),
                avg_entry_price=round(avg_px, 4),
                effective_leverage=round(cum_notional / wallet_usd, 3),
                liq_price=round(liq_px, 4),
                liquidated_before_fill=liq_before,
            )
        )
        prev_liq = liq_px
    return layers


def ahr999_index(btc_price: float, daily_closes_200d: list[float], days_since_genesis: int) -> dict[str, float | str]:
    """Compute the public Bitcoin AHR999 accumulation index from 200D daily closes."""
    if btc_price <= 0 or len(daily_closes_200d) < 30 or days_since_genesis <= 0:
        raise ValueError("Invalid inputs for AHR999 computation")
    geo200 = math.exp(sum(math.log(c) for c in daily_closes_200d) / len(daily_closes_200d))
    exp_val = 10.0 ** (5.84 * math.log10(days_since_genesis) - 17.01)
    idx = (btc_price / geo200) * (btc_price / exp_val)
    zone = "bottom" if idx < 0.45 else ("dca" if idx <= 1.2 else "wait")
    return {
        "ahr999": round(idx, 4),
        "geo200d": round(geo200, 2),
        "exp_valuation": round(exp_val, 2),
        "zone": zone,
    }


def mayer_multiple(price: float, sma_200d: float) -> dict[str, float | str]:
    """Compute the Bitcoin Mayer Multiple (spot price / 200-day simple moving average)."""
    if price <= 0 or sma_200d <= 0:
        raise ValueError("price and sma_200d must be > 0")
    ratio = price / sma_200d
    zone = "deep_value" if ratio < 0.8 else ("overheated" if ratio >= 2.4 else "normal")
    return {
        "mayer_multiple": round(ratio, 4),
        "zone": zone,
    }


@dataclass(frozen=True)
class OptionStrikeOI:
    strike: float
    call_oi: float
    put_oi: float


@dataclass(frozen=True)
class MaxPainResult:
    max_pain_strike: float
    min_payout_usd: float
    put_call_ratio: float


def options_max_pain(strikes: list[OptionStrikeOI]) -> MaxPainResult:
    """Solve the expiration Max Pain strike that minimizes total in-the-money option writer payout."""
    if not strikes:
        raise ValueError("strikes list must not be empty")
    total_calls = sum(max(0.0, s.call_oi) for s in strikes)
    total_puts = sum(max(0.0, s.put_oi) for s in strikes)
    best_strike = strikes[0].strike
    best_payout = math.inf
    for cand in strikes:
        s_px = cand.strike
        payout = sum(
            max(0.0, s.call_oi) * max(0.0, s_px - s.strike)
            + max(0.0, s.put_oi) * max(0.0, s.strike - s_px)
            for s in strikes
        )
        if payout < best_payout:
            best_payout = payout
            best_strike = s_px
    pcr = (total_puts / total_calls) if total_calls > 0 else math.inf
    return MaxPainResult(
        max_pain_strike=best_strike,
        min_payout_usd=round(best_payout, 2),
        put_call_ratio=round(pcr, 4) if math.isfinite(pcr) else math.inf,
    )


def whipsaw_leveraged_etf_return(
    daily_returns: list[float],
    leverage_multiple: float = -2.0,
) -> dict[str, float]:
    """Compute exact discrete path-dependent return and tracking gap for a daily-reset leveraged/inverse ETF."""
    if not daily_returns:
        raise ValueError("daily_returns must not be empty")
    spot_nav = 1.0
    etf_nav = 1.0
    for r in daily_returns:
        spot_nav *= 1.0 + r
        etf_nav *= max(0.0, 1.0 + leverage_multiple * r)
    spot_ret = (spot_nav - 1.0) * 100.0
    etf_ret = (etf_nav - 1.0) * 100.0
    naive_ret = leverage_multiple * spot_ret
    return {
        "underlying_return_pct": round(spot_ret, 2),
        "etf_return_pct": round(etf_ret, 2),
        "naive_multiple_pct": round(naive_ret, 2),
        "tracking_gap_pct": round(etf_ret - naive_ret, 2),
    }
