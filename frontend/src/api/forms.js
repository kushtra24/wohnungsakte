import { request } from './client'

/**
 * @typedef {Object} FormField
 * @property {string} key
 * @property {string} label as on the form
 * @property {string} question what the user is asked
 * @property {'text'|'digits'|'date'|'eur'|'count'|'choice'} type
 * @property {string|null} kz Kennzahl
 * @property {string|null} hint
 * @property {boolean} required
 * @property {{value: string, label: string}[]} choices
 * @property {Object<string, string[]>} only_if other answer -> values with which this field applies
 * @property {boolean} applies with the saved answers
 * @property {boolean} readonly calculated by the app
 * @property {string} origin where a calculated value comes from, or what is missing for it
 * @property {string} value as it is edited
 * @property {boolean} helper not on the official form, only helps to fill it
 * @property {string|null} booked sum of the entries in Einnahmen & Ausgaben
 * @property {string} shown as it is read and copied
 *
 * @typedef {Object} TaxForm
 * @property {'e1'|'e1b'} form
 * @property {number} year
 * @property {number[]} years tax years the app has fields for
 * @property {boolean} profile_missing
 * @property {boolean} available false: no fields for this year, everything below is missing
 * @property {{title: string, fields: FormField[]}[]} sections
 * @property {string} name E1 or E1b
 * @property {string} title
 * @property {string} source official form
 * @property {string|null} help official guide
 * @property {boolean} has_template the empty official PDF is in the data folder
 * @property {string} template_path where to save it
 */

/** @returns {Promise<TaxForm>} */
export const getForm = (form, year) => request(`/forms/${form}?year=${year}`)

/**
 * @param {Object<string, string>} values only the changed answers
 * @returns {Promise<TaxForm & {errors: Object<string, string>}>} errors: key -> message, those were not saved
 */
export const saveForm = (form, year, values) =>
  request(`/forms/${form}?year=${year}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ values }),
  })

export const formPdfUrl = (form, year) => `/api/forms/${form}/pdf?year=${year}`
