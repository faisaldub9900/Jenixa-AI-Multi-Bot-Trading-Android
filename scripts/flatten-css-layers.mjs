import fs from 'node:fs'
import path from 'node:path'

const dir = process.argv[2]
if (!dir || !fs.existsSync(dir)) throw new Error('CSS asset directory is missing')

function flattenLayers(css) {
  // CSS cascade layers are unsupported by older Android System WebViews.
  // Remove only the @layer wrappers while preserving the original rule order.
  css = css.replace(/@layer\\s+[^;{}]+;/g, '')
  let out = ''
  let i = 0
  let quote = ''
  let comment = false
  const stack = []
  let headerStart = 0
  while (i < css.length) {
    const ch = css[i], next = css[i + 1]
    if (comment) {
      if (ch === '*' && next === '/') { comment = false; out += '*/'; i += 2; continue }
      out += ch; i++; continue
    }
    if (quote) {
      out += ch
      if (ch === '\\\\' && i + 1 < css.length) { out += css[i + 1]; i += 2; continue }
      if (ch === quote) quote = ''
      i++; continue
    }
    if (ch === '/' && next === '*') { comment = true; out += '/*'; i += 2; continue }
    if (ch === '"' || ch === "'") { quote = ch; out += ch; i++; continue }
    if (ch === '{') {
      const header = css.slice(headerStart, i).trim()
      const isLayer = /^@layer\\b/.test(header)
      stack.push(isLayer)
      if (!isLayer) out += ch
      headerStart = i + 1
      i++; continue
    }
    if (ch === '}') {
      const isLayer = stack.pop()
      if (!isLayer) out += ch
      headerStart = i + 1
      i++; continue
    }
    out += ch
    if (ch === ';') headerStart = i + 1
    i++
  }
  return out
}

for (const name of fs.readdirSync(dir)) {
  if (!name.endsWith('.css')) continue
  const file = path.join(dir, name)
  fs.writeFileSync(file, flattenLayers(fs.readFileSync(file, 'utf8')))
  console.log('Flattened CSS layers:', name)
}
