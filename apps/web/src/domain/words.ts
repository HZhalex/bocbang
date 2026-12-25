import type { Job, JobFailure, ModelFailure } from './types'
import { percent, queueSecondsLeft, secondsLeft } from './progress'

/** Every number and state the user reads, in Vietnamese. */

export function duration(ms: number): string {
  const seconds = Math.round(ms / 1000)
  if (seconds < 60) return `${seconds} giây`
  return hoursAndMinutes(Math.round(seconds / 60))
}

export function waiting(seconds: number): string {
  if (seconds < 60) return 'dưới 1 phút'
  return `khoảng ${hoursAndMinutes(Math.ceil(seconds / 60))}`
}

function hoursAndMinutes(minutes: number): string {
  if (minutes < 60) return `${minutes} phút`
  const rest = minutes % 60
  return `${Math.floor(minutes / 60)} giờ${rest ? ` ${rest} phút` : ''}`
}

export function clock(ms: number): string {
  const seconds = Math.floor(ms / 1000)
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor(seconds / 60) % 60
  const tail = String(seconds % 60).padStart(2, '0')
  return hours ? `${hours}:${String(minutes).padStart(2, '0')}:${tail}` : `${minutes}:${tail}`
}

export function size(bytes: number): string {
  const megabytes = bytes / 1_000_000
  if (megabytes < 1000) return `${Math.round(megabytes)} MB`
  return `${(megabytes / 1000).toFixed(1).replace('.', ',')} GB`
}

/** `position` counts waiting files from 0. */
export function jobLine(job: Job, position: number, speed: number | null): string {
  if (job.status === 'done') return `Đã xong, ${duration(job.durationMs ?? 0)}`
  if (job.status === 'failed') return JOB_FAILURE[job.failure ?? 'engine_failed'].short
  if (job.status === 'queued') {
    return position === 0 ? 'Đang chờ, tới lượt kế tiếp' : `Đang chờ, đứng thứ ${position + 1}`
  }
  const left = secondsLeft(job, speed)
  return `Đang bóc ${percent(job)}%${left === null ? '' : `, còn ${waiting(left)}`}`
}

export function queueLine(jobs: Job[], speed: number | null): string {
  const open = jobs.filter((job) => job.status === 'queued' || job.status === 'running').length
  const done = jobs.filter((job) => job.status === 'done').length
  if (open === 0) return done ? `Đã xong ${done} file` : ''
  const left = queueSecondsLeft(jobs, speed)
  return left === null ? `Còn ${open} file` : `Còn ${open} file, ${waiting(left)} nữa là xong hết`
}

export const JOB_FAILURE: Record<JobFailure, { short: string; help: string }> = {
  unreadable_audio: {
    short: 'Không đọc được file này',
    help: 'File bị hỏng, chưa tải về đủ, hoặc không phải file audio. Hãy mở thử bằng trình nghe nhạc. Nếu vẫn không nghe được thì tải lại file rồi thêm lần nữa.',
  },
  no_audio_track: {
    short: 'File không có âm thanh',
    help: 'File mở được nhưng bên trong không có tiếng. Hãy kiểm tra xem bạn có chọn nhầm file không.',
  },
  source_missing: {
    short: 'Không còn file gốc',
    help: 'Bản audio tạm đã bị xoá khỏi máy trước khi bóc xong. Hãy thêm lại file.',
  },
  engine_failed: {
    short: 'Bóc chưa thành công',
    help: 'Máy có thể đang thiếu bộ nhớ. Hãy đóng bớt chương trình khác rồi bấm Thử lại.',
  },
}

export const MODEL_FAILURE: Record<ModelFailure, string> = {
  no_network: 'Không kết nối được mạng. Kiểm tra mạng rồi bấm Tải tiếp, phần đã tải vẫn còn.',
  disk_full: 'Ổ đĩa không đủ chỗ. Hãy xoá bớt để trống ít nhất 2 GB rồi bấm Tải tiếp.',
  corrupt: 'Phần đã tải bị lỗi nên phải tải lại từ đầu. Bấm Tải tiếp để bắt đầu.',
  unknown: 'Chưa tải được. Bấm Tải tiếp để thử lại.',
}
