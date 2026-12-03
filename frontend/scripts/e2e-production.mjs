import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const EDGE =
  process.env.EDGE_PATH ?? 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
const BASE = process.env.E2E_BASE_URL ?? 'http://127.0.0.1:5500'
const SAMPLE = fileURLToPath(
  new URL('../../backend/tests/fixtures/sample.jpg', import.meta.url),
)
const SHOT = fileURLToPath(new URL('../e2e-production.png', import.meta.url))
const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD ?? 'change_me'

const loginResponse = await fetch(`${BASE}/api/auth/login`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ username: 'root', password: ADMIN_PASSWORD }),
})
const loginBody = await loginResponse.json()
const token = loginBody?.data?.token
if (!token) {
  throw new Error(`production login failed: ${JSON.stringify(loginBody)}`)
}

const pageErrors = []
const browser = await chromium.launch({
  executablePath: EDGE,
  headless: true,
  args: ['--no-sandbox', '--disable-gpu'],
})
const context = await browser.newContext({ viewport: { width: 1500, height: 1000 } })
await context.addInitScript((value) => {
  localStorage.setItem('token', value)
}, token)
const page = await context.newPage()
page.setDefaultTimeout(30000)
page.on('pageerror', (err) => pageErrors.push(`pageerror: ${err.message}`))
page.on('console', (msg) => {
  if (msg.type() === 'error') {
    pageErrors.push(`console: ${msg.text()}`)
  }
})
page.on('response', (response) => {
  if (response.status() >= 400) {
    pageErrors.push(`http ${response.status()}: ${response.url()}`)
  }
})

function step(name) {
  console.log(`STEP ${name}`)
}

try {
  step('models page (production dist)')
  await page.goto(`${BASE}/models`)
  await page.getByRole('heading', { name: '模型资产' }).waitFor()
  const dummyRow = page.locator('.el-table__row', { hasText: 'dummy.onnx' })
  await dummyRow.waitFor()
  const hasElementCard = await page.locator('.el-card').count()
  if (hasElementCard === 0) {
    throw new Error('Element Plus components not rendered')
  }

  step('recognize page (production dist)')
  await page.goto(`${BASE}/recognize`)
  await page.getByRole('heading', { name: '病害识别', exact: true }).waitFor()
  await page.locator('input[type=file]').first().setInputFiles(SAMPLE)
  await page.waitForFunction(
    () => {
      const buttons = Array.from(document.querySelectorAll('button'))
      const target = buttons.find((button) => button.textContent?.includes('开始识别'))
      return Boolean(target && !target.disabled)
    },
    undefined,
    { timeout: 20000 },
  )
  await page.getByRole('button', { name: '开始识别' }).click()
  await page.getByText('识别完成').waitFor({ timeout: 60000 })
  await page.getByText('No detection').first().waitFor({ timeout: 30000 })

  step('admin page (production dist)')
  await page.goto(`${BASE}/admin`)
  await page.getByRole('heading', { name: '平台管理' }).waitFor()
  await page.getByRole('tab', { name: '增强脚本' }).click()
  await page.getByText('当前生效脚本').waitFor()

  step('screenshot')
  await page.goto(`${BASE}/recognize`)
  await page.locator('input[type=file]').first().setInputFiles(SAMPLE)
  await page.waitForFunction(
    () => {
      const buttons = Array.from(document.querySelectorAll('button'))
      const target = buttons.find((button) => button.textContent?.includes('开始识别'))
      return Boolean(target && !target.disabled)
    },
    undefined,
    { timeout: 20000 },
  )
  await page.getByRole('button', { name: '开始识别' }).click()
  await page.getByText('识别完成').waitFor({ timeout: 60000 })
  await page.waitForTimeout(800)
  await page.screenshot({ path: SHOT, fullPage: true })

  console.log('PROD_E2E_OK')
  console.log(pageErrors.length ? `BROWSER_ERRORS: ${pageErrors.join(' | ')}` : 'BROWSER_ERRORS: none')
  if (pageErrors.length) {
    process.exitCode = 1
  }
} catch (error) {
  console.log('PROD_E2E_FAILED:', error instanceof Error ? error.stack : String(error))
  console.log('PAGE_ERRORS:', pageErrors.join(' | ') || 'none')
  try {
    await page.screenshot({ path: SHOT, fullPage: true })
  } catch {
    /* ignore */
  }
  process.exitCode = 1
} finally {
  await browser.close()
}
