import { request } from './client'

/**
 * @typedef {Object} AkteDocument
 * @property {number} id
 * @property {number} year tax year
 * @property {number} files number of uploaded files
 * @property {'processing'|'confirmed'|'rejected'|'values'|'type'|'retake'|'error'} state
 * @property {string|null} type title of the document type (a suggestion while state is "type")
 * @property {string|null} note
 * @property {number} values number of values read from the document
 * @property {boolean} has_thumb
 */

/**
 * All files become the pages of one document, in this order.
 * @param {File[]} files
 * @param {number} year
 * @returns {Promise<{id: number}>}
 */
export function uploadDocument(files, year) {
  const body = new FormData()
  for (const file of files) body.append('pages', file)
  body.append('year', year)
  return request('/documents', { method: 'POST', body })
}

export const thumbUrl = (id) => `/api/documents/${id}/thumb`

/**
 * @typedef {Object} DocumentField a value read from the document
 * @property {string} name
 * @property {string} label
 * @property {string} value as printed, empty if not found
 * @property {number} page 1-based, 0 if not found
 * @property {string} quote
 * @property {boolean} corrected changed by the user
 *
 * @typedef {AkteDocument & {
 *   item_id: string|null,
 *   fields_status: 'review'|'confirmed'|'error'|null,
 *   can_read_values: boolean,
 *   can_book: boolean, its amount can become an entry in Einnahmen & Ausgaben
 *   pages: {url: string, pdf: boolean}[],
 *   fields: DocumentField[],
 *   options: {id: string, title: string}[],
 * }} DocumentDetail
 */

/** @returns {Promise<DocumentDetail>} */
export const getDocument = (id) => request(`/documents/${id}`)

// Every action answers with the updated document.
/** @returns {Promise<DocumentDetail>} */
const act = (id, action, body = {}) =>
  request(`/documents/${id}/${action}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })

export const confirmType = (id, itemId, year) => act(id, 'type', { item_id: itemId, year })
export const changeYear = (id, year) => act(id, 'year', { year })
export const saveValues = (id, values) => act(id, 'values', { values })
export const readValues = (id) => act(id, 'read-values')
export const retryDocument = (id) => act(id, 'retry')
export const rejectDocument = (id) => act(id, 'reject')
