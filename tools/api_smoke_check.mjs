import fs from 'node:fs'
import { fileURLToPath } from 'node:url'

const BASE = process.env.SMOKE_BASE_URL ?? 'http://127.0.0.1:7800'
const ADMIN_USER = process.env.SMOKE_ADMIN_USER ?? 'root'
const ADMIN_PASS = process.env.SMOKE_ADMIN_PASS ?? 'change_me'
const suffix = Date.now().toString().slice(-6)

const fixture = (name) =>
  fileURLToPath(new URL(`../backend/tests/fixtures/${name}`, import.meta.url))

const names = {
  user1: `smoke_${suffix}_a`,
  user2: `smoke_${suffix}_b`,
  dataset: `smoke_${suffix}`,
  folderDataset: `smokef_${suffix}`,
  zipDataset: `smokezip_${suffix}`,
  modelDisplay: `smoke_model_${suffix}`,
  adminModelDisplay: `admin_model_${suffix}`,
  scriptDisplay: `smoke_aug_${suffix}`,
}

const state = {
  adminToken: '',
  user1Token: '',
  user2Token: '',
  userIds: {},
  tempModelName: '',
  adminModelName: '',
  scriptName: '',
}

let passed = 0
let failed = 0
const failures = []

function assert(condition, message) {
  if (!condition) {
    throw new Error(message)
  }
}

async function step(name, fn) {
  try {
    await fn()
    passed += 1
    console.log(`PASS ${name}`)
  } catch (error) {
    failed += 1
    failures.push({ name, error: error.message })
    console.log(`FAIL ${name}: ${error.message}`)
  }
}

async function call(method, path, { token, json, form } = {}) {
  const headers = {}
  if (token) {
    headers['X-Auth-Token'] = token
  }
  let body
  if (json !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(json)
  } else if (form) {
    body = form
  }
  const response = await fetch(`${BASE}${path}`, { method, headers, body })
  const contentType = response.headers.get('content-type') ?? ''
  let data
  if (contentType.includes('application/json')) {
    data = await response.json()
  } else {
    data = Buffer.from(await response.arrayBuffer())
  }
  return { status: response.status, data, contentType }
}

function fileBlob(path, type) {
  return new Blob([fs.readFileSync(path)], { type })
}

function textBlob(text, type = 'text/plain') {
  return new Blob([text], { type })
}

function isZip(buffer) {
  return Buffer.isBuffer(buffer) && buffer.length > 4 && buffer[0] === 0x50 && buffer[1] === 0x4b
}

async function login(username, password) {
  const result = await call('POST', '/auth/login', {
    json: { username, password },
  })
  assert(result.status === 200 && result.data?.success, `login ${username} failed`)
  return result.data.data.token
}

