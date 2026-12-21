import { request } from './client'

/**
 * @typedef {Object} RentYear one calendar year whose price change counts
 * @property {number} year
 * @property {string} change VPI change in percent, German format
 * @property {string} counted the part that may be passed on, in percent
 * @property {number} months full months after the base month
 *
 * @typedef {Object} RentData
 * @property {number} year the increase on 1 April of this year
 * @property {Object<string, string>} settings miete.art, miete.hauptmietzins, miete.basis, miete.klausel, clause
 * @property {{id: string, label: string, why: string, capped: boolean, none?: boolean}[]} kinds
 * @property {{rent: string, new: string, difference: string, years: RentYear[]}|null} result amounts as plain decimals
 * @property {string} problem why there is no result
 * @property {{year: number, value: string}[]} index VPI 2020 annual averages
 * @property {{date: string, text: string, model: string}|null} check the last news check of the year
 * @property {string} source law, @property {string} explained, @property {string} vpi_source, @property {string} mrg_source
 */

const post = (url, body) =>
  request(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body ?? {}) })

/** @returns {Promise<RentData>} */
export const getRent = (year) => request(`/miete?year=${year}`)
export const saveRent = (year, values) => post(`/miete/settings?year=${year}`, { values })
export const applyRent = (year) => post(`/miete/applied?year=${year}`)
export const updateIndex = (year) => post(`/miete/index?year=${year}`)
export const checkNews = (year) => post(`/miete/check?year=${year}`)
