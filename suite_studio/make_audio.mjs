// Builds the final sound (voice + the suite's own music) with the suite's soundtrack(), then muxes it under the picture.
// Usage (in skill/template): node make_audio.mjs <silent_video.mp4> <out.mp4>
import fs from 'node:fs'
import path from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
const ROOT = path.dirname(fileURLToPath(import.meta.url))
const [, , silent, out] = process.argv
const story = JSON.parse(fs.readFileSync(path.join(ROOT, 'story.json'), 'utf8'))
const { ffmpegPath } = await import('./lib/ffmpeg.mjs')
const FF = await ffmpegPath()
let base = null
try { base = await (await import('./audio/soundtrack.mjs')).soundtrack(ROOT, story) } catch (e) { console.error('soundtrack failed:', e.message) }
if (!base) base = path.join(ROOT, 'voice', 'voice.mp3')
console.log('audio:', base)
const r = spawnSync(FF, ['-v', 'error', '-y', '-i', silent, '-i', base, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], { stdio: 'inherit' })
process.exit(r.status ?? 1)
