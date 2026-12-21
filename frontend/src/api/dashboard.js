import { request } from './client'

/**
 * @typedef {Object} ChecklistItem
 * @property {string} id
 * @property {string} title
 * @property {string} why
 * @property {'permanent'|'yearly'} kind
 * @property {boolean} optional
 * @property {string} source official URL
 * @property {{what: string, need: string, where: string[], tip: string,
 *   links: {label: string, url: string}[], page: 'e1'|'e1b'|'afa'|null}} help
 * @property {boolean} done
 */

/**
 * @param {number} year
 * @returns {Promise<{year: number, profile_missing: boolean, items: ChecklistItem[],
 *   documents: import('./documents').AkteDocument[], todo: import('./documents').AkteDocument[],
 *   deadlines: import('./deadlines').Deadline[]}>} deadlines: overdue or coming up, of every year
 */
export const getDashboard = (year) => request(`/dashboard?year=${year}`)
