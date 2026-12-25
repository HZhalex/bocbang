// Draws bocbang.svg at every size Windows asks for and packs the pictures into bocbang.ico.
// Usage: node apps/desktop/packaging/make-icon.mjs   (uses the browser that the web tests use)
import { readFile, writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'

const here = (name) => new URL(name, import.meta.url)
const { chromium } = createRequire(here('../../web/package.json'))('@playwright/test')
const SIZES = [16, 20, 24, 32, 40, 48, 64, 256]

const browser = await chromium.launch({ channel: 'msedge' })
const page = await browser.newPage()
const pictures = await page.evaluate(
  async ([svg, sizes]) => {
    const image = new Image()
    image.src = `data:image/svg+xml,${encodeURIComponent(svg)}`
    await image.decode()
    return sizes.map((size) => {
      const canvas = document.createElement('canvas')
      canvas.width = canvas.height = size
      const context = canvas.getContext('2d')
      context.drawImage(image, 0, 0, size, size)
      return {
        png: canvas.toDataURL('image/png').split(',')[1],
        rgba: [...context.getImageData(0, 0, size, size).data],
      }
    })
  },
  [await readFile(here('bocbang.svg'), 'utf8'), SIZES],
)
await browser.close()

/** Old parts of Windows read only bitmaps in the small sizes; 256 is always a PNG. */
function bitmap(size, rgba) {
  const header = Buffer.alloc(40)
  header.writeUInt32LE(40, 0)
  header.writeInt32LE(size, 4)
  header.writeInt32LE(size * 2, 8) // the picture and its mask, one above the other
  header.writeUInt16LE(1, 12)
  header.writeUInt16LE(32, 14)
  const pixels = Buffer.alloc(size * size * 4)
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const [r, g, b, a] = rgba.slice((y * size + x) * 4, (y * size + x) * 4 + 4)
      pixels.set([b, g, r, a], ((size - 1 - y) * size + x) * 4)
    }
  }
  const mask = Buffer.alloc(Math.ceil(size / 32) * 4 * size)
  return Buffer.concat([header, pixels, mask])
}

const images = SIZES.map((size, i) =>
  size === 256 ? Buffer.from(pictures[i].png, 'base64') : bitmap(size, pictures[i].rgba),
)
const table = Buffer.alloc(6 + 16 * SIZES.length)
table.writeUInt16LE(1, 2)
table.writeUInt16LE(SIZES.length, 4)
let offset = table.length
images.forEach((data, i) => {
  const at = 6 + 16 * i
  table[at] = table[at + 1] = SIZES[i] % 256 // 256 is written as 0
  table.writeUInt16LE(1, at + 4)
  table.writeUInt16LE(32, at + 6)
  table.writeUInt32LE(data.length, at + 8)
  table.writeUInt32LE(offset, at + 12)
  offset += data.length
})
await writeFile(here('bocbang.ico'), Buffer.concat([table, ...images]))
