import { useCallback, useRef, useState } from 'react'
import { ApiError, api } from './client'

export interface Upload {
  key: number
  name: string
  error: string | null
}

/** "Bài 2" before "Bài 10", like Windows Explorer. */
const BY_NAME = new Intl.Collator('vi', { numeric: true })

/**
 * Sends files one after another, so the list keeps the order the user expects.
 * Windows hands over a dragged batch starting with the file under the mouse, hence the sorting.
 */
export function useUploads(onAdded: () => Promise<void>) {
  const [uploads, setUploads] = useState<Upload[]>([])
  const waiting = useRef<{ key: number; file: File }[]>([])
  const sending = useRef(false)
  const nextKey = useRef(0)

  const sendAll = useCallback(async () => {
    if (sending.current) return
    sending.current = true
    for (let next = waiting.current.shift(); next; next = waiting.current.shift()) {
      const { key, file } = next
      try {
        await api.add(file)
        await onAdded()
        setUploads((all) => all.filter((upload) => upload.key !== key))
      } catch (error) {
        setUploads((all) =>
          all.map((upload) => (upload.key === key ? { ...upload, error: reason(error) } : upload)),
        )
      }
    }
    sending.current = false
  }, [onAdded])

  const add = useCallback(
    (files: File[]) => {
      const added = files
        .toSorted((a, b) => BY_NAME.compare(a.name, b.name))
        .map((file) => ({ key: nextKey.current++, file }))
      waiting.current.push(...added)
      setUploads((all) => [
        ...all,
        ...added.map(({ key, file }) => ({ key, name: file.name, error: null })),
      ])
      void sendAll()
    },
    [sendAll],
  )

  const dismiss = useCallback((key: number) => {
    setUploads((all) => all.filter((upload) => upload.key !== key))
  }, [])

  return { uploads, add, dismiss }
}

function reason(error: unknown): string {
  if (error instanceof ApiError && error.detail === 'disk_full') {
    return 'Ổ đĩa hết chỗ. Hãy xoá bớt rồi thêm lại file.'
  }
  return 'Chưa thêm được. Nếu đây là thư mục, hãy mở ra và chọn các file bên trong.'
}
