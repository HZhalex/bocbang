import { useCallback, useState } from 'react'
import { api } from './api/client'
import { useAppState } from './api/useAppState'
import { useUploads } from './api/useUploads'
import { queueLine } from './domain/words'
import { DropButton } from './features/files/DropButton'
import { FileList } from './features/files/FileList'
import { useFileDrop } from './features/files/useFileDrop'
import { Reader } from './features/reader/Reader'
import { ModelSetup, Welcome } from './features/setup/Welcome'

export function App() {
  const { state, disconnected, refresh } = useAppState()
  const { uploads, add, dismiss } = useUploads(refresh)
  const dragging = useFileDrop(add)
  const [chosenId, setChosenId] = useState<string | null>(null)

  /** The list may already have changed on the server; refreshing shows the truth either way. */
  const change = useCallback(
    (action: Promise<void>) => void action.catch(() => undefined).then(refresh),
    [refresh],
  )

  const jobs = state?.jobs ?? []
  const selected = jobs.find((job) => job.id === chosenId) ?? jobs[0]

  return (
    <div className={dragging ? 'app dragging' : 'app'}>
      <aside>
        <h1>Bóc Băng</h1>
        <DropButton onFiles={add} />
        <FileList
          jobs={jobs}
          uploads={uploads}
          speed={state?.speed ?? null}
          selectedId={selected?.id ?? null}
          onSelect={setChosenId}
          onRemove={(id) => change(api.remove(id))}
          onDismiss={dismiss}
        />
        <p className="summary" role="status">
          {queueLine(jobs, state?.speed ?? null)}
        </p>
      </aside>
      <main>
        {disconnected && (
          <p className="banner" role="alert">
            Phần xử lý đã ngừng. Hãy đóng rồi mở lại Bóc Băng, các file đang chờ vẫn còn.
          </p>
        )}
        {state && <ModelSetup model={state.model} onRetry={() => change(api.downloadModel())} />}
        {selected ? (
          <Reader
            job={selected}
            doneCount={jobs.filter((job) => job.status === 'done').length}
            onRetry={() => change(api.retry(selected.id))}
          />
        ) : (
          state && <Welcome />
        )}
      </main>
      {dragging && <div className="drop-cover">Thả ra để thêm file</div>}
    </div>
  )
}
