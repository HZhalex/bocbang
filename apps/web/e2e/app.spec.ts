import { type ChildProcess, spawn } from 'node:child_process'
import { readFile } from 'node:fs/promises'
import { createInterface } from 'node:readline'
import { type Page, test as base, expect } from '@playwright/test'

const test = base.extend<{ scenario: string; app: Page }>({
  scenario: ['ready', { option: true }],
  app: async ({ page, scenario }, use, info) => {
    // BOCBANG_PYTHON is for machines without uv, like a prepared CI step.
    const python = process.env['BOCBANG_PYTHON']
    // Playwright empties this folder at the start of the next run.
    const script = ['e2e/server.py', scenario, info.outputPath('data')]
    const server: ChildProcess = python
      ? spawn(python, script)
      : spawn('uv', ['run', 'python', ...script])
    server.stderr?.pipe(process.stderr)
    const address = await new Promise<string>((resolve, reject) => {
      if (server.stdout) createInterface(server.stdout).once('line', resolve)
      server.once('error', reject)
      server.once('exit', (code) => reject(new Error(`server exited with ${code}`)))
    })
    await page.goto(address)
    await use(page)
    server.kill()
  },
})

/** A real WAV: a quiet tone, so the server's own decoder has something to read. */
function wav(seconds: number): Buffer {
  const rate = 16_000
  const samples = Buffer.alloc(rate * seconds * 2)
  for (let i = 0; i < rate * seconds; i++) {
    samples.writeInt16LE(Math.round(8000 * Math.sin(i / 6)), i * 2)
  }
  const header = Buffer.alloc(44)
  header.write('RIFF', 0)
  header.writeUInt32LE(36 + samples.length, 4)
  header.write('WAVEfmt ', 8)
  header.writeUInt32LE(16, 16)
  header.writeUInt16LE(1, 20)
  header.writeUInt16LE(1, 22)
  header.writeUInt32LE(rate, 24)
  header.writeUInt32LE(rate * 2, 28)
  header.writeUInt16LE(2, 32)
  header.writeUInt16LE(16, 34)
  header.write('data', 36)
  header.writeUInt32LE(samples.length, 40)
  return Buffer.concat([header, samples])
}

const audio = (name: string, seconds = 2) => ({
  name,
  mimeType: 'audio/wav',
  buffer: wav(seconds),
})
const rows = (page: Page) => page.getByRole('list', { name: 'Danh sách file' }).getByRole('listitem')

test('a batch goes from upload to zip', async ({ app }) => {
  await app.getByLabel('Chọn file audio').setInputFiles([
    audio('Bài giảng 04.wav', 80),
    audio('interview.wav'),
    { name: 'broken.mp3', mimeType: 'audio/mpeg', buffer: Buffer.from('not audio') },
  ])
  await expect(rows(app)).toHaveCount(3)
  await expect(app.getByRole('progressbar')).toBeVisible()
  await expect(app.getByText('Đã xong 2 file')).toBeVisible()
  await expect(rows(app).filter({ hasText: 'broken.mp3' })).toContainText('Không đọc được file này')

  await rows(app).filter({ hasText: 'interview' }).getByText('interview').click()
  await expect(app.getByRole('heading', { level: 2 })).toHaveText('interview')
  await expect(app.getByRole('region', { name: 'Văn bản' })).toContainText('This is piece')

  await app.getByLabel('Tải về dạng').selectOption('docx')
  const downloading = app.waitForEvent('download')
  await app.getByRole('button', { name: 'Tải tất cả (2)' }).click()
  const download = await downloading
  expect(download.suggestedFilename()).toBe('Bóc Băng.zip')
  const zip = await readFile(await download.path())
  expect(zip.includes(Buffer.from('Bài giảng 04.docx'))).toBe(true)
  expect(zip.includes(Buffer.from('interview.docx'))).toBe(true)
})

test('dropping files anywhere in the window adds them', async ({ app }) => {
  const data = await app.evaluateHandle((bytes) => {
    const transfer = new DataTransfer()
    for (const name of ['one.wav', 'two.wav']) {
      transfer.items.add(new File([new Uint8Array(bytes)], name))
    }
    return transfer
  }, [...wav(1)])
  const heading = app.getByRole('heading', { level: 2 })
  await heading.dispatchEvent('dragenter', { dataTransfer: data })
  await expect(app.getByText('Thả ra để thêm file')).toBeVisible()
  await heading.dispatchEvent('drop', { dataTransfer: data })
  await expect(app.getByText('Thả ra để thêm file')).toBeHidden()
  await expect(rows(app)).toHaveCount(2)
  await expect(app.getByText('Đã xong 2 file')).toBeVisible()
})

