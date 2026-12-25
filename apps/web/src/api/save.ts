import type { ExportFormat } from '../domain/types'
import { api } from './client'

export type SaveResult = 'saved' | 'cancelled' | 'failed'

declare global {
  interface Window {
    /** Present only inside the desktop window. See apps/desktop/bocbang_desktop/save.py. */
    pywebview?: {
      api?: { save?: (jobId: string | null, format: ExportFormat) => Promise<SaveResult> }
    }
  }
}

/** Saves one file, or all finished files when `jobId` is null. */
export async function saveExport(jobId: string | null, format: ExportFormat): Promise<SaveResult> {
  const native = window.pywebview?.api?.save
  if (native) return native(jobId, format)
  try {
    const { name, data } = await api.export(jobId, format)
    downloadInBrowser(name, data)
    return 'saved'
  } catch {
    return 'failed'
  }
}

/** For development, where the page is open in an ordinary browser. */
function downloadInBrowser(name: string, data: Blob): void {
  const url = URL.createObjectURL(data)
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 60_000)
}
