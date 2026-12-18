/**
 * perp-math: Zero-dependency perpetual futures & derivatives math formulas (TypeScript / ESM).
 * Interactive web calculators: https://perptool.com/en
 * License: MIT
 */

export type Side = "long" | "short";

export const VENUE_FEES = {
  okx: { maker: 0.0002, taker: 0.0005, baseMmr: 0.004 },
  binance: { maker: 0.0002, taker: 0.0005, baseMmr: 0.004 },
  bybit: { maker: 0.0002, taker: 0.00055, baseMmr: 0.005 },
  bitget: { maker: 0.0002, taker: 0.0006, baseMmr: 0.004 },
  hyperliquid: { maker: 0.00015, taker: 0.00045, baseMmr: 0.005 },
} as const;

export function isolatedLiquidationPrice(
  entryPrice: number,
  leverage: number,
  side: Side = "long",
  mmr = 0.004
): number {
  if (entryPrice <= 0 || leverage < 1) {
    throw new Error("entryPrice must be > 0 and leverage >= 1");
  }
  if (mmr < 0 || mmr >= 0.5) {
    throw new Error("mmr must be in [0, 0.5)");
  }
  const imr = 1 / leverage;
  if (side === "long") {
    return Math.max(0, entryPrice * (1 - imr + mmr));
  }
  return entryPrice * (1 + imr - mmr);
}

export interface RiskSizingResult {
  maxLossUsd: number;
  safeNotionalUsd: number;
  effectiveLeverage: number;
  stopDistancePct: number;
  roundTripFeeUsd: number;
}

export function riskPositionSize(
  walletUsd: number,
  riskPct: number,
  stopLossPct: number,
  takerFeeRate = 0.0005
): RiskSizingResult {
  if (walletUsd <= 0 || riskPct <= 0 || stopLossPct <= 0) {
    throw new Error("walletUsd, riskPct, and stopLossPct must be > 0");
  }
  const maxLossUsd = walletUsd * (riskPct / 100);
  const totalLossRatio = stopLossPct / 100 + 2 * takerFeeRate;
  const safeNotionalUsd = maxLossUsd / totalLossRatio;
  return {
    maxLossUsd: Number(maxLossUsd.toFixed(2)),
    safeNotionalUsd: Number(safeNotionalUsd.toFixed(2)),
    effectiveLeverage: Number((safeNotionalUsd / walletUsd).toFixed(4)),
    stopDistancePct: stopLossPct,
    roundTripFeeUsd: Number((safeNotionalUsd * 2 * takerFeeRate).toFixed(2)),
  };
}

export interface FundingArbResult {
  grossAprPct: number;
  fourLegCostPct: number;
  breakevenDays: number;
  netAprPct: number;
  expectedNetProfitUsd: number;
}

export function fundingRateArbitrage(params: {
  shortVenue8hRate: number;
  longVenue8hRate: number;
  notionalPerLegUsd: number;
  shortTakerFee?: number;
  longTakerFee?: number;
  slippagePerLeg?: number;
  holdDays?: number;
}): FundingArbResult {
  const {
    shortVenue8hRate,
    longVenue8hRate,
    notionalPerLegUsd,
    shortTakerFee = 0.0005,
    longTakerFee = 0.00045,
    slippagePerLeg = 0.0002,
    holdDays = 14,
  } = params;
  if (notionalPerLegUsd <= 0 || holdDays <= 0) {
    throw new Error("notionalPerLegUsd and holdDays must be > 0");
  }
  const dailyYield = (shortVenue8hRate - longVenue8hRate) * 3;
  const grossApr = dailyYield * 365;
  const fourLegCost = 2 * (shortTakerFee + longTakerFee) + 4 * slippagePerLeg;
  const breakevenDays = dailyYield <= 0 ? Infinity : fourLegCost / dailyYield;
  const periodNetYield = dailyYield * holdDays - fourLegCost;
  const netApr = (periodNetYield / holdDays) * 365;
  return {
    grossAprPct: Number((grossApr * 100).toFixed(2)),
    fourLegCostPct: Number((fourLegCost * 100).toFixed(4)),
    breakevenDays: Number.isFinite(breakevenDays) ? Number(breakevenDays.toFixed(2)) : Infinity,
    netAprPct: Number((netApr * 100).toFixed(2)),
    expectedNetProfitUsd: Number((notionalPerLegUsd * periodNetYield).toFixed(2)),
  };
}

