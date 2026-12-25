/** What the server sends. Mirrors apps/server/bocbang_server/api/schemas.py. */

export type JobStatus = 'queued' | 'running' | 'done' | 'failed'
export type JobFailure = 'unreadable_audio' | 'no_audio_track' | 'source_missing' | 'engine_failed'

export interface Job {
  id: string
  fileName: string
  status: JobStatus
  durationMs: number | null
  processedMs: number
  failure: JobFailure | null
  canRetry: boolean
}

export type ModelPhase = 'missing' | 'downloading' | 'verifying' | 'ready' | 'failed'
export type ModelFailure = 'no_network' | 'disk_full' | 'corrupt' | 'unknown'

export interface ModelState {
  phase: ModelPhase
  receivedBytes: number
  totalBytes: number
  failure: ModelFailure | null
}

export interface AppState {
  model: ModelState
  speed: number | null
  jobs: Job[]
}

export interface Paragraph {
  startMs: number
  text: string
}

export type ExportFormat = 'txt' | 'docx' | 'srt'
