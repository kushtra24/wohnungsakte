/** -3 -> "seit 3 Tagen vorbei", 0 -> "heute", 12 -> "in 12 Tagen" */
export function daysText(days) {
  if (days === 0) return 'heute'
  if (Math.abs(days) === 1) return days > 0 ? 'morgen' : 'seit gestern vorbei'
  return days > 0 ? `in ${days} Tagen` : `seit ${-days} Tagen vorbei`
}
