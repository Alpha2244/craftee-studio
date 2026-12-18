// Craftee motion layer (our own addition to the suite): every sub-shot slowly moves, so no frame is a still picture.
// drift(camera, look, u, seed, t): u = seconds since this sub-shot began, seed = which sub-shot it is, t = seconds in the video.
// Four moves, picked by seed: push in, pull back, orbit left, orbit right (all small), plus a tiny handheld sway.
export function drift(camera, look, u, seed, t, strength = 1) {
  if (!look || !(strength > 0)) return
  const p = camera.position
  let vx = p.x - look[0], vy = p.y - look[1], vz = p.z - look[2]
  const dist = Math.hypot(vx, vy, vz)
  if (!(dist > 0.5)) return
  const k = Math.min(u, 2.6) * strength          // sub-shots are short; stop growing after 2.6 s
  const kind = ((seed % 4) + 4) % 4
  let scale = 1, yaw = 0, rise = 0
  if (kind === 0) { scale = 1 - 0.06 * k }                       // push in: up to about 15 % closer over 2.6 s
  else if (kind === 1) { scale = 1 + 0.05 * k; rise = 0.10 * k } // pull back, rising a little
  else if (kind === 2) { yaw = -0.06 * k; scale = 1 - 0.025 * k } // orbit left, slightly closer
  else { yaw = 0.06 * k; scale = 1 - 0.025 * k }                // orbit right
  const c = Math.cos(yaw), s = Math.sin(yaw)
  const nx = (vx * c - vz * s) * scale, nz = (vx * s + vz * c) * scale
  const sway = 0.045 * strength * Math.min(dist / 8, 1.5)     // handheld
  p.set(look[0] + nx + Math.sin(t * 1.7) * sway, look[1] + vy * scale + rise + Math.sin(t * 2.3 + 1) * sway * 0.7, look[2] + nz + Math.cos(t * 1.3) * sway)
  camera.lookAt(look[0], look[1], look[2])
}
