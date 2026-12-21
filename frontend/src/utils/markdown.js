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
