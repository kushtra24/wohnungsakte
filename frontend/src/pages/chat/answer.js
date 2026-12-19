import MarkdownIt from 'markdown-it'

// Answers contain text from the web and from documents: no HTML, and no images (loading one would contact its server).
const md = new MarkdownIt({ html: false, linkify: true, breaks: true }).disable('image')
md.linkify.set({ fuzzyLink: false, fuzzyEmail: false })
md.renderer.rules.link_open = (tokens, i, options, env, self) => {
  if (!tokens[i].attrGet('href').startsWith(env.base)) {
    tokens[i].attrSet('target', '_blank')
    tokens[i].attrSet('rel', 'noreferrer')
  }
  return self.renderToken(tokens, i, options)
}

/** Markdown to safe HTML. "Dokument #12" becomes a link into the app, which lives under `base`. */
export const renderMarkdown = (text, base) =>
  md.render(text.replace(/(?<![[\w])Dokument #(\d+)/g, `[$&](${base}documents/$1)`), { base })

// The parts the answer model is asked for (CHAT_RULES in llm.py)
const titles = {
  'In deinen Unterlagen': 'documents',
  'Allgemeine Rechtslage': 'law',
  'Was das für dich heißt': 'meaning',
  'Prüfen lassen': 'check',
}
// "**Title:** text", "- **Title**: text", "## Title"; not a sentence that only starts with these words
const heading = new RegExp(
  `^\\s*(?:[-*]\\s+|\\d+\\.\\s+)?(?:#{1,6}\\s+)?(\\*\\*)?(${Object.keys(titles).join('|')})(:?)(\\*\\*)?(:?)\\s*(.*)$`,
)
const sourceList = /\n\nQuellen:\n((?:- .*: https?:\/\/\S+(?:\n|$))+)\s*$/

/**
 * Splits an answer into its parts. An answer without them is only `intro`.
 * @param {string} text
 * @returns {{intro: string, parts: {kind: string, title: string, text: string}[], sources: {title: string, url: string}[]}}
 */
export function splitAnswer(text) {
  const found = text.match(sourceList)
  const sources = (found?.[1].trim().split('\n') ?? []).map((line) => {
    const [, title, url] = line.match(/^- (.*): (https?:\/\/\S+)$/)
    return { title, url }
  })
  const intro = []
  const parts = []
  for (const line of (found ? text.slice(0, found.index) : text).split('\n')) {
    const m = line.match(heading)
    const isHeading = m && (m[1] || line.includes('#')) && (m[3] || m[5] || !m[6])
    if (isHeading) parts.push({ kind: titles[m[2]], title: m[2], lines: [m[6]] })
    else (parts.at(-1)?.lines ?? intro).push(line)
  }
  return {
    intro: intro.join('\n').trim(),
    parts: parts.map(({ lines, ...part }) => ({ ...part, text: dedent(lines) })),
    sources,
  }
}

/** Text under a bullet is indented; without its bullet Markdown would read it as code. */
function dedent([first, ...rest]) {
  const indent = Math.min(...rest.filter((l) => l.trim()).map((l) => l.match(/^ */)[0].length))
  return [first, ...rest.map((l) => l.slice(Number.isFinite(indent) ? indent : 0))].join('\n').trim()
}
