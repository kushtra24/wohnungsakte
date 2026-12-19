// How each document state looks: `badge` and `tone` everywhere, the rest in "Zu erledigen" on the dashboard.
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`

export const documentStates = {
  values: {
    badge: 'Werte prüfen',
    tone: 'warning',
    task: 'Werte prüfen',
    detail: (d) => plural(d.values, 'ausgelesenen Wert prüfen', 'ausgelesene Werte prüfen'),
    icon: 'chevron_right',
    card: 'bg-surface-low hover:bg-surface-container',
    accent: 'text-warning',
  },
  type: {
    badge: 'bitte prüfen',
    tone: 'warning',
    task: 'Typ bestätigen',
    detail: (d) => `Vorschlag: ${d.type ?? 'keiner'}`,
    icon: 'chevron_right',
    card: 'bg-surface-low hover:bg-surface-container',
    accent: 'text-primary',
  },
  retake: {
    badge: 'neu fotografieren',
    tone: 'warning',
    task: 'Neu fotografieren',
    detail: (d) => d.note ?? 'Nicht gut lesbar',
    icon: 'photo_camera',
    card: 'bg-warning-container/40 hover:bg-warning-container/70',
    accent: 'text-on-warning-container',
  },
  error: {
    badge: 'Fehler',
    tone: 'error',
    task: 'Fehler',
    detail: (d) => d.note ?? 'Öffnen und nochmal versuchen',
    icon: 'error',
    card: 'bg-error-container/40 hover:bg-error-container/70',
    accent: 'text-on-error-container',
  },
  processing: { badge: 'wird verarbeitet', tone: 'info' },
  confirmed: { badge: 'bestätigt', tone: 'success' },
  rejected: { badge: 'verworfen', tone: 'neutral' },
}

/** While the type is only a suggestion the document has no name yet. */
export const documentTitle = (d) => (d.state !== 'type' && d.type) || `Dokument #${d.id}`
