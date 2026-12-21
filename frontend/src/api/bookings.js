import { request } from './client'

/**
 * @typedef {Object} Booking
 * @property {number} id
 * @property {string} date day of the payment, ISO
 * @property {number} year tax year it counts for
 * @property {string} category
 * @property {string} amount decimal, negative = money back
 * @property {string} text
 * @property {number|null} document_id the receipt
 *
 * @typedef {Object} BookingsData
 * @property {number} year
 * @property {{id: string, label: string, group: 'income'|'cost'|'none', why: string}[]} categories
 * @property {string} source official form
 * @property {Booking[]} bookings newest first
 * @property {string} income
 * @property {string} costs
 * @property {string} difference
 * @property {{key: string, label: string, kz: string|null, sum: string, count: number, typed: string|null}[]} fields
 *   E1b fields the entries add up to; typed = amount entered in the E1b, which wins over the sum
 * @property {{document_id: number, title: string, category: string, amount: string, text: string, date: string, months: number}[]} suggestions
 *   date and months: set for a Vorschreibung, the months in a row that have no entry yet
 * @property {number[]} rent_gaps months (1-12) without rent
 */

const json = (method, body) => ({ method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })

// Every action answers with the updated data of the year shown.
/** @returns {Promise<BookingsData>} */
export const getBookings = (year) => request(`/bookings?year=${year}`)
export const addBooking = (year, booking) => request(`/bookings?year=${year}`, json('POST', booking))
export const changeBooking = (year, id, booking) => request(`/bookings/${id}?year=${year}`, json('PUT', booking))
export const deleteBooking = (year, id) => request(`/bookings/${id}?year=${year}`, { method: 'DELETE' })
/** Use the sum of the entries in the E1b instead of the typed amount. */
export const useSum = (year, key) => request(`/bookings/use?year=${year}&key=${key}`, { method: 'POST' })
