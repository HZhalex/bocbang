import { useEffect, useState } from 'react'
import type { SaveResult } from '../../api/save'

interface Props {
  label: string
  doneLabel: string
  strong?: boolean
  action: () => Promise<SaveResult>
}

/** Says for a moment that it worked, in place, where the user is already looking. */
export function ActionButton({ label, doneLabel, strong = false, action }: Props) {
  const [done, setDone] = useState(false)
  useEffect(() => {
    if (!done) return
    const timer = setTimeout(() => setDone(false), 2000)
    return () => clearTimeout(timer)
  }, [done])
  return (
    <button
      type="button"
      className={strong ? 'button action go' : 'button action'}
      onClick={() => void action().then((result) => setDone(result === 'saved'))}
    >
      <span aria-hidden={done}>{label}</span>
      <span aria-hidden={!done}>{doneLabel}</span>
    </button>
  )
}
