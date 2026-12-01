/** $1,234.50 / -$12.00 / "-" for missing values. */
export function money(v: number | null | undefined): string {
  if (v == null) return '-';
  const abs = Math.abs(v).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return v < 0 ? `-$${abs}` : `$${abs}`;
}
