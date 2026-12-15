const { chromium } = require("playwright-core")
const assert = require("node:assert/strict")

async function capture() {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM, args:["--disable-gpu"]})
  try {
    for (const mode of ["Reactivo", "Proactivo"]) {
      const page = await browser.newPage({viewport:{width:960, height:1350}})
      await page.route("**/*", route => new URL(route.request().url()).hostname === "127.0.0.1"
        ? route.continue() : route.abort())
      await page.goto("http://127.0.0.1:18010/demo/")
      await page.getByRole("radio", {name:mode}).check()
      const id = page.getByRole("textbox", {name:"ID enmascarado del cliente"})
      await id.fill("100008")
      await id.press("Tab")
      await page.getByRole("button", {name:"Iniciar sesión"}).click()
      const send = page.getByRole("button", {name:"Enviar"})
      const reactive = mode === "Reactivo"
      if (!reactive) await page.getByText(/preaprobada/).waitFor()
      await page.getByRole("textbox", {name:"Mensaje"}).fill(reactive ? "¿Cuánto debo?" : "Sí autorizo")
      await send.click()
      await page.getByText(reactive ? /75000/ : /gestor de la demostración recibió/).waitFor()
      if (!reactive) {
        await page.getByText("Sesión del agente cerrada.").waitFor()
        assert(await send.isDisabled())
      }
      await page.mouse.move(0,0)
      await page.locator("#cobranza-demo").screenshot({
        path:"docs/figuras/gradio-" + mode.toLowerCase() + ".png", animations:"disabled"
      })
      console.log(mode, "verificado con datos sintéticos")
    }
  } finally {
    await browser.close()
  }
}
capture().catch(error => {console.error(error); process.exitCode = 1})
