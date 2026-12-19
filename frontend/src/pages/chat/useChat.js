import { onBeforeUnmount, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { getChat, getConversation, retryAnswer, sendMessage } from '@/api/chat'
import { useYear } from '@/composables/useYear'

const emptyDraft = (year) => ({ text: '', file: null, asDocument: true, year })

/** The open conversation, the list of all, and sending. @param {() => number|null} id null = new conversation */
export function useChat(id) {
  const router = useRouter()
  const { year } = useYear()
  const info = ref(null) // { accept, document_types, conversations }
  const conversation = ref(null)
  const loadError = ref('')
  const draft = reactive(emptyDraft(year.value))
  const pending = ref(null) // the message on its way: { conversationId, text, fileName }
  const answering = ref(null) // id of the conversation whose answer is fetched again
  const sendError = ref('')
  let left = false
  onBeforeUnmount(() => (left = true))

  async function load() {
    const wanted = id()
    loadError.value = ''
    if (conversation.value?.id !== wanted) conversation.value = null
    try {
      const [chat, conv] = await Promise.all([
        getChat(),
        wanted && conversation.value === null ? getConversation(wanted) : conversation.value,
      ])
      info.value = chat
      if (id() === wanted) conversation.value = conv
    } catch (e) {
      if (id() === wanted) loadError.value = e.message
    }
  }
  watch(id, () => {
    sendError.value = ''
    load()
  }, { immediate: true })

  async function send() {
    const sent = { ...draft }
    const from = id()
    Object.assign(draft, emptyDraft(sent.year))
    pending.value = { conversationId: from, text: sent.text.trim(), fileName: sent.file?.name ?? '' }
    sendError.value = ''
    try {
      const result = await sendMessage(sent, from)
      if (left) return
      if (id() === from) {
        conversation.value = result
        if (!from) return await router.replace({ name: 'chat', params: { id: result.id } }) // loads the list
      }
      load()
    } catch (e) {
      Object.assign(draft, sent) // nothing was stored, so nothing the user wrote is lost
      sendError.value = e.message
    } finally {
      pending.value = null
    }
  }

  async function retry() {
    const from = id()
    answering.value = from
    try {
      const result = await retryAnswer(from)
      if (id() === from) conversation.value = result
    } catch (e) {
      if (id() === from) conversation.value.error = e.message
    } finally {
      answering.value = null
    }
  }

  return { info, conversation, loadError, load, draft, pending, answering, sendError, send, retry }
}
