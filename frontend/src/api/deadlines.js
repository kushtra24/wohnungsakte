import { request } from './client'

/**
 * @typedef {Object} Deadline
 * @property {string} id
 * @property {number} year tax year it belongs to
 * @property {string} title
 * @property {string} why
 * @property {string} source official URL
 * @property {string} date ISO, weekends and holidays already taken into account
 * @property {number} days from today, negative = over
 * @property {boolean} todo the user has to do something, can be ticked off
 * @property {boolean} by_document ticked off by a confirmed document
 * @property {'done'|'overdue'|'soon'|'open'|'past'} state
 *
 * @typedef {Object} Reminder calendar entries that repeat every year, the same for every tax year
 * @property {string} id
 * @property {string} title
 * @property {string} day next date, ISO
 * @property {{id: string, label: string, title: string, date: string, google: string}[]} entries earliest reminder first
 *
 * @typedef {{year: number, profile_missing: boolean, folder_allowed: boolean, prepayments: boolean,
 *   deadlines: Deadline[], reminders: Reminder[]}} DeadlinesData
 */

const tick = (done) => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ done }),
})

/** @returns {Promise<DeadlinesData>} */
export const getDeadlines = (year) => request(`/deadlines?year=${year}`)
export const tickDeadline = (year, id, done) => request(`/deadlines/${id}?year=${year}`, tick(done))
/** Whether the quarterly prepayments are shown, for every year. */
export const setPrepayments = (year, on) => request(`/deadlines/prepayments?year=${year}`, tick(on))

export const calendarUrl = '/api/deadlines/calendar'
export const yearFolderUrl = (year) => `/api/year-folder?year=${year}`
