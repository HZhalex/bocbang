import { useState } from 'react'
import { saveExport } from '../../api/save'
import { percent } from '../../domain/progress'
import type { ExportFormat, Job } from '../../domain/types'
import { JOB_FAILURE, clock } from '../../domain/words'
import { ActionButton } from './ActionButton'
import { useText } from './useText'

const FORMATS: Record<ExportFormat, string> = {
  txt: 'Văn bản (.txt)',
  docx: 'Word (.docx)',
  srt: 'Phụ đề (.srt)',
}

interface Props {
  job: Job
  doneCount: number
  onRetry: () => void
}

export function Reader({ job, doneCount, onRetry }: Props) {
  const [format, setFormat] = useState<ExportFormat>('txt')
  const [saveFailed, setSaveFailed] = useState(false)
  const paragraphs = useText(job)
  const save = async (jobId: string | null) => {
    setSaveFailed(false)
    const result = await saveExport(jobId, format)
    setSaveFailed(result === 'failed')
    return result
  }
  const title = job.fileName.replace(/\.[^.]+$/, '')
  return (
    <>
      <header className="reader-top">
        <h2 title={job.fileName}>{title}</h2>
        <div className="reader-actions">
          {job.status === 'done' && (
            <ActionButton
              label="Chép văn bản"
              doneLabel="Đã chép"
              action={() => copy((paragraphs ?? []).map((p) => p.text).join('\n\n'))}
            />
          )}
          {doneCount > 0 && (
            <>
              <label className="format">
                <span>Tải về dạng</span>
                <select
                  value={format}
                  onChange={(event) => setFormat(event.target.value as ExportFormat)}
                >
                  {Object.entries(FORMATS).map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
              {job.status === 'done' && (
                <ActionButton
                  label="Tải file này"
                  doneLabel="Đã tải về"
                  action={() => save(job.id)}
                />
              )}
              <ActionButton
                strong
                label={`Tải tất cả (${doneCount})`}
                doneLabel="Đã tải về"
                action={() => save(null)}
              />
            </>
          )}
        </div>
      </header>
      {saveFailed && (
        <p className="save-failed" role="alert">
          Chưa tải về được. Nếu file cũ đang mở trong Word thì hãy đóng nó rồi thử lại.
        </p>
      )}
      <div className="reader-body" key={job.id} tabIndex={0} role="region" aria-label="Văn bản">
        {paragraphs?.map((paragraph) => (
          <div className="line" key={paragraph.startMs}>
            <time>{clock(paragraph.startMs)}</time>
            <p lang="en">{paragraph.text}</p>
          </div>
        ))}
        <Status job={job} empty={paragraphs?.length === 0} onRetry={onRetry} />
      </div>
    </>
  )
}

function Status({ job, empty, onRetry }: { job: Job; empty: boolean; onRetry: () => void }) {
  if (job.status === 'failed') {
    const failure = JOB_FAILURE[job.failure ?? 'engine_failed']
    return (
      <div className="note" role="alert">
        <h3>{failure.short}</h3>
        <p>{failure.help}</p>
        {job.canRetry && (
          <button type="button" className="button go" onClick={onRetry}>
            Thử lại
          </button>
        )}
      </div>
    )
  }
  if (job.status === 'running') {
    return <p className="note quiet">Đang bóc tiếp, được {percent(job)}%. Chữ sẽ hiện dần ở đây.</p>
  }
  if (job.status === 'queued') {
    return <p className="note quiet">File đang chờ tới lượt. Bạn không cần làm gì thêm.</p>
  }
  if (empty) return <p className="note quiet">Không nghe thấy lời nói nào trong file này.</p>
  return null
}

function copy(text: string): Promise<'saved' | 'failed'> {
  return navigator.clipboard.writeText(text).then(
    () => 'saved',
    () => 'failed',
  )
}
