import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const EDGE =
  process.env.EDGE_PATH ?? 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
const BASE = process.env.E2E_BASE_URL ?? 'http://127.0.0.1:5173'
const fixture = (name) =>
  fileURLToPath(new URL(`../../backend/tests/fixtures/${name}`, import.meta.url))
const SHOT =
  process.env.E2E_SHOT ?? fileURLToPath(new URL('../e2e-recognition.png', import.meta.url))
const suffix = Date.now().toString().slice(-6)
const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD ?? 'change_me'
const modelDisplay = `识别模型_${suffix}`
const pageErrors = []

const browser = await chromium.launch({
  executablePath: EDGE,
  headless: true,
  args: ['--no-sandbox', '--disable-gpu'],
})
const context = await browser.newContext({ viewport: { width: 1500, height: 1000 } })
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

async function waitRecognizeEnabled() {
  await page.waitForFunction(
    () => {
      const buttons = Array.from(document.querySelectorAll('button'))
      const target = buttons.find((button) => button.textContent?.includes('开始识别'))
      return Boolean(target && !(target).disabled)
    },
    undefined,
    { timeout: 20000 },
  )
}

try {
  step('login')
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('请输入用户名').fill('root')
  await page.getByPlaceholder('请输入密码').fill(ADMIN_PASSWORD)
  await page.getByRole('button', { name: '进入工作台' }).click()
  await page.waitForURL('**/recognize', { timeout: 25000 })

  step('upload image')
  await page.locator('input[type=file]').first().setInputFiles(fixture('sample.jpg'))
  await page.waitForSelector('canvas', { timeout: 25000 })
  await page.waitForTimeout(500)
  await waitRecognizeEnabled()

  step('recognize')
  await page.getByRole('button', { name: '开始识别' }).click()
  await page.getByText('识别完成').waitFor({ timeout: 60000 })
  await page.getByText('No detection').first().waitFor({ timeout: 30000 })

  step('attention snapshot')
  await page.getByRole('button', { name: '注意力快照' }).click()
  await page.getByText('注意力快照已生成').waitFor({ timeout: 60000 })
  await page.getByText('纹理感知').first().waitFor({ timeout: 30000 })

  step('popout')
  const [popup] = await Promise.all([
    context.waitForEvent('page', { timeout: 15000 }),
    page.getByRole('button', { name: '独立窗口' }).click(),
  ])
  await popup.waitForLoadState('domcontentloaded')
  await popup.getByText('No detection').first().waitFor({ timeout: 15000 })
  await popup.close()

  step('models page')
  await page.goto(`${BASE}/models`)
  await page.getByRole('heading', { name: '模型资产' }).waitFor()
  const dummyRow = page.locator('.el-table__row', { hasText: 'dummy.onnx' })
  await dummyRow.waitFor()

  step('download model')
  const [download] = await Promise.all([
    page.waitForEvent('download', { timeout: 30000 }),
    dummyRow.getByRole('button', { name: '下载' }).click(),
  ])
  const filename = download.suggestedFilename()
  if (!filename.endsWith('_model.zip')) {
    throw new Error(`unexpected download filename: ${filename}`)
  }

  step('upload model via dialog')
  await page.getByRole('button', { name: '上传模型' }).click()
  const dialog = page.locator('.el-dialog').filter({ hasText: '上传模型' })
  await dialog.waitFor({ state: 'visible' })
  const inputs = dialog.locator('input[type=file]')
  await inputs.nth(0).setInputFiles(fixture('dummy.onnx'))
  await inputs.nth(1).setInputFiles(fixture('dummy.labels.json'))
  await dialog.getByPlaceholder('不填则使用文件名').fill(modelDisplay)
  await dialog.getByRole('button', { name: '上传' }).click()
  await page.getByText('模型已上传').waitFor({ timeout: 60000 })

  const uploadedRow = page.locator('.el-table__row', { hasText: modelDisplay })
  await uploadedRow.waitFor()
  await uploadedRow.getByRole('button', { name: '删除' }).click()
  await page.locator('.el-message-box').getByRole('button', { name: '删除' }).click()
  await page.getByText(/已删除模型/).waitFor({ timeout: 30000 })

  step('restore current model')
  await page.evaluate(async () => {
    const token = localStorage.getItem('token') || ''
    await fetch('/api/models/select?model_name=dummy.onnx', {
      method: 'POST',
      headers: { 'X-Auth-Token': token },
    })
  })

  step('screenshot')
  await page.goto(`${BASE}/recognize`)
  await page.locator('input[type=file]').first().setInputFiles(fixture('sample.jpg'))
  await waitRecognizeEnabled()
  await page.getByRole('button', { name: '开始识别' }).click()
  await page.getByText('识别完成').waitFor({ timeout: 60000 })
  await page.waitForTimeout(800)
  await page.screenshot({ path: SHOT, fullPage: true })

  if (pageErrors.length) {
    console.log('BROWSER_ERRORS:')
    pageErrors.forEach((item) => console.log(`  ${item}`))
  } else {
    console.log('BROWSER_ERRORS: none')
  }
  console.log('E2E_OK')
} catch (error) {
  console.log('E2E_FAILED:', error instanceof Error ? error.stack : String(error))
  console.log('PAGE_ERRORS:', pageErrors.join(' | ') || 'none')
  try {
    await page.screenshot({ path: SHOT, fullPage: true })
  } catch {
    /* ignore */
  }
  process.exitCode = 1
} finally {
  try {
    if (!page.isClosed()) {
      await page.evaluate(async (prefix) => {
        const token = localStorage.getItem('token') || ''
        const headers = { 'Content-Type': 'application/json', 'X-Auth-Token': token }
        const response = await fetch('/api/models', { headers })
        const data = (await response.json())?.data || {}
        for (const item of data.available_model_items || []) {
          if ((item.display_name || '').startsWith(prefix)) {
            await fetch('/api/models/delete', {
              method: 'POST',
              headers,
              body: JSON.stringify({ model_name: item.name }),
            })
          }
        }
        await fetch('/api/models/select?model_name=dummy.onnx', {
          method: 'POST',
          headers,
        })
      }, '识别模型_')
    }
  } catch {
    /* best-effort cleanup */
  }
  await browser.close()
}
