import { describe, expect, it } from 'vitest'
import { percent, queueSecondsLeft, secondsLeft } from './progress'
import type { Job } from './types'
import { clock, duration, jobLine, queueLine, size, waiting } from './words'

function job(changes: Partial<Job> = {}): Job {
  return {
    id: 'a',
    fileName: 'a.mp3',
    status: 'queued',
    durationMs: 600_000,
    processedMs: 0,
    failure: null,
    canRetry: false,
    ...changes,
  }
}

describe('percent', () => {
  it('never claims to be finished early, even when the header length was wrong', () => {
    expect(percent(job({ status: 'running', processedMs: 700_000 }))).toBe(99)
    expect(percent(job({ status: 'running', processedMs: 276_000 }))).toBe(46)
  })
  it('copes with an unknown length', () => {
    expect(percent(job({ status: 'running', durationMs: null, processedMs: 5 }))).toBe(0)
    expect(percent(job({ status: 'done', durationMs: 0 }))).toBe(100)
  })
})

describe('time left', () => {
  it('uses the measured speed', () => {
    expect(secondsLeft(job({ processedMs: 300_000 }), 7.5)).toBe(40)
    expect(secondsLeft(job(), null)).toBeNull()
  })
  it('adds up everything still open', () => {
    const jobs = [job({ status: 'done' }), job({ status: 'running', processedMs: 300_000 }), job()]
    expect(queueSecondsLeft(jobs, 10)).toBe(90)
  })
  it('says nothing rather than guess', () => {
    expect(queueSecondsLeft([job(), job({ durationMs: null })], 10)).toBeNull()
    expect(queueSecondsLeft([job({ status: 'done' })], 10)).toBeNull()
  })
})

describe('words', () => {
  it.each([
    [3_400, '3 giây'],
    [59_700, '1 phút'],
    [48 * 60_000, '48 phút'],
    [60 * 60_000, '1 giờ'],
    [72 * 60_000, '1 giờ 12 phút'],
  ])('duration %i', (ms, text) => expect(duration(ms)).toBe(text))

  it.each([
    [20, 'dưới 1 phút'],
    [61, 'khoảng 2 phút'],
    [4_000, 'khoảng 1 giờ 7 phút'],
  ])('waiting %i', (seconds, text) => expect(waiting(seconds)).toBe(text))

  it.each([
    [0, '0:00'],
    [86_400, '1:26'],
    [3_661_000, '1:01:01'],
  ])('clock %i', (ms, text) => expect(clock(ms)).toBe(text))

  it('size uses a decimal comma', () => {
    expect(size(1_404_711_296)).toBe('1,4 GB')
    expect(size(492_000_000)).toBe('492 MB')
  })

  it('describes each state', () => {
    expect(jobLine(job(), 0, null)).toBe('Đang chờ, tới lượt kế tiếp')
    expect(jobLine(job(), 2, null)).toBe('Đang chờ, đứng thứ 3')
    const running = job({ status: 'running', processedMs: 276_000 })
    expect(jobLine(running, -1, null)).toBe('Đang bóc 46%')
    expect(jobLine(running, -1, 1)).toBe('Đang bóc 46%, còn khoảng 6 phút')
    expect(jobLine(job({ status: 'failed', failure: 'no_audio_track' }), -1, 1)).toBe(
      'File không có âm thanh',
    )
  })

  it('sums up the queue', () => {
    expect(queueLine([], 1)).toBe('')
    expect(queueLine([job({ status: 'done' })], 1)).toBe('Đã xong 1 file')
    expect(queueLine([job(), job()], null)).toBe('Còn 2 file')
    expect(queueLine([job(), job()], 10)).toBe('Còn 2 file, khoảng 2 phút nữa là xong hết')
  })
})
