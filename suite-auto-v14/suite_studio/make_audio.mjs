// Final sound + "improver" look, then mux. Usage (in skill/template): node make_audio.mjs <silent_video.mp4> <out.mp4>
// IMPROVE=0 turns the picture filter off.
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
// Improver: a little more brightness/contrast/colour, crisp edges, and a soft glow (blurred copy blended with "screen").
const improve = process.env.IMPROVE !== '0'
const vf = 'split[a][b];[b]gblur=sigma=22,eq=brightness=-0.02:contrast=1.1[g];[a][g]blend=all_mode=screen:all_opacity=0.16,' +
  'eq=brightness=0.025:contrast=1.07:saturation=1.2:gamma=1.03,unsharp=5:5:0.7:3:3:0.0'
const vArgs = improve ? ['-vf', vf, '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p'] : ['-c:v', 'copy']
const r = spawnSync(FF, ['-v', 'error', '-y', '-i', silent, '-i', base, '-map', '0:v', '-map', '1:a', ...vArgs, '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], { stdio: 'inherit' })
process.exit(r.status ?? 1)
