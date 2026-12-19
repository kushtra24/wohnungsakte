import { request } from './client'

/**
 * @typedef {Object} ChecklistItem
 * @property {string} id
 * @property {string} title
 * @property {string} why
 * @property {'permanent'|'yearly'} kind
 * @property {boolean} optional
 * @property {string} source official URL
 * @property {boolean} done
 */

/**
 * @param {number} year
 * @returns {Promise<{year: number, profile_missing: boolean, items: ChecklistItem[],
 *   documents: import('./documents').AkteDocument[], todo: import('./documents').AkteDocument[]}>}
 */
export const getDashboard = (year) => request(`/dashboard?year=${year}`)
