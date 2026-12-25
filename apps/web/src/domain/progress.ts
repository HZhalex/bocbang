import type { Job } from './types'

/** Whole percent. Stays below 100 until the server says the file is done. */
export function percent(job: Job): number {
  if (job.status === 'done') return 100
  if (!job.durationMs) return 0
  return Math.min(99, Math.floor((job.processedMs / job.durationMs) * 100))
}

/** Seconds until this file alone is done, or null when it cannot be known yet. */
export function secondsLeft(job: Job, speed: number | null): number | null {
  if (!speed || job.durationMs === null) return null
  return Math.max(0, job.durationMs - job.processedMs) / 1000 / speed
}

/** Seconds until the whole queue is done, or null when any part of it is unknown. */
export function queueSecondsLeft(jobs: Job[], speed: number | null): number | null {
  const open = jobs.filter((job) => job.status === 'queued' || job.status === 'running')
  if (open.length === 0) return null
  let total = 0
  for (const job of open) {
    const seconds = secondsLeft(job, speed)
    if (seconds === null) return null
    total += seconds
  }
  return total
}
