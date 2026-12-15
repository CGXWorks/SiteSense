/**
 * Formatting helpers preserving explicit ISO currency and date display.
 */

export function formatCurrencyAmount(amount, currencyCode = 'INR') {
  const num = Number(amount ?? 0);
  const code = (currencyCode || 'INR').toUpperCase();
  try {
    return new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency: code,
      maximumFractionDigits: 2,
    }).format(Number.isFinite(num) ? num : 0);
  } catch {
    return `${code} ${num.toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
  }
}

export function getTodayIsoDate() {
  return new Date().toISOString().split('T')[0];
}

export function addDaysIsoDate(days) {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return d.toISOString().split('T')[0];
}
