// Verificación local con Playwright y el Mermaid incluido en Gradio.
const { chromium } = require("playwright-core")
const fs = require("node:fs")
const path = require("node:path")
const { execFileSync } = require("node:child_process")

const assets = "services/conversational-agent/.venv/lib/python3.12/site-packages/gradio/templates/frontend/assets"
const mermaid = fs.readdirSync(assets).find(name => name.startsWith("mermaid.core-"))
const html = execFileSync("services/conversational-agent/.venv/bin/python", [
  "-c", "from markdown_it import MarkdownIt; from pathlib import Path; print(MarkdownIt().enable('table').render(Path('docs/informe-tecnico.md').read_text()))"
], { encoding: "utf8" })

async function verify() {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM, args: ["--disable-gpu"] })
  try {
    const page = await browser.newPage({ viewport: { width: 1080, height: 850 } })
    await page.route("**/*", route => {
      const url = new URL(route.request().url())
      if (url.origin !== "http://informe.local") return route.abort()
      if (url.pathname === "/") {
        return route.fulfill({ contentType: "text/html", body: `<!doctype html><meta charset="utf-8">
          <style>body{margin:auto;max-width:960px;font:17px/1.5 sans-serif}img,svg{max-width:100%}
          td,th{padding:6px;border-bottom:1px solid #ccc}pre{text-align:center}</style>${html}` })
      }
      const file = path.basename(url.pathname)
      return route.fulfill({ path: path.join(file.endsWith(".png") ? "docs/figuras" : assets, file) })
    })
    await page.goto("http://informe.local/")
    const count = await page.evaluate(async file => {
      const { default: diagrams } = await import("/" + file)
      diagrams.initialize({ startOnLoad: false, theme: "neutral" })
      const blocks = document.querySelectorAll("code.language-mermaid")
      for (const [index, block] of blocks.entries()) {
        const { svg } = await diagrams.render("figure" + index, block.textContent)
        block.parentElement.innerHTML = svg
      }
      for (const image of document.images) await image.decode()
      if (document.body.scrollWidth > innerWidth || document.images.length !== 4) throw Error("Revisar maquetación")
      return { diagrams: blocks.length, figures: document.images.length }
    }, mermaid)
    if (!count.diagrams) throw Error("Faltan diagramas")
    console.log(count.diagrams, "diagramas renderizados y", count.figures, "figuras cargadas")
    if (process.argv[2]) await page.screenshot({ fullPage: true, path: process.argv[2] })
  } finally {
    await browser.close()
  }
}
verify().catch(error => {
  console.error(error)
  process.exitCode = 1
})
