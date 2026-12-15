// Renderiza y verifica la presentación con Chromium.
const { chromium } = require("playwright-core")
const path = require("node:path")

async function verify() {
  const file = path.resolve(process.argv[2] || "docs/presentacion.html")
  const browser = await chromium.launch({
    executablePath: process.env.CHROMIUM,
    args: ["--disable-gpu"]
  })
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 720 } })
    await page.goto("file://" + file)
    const count = await page.locator(".slide").count()
    if (count !== 14) throw Error("Se esperaban 14 diapositivas")
    await page.keyboard.press("End")
    if ((await page.locator(".slide.is-active").getAttribute("data-slide")) !== "14") {
      throw Error("Fin no llega a la diapositiva 14")
    }
    await page.keyboard.press("Home")
    if ((await page.locator(".slide.is-active").getAttribute("data-slide")) !== "1") {
      throw Error("Inicio no llega a la diapositiva 1")
    }
    await page.keyboard.press("ArrowRight")
    if ((await page.locator(".slide.is-active").getAttribute("data-slide")) !== "2") {
      throw Error("Flecha derecha no avanza")
    }
    await page.keyboard.press("ArrowLeft")
    for (const [width, height] of [[1280,720], [1440,900], [1920,1080]]) {
      await page.setViewportSize({width, height})
      await page.keyboard.press("Home")
      for (let index = 1; index <= count; index++) {
        const active = page.locator(".slide.is-active")
        if (await active.getAttribute("data-slide") !== String(index)) throw Error("Navegación")
        const overflow = await active.evaluate(slide =>
          slide.scrollWidth > slide.clientWidth || slide.scrollHeight > slide.clientHeight ||
          slide.querySelector("small").getBoundingClientRect().bottom > slide.getBoundingClientRect().bottom
        )
        if (overflow) throw Error(`Desbordamiento en ${index} a ${width}`)
        for (const image of await active.locator("img").all()) {
          await image.click()
          if (!await active.locator(".large img").evaluate(img => img.naturalWidth > 0)) throw Error("Figura")
          await page.keyboard.press("Escape")
        }
        for (const diagram of await active.locator(".diagram").all()) {
          const labels = await diagram.evaluate(element => {
            const svg = element.querySelector("svg")
            const view = svg.viewBox.baseVal
            return [...svg.querySelectorAll("text")].filter(label => {
              const area = label.getBBox()
              const rect = label.parentElement.querySelector(":scope > rect")
              const bounds = rect ? rect.getBBox() : view
              return area.x < bounds.x || area.y < bounds.y ||
                area.x + area.width > bounds.x + bounds.width ||
                area.y + area.height > bounds.y + bounds.height
            }).map(label => label.textContent)
          })
          if (labels.length) throw Error(`Texto fuera del diagrama ${index}: ${labels}`)
          await diagram.click()
          if (!await diagram.evaluate(d => d.classList.contains("large"))) throw Error("Ampliación")
          await page.keyboard.press("Escape")
          if (await diagram.evaluate(d => d.classList.contains("large"))) throw Error("Cierre")
        }
        if (width === 1280 && process.argv[3]) {
          const output = path.parse(process.argv[3])
          await page.screenshot({path: path.join(output.dir, output.name + "-" + index + ".png")})
        }
        await page.keyboard.press("Space")
      }
      console.log(`14 diapositivas navegables y sin desbordamiento a ${width} × ${height}`)
    }
  } finally {
    await browser.close()
  }
}

verify().catch(error => {
  console.error(error)
  process.exitCode = 1
})
