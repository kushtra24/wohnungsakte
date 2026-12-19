import { request } from './client'

/**
 * @typedef {Object} Payment
 * @property {string} source id of the payment, the same in every export
 * @property {string} date ISO
 * @property {string} partner
 * @property {string} partner_key
 * @property {string} reference
 * @property {string} amount as in the bank account, negative = money going out
 * @property {string} category suggestion, "" = none
 * @property {string} reserve part of a payment to the Hausverwaltung that goes into the Rücklage
 * @property {boolean} imported already taken over from an earlier export
 * @property {boolean} by_hand an entry typed in by hand has the same day and amount
 */

/** ready: false = only a placeholder. @returns {Promise<{id: string, label: string, ready: boolean}[]>} */
export const getBanks = () => request('/bank')

/** Reads the file without storing anything. @returns {Promise<{payments: Payment[], other_years: number}>} */
export function previewExport(bank, file, year) {
  const body = new FormData()
  body.append('name', bank)
  body.append('file', file)
  body.append('year', year)
  return request('/bank/preview', { method: 'POST', body })
}

/** @param {Payment[]} payments @returns {Promise<import('./bookings').BookingsData>} */
export const importPayments = (year, payments) =>
  request(`/bank/import?year=${year}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ payments }),
  })
