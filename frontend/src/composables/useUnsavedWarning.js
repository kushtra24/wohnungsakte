import { onBeforeUnmount, onMounted } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'

/**
 * Asks before unsaved input is lost by leaving the page or closing the tab.
 * @param {() => boolean} hasChanges
 * @returns {() => boolean} the same question for other changes that would lose the input
 */
export function useUnsavedWarning(hasChanges) {
  const mayLeave = () => !hasChanges() || window.confirm('Nicht gespeicherte Änderungen verwerfen?')
  const onClose = (event) => hasChanges() && event.preventDefault()
  onBeforeRouteLeave(mayLeave)
  onMounted(() => window.addEventListener('beforeunload', onClose))
  onBeforeUnmount(() => window.removeEventListener('beforeunload', onClose))
  return mayLeave
}
