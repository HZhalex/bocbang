import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { App } from './App'
import type { AppState, Job, ModelState } from './domain/types'

const READY: ModelState = { phase: 'ready', receivedBytes: 0, totalBytes: 100, failure: null }

function job(id: string, changes: Partial<Job> = {}): Job {
  return {
    id,
    fileName: `${id}.mp3`,
    status: 'done',
    durationMs: 60_000,
    processedMs: 60_000,
    failure: null,
    canRetry: false,
    ...changes,
  }
}

/** Stands in for the server at the network edge, so everything above it is real. */
class FakeServer {
  state: AppState = { model: READY, speed: 7.5, jobs: [] }
  requests: string[] = []
  down = false
  stateTakesMs = 0
  uploadStatus = 201
  slowUpload = ''
  exportAnswer = () => Response.json(null)
  text = [{ startMs: 0, text: 'Good morning, everyone.' }]

  fetch = async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const url = String(input)
    const method = init?.method ?? 'GET'
    if (this.down) throw new TypeError('Failed to fetch')
    if (method !== 'GET') {
      this.requests.push(`${method} ${decodeURIComponent(url)}`)
      if (!new Headers(init?.headers).has('X-BocBang')) return new Response(null, { status: 403 })
    }
    if (url === '/api/state') {
      const answer = Response.json(this.state)
      if (this.stateTakesMs) await new Promise((done) => setTimeout(done, this.stateTakesMs))
      return answer
    }
    if (url.endsWith('/text')) return Response.json(this.text)
    if (url.includes('/export?')) return this.exportAnswer()
    if (method === 'POST' && url.startsWith('/api/jobs?name=')) {
      if (this.uploadStatus !== 201) {
        return Response.json({ detail: 'disk_full' }, { status: this.uploadStatus })
      }
      const name = decodeURIComponent(url.split('name=')[1] ?? '')
      if (name === this.slowUpload) await new Promise((resolve) => setTimeout(resolve, 50))
      const added = job(name, { fileName: name, status: 'queued', processedMs: 0 })
      this.state = { ...this.state, jobs: [...this.state.jobs, added] }
      return Response.json(added, { status: 201 })
    }
    if (method === 'DELETE') {
      const id = url.split('/').at(-1)
      this.state = { ...this.state, jobs: this.state.jobs.filter((j) => j.id !== id) }
      return new Response(null, { status: 204 })
    }
    return Response.json(null)
  }
}

let server: FakeServer

