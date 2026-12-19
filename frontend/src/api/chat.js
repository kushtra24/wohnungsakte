import { request } from './client'

/**
 * @typedef {Object} ChatMessage
 * @property {number} id
 * @property {'user'|'assistant'} role
 * @property {string} created ISO date
 * @property {string} text
 * @property {string|null} model which model answered, and why others did not
 * @property {{name: string, url: string, text: string}|null} file attachment and the text read from it
 * @property {{id: number, state: string}|null} document the attachment was also filed as this document
 *
 * @typedef {{id: number, title: string, error: string, messages: ChatMessage[]}} Conversation
 * @typedef {{id: number, title: string, last: string, messages: number}} ConversationInfo
 * @typedef {{id: number, conversation_id: number, title: string, role: string, created: string, snippet: string}} ChatHit
 */

/** @returns {Promise<{accept: string, document_types: string[], conversations: ConversationInfo[]}>} */
export const getChat = () => request('/chat')
/** @returns {Promise<Conversation>} */
export const getConversation = (id) => request(`/chat/${id}`)
/** @returns {Promise<ChatHit[]>} */
export const searchChat = (q) => request(`/chat/search?${new URLSearchParams({ q })}`)
/** Answers the last message again after an error. @returns {Promise<Conversation>} */
export const retryAnswer = (id) => request(`/chat/${id}/answer`, { method: 'POST' })

/**
 * @param {{text: string, file: File|null, asDocument: boolean, year: number}} draft
 * @param {number|null} conversationId null starts a new conversation
 * @returns {Promise<Conversation>} with `error` set if only the answer failed
 */
export function sendMessage({ text, file, asDocument, year }, conversationId) {
  const body = new FormData()
  body.append('text', text)
  if (file) body.append('file', file)
  body.append('as_document', asDocument)
  body.append('year', year)
  if (conversationId) body.append('conversation_id', conversationId)
  return request('/chat', { method: 'POST', body })
}
