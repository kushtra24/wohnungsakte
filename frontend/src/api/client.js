/** fetch with JSON in, JSON out. Throws an Error with a message that can be shown to the user. */
export async function request(path, options) {
  let res
  try {
    res = await fetch(`/api${path}`, options)
  } catch {
    throw new Error('Keine Verbindung zur App. Läuft der Server?')
  }
  if (!res.ok) {
    const detail = (await res.json().catch(() => null))?.detail
    throw new Error(typeof detail === 'string' ? detail : `Fehler vom Server (${res.status})`)
  }
  return res.json()
}
