import { request } from './client'

/**
 * @typedef {Object} EvalPhoto
 * @property {string} name
 * @property {string} type document type, `ignore` or "" (open)
 * @property {boolean} split first page of a new document of the same type as the photo before
 * @property {boolean} suggested the type is the model's suggestion, not a label
 *
 * @typedef {Object} EvalRun
 * @property {string} file
 * @property {string|null} when ISO date
 * @property {string} model
 * @property {number} documents
 * @property {number|null} accuracy 0..1
 * @property {number} false_retakes
 * @property {{expected: string, predicted: string, count: number}[]} confusions
 *
 * @typedef {{photos: EvalPhoto[], options: {id: string, title: string}[], ignore: string,
 *   photos_path: string, runs: EvalRun[]}} EvalData
 */

/** @returns {Promise<EvalData>} */
export const getEval = () => request('/eval')

/** Replaces all labels. @param {{name: string, type: string, split: boolean}[]} photos @returns {Promise<EvalData>} */
export const saveLabels = (photos) =>
  request('/eval/labels', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ photos }),
  })

/** Sends every open photo to Gemini. @returns {Promise<EvalData & {suggested: number, failed: number}>} */
export const fetchSuggestions = () => request('/eval/suggest', { method: 'POST' })

export const evalPhotoUrl = (name) => `/api/eval/photos/${encodeURIComponent(name)}`
export const evalThumbUrl = (name) => `${evalPhotoUrl(name)}/thumb`
