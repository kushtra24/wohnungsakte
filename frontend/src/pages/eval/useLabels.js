import { computed, ref } from 'vue'

/**
 * The labels as the user sees them: saved ones plus the changes not saved yet.
 * @param {import('vue').Ref<import('@/api/eval').EvalData|null>} data
 */
export function useLabels(data) {
  const edits = ref({}) // name -> { type, split }, an edit is always a decision of the user

  const photos = computed(() => {
    let document = 0
    let page = 0
    let before = null
    return (data.value?.photos ?? []).map((saved, i) => {
      const edit = edits.value[saved.name]
      const photo = { ...saved, ...edit, suggested: edit ? false : saved.suggested, number: i + 1 }
      photo.labelled = !photo.suggested && photo.type !== '' && photo.type !== data.value.ignore
      // Same grouping as evaluation.to_documents, which decides when saving. Here only to show it right away.
      photo.canSplit = photo.labelled && before?.labelled === true && before.type === photo.type
      if (photo.labelled) {
        page = photo.canSplit && !photo.split ? page + 1 : 1
        if (page === 1) document += 1
        Object.assign(photo, { document, page })
      }
      photo.changed = !!edit && (saved.suggested || photo.type !== saved.type || photo.split !== saved.split)
      before = photo
      return photo
    })
  })

  const changes = computed(() => photos.value.filter((p) => p.changed).length)
  const counts = computed(() => ({
    all: photos.value.length,
    open: photos.value.filter((p) => !p.type).length,
    suggested: photos.value.filter((p) => p.suggested).length,
    documents: photos.value.filter((p) => p.page === 1).length,
  }))

  const set = (photo, change) => (edits.value[photo.name] = { type: photo.type, split: photo.split, ...change })
  const acceptAll = () => photos.value.filter((p) => p.suggested).forEach((p) => set(p, {}))
  /** What to save: suggestions nobody confirmed stay open. */
  const payload = () =>
    photos.value.map((p) => ({ name: p.name, type: p.suggested ? '' : p.type, split: p.canSplit && p.split }))
  const snapshot = () => ({ ...edits.value })
  /** Forget the edits that were sent; one made while saving stays. */
  const settle = (sent) =>
    (edits.value = Object.fromEntries(Object.entries(edits.value).filter(([name, edit]) => sent[name] !== edit)))

  return { photos, changes, counts, set, acceptAll, payload, snapshot, settle }
}
