// Terminals in VS Code start in "c:\" while Windows itself says "C:\". Vitest then loads itself
// twice and finds no tests. Starting it from the real path avoids that.
import { realpathSync } from 'node:fs'
import { join } from 'node:path'
import { pathToFileURL } from 'node:url'

const here = realpathSync.native(import.meta.dirname)
process.chdir(here)
await import(pathToFileURL(join(here, 'node_modules', 'vitest', 'vitest.mjs')).href)
