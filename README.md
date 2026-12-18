# perp-math

Zero-dependency perpetual futures & crypto derivatives math formulas in **Python 3.10+** and **TypeScript / ESM**.

Every function in this repository implements standard, auditable public exchange math—no external dependencies, no hidden black boxes, no exchange SDK bloat. Copy a single file into your bot, notebook, or frontend, or try the live browser calculators at **[PerpTool.com](https://perptool.com/en)**.

[![CI](https://github.com/aizou26/perp-math/actions/workflows/ci.yml/badge.svg)](https://github.com/aizou26/perp-math/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![HL Whales](https://perptool.com/api/badge/hl-whales)](https://perptool.com/en/tools/hyperliquid-whales)
[![BTC Cycle](https://perptool.com/api/badge/cycle)](https://perptool.com/en/tools/btc-cycle-indicators)
[![BTC AHR999](https://perptool.com/api/badge/ahr999)](https://perptool.com/en/tools/macro-liquidity)
[![BTC Max Pain](https://perptool.com/api/badge/max-pain?asset=BTC)](https://perptool.com/en/tools/options-max-pain)
[![BTC L/S & Premium](https://perptool.com/api/badge/sentiment?asset=BTC)](https://perptool.com/en/tools/market-sentiment)

---

## Included Formulas & Interactive Calculators

| Module / Function | What It Solves | Interactive Web Tool |
| :--- | :--- | :--- |
| `isolated_liquidation_price` / `isolatedLiquidationPrice` | Linear USDT-margined isolated liquidation price (`long` / `short`) with maintenance margin rate (`MMR`) | [Futures Risk & Liquidation Calculator](https://perptool.com/en/tools/futures-calculator) |
| `risk_position_size` / `riskPositionSize` | Fixed-fractional position sizing (e.g. 2% max account risk) adjusted for round-trip taker fees | [Futures Risk & Liquidation Calculator](https://perptool.com/en/tools/futures-calculator) |
| `funding_rate_arbitrage` / `fundingRateArbitrage` | Cross-exchange delta-neutral funding arb net APR & break-even holding days after all **4 execution legs + slippage** | [Funding Rate Arbitrage Calculator](https://perptool.com/en/tools/funding-rate-arbitrage) |
| `inverse_etf_volatility_decay` / `inverseEtfVolatilityDecay` | Continuous-time daily-reset leveraged / inverse ETF variance drag (`-2x` / `-3x` like SNDQ, MSTZ, NVD, TSLQ, SQQQ) | [Short Stock & Inverse ETF Cost Calculator](https://perptool.com/en/tools/short-stock-calculator) |
| `whipsaw_leveraged_etf_return` / `whipsawLeveragedEtfReturn` | Exact discrete path-dependent return & tracking gap across multi-day leveraged/inverse ETF whipsaws | [Short Stock & Inverse ETF Cost Calculator](https://perptool.com/en/tools/short-stock-calculator) |
| `simulate_martingale_grid` / `simulateMartingaleGrid` | Layer-by-layer Martingale (`multiplier > 1`) & equal-size Futures Grid (`multiplier = 1`) blended entry, effective leverage, and pre-fill liquidation detection | [Grid & Martingale Liquidation Simulator](https://perptool.com/en/tools/grid-martingale-simulator) |
| `options_max_pain` / `optionsMaxPain` | Expiration Max Pain strike solver & Put/Call OI ratio across option chains | [BTC/ETH Options Max Pain (Deribit + OKX)](https://perptool.com/en/tools/options-max-pain) |
| `mayer_multiple` / `mayerMultiple` | Bitcoin Mayer Multiple (`price / 200D SMA`) & historical cycle valuation zone | [BTC Cycle Bottom/Top Checklist](https://perptool.com/en/tools/btc-cycle-indicators) |
| `ahr999_index` / `ahr999Index` | Bitcoin AHR999 valuation index (`geo200d` × power-law genesis growth curve) & DCA zone | [Crypto Macro & AHR999 Liquidity Radar](https://perptool.com/en/tools/macro-liquidity) |

All 12 free, ad-free browser tools on **PerpTool.com**:
- **Core Trading & Tokenized Stocks (4)**: [Perp Fee Comparison](https://perptool.com/en/tools/fee-calculator) · [24/7 Tokenized US Stocks](https://perptool.com/en/tools/stock-token-compare) · [Short Stock & ETF Decay](https://perptool.com/en/tools/short-stock-calculator) · [Funding Rate Arbitrage](https://perptool.com/en/tools/funding-rate-arbitrage)
- **On-Chain Smart Money & Cycle Radars (4)**: [Hyperliquid Whale Radar](https://perptool.com/en/tools/hyperliquid-whales) · [BTC Cycle Indicators](https://perptool.com/en/tools/btc-cycle-indicators) · [BTC/ETH Monthly Returns](https://perptool.com/en/tools/monthly-returns) · [Macro & ETF Liquidity](https://perptool.com/en/tools/macro-liquidity)
- **Perp Risk & Sentiment Calculators (4)**: [Liquidation & 2% Sizing](https://perptool.com/en/tools/futures-calculator) · [Grid & Martingale Simulator](https://perptool.com/en/tools/grid-martingale-simulator) · [Long/Short & Coinbase Premium](https://perptool.com/en/tools/market-sentiment) · [Options Max Pain](https://perptool.com/en/tools/options-max-pain)

---

## Free Live Market SVG Badges (Copy-Paste for Any README)

```markdown
[![HL Whales](https://perptool.com/api/badge/hl-whales)](https://perptool.com/en/tools/hyperliquid-whales)
[![BTC Cycle](https://perptool.com/api/badge/cycle)](https://perptool.com/en/tools/btc-cycle-indicators)
[![BTC AHR999](https://perptool.com/api/badge/ahr999)](https://perptool.com/en/tools/macro-liquidity)
[![BTC Max Pain](https://perptool.com/api/badge/max-pain?asset=BTC)](https://perptool.com/en/tools/options-max-pain)
[![BTC L/S & Premium](https://perptool.com/api/badge/sentiment?asset=BTC)](https://perptool.com/en/tools/market-sentiment)
```

---

## Reference VIP0 Exchange Fee Schedule

Included as `VENUE_FEES` in both Python and TypeScript (always verify current tier schedules on each exchange before live execution):

| Venue | Maker | Taker | Base MMR |
| :--- | ---: | ---: | ---: |
| **OKX** | `0.020%` | `0.050%` | `0.40%` |
| **Binance** | `0.020%` | `0.050%` | `0.40%` |
| **Bybit** | `0.020%` | `0.055%` | `0.50%` |
| **Bitget** | `0.020%` | `0.060%` | `0.40%` |
| **Hyperliquid** | `0.015%` | `0.045%` | `0.50%` |

---

## Quickstart

### Python (Zero Dependencies, 3.10+)

Drop `python/perp_math.py` into your project or import directly:

```python
from perp_math import (
    isolated_liquidation_price,
    risk_position_size,
    funding_rate_arbitrage,
    inverse_etf_volatility_decay,
    simulate_martingale_grid,
)

# 1. Isolated 10x long liquidation price on BTC @ $100,000 (0.4% MMR)
liq = isolated_liquidation_price(entry_price=100_000, leverage=10, side="long", mmr=0.004)
# -> 90400.0

# 2. Fixed 2% risk sizing on a $10,000 wallet with 4% stop-loss (incl. 0.10% round-trip taker fee)
sizing = risk_position_size(wallet_usd=10_000, risk_pct=2.0, stop_loss_pct=4.0, taker_fee_rate=0.0005)
# -> RiskSizingResult(max_loss_usd=200.0, safe_notional_usd=4878.05, effective_leverage=0.4878, ...)

# 3. Cross-exchange funding arb: short @ +0.03%/8h vs long @ +0.01%/8h, 14-day hold
arb = funding_rate_arbitrage(
    short_venue_8h_rate=0.0003,
    long_venue_8h_rate=0.0001,
    notional_per_leg_usd=10_000,
    hold_days=14,
)
# -> gross_apr_pct=21.9, four_leg_cost_pct=0.27, breakeven_days=4.5, net_apr_pct=14.86

# 4. -3x Inverse ETF sideways volatility decay (2% daily vol over 21 trading days)
drag_pct = inverse_etf_volatility_decay(daily_volatility=0.02, leverage_multiple=-3.0, trading_days=21)
# -> -4.99 (%)

# 5. Stress-test a 2x Martingale ladder against liquidation
layers = simulate_martingale_grid(
    wallet_usd=1_000,
    entry_price=100.0,
    base_notional_usd=200.0,
    multiplier=2.0,
    step_pct=5.0,
    safety_orders=4,
)
```

### TypeScript / Node.js 22+ (Zero Dependencies, ESM)

```ts
import {
  isolatedLiquidationPrice,
  riskPositionSize,
  fundingRateArbitrage,
  inverseEtfVolatilityDecay,
  simulateMartingaleGrid,
} from "./ts/index.ts";

const liq = isolatedLiquidationPrice(100_000, 10, "long", 0.004); // 90400
const sizing = riskPositionSize(10_000, 2, 4, 0.0005); // safeNotionalUsd: 4878.05
const arb = fundingRateArbitrage({
  shortVenue8hRate: 0.0003,
  longVenue8hRate: 0.0001,
  notionalPerLegUsd: 10_000,
  holdDays: 14,
}); // netAprPct: 14.86, breakevenDays: 4.5
const decayPct = inverseEtfVolatilityDecay(0.02, -3, 21, 0.0095); // -4.99
```

---

## Mathematical Formulas

1. **Isolated Linear Perpetual Liquidation Price**
   $$\text{Liq}_{\text{long}} = P_0 \cdot \left(1 - \frac{1}{L} + \text{MMR}\right), \qquad \text{Liq}_{\text{short}} = P_0 \cdot \left(1 + \frac{1}{L} - \text{MMR}\right)$$

2. **Fee-Adjusted Fixed-Risk Position Sizing**
   $$\text{Notional}_{\text{safe}} = \frac{\text{Wallet} \times r_{\text{risk}}}{d_{\text{SL}} + 2 f_{\text{taker}}}$$

3. **4-Leg Funding Rate Arbitrage Net APR**
   $$\text{Cost}_{4\text{-leg}} = 2(f_{\text{short}} + f_{\text{long}}) + 4 s_{\text{slippage}}, \qquad \text{Days}_{\text{BE}} = \frac{\text{Cost}_{4\text{-leg}}}{3 \cdot (\text{FR}_{\text{short}} - \text{FR}_{\text{long}})}$$

4. **Daily-Reset Leveraged / Inverse ETF Variance Drag**
   $$\text{Drag}(T) = \exp\!\left(-\tfrac{1}{2} k(k - 1)\sigma^2 T\right)\left(1 - \text{ER}\cdot\frac{T}{252}\right) - 1$$

---

## Running Tests

Both test suites run with standard libraries only (no `pip install` or `npm install` needed):

```bash
# Python 3.10+
python3 -m unittest discover -s python -v

# Node.js 22+
node --experimental-strip-types --test ts/index.test.ts
```

## Disclaimer

This library is provided for educational and analytical modeling purposes only. Exchange tiered MMR brackets, ADL mechanisms, funding intervals, and VIP fee schedules vary by venue and position size—always verify exact margin rules on your exchange before trading.

## License

[MIT](LICENSE) © 2026 [PerpTool](https://perptool.com/en)
