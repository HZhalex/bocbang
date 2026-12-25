import { useEffect, useState } from 'react'
import { api } from '../../api/client'
import type { Job, Paragraph } from '../../domain/types'

/** The text of one file, fetched again whenever the server has got further with it. */
export function useText(job: Job): Paragraph[] | null {
  const [loaded, setLoaded] = useState<{ jobId: string; paragraphs: Paragraph[] } | null>(null)
  const { id, status, processedMs } = job
  useEffect(() => {
    let current = true
    api.text(id).then(
      (paragraphs) => current && setLoaded({ jobId: id, paragraphs }),
      // The file was just removed, or the server is gone; the page already shows either.
      () => undefined,
    )
    return () => {
      current = false
    }
  }, [id, status, processedMs])
  return loaded?.jobId === id ? loaded.paragraphs : null
}