test('removing finished text asks first', async ({ app }) => {
  await app.getByLabel('Chọn file audio').setInputFiles(audio('talk.wav'))
  await expect(app.getByText('Đã xong 1 file')).toBeVisible()
  await app.getByRole('button', { name: 'Bỏ file talk.wav' }).click()
  // The safe answer has the focus, so pressing Enter by reflex loses nothing.
  await expect(app.getByRole('button', { name: 'Giữ lại' })).toBeFocused()
  await app.getByRole('button', { name: 'Bỏ file', exact: true }).click()
  await expect(rows(app)).toHaveCount(0)
  await expect(app.getByRole('heading', { level: 2 })).toContainText('Đưa file ghi âm')
})

test('the smallest window still fits everything', async ({ app }) => {
  await app.setViewportSize({ width: 860, height: 560 })
  const long = `${'A very long recording name '.repeat(6)}.wav`
  await app.getByLabel('Chọn file audio').setInputFiles([audio(long), audio('b.wav')])
  await expect(app.getByText('Đã xong 2 file')).toBeVisible()
  const overflow = await app.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow).toBe(0)
  for (const name of ['Tải file này', 'Tải tất cả (2)']) {
    await expect(app.getByRole('button', { name })).toBeInViewport({ ratio: 1 })
  }
})

/** Where the ink of `text` ends, in pixels: how high it reaches and how far right it goes. */
async function ink(page: Page, font: string, text: string) {
  await page.evaluate(
    ([family, letters]) => {
      const probe = document.createElement('div')
      probe.id = 'probe'
      probe.textContent = letters
      probe.style.cssText = `position:fixed;top:0;left:0;z-index:9;padding:40px;width:260px;
        background:#fff;color:#000;font:400 100px/1.6 var(${family})`
      document.body.append(probe)
    },
    [font, text] as const,
  )
  await page.evaluate(() => document.fonts.ready)
  const picture = (await page.locator('#probe').screenshot()).toString('base64')
  return page.evaluate(async (png) => {
    document.getElementById('probe')?.remove()
    const image = new Image()
    image.src = `data:image/png;base64,${png}`
    await image.decode()
    const canvas = new OffscreenCanvas(image.width, image.height)
    const context = canvas.getContext('2d') as OffscreenCanvasRenderingContext2D
    context.drawImage(image, 0, 0)
    const { data, width } = context.getImageData(0, 0, image.width, image.height)
    let top = image.height
    let right = 0
    for (let i = 0; i < data.length; i += 4) {
      if ((data[i] ?? 255) > 127) continue
      top = Math.min(top, Math.floor(i / 4 / width))
      right = Math.max(right, (i / 4) % width)
    }
    return { top, right }
  }, picture)
}

test('accents sit on their letters', async ({ app }) => {
  // Version 6.0.0 of both font packages draws the grave of these letters beside or over the hat,
  // but only when another letter comes before them.
  const pairs = [
    ['vê', 'về'],
    ['vâ', 'vầ'],
    ['vô', 'vồ'],
  ] as const
  for (const font of ['--ui', '--reading']) {
    for (const [plain, accented] of pairs) {
      const without = await ink(app, font, plain)
      const drawn = await ink(app, font, accented)
      expect.soft(drawn.top, `${accented} in ${font}`).toBeLessThan(without.top - 8)
      expect.soft(drawn.right, `${accented} in ${font}`).toBeLessThan(without.right + 8)
    }
  }
})

test.describe('first start without a network', () => {
  test.use({ scenario: 'no-network' })
  test('files wait, and continue once the model arrives', async ({ app }) => {
    await expect(app.getByText('Không kết nối được mạng.')).toBeVisible()
    await app.getByLabel('Chọn file audio').setInputFiles(audio('talk.wav'))
    await expect(rows(app)).toContainText('Đang chờ')
    await app.getByRole('button', { name: 'Tải tiếp' }).click()
    await expect(app.getByText('Đã xong 1 file')).toBeVisible()
    await expect(app.getByLabel('Chuẩn bị lần đầu')).toBeHidden()
  })
})
