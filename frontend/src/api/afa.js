import { request } from './client'

/**
 * Amounts and shares are decimal strings, e.g. "164100.00" and "0.4".
 * @typedef {Object} AfaResult
 * @property {string} building AfA basis
 * @property {string} land
 * @property {string} total Anschaffungskosten
 * @property {string} land_share
 * @property {string} building_share
 * @property {string} amount AfA of the chosen year, "0" if there is none
 * @property {string} rate
 * @property {number} first_year year the rental starts
 * @property {{label: string, amount: string, sources: {id: number, label: string}[]}[]} costs
 * @property {{first: number, last: number, amount: string, rate: string}[]} plan
 */

/**
 * @param {number} year
 * @returns {Promise<{year: number, profile_missing: boolean, missing: string[], warnings: string[],
 *   price_docs: number[], result: AfaResult|null, rules: {title: string, why: string, source: string}[]}>}
 */
export const getAfa = (year) => request(`/afa?year=${year}`)