beforeEach(() => {
  server = new FakeServer()
  vi.stubGlobal('fetch', server.fetch)
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

const list = () => screen.getByRole('list', { name: 'Danh sách file' })

describe('adding files', () => {
  it('explains itself when empty', async () => {
    render(<App />)
    expect(await screen.findByRole('heading', { level: 2 })).toHaveTextContent('Đưa file ghi âm')
  })

  it('takes many files at once, in the order of their names', async () => {
    server.slowUpload = 'Bài 2.m4a'
    render(<App />)
    const files = ['c.wav', 'Bài 10.m4a', 'Bài 2.m4a'].map((name) => new File(['x'], name))
    await userEvent.upload(screen.getByLabelText('Chọn file audio'), files, { applyAccept: false })
    expect(await within(list()).findByText('Đang chờ, đứng thứ 3')).toBeInTheDocument()
    expect(server.state.jobs.map((added) => added.fileName)).toEqual([
      'Bài 2.m4a',
      'Bài 10.m4a',
      'c.wav',
    ])
    const rows = within(list()).getAllByRole('listitem')
    expect(rows.map((row) => row.querySelector('b')?.textContent)).toEqual([
      'Bài 2.m4a',
      'Bài 10.m4a',
      'c.wav',
    ])
  })

  it('says why a file could not be added and lets the user clear it', async () => {
    server.uploadStatus = 507
    render(<App />)
    await userEvent.upload(screen.getByLabelText('Chọn file audio'), new File(['x'], 'a.mp3'))
    expect(await screen.findByText(/Ổ đĩa hết chỗ/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Bỏ file a.mp3' }))
    expect(screen.queryByText(/Ổ đĩa hết chỗ/)).not.toBeInTheDocument()
  })
})

describe('reading', () => {
  it('shows the text and offers downloads in the chosen format', async () => {
    server.state.jobs = [job('a'), job('b')]
    render(<App />)
    expect(await screen.findByText('Good morning, everyone.')).toBeInTheDocument()
    const save = vi.fn().mockResolvedValue('saved')
    vi.stubGlobal('pywebview', { api: { save } })
    await userEvent.selectOptions(screen.getByLabelText('Tải về dạng'), 'Word (.docx)')
    await userEvent.click(screen.getByRole('button', { name: 'Tải file này' }))
    expect(await screen.findByRole('button', { name: 'Đã tải về' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Tải tất cả (2)' }))
    expect(save.mock.calls).toEqual([
      ['a', 'docx'],
      [null, 'docx'],
    ])
  })

  it('explains a failed save, and stays quiet when the user cancels', async () => {
    server.state.jobs = [job('a')]
    render(<App />)
    const save = vi.fn().mockResolvedValue('failed')
    vi.stubGlobal('pywebview', { api: { save } })
    await userEvent.click(await screen.findByRole('button', { name: 'Tải file này' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Chưa tải về được')
    save.mockResolvedValue('cancelled')
    await userEvent.click(screen.getByRole('button', { name: 'Tải file này' }))
    await waitFor(() => expect(screen.queryByRole('alert')).not.toBeInTheDocument())
    expect(screen.queryByRole('button', { name: 'Đã tải về' })).not.toBeInTheDocument()
  })

  it('does not call an empty answer a saved file', async () => {
    server.state.jobs = [job('a')]
    server.exportAnswer = () => new Response(null, { status: 204 })
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'Tải file này' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Chưa tải về được')
  })

  it('copies the text', async () => {
    server.state.jobs = [job('a')]
    server.text.push({ startMs: 5000, text: 'Second.' })
    const user = userEvent.setup()
    render(<App />)
    await screen.findByText('Second.')
    await user.click(screen.getByRole('button', { name: 'Chép văn bản' }))
    expect(await screen.findByRole('button', { name: 'Đã chép' })).toBeInTheDocument()
    expect(await navigator.clipboard.readText()).toBe('Good morning, everyone.\n\nSecond.')
  })

  it('shows text so far without offering an unfinished file for download', async () => {
    server.state.jobs = [job('a', { status: 'running', processedMs: 27_600 })]
    render(<App />)
    expect(await screen.findByText('Good morning, everyone.')).toBeInTheDocument()
    expect(screen.getByText(/Đang bóc tiếp, được 46%/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /^Tải/ })).not.toBeInTheDocument()
  })

  it('says so when nobody speaks', async () => {
    server.state.jobs = [job('a')]
    server.text = []
    render(<App />)
    expect(await screen.findByText(/Không nghe thấy lời nói/)).toBeInTheDocument()
  })
})

describe('problems', () => {
  it('offers a retry only when it can help', async () => {
    server.state.jobs = [
      job('a', { status: 'failed', failure: 'engine_failed', canRetry: true }),
      job('b', { status: 'failed', failure: 'unreadable_audio' }),
    ]
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'Thử lại' }))
    expect(server.requests).toEqual(['POST /api/jobs/a/retry'])
    await userEvent.click(within(list()).getByText('b.mp3'))
    expect(screen.getByRole('alert')).toHaveTextContent('Không đọc được file này')
    expect(screen.queryByRole('button', { name: 'Thử lại' })).not.toBeInTheDocument()
  })

  it('asks before throwing finished text away, but not for a waiting file', async () => {
    server.state.jobs = [job('a'), job('b', { status: 'queued', processedMs: 0 })]
    render(<App />)
    await userEvent.click(await screen.findByRole('button', { name: 'Bỏ file a.mp3' }))
    expect(screen.getByRole('group', { name: 'Bỏ file a.mp3' })).toHaveTextContent('a.mp3')
    expect(server.requests).toEqual([])
    await userEvent.click(screen.getByRole('button', { name: 'Giữ lại' }))
    await userEvent.click(screen.getByRole('button', { name: 'Bỏ file a.mp3' }))
    await userEvent.click(screen.getByRole('button', { name: 'Bỏ file' }))
    await userEvent.click(await screen.findByRole('button', { name: 'Bỏ file b.mp3' }))
    await waitFor(() => expect(within(list()).queryAllByRole('listitem')).toHaveLength(0))
    expect(server.requests).toEqual(['DELETE /api/jobs/a', 'DELETE /api/jobs/b'])
  })

  it('explains a failed model download and continues it', async () => {
    server.state.model = { phase: 'failed', receivedBytes: 50, totalBytes: 100, failure: 'no_network' }
    render(<App />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Không kết nối được mạng')
    await userEvent.click(screen.getByRole('button', { name: 'Tải tiếp' }))
    expect(server.requests).toEqual(['POST /api/model/download'])
  })

  it('warns when the server stops, and recovers', async () => {
    vi.useFakeTimers()
    server.state.jobs = [job('a')]
    render(<App />)
    await act(() => vi.advanceTimersByTimeAsync(100))
    server.down = true
    await act(() => vi.advanceTimersByTimeAsync(2_000))
    expect(screen.queryByText(/Phần xử lý đã ngừng/)).not.toBeInTheDocument()
    await act(() => vi.advanceTimersByTimeAsync(2_000))
    expect(screen.getByText(/Phần xử lý đã ngừng/)).toBeInTheDocument()
    server.down = false
    await act(() => vi.advanceTimersByTimeAsync(1_000))
    expect(screen.queryByText(/Phần xử lý đã ngừng/)).not.toBeInTheDocument()
  })

  it('keeps up when every answer takes longer than the time between questions', async () => {
    vi.useFakeTimers()
    server.stateTakesMs = 1_500
    server.state.jobs = [job('a')]
    render(<App />)
    await act(() => vi.advanceTimersByTimeAsync(5_000))
    expect(screen.getByText('a.mp3')).toBeInTheDocument()
  })

  it('ignores an old answer that arrives after a newer one', async () => {
    vi.useFakeTimers()
    server.stateTakesMs = 1_500
    render(<App />)
    await act(() => vi.advanceTimersByTimeAsync(500))
    server.stateTakesMs = 0
    server.state = { ...server.state, jobs: [job('a')] }
    await act(() => vi.advanceTimersByTimeAsync(600))
    expect(screen.getByText('a.mp3')).toBeInTheDocument()
    await act(() => vi.advanceTimersByTimeAsync(450))
    expect(screen.getByText('a.mp3')).toBeInTheDocument()
  })
})
