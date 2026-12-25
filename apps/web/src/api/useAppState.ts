import { useCallback, useEffect, useRef, useState } from 'react'
import type { AppState } from '../domain/types'
import { api } from './client'

const EVERY_MS = 1000
/** One slow answer is not a problem worth showing. */
const MISSES_BEFORE_WARNING = 3

/** Asks the server for its state every second. Why not push: docs/adr/0005. */
export function useAppState() {
  const [state, setState] = useState<AppState | null>(null)
  const [disconnected, setDisconnected] = useState(false)
  const misses = useRef(0)
  const asked = useRef(0)
  const shown = useRef(0)

  const refresh = useCallback(async () => {
    const request = ++asked.current
    try {
      const next = await api.state()
      misses.current = 0
      setDisconnected(false)
      // An older answer arriving late must not undo a newer one.
      if (request < shown.current) return
      shown.current = request
      setState(next)
    } catch {
      misses.current += 1
      if (misses.current >= MISSES_BEFORE_WARNING) setDisconnected(true)
    }
  }, [])

  useEffect(() => {
    void refresh()
    const timer = setInterval(() => void refresh(), EVERY_MS)
    return () => clearInterval(timer)
  }, [refresh])

  return { state, disconnected, refresh }
}
