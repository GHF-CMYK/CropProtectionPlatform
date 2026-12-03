import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const EDGE =
  process.env.EDGE_PATH ?? 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
const BASE = process.env.E2E_BASE_URL ?? 'http://127.0.0.1:5173'
const SAMPLE =
  process.env.E2E_SAMPLE ??
  fileURLToPath(new URL('../../backend/tests/fixtures/sample.jpg', import.meta.url))
const SHOT =
  process.env.E2E_SHOT ?? fileURLToPath(new URL('../e2e-annotation.png', import.meta.url))
const SKIP_TRAIN = process.env.E2E_SKIP_TRAIN === '1'
const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD ?? 'change_me'
const DATASET = `e2eds_${Date.now().toString().slice(-6)}`

const pageErrors = []

const browser = await chromium.launch({
  executablePath: EDGE,
  headless: true,
  args: ['--no-sandbox', '--disable-gpu'],
})
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 } })
const page = await context.newPage()
page.setDefaultTimeout(25000)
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
  step('login')
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('请输入用户名').fill('root')
  await page.getByPlaceholder('请输入密码').fill(ADMIN_PASSWORD)
  await page.getByRole('button', { name: '进入工作台' }).click()
  await page.waitForURL('**/recognize', { timeout: 25000 })

  step('open annotation')
  await page.goto(`${BASE}/annotation`)
  await page.getByRole('heading', { name: '标注与训练' }).waitFor()

  step('create dataset')
  await page.getByRole('tab', { name: '数据集' }).click()
  await page.getByPlaceholder('例如 my_dataset').fill(DATASET)
  await page.getByRole('button', { name: '创建数据集' }).click()
  await page.getByText(`数据集已就绪：${DATASET}`).waitFor({ timeout: 25000 })
  console.log(`dataset=${DATASET}`)

  step('upload image')
  await page.getByRole('tab', { name: '标注图片' }).click()
  await page.locator('input[type=file]').first().setInputFiles(SAMPLE)
  await page.getByText('sample.jpg').first().waitFor({ timeout: 30000 })

  step('open image')
  await page.locator('.image-row', { hasText: 'sample.jpg' }).first().click()
  await page.waitForSelector('canvas.annotation-canvas.ready', { timeout: 25000 })

  step('draw box')
  const canvas = page.locator('canvas.annotation-canvas').first()
  await canvas.scrollIntoViewIfNeeded()
  const box = await canvas.boundingBox()
  if (!box) {
    throw new Error('canvas has no bounding box')
  }
  await page.mouse.move(box.x + box.width * 0.2, box.y + box.height * 0.2)
  await page.mouse.down()
  await page.mouse.move(box.x + box.width * 0.65, box.y + box.height * 0.7, { steps: 10 })
  await page.mouse.up()
  await page.waitForTimeout(400)

  step('save annotation')
  await page.getByRole('button', { name: '保存标注' }).click()
  await page.getByText(/已保存 \d+ 个标注框/).waitFor({ timeout: 25000 })
  await page.getByText('1 个框').first().waitFor({ timeout: 25000 })

  step('add class')
  const annotate = page.locator('.annotate-grid')
  await annotate.getByPlaceholder('新增类别名称').fill('E2EClass')
  await annotate.getByRole('button', { name: '添加' }).click()
  await page.getByText('类别已添加：E2EClass').waitFor({ timeout: 25000 })
  await annotate.locator('.el-tag', { hasText: 'E2EClass' }).first().waitFor()

  step('delete class')
  const tag = annotate.locator('.el-tag', { hasText: 'E2EClass' }).first()
  await tag.locator('.el-tag__close').click()
  const messageBox = page.locator('.el-message-box')
  await messageBox.getByRole('button', { name: '删除' }).click()
  await page.getByText('类别已删除：E2EClass').waitFor({ timeout: 25000 })

  step('augment')
  await page.getByRole('tab', { name: '增强与训练' }).click()
  await page.getByRole('button', { name: '开始增强并重划分' }).click()
  await page.getByText(/增强完成：新增 \d+ 张/).waitFor({ timeout: 180000 })

  if (SKIP_TRAIN) {
    step('train skipped (E2E_SKIP_TRAIN=1)')
  } else {
    step('train')
    await page.getByRole('button', { name: '开始训练' }).click()
    await page.getByText('训练任务已启动').waitFor({ timeout: 25000 })
    await page.waitForFunction(
      () => document.body.innerText.includes('已完成') || document.body.innerText.includes('失败'),
      undefined,
      { timeout: 120000 },
    )
  }

  step('screenshot')
  await page.waitForTimeout(900)
  await page.screenshot({ path: SHOT, fullPage: true })

  step('cleanup')
  const cleanup = await page.evaluate(async (dataset) => {
    const token = localStorage.getItem('token') || ''
    const headers = { 'Content-Type': 'application/json', 'X-Auth-Token': token }
    const results = []
    const modelsResponse = await fetch('/api/models', { headers })
    const modelsBody = await modelsResponse.json()
    const models = modelsBody?.data?.available_models || []
    for (const name of models.filter((item) => item.startsWith(dataset))) {
      const response = await fetch('/api/models/delete', {
        method: 'POST',
        headers,
        body: JSON.stringify({ model_name: name }),
      })
      results.push(`model ${name}: ${response.status}`)
    }
    const datasetResponse = await fetch('/api/annotation/datasets/delete', {
      method: 'POST',
      headers,
      body: JSON.stringify({ dataset_name: dataset }),
    })
    results.push(`dataset ${dataset}: ${datasetResponse.status}`)
    return results
  }, DATASET)
  console.log('cleanup:', cleanup.join('; '))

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
  await browser.close()
}
