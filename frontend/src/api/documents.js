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

// The document page is still the old template page.
export const documentUrl = (id) => `/documents/${id}`
