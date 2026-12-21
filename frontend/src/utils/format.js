// Amounts arrive as strings ("1234.50") and are only displayed here, never calculated.
// de-DE on purpose: de-AT would write "€ 1.234,50" instead of the design's "1.234,50 €".
const eur = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' })

/** "1234.5" -> "1.234,50 €" */
export const formatEur = (amount) => eur.format(amount)

/** "0.045" -> "4,5 %". `digits`: decimals that are always shown. */
export const formatPercent = (share, digits = 0) =>
  new Intl.NumberFormat('de-DE', {
    style: 'percent',
    minimumFractionDigits: digits,
    maximumFractionDigits: Math.max(digits, 1),
  }).format(share)

const dateTime = new Intl.DateTimeFormat('de-AT', { dateStyle: 'medium', timeStyle: 'short' })

/** "2026-01-02T03:04:05" -> "02.01.2026, 03:04" */
export const formatDateTime = (iso) => dateTime.format(new Date(iso))

/** "2026-01-02" -> "02.01.2026" */
export const formatDate = (iso) =>
  new Date(iso).toLocaleDateString('de-AT', { day: '2-digit', month: '2-digit', year: 'numeric' })

/** "2026-06-30" -> "30.06." */
export const formatDayMonth = (iso) => new Date(iso).toLocaleDateString('de-AT', { day: '2-digit', month: '2-digit' })

/** "2026-01-02T03:04:05" -> "02.01.2026", or "Heute" */
export function formatDay(iso) {
  const day = new Date(iso)
  return day.toDateString() === new Date().toDateString()
    ? 'Heute'
    : formatDate(iso)
}