try {
  await step('GET /health (anonymous)', async () => {
    const result = await call('GET', '/health')
    assert(result.status === 200 && result.data?.success === true, 'health failed')
    assert(result.data.data.current_model, 'health missing current_model')
  })

  await step('GET / (anonymous)', async () => {
    const result = await call('GET', '/')
    assert(result.status === 200 && result.data?.success === true, 'root failed')
  })

  await step('POST /auth/login (admin)', async () => {
    state.adminToken = await login(ADMIN_USER, ADMIN_PASS)
  })

  await step('GET /auth/session', async () => {
    const result = await call('GET', '/auth/session', { token: state.adminToken })
    assert(result.status === 200 && result.data?.data?.user?.role === 'admin', 'session failed')
  })

  await step('POST /auth/register + POST /auth/logout', async () => {
    const result = await call('POST', '/auth/register', {
      json: { username: names.user1, password: 'test1234' },
    })
    assert(result.status === 200 && result.data?.success, 'register failed')
    state.user1Token = result.data.data.token
    const logout = await call('POST', '/auth/logout', { token: state.user1Token })
    assert(logout.status === 200 && logout.data?.success, 'logout failed')
    const session = await call('GET', '/auth/session', { token: state.user1Token })
    assert(session.status === 401, 'logged-out token should be invalid')
  })

  await step('GET /users (admin) + permission check', async () => {
    const result = await call('GET', '/users', { token: state.adminToken })
    assert(result.status === 200 && Array.isArray(result.data?.data?.users), 'users failed')
    const usernames = result.data.data.users.map((item) => item.username)
    assert(usernames.includes(names.user1), 'user1 missing from users list')
    for (const user of result.data.data.users) {
      if (user.username === names.user1) {
        state.userIds.user1 = user.id
      }
    }
    const registered = await call('POST', '/auth/register', {
      json: { username: names.user2, password: 'test1234' },
    })
    assert(registered.status === 200, 'register user2 failed')
    state.user2Token = registered.data.data.token
    const denied = await call('GET', '/users', { token: state.user2Token })
    assert(denied.status === 403, `normal user should get 403, got ${denied.status}`)
    const refreshed = await call('GET', '/users', { token: state.adminToken })
    for (const user of refreshed.data.data.users) {
      if (user.username === names.user2) {
        state.userIds.user2 = user.id
      }
    }
  })

  await step('GET /models + GET /models/training-bases', async () => {
    const models = await call('GET', '/models', { token: state.adminToken })
    assert(models.status === 200 && Array.isArray(models.data?.data?.available_models), 'models failed')
    const bases = await call('GET', '/models/training-bases', { token: state.adminToken })
    assert(bases.status === 200 && Array.isArray(bases.data?.data?.models), 'training bases failed')
    assert(bases.data.data.models.length >= 5, 'training bases incomplete')
  })

  await step('POST /models/upload + select + download + delete', async () => {
    const form = new FormData()
    form.append('model_file', fileBlob(fixture('dummy.onnx'), 'application/octet-stream'), `smoke_model_${suffix}.onnx`)
    form.append('labels_file', fileBlob(fixture('dummy.labels.json'), 'application/json'), 'smoke.labels.json')
    form.append('activate', 'false')
    form.append('is_public', 'true')
    form.append('display_name', names.modelDisplay)
    const uploaded = await call('POST', '/models/upload', { token: state.adminToken, form })
    assert(uploaded.status === 200 && uploaded.data?.success, `upload failed: ${uploaded.status}`)
    const item = (uploaded.data.data.available_model_items || []).find(
      (model) => model.display_name === names.modelDisplay,
    )
    assert(item, 'uploaded model not found')
    state.tempModelName = item.name

    const selected = await call(
      'POST',
      `/models/select?model_name=${encodeURIComponent(state.tempModelName)}`,
      { token: state.adminToken },
    )
    assert(selected.data?.data?.current_model === state.tempModelName, 'select failed')

    const download = await call(
      'GET',
      `/models/${encodeURIComponent(state.tempModelName)}/download`,
      { token: state.adminToken },
    )
    assert(download.status === 200 && isZip(download.data), 'model download is not a ZIP')

    const removed = await call('POST', '/models/delete', {
      token: state.adminToken,
      json: { model_name: state.tempModelName },
    })
    assert(removed.status === 200 && removed.data?.success, 'model delete failed')
    state.tempModelName = ''
    await call('POST', '/models/select?model_name=dummy.onnx', { token: state.adminToken })
  })

  await step('annotation dataset lifecycle', async () => {
    const created = await call('POST', '/annotation/datasets', {
      token: state.adminToken,
      json: {
        dataset_name: names.dataset,
        is_public: false,
        class_template_key: 'universal',
      },
    })
    assert(created.status === 200 && created.data?.data?.selected_dataset === names.dataset, 'create dataset failed')

    const uploadForm = new FormData()
    uploadForm.append('dataset_name', names.dataset)
    uploadForm.append('files', fileBlob(fixture('sample.jpg'), 'image/jpeg'), 'sample.jpg')
    const uploaded = await call('POST', '/annotation/source-images/upload', {
      token: state.adminToken,
      form: uploadForm,
    })
    assert(uploaded.status === 200 && uploaded.data?.data?.source_image_count === 1, 'image upload failed')

    const image = await call(
      'GET',
      `/annotation/source-images/${encodeURIComponent(names.dataset)}/sample.jpg`,
      { token: state.adminToken },
    )
    assert(image.status === 200 && Buffer.isBuffer(image.data) && image.data.length > 0, 'raw image failed')

    const classes = await call(
      'GET',
      `/annotation/classes?dataset=${encodeURIComponent(names.dataset)}`,
      { token: state.adminToken },
    )
    const classNames = classes.data?.data?.classes ?? []
    assert(classNames.length > 0, 'dataset has no classes')

    const saveForm = new FormData()
    saveForm.append(
      'annotations',
      JSON.stringify([
        { label: classNames[0], x1: 80, y1: 90, x2: 320, y2: 330, source: 'manual' },
      ]),
    )
    saveForm.append('dataset_name', names.dataset)
    saveForm.append('source_filename', 'sample.jpg')
    const saved = await call('POST', '/annotation/save', {
      token: state.adminToken,
      form: saveForm,
    })
    assert(saved.status === 200 && saved.data?.data?.annotation_count === 1, 'save annotation failed')

    const detail = await call(
      'GET',
      `/annotation/source-images/${encodeURIComponent(names.dataset)}/sample.jpg/detail`,
      { token: state.adminToken },
    )
    assert(detail.data?.data?.annotation_count === 1, 'detail annotation count mismatch')

    const added = await call('POST', '/annotation/classes', {
      token: state.adminToken,
      json: { dataset_name: names.dataset, class_name: 'SmokeClass' },
    })
    assert(added.data?.data?.classes?.includes('SmokeClass'), 'add class failed')
    const removedClass = await call('POST', '/annotation/classes/delete', {
      token: state.adminToken,
      json: { dataset_name: names.dataset, class_name: 'SmokeClass' },
    })
    assert(!removedClass.data?.data?.classes?.includes('SmokeClass'), 'delete class failed')

    const augmented = await call('POST', '/annotation/augment', {
      token: state.adminToken,
      json: { dataset_name: names.dataset, copies: 1, train_ratio: 0.8, seed: 42 },
    })
    assert(augmented.status === 200 && augmented.data?.data?.total_count >= 2, 'augment failed')

    const download = await call(
      'GET',
      `/annotation/datasets/${encodeURIComponent(names.dataset)}/download`,
      { token: state.adminToken },
    )
    assert(download.status === 200 && isZip(download.data), 'dataset download is not a ZIP')
  })

  await step('POST /annotation/datasets/import-folder', async () => {
    const root = `folder_${suffix}`
    const form = new FormData()
    form.append('files', textBlob('健康叶\n病叶\n'), 'classes.txt')
    form.append('relative_paths', `${root}/classes.txt`)
    form.append('files', fileBlob(fixture('sample.jpg'), 'image/jpeg'), 'sample.jpg')
    form.append('relative_paths', `${root}/images/raw/sample.jpg`)
    form.append('files', textBlob('0 0.5 0.5 0.2 0.2\n'), 'sample.txt')
    form.append('relative_paths', `${root}/labels/raw/sample.txt`)
    form.append('dataset_name', names.folderDataset)
    form.append('is_public', 'false')
    const imported = await call('POST', '/annotation/datasets/import-folder', {
      token: state.adminToken,
      form,
    })
    assert(imported.status === 200 && imported.data?.data?.selected_dataset === names.folderDataset, 'folder import failed')
    const removed = await call('POST', '/annotation/datasets/delete', {
      token: state.adminToken,
      json: { dataset_name: names.folderDataset },
    })
    assert(removed.status === 200 && removed.data?.success, 'folder dataset delete failed')
  })

  await step('POST /annotation/source-images/{d}/{i}/delete + dataset delete', async () => {
    const removedImage = await call(
      'POST',
      `/annotation/source-images/${encodeURIComponent(names.dataset)}/sample.jpg/delete`,
      { token: state.adminToken },
    )
    assert(removedImage.status === 200 && removedImage.data?.success, 'image delete failed')
    const removed = await call('POST', '/annotation/datasets/delete', {
      token: state.adminToken,
      json: { dataset_name: names.dataset },
    })
    assert(removed.status === 200 && removed.data?.success, 'dataset delete failed')
  })

  await step('POST /predict + /attention/snapshot + /ai/recommendation', async () => {
    const predictForm = new FormData()
    predictForm.append('file', fileBlob(fixture('sample.jpg'), 'image/jpeg'), 'sample.jpg')
    const prediction = await call('POST', '/predict?include_ai_advice=false', {
      token: state.adminToken,
      form: predictForm,
    })
    assert(prediction.status === 200 && prediction.data?.data?.predicted_class, 'predict failed')

    const attentionForm = new FormData()
    attentionForm.append('file', fileBlob(fixture('sample.jpg'), 'image/jpeg'), 'sample.jpg')
    const attention = await call('POST', '/attention/snapshot', {
      token: state.adminToken,
      form: attentionForm,
    })
    assert(attention.status === 200 && attention.data?.data?.stages?.length === 4, 'attention failed')

    const advice = await call('POST', '/ai/recommendation', {
      json: { disease_label: 'No detection' },
    })
    assert(advice.status === 200 && advice.data?.data?.summary, 'anonymous recommendation failed')
  })

  await step('GET /admin/console', async () => {
    const result = await call('GET', '/admin/console', { token: state.adminToken })
    assert(result.status === 200 && Array.isArray(result.data?.data?.managed_models), 'admin console failed')
  })

  await step('POST /admin/models/upload + delete', async () => {
    const form = new FormData()
    form.append('model_file', fileBlob(fixture('dummy.onnx'), 'application/octet-stream'), `admin_model_${suffix}.onnx`)
    form.append('labels_file', fileBlob(fixture('dummy.labels.json'), 'application/json'), 'admin.labels.json')
    form.append('is_public', 'true')
    form.append('display_name', names.adminModelDisplay)
    const uploaded = await call('POST', '/admin/models/upload', { token: state.adminToken, form })
    assert(uploaded.status === 200 && uploaded.data?.success, 'admin model upload failed')
    const item = (uploaded.data.data.managed_models || []).find(
      (model) => model.display_name === names.adminModelDisplay,
    )
    assert(item, 'admin model not found')
    state.adminModelName = item.name
    const removed = await call('POST', '/models/delete', {
      token: state.adminToken,
      json: { model_name: state.adminModelName },
    })
    assert(removed.status === 200, 'admin model delete failed')
    state.adminModelName = ''
  })

  await step('POST /admin/datasets/upload + delete', async () => {
    const form = new FormData()
    form.append('dataset_file', fileBlob(fixture('zipds.zip'), 'application/zip'), 'zipds.zip')
    form.append('dataset_name', names.zipDataset)
    form.append('is_public', 'true')
    const uploaded = await call('POST', '/admin/datasets/upload', { token: state.adminToken, form })
    assert(uploaded.status === 200 && uploaded.data?.data?.selected_dataset === names.zipDataset, 'admin dataset upload failed')
    const removed = await call('POST', '/annotation/datasets/delete', {
      token: state.adminToken,
      json: { dataset_name: names.zipDataset },
    })
    assert(removed.status === 200, 'admin dataset delete failed')
  })

  await step('admin augmentation upload/select/delete', async () => {
    const form = new FormData()
    form.append('script_file', fileBlob(fixture('fake_augment.py'), 'text/x-python'), 'fake_augment.py')
    form.append('activate', 'true')
    form.append('display_name', names.scriptDisplay)
    const uploaded = await call('POST', '/admin/augmentations/upload', { token: state.adminToken, form })
    assert(uploaded.status === 200 && uploaded.data?.success, 'augmentation upload failed')
    const script = (uploaded.data.data.managed_augmentation_scripts || []).find(
      (item) => item.display_name === names.scriptDisplay,
    )
    assert(script, 'uploaded script not found')
    state.scriptName = script.name

    const reset = await call('POST', '/admin/augmentations/select', { token: state.adminToken })
    assert(reset.data?.data?.active_augmentation_script === 'augment_yolo.py', 'reset builtin failed')

    const removed = await call(
      'DELETE',
      `/admin/augmentations/${encodeURIComponent(state.scriptName)}`,
      { token: state.adminToken },
    )
    assert(removed.status === 200 && removed.data?.success, 'augmentation delete failed')
    state.scriptName = ''
  })

  await step('admin users disable/flag/delete', async () => {
    const disabled = await call(
      'POST',
      `/admin/users/${state.userIds.user2}/disabled`,
      { token: state.adminToken, json: { value: true } },
    )
    assert(disabled.status === 200, 'disable user failed')
    const target = disabled.data.data.users.find((user) => user.id === state.userIds.user2)
    assert(target?.is_disabled === true, 'user not disabled')

    const flagged = await call(
      'POST',
      `/admin/users/${state.userIds.user1}/flagged`,
      { token: state.adminToken, json: { value: true } },
    )
    assert(flagged.status === 200, 'flag user failed')

    for (const id of [state.userIds.user1, state.userIds.user2]) {
      const removed = await call('DELETE', `/admin/users/${id}`, { token: state.adminToken })
      assert(removed.status === 200, `delete user ${id} failed`)
    }
  })
} catch (error) {
  console.log('UNEXPECTED:', error instanceof Error ? error.stack : String(error))
  failed += 1
} finally {
  // Best-effort cleanup for interrupted runs.
  try {
    if (state.adminToken) {
      for (const dataset of [names.dataset, names.folderDataset, names.zipDataset]) {
        await call('POST', '/annotation/datasets/delete', {
          token: state.adminToken,
          json: { dataset_name: dataset },
        })
      }
      if (state.tempModelName) {
        await call('POST', '/models/delete', {
          token: state.adminToken,
          json: { model_name: state.tempModelName },
        })
      }
      if (state.adminModelName) {
        await call('POST', '/models/delete', {
          token: state.adminToken,
          json: { model_name: state.adminModelName },
        })
      }
      if (state.scriptName) {
        await call('DELETE', `/admin/augmentations/${encodeURIComponent(state.scriptName)}`, {
          token: state.adminToken,
        })
      }
      const users = await call('GET', '/users', { token: state.adminToken })
      for (const user of users.data?.data?.users ?? []) {
        if (user.username === names.user1 || user.username === names.user2) {
          await call('DELETE', `/admin/users/${user.id}`, { token: state.adminToken })
        }
      }
    }
  } catch {
    /* cleanup is best-effort */
  }

  console.log(`\nRESULT ${passed} passed, ${failed} failed`)
  if (failures.length) {
    for (const failure of failures) {
      console.log(`  - ${failure.name}: ${failure.error}`)
    }
  }
  process.exitCode = failed ? 1 : 0
}
