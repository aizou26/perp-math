import assert from "node:assert/strict";
import test from "node:test";
import {
  VENUE_FEES,
  ahr999Index,
  fundingRateArbitrage,
  inverseEtfVolatilityDecay,
  isolatedLiquidationPrice,
  mayerMultiple,
  optionsMaxPain,
  riskPositionSize,
  simulateMartingaleGrid,
  whipsawLeveragedEtfReturn,
} from "./index.ts";

test("isolatedLiquidationPrice matches long/short formulas and guards inputs", () => {
  assert.equal(Number(isolatedLiquidationPrice(100_000, 10, "long", 0.004).toFixed(4)), 90_400);
  assert.equal(Number(isolatedLiquidationPrice(100_000, 10, "short", 0.004).toFixed(4)), 109_600);
  assert.equal(Number(isolatedLiquidationPrice(50_000, 1, "long", 0.004).toFixed(4)), 200);
  assert.throws(() => isolatedLiquidationPrice(100_000, 0.5));
  assert.throws(() => isolatedLiquidationPrice(100_000, 5, "long", 0.6));
});

test("riskPositionSize matches Python golden values", () => {
  const res = riskPositionSize(10_000, 2.0, 4.0, 0.0005);
  assert.equal(res.maxLossUsd, 200);
  assert.equal(res.safeNotionalUsd, 4878.05);
  assert.equal(res.effectiveLeverage, 0.4878);
  assert.equal(res.stopDistancePct, 4.0);
  assert.equal(res.roundTripFeeUsd, 4.88);
  assert.throws(() => riskPositionSize(0, 2, 4));
});

test("fundingRateArbitrage matches Python golden values", () => {
  const res = fundingRateArbitrage({
    shortVenue8hRate: 0.0003,
    longVenue8hRate: 0.0001,
    notionalPerLegUsd: 10_000,
    shortTakerFee: 0.0005,
    longTakerFee: 0.00045,
    slippagePerLeg: 0.0002,
    holdDays: 14,
  });
  assert.equal(res.grossAprPct, 21.9);
  assert.equal(res.fourLegCostPct, 0.27);
  assert.equal(res.breakevenDays, 4.5);
  assert.equal(res.netAprPct, 14.86);
  assert.equal(res.expectedNetProfitUsd, 57);

  const neg = fundingRateArbitrage({
    shortVenue8hRate: 0.0001,
    longVenue8hRate: 0.0002,
    notionalPerLegUsd: 10_000,
  });
  assert.equal(neg.breakevenDays, Infinity);
  assert.ok(neg.expectedNetProfitUsd < 0);
});

test("inverseEtfVolatilityDecay matches Python golden values", () => {
  assert.equal(inverseEtfVolatilityDecay(0.02, -3, 21, 0.0095), -4.99);
  assert.equal(inverseEtfVolatilityDecay(0.03, 1, 252, 0.01), -1);
  assert.throws(() => inverseEtfVolatilityDecay(-0.01));
});

test("simulateMartingaleGrid matches Python scaling & liquidation detection", () => {
  const layers = simulateMartingaleGrid({
    walletUsd: 1_000,
    entryPrice: 100,
    baseNotionalUsd: 200,
    multiplier: 2,
    stepPct: 5,
    safetyOrders: 4,
    side: "long",
    takerFeeRate: 0.0005,
    mmr: 0.005,
  });
  assert.equal(layers.length, 5);
  assert.equal(layers[0].cumNotionalUsd, 200);
  assert.equal(layers[0].liqPrice, 0);
  assert.equal(layers[4].cumNotionalUsd, 6200);
  assert.equal(layers[4].effectiveLeverage, 6.2);
  assert.ok(layers[4].liqPrice > 60);

  const blown = simulateMartingaleGrid({
    walletUsd: 500,
    entryPrice: 100,
    baseNotionalUsd: 500,
    multiplier: 2,
    stepPct: 10,
    safetyOrders: 5,
    side: "long",
  });
  assert.ok(blown.some((l) => l.liquidatedBeforeFill));
});

test("ahr999Index and VENUE_FEES match Python", () => {
  const closes = Array.from({ length: 200 }, () => 60_000);
  const res = ahr999Index(45_000, closes, 6200);
  assert.equal(res.geo200d, 60_000);
  assert.ok(["bottom", "dca", "wait"].includes(res.zone));
  assert.deepEqual(Object.keys(VENUE_FEES).sort(), ["binance", "bitget", "bybit", "hyperliquid", "okx"]);
});

test("mayerMultiple, optionsMaxPain and whipsawLeveragedEtfReturn match Python", () => {
  const mm = mayerMultiple(44_000, 60_000);
  assert.equal(mm.mayerMultiple, 0.7333);
  assert.equal(mm.zone, "deep_value");

  const mp = optionsMaxPain([
    { strike: 80_000, callOi: 10, putOi: 120 },
    { strike: 90_000, callOi: 80, putOi: 90 },
    { strike: 100_000, callOi: 150, putOi: 20 },
  ]);
  assert.equal(mp.maxPainStrike, 90_000);
  assert.equal(mp.putCallRatio, Number((230 / 240).toFixed(4)));

  const whip = whipsawLeveragedEtfReturn([0.1, -1 / 11], -2);
  assert.equal(whip.underlyingReturnPct, 0);
  assert.equal(whip.etfReturnPct, -5.45);
  assert.equal(whip.trackingGapPct, -5.45);
});
