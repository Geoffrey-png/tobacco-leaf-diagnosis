// generate-icons.mjs — 生成 tabBar 占位图标 PNG
// 运行: node scripts/generate-icons.mjs
import { writeFileSync, mkdirSync } from 'fs'
import { join, dirname } from 'path'
import { fileURLToPath } from 'url'
import { deflateSync } from 'zlib'

const __dirname = dirname(fileURLToPath(import.meta.url))
const outDir = join(__dirname, '..', 'miniprogram', 'src', 'static')
mkdirSync(outDir, { recursive: true })

/** 生成极简 PNG（纯色方块） */
function createPng(size, r, g, b, alpha = 255) {
  // PNG signature
  const sig = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10])

  // IHDR chunk
  const ihdrData = Buffer.alloc(13)
  ihdrData.writeUInt32BE(size, 0)   // width
  ihdrData.writeUInt32BE(size, 4)   // height
  ihdrData[8] = 8                   // bit depth
  ihdrData[9] = 6                   // color type: RGBA
  ihdrData[10] = 0                  // compression
  ihdrData[11] = 0                  // filter
  ihdrData[12] = 0                  // interlace
  const ihdr = makeChunk('IHDR', ihdrData)

  // IDAT chunk — raw pixel rows (filter byte 0 + RGBA per pixel)
  const row = Buffer.alloc(1 + size * 4)
  row[0] = 0 // no filter
  for (let x = 0; x < size; x++) {
    row[1 + x * 4] = r
    row[1 + x * 4 + 1] = g
    row[1 + x * 4 + 2] = b
    row[1 + x * 4 + 3] = alpha
  }
  const rawRows = Buffer.concat(Array(size).fill(row))
  const compressed = deflateSync(rawRows)
  const idat = makeChunk('IDAT', compressed)

  // IEND chunk
  const iend = makeChunk('IEND', Buffer.alloc(0))

  return Buffer.concat([sig, ihdr, idat, iend])
}

function makeChunk(type, data) {
  const len = Buffer.alloc(4)
  len.writeUInt32BE(data.length, 0)
  const typeB = Buffer.from(type, 'ascii')
  const crcData = Buffer.concat([typeB, data])
  const crc = Buffer.alloc(4)
  crc.writeUInt32BE(crc32(crcData), 0)
  return Buffer.concat([len, typeB, data, crc])
}

function crc32(buf) {
  let crc = 0xFFFFFFFF
  for (let i = 0; i < buf.length; i++) {
    crc ^= buf[i]
    for (let j = 0; j < 8; j++) {
      crc = (crc >>> 1) ^ (crc & 1 ? 0xEDB88320 : 0)
    }
  }
  return (crc ^ 0xFFFFFFFF) >>> 0
}

const SIZE = 81
// 检测 tab — 灰色 / 绿色
writeFileSync(join(outDir, 'tab-detect.png'), createPng(SIZE, 153, 153, 153))
writeFileSync(join(outDir, 'tab-detect-active.png'), createPng(SIZE, 46, 139, 87))
// 历史 tab — 灰色 / 绿色
writeFileSync(join(outDir, 'tab-history.png'), createPng(SIZE, 153, 153, 153))
writeFileSync(join(outDir, 'tab-history-active.png'), createPng(SIZE, 46, 139, 87))

console.log('✅ TabBar icons generated in', outDir)
