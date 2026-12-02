// Copies frontend/dist/ to backend/static/ (cross-platform).
// Flask (backend/app.py) serves the React build from backend/static/.
import { cpSync, existsSync, rmSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const src = resolve(root, 'dist')
const dest = resolve(root, '..', 'backend', 'static')

if (!existsSync(src)) {
  console.error(`Build output not found: ${src}. Run "vite build" first.`)
  process.exit(1)
}

rmSync(dest, { recursive: true, force: true })
cpSync(src, dest, { recursive: true })
console.log(`Copied ${src} -> ${dest}`)
