/**
 * Copies text. navigator.clipboard exists only on https and localhost, not when the phone opens
 * http://<computer-ip>:8000, so there the old selection way is used.
 * @param {string} text
 * @returns {Promise<boolean>} whether it worked
 */
export async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    const focused = document.activeElement
    const area = document.createElement('textarea')
    area.value = text
    area.readOnly = true // no keyboard on phones
    area.style.cssText = 'position:fixed;top:0;opacity:0;font-size:16px'
    document.body.append(area)
    area.select()
    const ok = document.execCommand('copy')
    area.remove()
    focused?.focus({ preventScroll: true })
    return ok
  }
}
