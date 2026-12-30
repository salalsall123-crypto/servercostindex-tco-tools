export interface Tco24Input {
  setup?: number;
  promoMonths?: number;
  promoMonthly?: number;
  renewalMonthly: number;
  mandatoryAddonsMonthly?: number;
  guaranteedCredits?: number;
}

export interface Tco24Output {
  tco24m: number;
  effectiveMonthly: number;
  renewalJumpPct: number | null;
}

export function calculateTco24(input: Tco24Input): Tco24Output {
  const promoMonths = input.promoMonths ?? 0;
  if (promoMonths < 0 || promoMonths > 24 || !Number.isInteger(promoMonths)) {
    throw new Error("promoMonths must be an integer between 0 and 24");
  }
  const setup = input.setup ?? 0;
  const promoMonthly = input.promoMonthly ?? 0;
  const renewalMonths = 24 - promoMonths;
  const addons = input.mandatoryAddonsMonthly ?? 0;
  const credits = input.guaranteedCredits ?? 0;

  const rawTotal =
    setup +
    promoMonths * promoMonthly +
    renewalMonths * input.renewalMonthly +
    24 * addons -
    credits;
  const tco24m = Math.round(Math.max(0, rawTotal) * 100) / 100;
  const effectiveMonthly = Math.round((tco24m / 24) * 100) / 100;
  let renewalJumpPct: number | null = null;
  if (promoMonths > 0 && promoMonthly > 0) {
    renewalJumpPct = Math.round((((input.renewalMonthly - promoMonthly) / promoMonthly) * 100) * 100) / 100;
  } else if (input.renewalMonthly > 0) {
    renewalJumpPct = 0;
  }
  return { tco24m, effectiveMonthly, renewalJumpPct };
}