export function inverseEtfVolatilityDecay(
  dailyVolatility: number,
  leverageMultiple = -3,
  tradingDays = 21,
  annualExpenseRatio = 0.0095
): number {
  if (dailyVolatility < 0 || tradingDays < 0) {
    throw new Error("dailyVolatility and tradingDays must be >= 0");
  }
  const k = leverageMultiple;
  const varianceDrag = Math.exp(-0.5 * k * (k - 1) * dailyVolatility * dailyVolatility * tradingDays);
  const feeFactor = Math.max(0, 1 - annualExpenseRatio * (tradingDays / 252));
  return Number(((varianceDrag * feeFactor - 1) * 100).toFixed(2));
}

export interface MartingaleLayer {
  layer: number;
  triggerPrice: number;
  orderNotionalUsd: number;
  cumNotionalUsd: number;
  avgEntryPrice: number;
  effectiveLeverage: number;
  liqPrice: number;
  liquidatedBeforeFill: boolean;
}

export function simulateMartingaleGrid(params: {
  walletUsd: number;
  entryPrice: number;
  baseNotionalUsd: number;
  multiplier?: number;
  stepPct?: number;
  safetyOrders?: number;
  side?: Side;
  takerFeeRate?: number;
  mmr?: number;
}): MartingaleLayer[] {
  const {
    walletUsd,
    entryPrice,
    baseNotionalUsd,
    multiplier = 2,
    stepPct = 3,
    safetyOrders = 5,
    side = "long",
    takerFeeRate = 0.0005,
    mmr = 0.005,
  } = params;
  if (walletUsd <= 0 || entryPrice <= 0 || baseNotionalUsd <= 0) {
    throw new Error("walletUsd, entryPrice, and baseNotionalUsd must be > 0");
  }

  const layers: MartingaleLayer[] = [];
  let cumNotional = 0;
  let cumQty = 0;
  let cumFee = 0;
  let prevLiq = side === "long" ? 0 : Infinity;

  for (let k = 0; k <= safetyOrders; k++) {
    const move = (k * stepPct) / 100;
    const trig = side === "long" ? Math.max(entryPrice * (1 - move), entryPrice * 0.01) : entryPrice * (1 + move);
    const liqBefore = k > 0 && (side === "long" ? trig <= prevLiq : trig >= prevLiq);
    const orderNotional = baseNotionalUsd * Math.pow(multiplier, k);
    const orderQty = orderNotional / trig;
    cumNotional += orderNotional;
    cumQty += orderQty;
    cumFee += orderNotional * takerFeeRate;
    const avgPx = cumNotional / cumQty;
    const netMargin = walletUsd - cumFee;
    const liqPx =
      side === "long"
        ? Math.max(0, (avgPx * cumQty - netMargin) / (cumQty * (1 - mmr)))
        : Math.max(0, (avgPx * cumQty + netMargin) / (cumQty * (1 + mmr)));

    layers.push({
      layer: k,
      triggerPrice: Number(trig.toFixed(4)),
      orderNotionalUsd: Number(orderNotional.toFixed(2)),
      cumNotionalUsd: Number(cumNotional.toFixed(2)),
      avgEntryPrice: Number(avgPx.toFixed(4)),
      effectiveLeverage: Number((cumNotional / walletUsd).toFixed(3)),
      liqPrice: Number(liqPx.toFixed(4)),
      liquidatedBeforeFill: liqBefore,
    });
    prevLiq = liqPx;
  }
  return layers;
}

