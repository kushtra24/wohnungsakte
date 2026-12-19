import { request } from './client'

/** @returns {Promise<{last: string|null, allowed: boolean}>} allowed: only on the computer the app runs on */
export const getBackupInfo = () => request('/backup/info')
export const backupUrl = '/api/backup'
