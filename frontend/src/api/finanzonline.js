import { request } from './client'

/**
 * @typedef {Object} StepValue a value of the app to copy into FinanzOnline
 * @property {string} key
 * @property {string} label
 * @property {string|null} kz
 * @property {string} shown as it is typed in FinanzOnline
 *
 * @typedef {Object} Step
 * @property {string} id
 * @property {string} title
 * @property {string} where path in FinanzOnline
 * @property {string[]} what
 * @property {string} source official URL
 * @property {StepValue[]} values
 * @property {{key: string, label: string, form: 'e1'|'e1b'}[]} missing still to fill in on that page of the app
 * @property {boolean} done
 *
 * @typedef {{year: number, profile_missing: boolean, available: boolean, steps: Step[]}} FinanzOnlineData
 */

/** @returns {Promise<FinanzOnlineData>} */
export const getSteps = (year) => request(`/finanzonline?year=${year}`)
export const tickStep = (year, id, done) =>
  request(`/finanzonline/${id}?year=${year}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ done }),
  })