export function ahr999Index(
  btcPrice: number,
  dailyCloses200d: number[],
  daysSinceGenesis: number
): { ahr999: number; geo200d: number; expValuation: number; zone: "bottom" | "dca" | "wait" } {
  if (btcPrice <= 0 || dailyCloses200d.length < 30 || daysSinceGenesis <= 0) {
    throw new Error("Invalid inputs for AHR999 computation");
  }
  const geo200d = Math.exp(dailyCloses200d.reduce((a, c) => a + Math.log(c), 0) / dailyCloses200d.length);
  const expValuation = Math.pow(10, 5.84 * Math.log10(daysSinceGenesis) - 17.01);
  const idx = (btcPrice / geo200d) * (btcPrice / expValuation);
  const zone = idx < 0.45 ? "bottom" : idx <= 1.2 ? "dca" : "wait";
  return {
    ahr999: Number(idx.toFixed(4)),
    geo200d: Number(geo200d.toFixed(2)),
    expValuation: Number(expValuation.toFixed(2)),
    zone,
  };
}

export function mayerMultiple(
  price: number,
  sma200d: number
): { mayerMultiple: number; zone: "deep_value" | "normal" | "overheated" } {
  if (price <= 0 || sma200d <= 0) {
    throw new Error("price and sma200d must be > 0");
  }
  const ratio = price / sma200d;
  const zone = ratio < 0.8 ? "deep_value" : ratio >= 2.4 ? "overheated" : "normal";
  return {
    mayerMultiple: Number(ratio.toFixed(4)),
    zone,
  };
}

export interface OptionStrikeOI {
  strike: number;
  callOi: number;
  putOi: number;
}

export interface MaxPainResult {
  maxPainStrike: number;
  minPayoutUsd: number;
  putCallRatio: number;
}

export function optionsMaxPain(strikes: OptionStrikeOI[]): MaxPainResult {
  if (strikes.length === 0) {
    throw new Error("strikes list must not be empty");
  }
  let totalCalls = 0;
  let totalPuts = 0;
  for (const s of strikes) {
    totalCalls += Math.max(0, s.callOi);
    totalPuts += Math.max(0, s.putOi);
  }
  let bestStrike = strikes[0].strike;
  let bestPayout = Infinity;
  for (const cand of strikes) {
    const sPx = cand.strike;
    let payout = 0;
    for (const s of strikes) {
      payout +=
        Math.max(0, s.callOi) * Math.max(0, sPx - s.strike) +
        Math.max(0, s.putOi) * Math.max(0, s.strike - sPx);
    }
    if (payout < bestPayout) {
      bestPayout = payout;
      bestStrike = sPx;
    }
  }
  const pcr = totalCalls > 0 ? totalPuts / totalCalls : Infinity;
  return {
    maxPainStrike: bestStrike,
    minPayoutUsd: Number(bestPayout.toFixed(2)),
    putCallRatio: Number.isFinite(pcr) ? Number(pcr.toFixed(4)) : Infinity,
  };
}

export function whipsawLeveragedEtfReturn(
  dailyReturns: number[],
  leverageMultiple = -2
): {
  underlyingReturnPct: number;
  etfReturnPct: number;
  naiveMultiplePct: number;
  trackingGapPct: number;
} {
  if (dailyReturns.length === 0) {
    throw new Error("dailyReturns must not be empty");
  }
  let spotNav = 1;
  let etfNav = 1;
  for (const r of dailyReturns) {
    spotNav *= 1 + r;
    etfNav *= Math.max(0, 1 + leverageMultiple * r);
  }
  const spotRet = (spotNav - 1) * 100;
  const etfRet = (etfNav - 1) * 100;
  const naiveRet = leverageMultiple * spotRet;
  return {
    underlyingReturnPct: Number(spotRet.toFixed(2)),
    etfReturnPct: Number(etfRet.toFixed(2)),
    naiveMultiplePct: Number(naiveRet.toFixed(2)),
    trackingGapPct: Number((etfRet - naiveRet).toFixed(2)),
  };
}
