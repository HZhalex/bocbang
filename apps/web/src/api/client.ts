import type { AppState, ExportFormat, Job, Paragraph } from '../domain/types'

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly detail: string | null,
  ) {
    super(`HTTP ${status}`)
  }
}

/** The server refuses changes without this header. See apps/server/.../guard.py. */
const CHANGE = { 'X-BocBang': '1' }

async function call(path: string, init?: RequestInit): Promise<Response> {
  const response = await fetch(`/api${path}`, init)
  if (!response.ok) {
    const body: unknown = await response.json().catch(() => null)
    const detail = (body as { detail?: unknown } | null)?.detail
    throw new ApiError(response.status, typeof detail === 'string' ? detail : null)
  }
  return response
}

export const api = {
  async state(): Promise<AppState> {
    return (await call('/state')).json()
  },
  async text(jobId: string): Promise<Paragraph[]> {
    return (await call(`/jobs/${jobId}/text`)).json()
  },
  async add(file: File): Promise<Job> {
    const path = `/jobs?name=${encodeURIComponent(file.name)}`
    return (await call(path, { method: 'POST', headers: CHANGE, body: file })).json()
  },
  async retry(jobId: string): Promise<void> {
    await call(`/jobs/${jobId}/retry`, { method: 'POST', headers: CHANGE })
  },
  async remove(jobId: string): Promise<void> {
    await call(`/jobs/${jobId}`, { method: 'DELETE', headers: CHANGE })
  },
  async downloadModel(): Promise<void> {
    await call('/model/download', { method: 'POST', headers: CHANGE })
  },
  /** One file, or all finished files when `jobId` is null. */
  async export(jobId: string | null, format: ExportFormat): Promise<{ name: string; data: Blob }> {
    const path = jobId ? `/jobs/${jobId}/export` : '/export'
    const response = await call(`${path}?format=${format}`)
    const name = response.headers.get('Content-Disposition')?.split("filename*=UTF-8''")[1]
    // A download manager can take the file and leave an empty answer. That is not a saved file.
    if (!name) throw new ApiError(response.status, 'no_file')
    return { name: decodeURIComponent(name), data: await response.blob() }
  },
}
