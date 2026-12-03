import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const EDGE =
  process.env.EDGE_PATH ?? 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
const BASE = process.env.E2E_BASE_URL ?? 'http://127.0.0.1:5173'
const fixture = (name) =>
  fileURLToPath(new URL(`../../backend/tests/fixtures/${name}`, import.meta.url))
const SHOT =
  process.env.E2E_SHOT ?? fileURLToPath(new URL('../e2e-admin.png', import.meta.url))

const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD ?? 'change_me'
const stamp = Date.now().toString().slice(-6)
const username = `admt_${stamp}`
const modelDisplay = `平台模型_${stamp}`
const datasetName = `平台集_${stamp}`
const scriptDisplay = `平台增强_${stamp}`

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

async function confirmDelete() {
  const messageBox = page.locator('.el-message-box')
  await messageBox.getByRole('button', { name: '删除' }).click()
}

try {
  step('login')
  await page.goto(`${BASE}/login`)
  await page.getByPlaceholder('请输入用户名').fill('root')
  await page.getByPlaceholder('请输入密码').fill(ADMIN_PASSWORD)
  await page.getByRole('button', { name: '进入工作台' }).click()
  await page.waitForURL('**/recognize', { timeout: 25000 })

  step('register temp user')
  await page.evaluate(
    async ({ username, password }) => {
      await fetch('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password }),
      })
    },
    { username, password: 'test1234' },
  )

  step('open admin')
  await page.goto(`${BASE}/admin`)
  await page.getByRole('heading', { name: '平台管理' }).waitFor()

  step('user disable/flag/delete')
  const userRow = page.locator('.el-table__row', { hasText: username })
  await userRow.waitFor()
  await userRow.getByRole('button', { name: '禁用' }).click()
  await page.getByText(`已禁用用户：${username}`).waitFor()
  await userRow.getByRole('button', { name: '标记重点' }).click()
  await page.getByText(`已标记重点关注：${username}`).waitFor()
  await userRow.getByRole('button', { name: '删除' }).click()
  await confirmDelete()
  await page.getByText(`已删除用户：${username}`).waitFor()

  step('upload platform model')
  await page.getByRole('tab', { name: '平台模型' }).click()
  await page.getByRole('button', { name: '上传平台模型' }).click()
  const modelDialog = page.locator('.el-dialog').filter({ hasText: '上传平台模型' })
  await modelDialog.waitFor({ state: 'visible' })
  const modelInputs = modelDialog.locator('input[type=file]')
  await modelInputs.nth(0).setInputFiles(fixture('dummy.onnx'))
  await modelInputs.nth(1).setInputFiles(fixture('dummy.labels.json'))
  await modelDialog.getByPlaceholder('不填则使用文件名').fill(modelDisplay)
  await modelDialog.getByRole('button', { name: '上传' }).click()
  await page.getByText('平台模型已上传').waitFor({ timeout: 60000 })
  const modelRow = page.locator('.el-table__row', { hasText: modelDisplay })
  await modelRow.waitFor()
  await modelRow.getByRole('button', { name: '删除' }).click()
  await confirmDelete()
  await page.getByText(/已删除模型/).waitFor({ timeout: 30000 })

  step('import platform dataset')
  await page.getByRole('tab', { name: '平台数据集' }).click()
  await page.getByRole('button', { name: '导入 ZIP 数据集' }).click()
  const datasetDialog = page.locator('.el-dialog').filter({ hasText: '导入 ZIP 数据集' })
  await datasetDialog.waitFor({ state: 'visible' })
  await datasetDialog.locator('input[type=file]').setInputFiles(fixture('zipds.zip'))
  await datasetDialog.getByPlaceholder('不填则使用压缩包名').fill(datasetName)
  await datasetDialog.getByRole('button', { name: '导入' }).click()
  await page.getByText(`已导入数据集：${datasetName}`).waitFor({ timeout: 60000 })
  const datasetRow = page.locator('.el-table__row', { hasText: datasetName })
  await datasetRow.waitFor()
  await datasetRow.getByRole('button', { name: '删除' }).click()
  await confirmDelete()
  await page.getByText(/已删除数据集/).waitFor({ timeout: 30000 })

  step('upload augmentation script')
  await page.getByRole('tab', { name: '增强脚本' }).click()
  await page.getByRole('button', { name: '上传增强脚本' }).click()
  const scriptDialog = page.locator('.el-dialog').filter({ hasText: '上传增强脚本' })
  await scriptDialog.waitFor({ state: 'visible' })
  await scriptDialog.locator('input[type=file]').setInputFiles(fixture('fake_augment.py'))
  await scriptDialog.getByPlaceholder('例如 注意力增强').fill(scriptDisplay)
  await scriptDialog.getByRole('button', { name: '上传' }).click()
  await page.getByText('增强脚本已上传').waitFor({ timeout: 60000 })
  const scriptRow = page.locator('.el-table__row', { hasText: scriptDisplay })
  await scriptRow.waitFor()
  await scriptRow.getByRole('button', { name: '删除' }).click()
  await confirmDelete()
  await page.getByText(/已删除增强脚本/).waitFor({ timeout: 30000 })

  step('screenshot')
  await page.waitForTimeout(800)
  await page.screenshot({ path: SHOT, fullPage: true })

  step('cleanup check')
  const leftovers = await page.evaluate(
    async ({ username, modelDisplay, datasetName, scriptDisplay }) => {
      const token = localStorage.getItem('token') || ''
      const headers = { 'Content-Type': 'application/json', 'X-Auth-Token': token }
      const consoleResponse = await fetch('/api/admin/console', { headers })
      const consoleData = (await consoleResponse.json())?.data || {}
      const usersResponse = await fetch('/api/users', { headers })
      const users = (await usersResponse.json())?.data?.users || []
      const result = []

      const user = users.find((item) => item.username === username)
      if (user) {
        const response = await fetch(`/api/admin/users/${user.id}`, {
          method: 'DELETE',
          headers,
        })
        result.push(`user leftover cleanup ${response.status}`)
      }

      const model = (consoleData.managed_models || []).find(
        (item) => (item.display_name || '') === modelDisplay,
      )
      if (model) {
        const response = await fetch('/api/models/delete', {
          method: 'POST',
          headers,
          body: JSON.stringify({ model_name: model.name }),
        })
        result.push(`model leftover cleanup ${response.status}`)
      }

      if ((consoleData.managed_datasets || []).some((item) => item.name === datasetName)) {
        const response = await fetch('/api/annotation/datasets/delete', {
          method: 'POST',
          headers,
          body: JSON.stringify({ dataset_name: datasetName }),
        })
        result.push(`dataset leftover cleanup ${response.status}`)
      }

      const script = (consoleData.managed_augmentation_scripts || []).find(
        (item) => (item.display_name || '') === scriptDisplay,
      )
      if (script) {
        const response = await fetch(`/api/admin/augmentations/${encodeURIComponent(script.name)}`, {
          method: 'DELETE',
          headers,
        })
        result.push(`script leftover cleanup ${response.status}`)
      }

      return result
    },
    { username, modelDisplay, datasetName, scriptDisplay },
  )
  console.log('leftovers:', leftovers.length ? leftovers.join('; ') : 'none')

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
