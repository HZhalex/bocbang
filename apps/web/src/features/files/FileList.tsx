import { useState } from 'react'
import type { Upload } from '../../api/useUploads'
import { percent } from '../../domain/progress'
import type { Job } from '../../domain/types'
import { jobLine } from '../../domain/words'

interface Props {
  jobs: Job[]
  uploads: Upload[]
  speed: number | null
  selectedId: string | null
  onSelect: (jobId: string) => void
  onRemove: (jobId: string) => void
  onDismiss: (key: number) => void
}

export function FileList({
  jobs,
  uploads,
  speed,
  selectedId,
  onSelect,
  onRemove,
  onDismiss,
}: Props) {
  const queued = jobs.filter((job) => job.status === 'queued')
  return (
    <ul className="files" aria-label="Danh sách file">
      {jobs.map((job) => (
        <FileRow
          key={job.id}
          job={job}
          line={jobLine(job, queued.indexOf(job), speed)}
          selected={job.id === selectedId}
          onSelect={() => onSelect(job.id)}
          onRemove={() => onRemove(job.id)}
        />
      ))}
      {uploads.map((upload) => (
        <li key={upload.key} className={upload.error ? 'file bad' : 'file'}>
          <div className="file-main">
            <b title={upload.name}>{upload.name}</b>
            <small>{upload.error ?? 'Đang thêm…'}</small>
          </div>
          {upload.error && (
            <RemoveButton name={upload.name} onClick={() => onDismiss(upload.key)} />
          )}
        </li>
      ))}
    </ul>
  )
}

interface RowProps {
  job: Job
  line: string
  selected: boolean
  onSelect: () => void
  onRemove: () => void
}

function FileRow({ job, line, selected, onSelect, onRemove }: RowProps) {
  const [asking, setAsking] = useState(false)
  // Only finished or half-finished work is worth a question.
  const hasWork = job.status === 'done' || job.status === 'running'
  const classes = ['file', selected && 'on', job.status === 'failed' && 'bad']
  return (
    <li className={classes.filter(Boolean).join(' ')}>
      {asking ? (
        <div className="file-ask" role="group" aria-label={`Bỏ file ${job.fileName}`}>
          <div>
            <b title={job.fileName}>{job.fileName}</b>
            <span>Bỏ file này và văn bản của nó?</span>
          </div>
          <button type="button" className="danger" onClick={onRemove}>
            Bỏ file
          </button>
          <button type="button" autoFocus onClick={() => setAsking(false)}>
            Giữ lại
          </button>
        </div>
      ) : (
        <>
          <button
            type="button"
            className="file-main"
            aria-current={selected ? 'true' : undefined}
            onClick={onSelect}
          >
            <b title={job.fileName}>{job.fileName}</b>
            {job.status === 'running' && (
              <progress max={100} value={percent(job)} aria-label={`Tiến độ ${job.fileName}`} />
            )}
            <small>{line}</small>
          </button>
          <RemoveButton
            name={job.fileName}
            onClick={() => (hasWork ? setAsking(true) : onRemove())}
          />
        </>
      )}
    </li>
  )
}

function RemoveButton({ name, onClick }: { name: string; onClick: () => void }) {
  return (
    <button
      type="button"
      className="file-remove"
      aria-label={`Bỏ file ${name}`}
      title="Bỏ file"
      onClick={onClick}
    >
      <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
        <path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      </svg>
    </button>
  )
}
