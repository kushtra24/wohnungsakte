import assert from 'node:assert'
import { test } from 'node:test'
import { renderMarkdown, splitAnswer } from './answer.js'

test('splits the four parts in every way the models write them', () => {
  const { intro, parts, sources } = splitAnswer(
    'Kurz: ja.\n\n**In deinen Unterlagen:** Rechnung\n- **Allgemeine Rechtslage**: gilt\n    - Punkt\n\n' +
      '## Was das für dich heißt\nAnsetzen.\n**Prüfen lassen:**\nSteuerberater\n\nQuellen:\n- BMF: Info: https://bmf.gv.at/a\n',
  )
  assert.equal(intro, 'Kurz: ja.')
  assert.deepEqual(parts.map((p) => [p.kind, p.text]), [
    ['documents', 'Rechnung'], ['law', 'gilt\n- Punkt'], ['meaning', 'Ansetzen.'], ['check', 'Steuerberater'],
  ])
  assert.deepEqual(sources, [{ title: 'BMF: Info', url: 'https://bmf.gv.at/a' }])
})

test('a sentence starting with the same words is not a heading', () => {
  for (const text of ['In deinen Unterlagen finde ich nichts.', 'In deinen Unterlagen: nichts.', '**In deinen Unterlagen** steht nichts.'])
    assert.deepEqual(splitAnswer(text), { intro: text, parts: [], sources: [] })
})

test('renders nothing dangerous and links documents', () => {
  const html = renderMarkdown('<img src=x onerror=a()> ![x](https://evil.example/p) [a](javascript:a()) Dokument #12 https://bmf.gv.at', '/app/')
  assert(!html.includes('<img') && !html.includes('href="javascript'))
  assert(html.includes('<a href="/app/documents/12">Dokument #12</a>'))
  assert(html.includes('<a href="https://bmf.gv.at" target="_blank" rel="noreferrer">'))
})
