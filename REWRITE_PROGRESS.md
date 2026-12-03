# 重构进度（标准前后端平台）

技术栈：Vue 3 + TS + Element Plus / FastAPI + SQLAlchemy 2.0 + Alembic
计划文件：`C:\Users\FYF\.claude\plans\temporal-inventing-meerkat.md`

> 2026-12-03 清理：`legacy/`、`backups/`、旧 SQLite 库与 `frontend/dist` 已从项目移除，
> 归档在项目外 `C:\Users\FYF\Downloads\plant-deleted-backup-20261203.tar.gz`。

## 已完成并验证

### Phase 0 — 备份
- 旧代码：`legacy/`（60 个文件 + `legacy/MANIFEST.sha256`）
- 旧库备份：`backups/pre-rewrite/20261128-150941/`（`plant_auth.db`、`knowledge_base.db`、`.env`）

### Phase 1 — 后端地基与迁移
- 新包：`backend/app/`（core / db / schemas / services / api / workers）
- 模型：`backend/app/db/models/`（users, sessions, model_assets, user_model_preferences,
  datasets, knowledge_entries, training_jobs, augmentation_jobs, augmentation_scripts, app_settings）
- Alembic：`backend/alembic/`，基线 revision `b9faeefe6869`
- CLI：`python -m backend.app.cli migrate-legacy|verify|reconcile-storage|create-admin`
- 验证：DB 副本迁移行数一致；旧密码可登录；旧 token 仍有效；`legacy_id` 保留。

### Phase 2 — 认证 / 系统 / 用户管理
- `POST /auth/login|register|logout`、`GET /auth/session`、`POST /auth/password`
- `GET /users`、禁用/标记/删除用户
- 验证：401/403、禁用后登录 403、删除后用户数正确。
- 注意：`/ai/recommendation` 现要求登录。

### Phase 3 — 模型 / 推理 / 预测 / AI
- `GET /models`、`GET /models/training-bases`、`POST /models/upload|select|delete`、
  `GET /models/{name}/download`
- `POST /predict`、`POST /attention/snapshot`、`POST /ai/recommendation`
- `GET /health` 返回真实模型状态
- 复用算法：`inference_service.py`（原 model_service）、`ai_advice_service.py`、
  `knowledge_base_service.py`（改为 SQLAlchemy 仓储，并修复“真实标签不走视觉”的问题）
- 存储：新模型写入 `backend/models/assets/<ulid>/`，逻辑名仍为 `<stem>.onnx`
- 验证：dummy ONNX 上传 → 健康检查 model_loaded=true → 预测 149ms → 内置建议 →
  切换 → 删除（文件同步删除）→ 重新上传；下载 ZIP 含 `dummy/dummy.onnx` + labels。

### Phase 4 — 数据集 / 标注 / 增强（13 个接口）
- `GET /annotation/classes`、`POST /annotation/datasets`、`POST /annotation/datasets/import-folder`、
  `GET /annotation/datasets/{name}/download`、`POST /annotation/datasets/delete`
- `POST /annotation/source-images/upload`、`GET /annotation/source-images/{d}/{i}`、
  `GET .../detail`、`POST .../delete`
- `POST /annotation/classes`、`POST /annotation/classes/delete`
- `POST /annotation/augment`、`POST /annotation/save`
- 复用旧逻辑：YOLO 读写、类别索引重排、train/val 划分、增强子进程、ZIP 导入导出
- 行为保持：公开数据集任何登录用户可写/可删；数据集目录 `images/{raw,train,val}` +
  `labels/{raw,train,val}`、`classes.txt`、`dataset.yaml` 完全不变
- 验证：建集 → 传图 → 保存框 → 详情回读一致 → 类别增删 → 增强（1 源图生成 1 增强，
  train/val 各 1）→ 下载 ZIP（目录结构正确）→ 公开集非属主可写/可删 → 私有集 404
- 修复：注册/引导用户不再传 ULID，整数自增 ID 正常

### Phase 5 — 训练任务 + 管理台
- 训练：`POST /models/train`（同步）、`POST /models/train/tasks`（异步）、
  `GET /models/train/tasks/{task_id}`
- 状态机与旧版一致：内存任务表、全局单任务、并发启动返回 409、重启丢失
- 子进程契约、`__TRAIN_PROGRESS__` 解析、指标 CSV、训练质量建议、模型登记/激活
- 管理台：`GET /admin/console`、`POST /admin/models/upload`、`POST /admin/datasets/upload`、
  `POST /admin/augmentations/upload|select`、`DELETE /admin/augmentations/{name}`
- 增强脚本目录、`.meta.json`、生效记录文件与旧版一致
- 验证：管理台聚合；脚本上传/切换/删除；ZIP 数据集导入；管理端模型导入；
  异步训练 running→completed（第二次启动 409）、同步训练、mAP50=0.85、train/val 1/1
- 测试专用环境变量：`TRAIN_SCRIPT_PATH=fake_train.py`、`TRAINING_ENV_CHECK=0`
  （默认仍为真实 train_yolo.py + 环境检查）

### Phase 6 — 后端切流（已完成）
- 正式库已迁移并原子替换：`backend/plant_auth.db`
  - 迁移前备份：`backups/pre-rewrite/pre-cutover-20261128-153755/plant_auth.db`
  - CLI 自动备份：`backend/plant_auth.db.bak-20261128-153757`
- `backend/asgi.py` 已指向 `backend.app`；`python -m backend` 改用新配置
- 旧模型登记：`dummy.onnx`（`models/users/root/public/`）经 `reconcile-storage` 解析成功
- 启动时若未设置全局模型，自动选择默认模型并加载（与旧版一致）
- 正式库冒烟：登录/会话/用户、模型列表/上传/切换/下载/删除、训练基座、
  predict/attention/推荐（匿名）、管理台、数据集全生命周期、增强、标注、
  用户标记/禁用/删除、增强脚本上传/删除 —— 全部通过
- 新应用不再 import 任何旧模块（api_router / auth_store / factory 等）
- Docker：本机未安装 Docker，镜像构建与 compose 启动**未验证**

### Phase 7 — 前端地基（已完成）
- 技术栈：Vue 3 + TypeScript + Vite 5 + Vue Router + Pinia + Element Plus + Axios
- 工程：`tsconfig.json`、`tsconfig.node.json`、`env.d.ts`、`vite.config.ts`
- 基础设施：
  - `api/http.ts`：Axios 实例、`X-Auth-Token` 注入、envelope 解包、401 事件、超时/错误归一化、Blob 下载
  - `stores/auth.ts`：token 持久化、`hydrate()`、登录/注册/登出、`isAdmin`
  - `router/`：路由表 + 守卫（登录态恢复、requiresAuth/requiresAdmin、redirect）
  - Element Plus 中文 locale + Monet 主题覆盖
- 页面：`LoginView`（登录/注册）、`WorkbenchView`（侧栏布局）、
  四个占位页（识别/标注/模型/管理）、弹窗页、404
- 验证：`vue-tsc --noEmit` 通过；`vite build --outDir dist-next` 成功；
  Vite dev 5173 启动、`/api` 代理 7800、登录接口经代理成功
- 说明：尚未覆盖 `frontend/dist`，旧前端 5500 仍提供旧版页面；新前端用 5173 开发

### Phase 8 — 模型资产 + 病害识别（已完成）
- 模型页：列表/当前模型/属性标签、上传对话框（名称/ONNX/标签/元数据/公开/启用）、
  全局切换、ZIP 下载、删除确认
- 识别页：
  - 输入源：上传图片 / 摄像头 / 屏幕共享
  - 控制：模型选择、置信度、热力图、目标帧率、开始识别、注意力快照、实时、录制、独立窗口
  - 画布：`RecognitionCanvas` 绘制图片/视频、检测框、标签、热力图
  - 结果：主要类别、置信度、候选类别、耗时；AI 建议面板；注意力阶段条
  - 组合式：`useMediaStream`、`useScreenRecorder`、`useRealtimeInference`、
    `useDetectionCanvas`、`useRecognition`
  - 独立窗口：`BroadcastChannel` 同步画面、检测框、热力图与结果
- 验证：
  - `vue-tsc --noEmit` 通过；`vite build --outDir dist-next` 成功
  - Edge 无头渲染：登录页正常；未登录访问 `/` 守卫跳转登录
  - 带 token 无头渲染：`/models` 显示 `dummy.onnx` 与当前模型；`/recognize` 完整渲染控件与结果面板
- 待人工验证：摄像头/屏幕权限、实时循环、录制下载、独立窗口同步（需浏览器交互）

### Phase 9 — 标注与训练（已完成）
- 标注工作区：数据集选择、类别选择/新增/删除、图片上传/列表/删除/下一张未标注、
  线框绘制（Pointer Events，鼠标与触屏）、选中/删除/清空、保存 YOLO 标注
- 数据集页：创建（类别模板/公开）、卡片列表（数量/所有者/权限）、ZIP 下载、删除、类别管理
- 增强与训练：增强参数与结果统计；训练基座/输出名/轮数/尺寸/比例；
  异步任务轮询、进度、Epoch、错误、指标与训练建议
- 新增：`stores/datasets.ts`、`stores/annotation.ts`、`stores/training.ts`，
  `api/datasets.ts`、`api/training.ts`
- 验证：
  - `vue-tsc --noEmit` 通过；`vite build --outDir dist-next` 成功
  - Playwright + Edge 真实交互 E2E（`npm run e2e:annotation`）完整通过：
    登录 → 建集 → 传图 → 画布拖拽画框 → 保存（1 个框）→ 类别新增/删除 →
    增强（1 源图 → 3 增强，train/val 3/1）→ 异步训练完成（mAP50 85%）→ 自动清理；
    浏览器无控制台/网络错误
  - 训练 E2E 使用 `fake_train.py` 临时环境，结束后已恢复正式配置
    （`train_yolo.py` + 训练环境检查开启），测试数据与 run 目录已清理
- 待人工验证：触屏设备画框（Pointer Events 已支持，未做真机实测）

### Phase 10 — 前端管理台（已完成）
- 四个面板：用户管理、平台模型、平台数据集、增强脚本
- 用户：搜索、禁用/启用、标记/取消重点关注、删除（管理员与当前账号受保护）
- 平台模型：列表、上传（标签/元数据/公开/启用）、全局切换、下载、删除
- 平台数据集：ZIP 导入、列表、下载、删除
- 增强脚本：当前生效/内置、上传（元数据/立即生效）、启用、切回内置、删除
- 新增：`api/admin.ts`、`stores/admin.ts`、四个管理面板组件
- 验证：
  - `vue-tsc --noEmit` 通过；`vite build --outDir dist-next` 成功
  - Playwright + Edge E2E（`npm run e2e:admin`）完整通过：
    临时用户禁用/标记/删除 → 平台模型上传/删除 → ZIP 数据集导入/删除 →
    增强脚本上传/删除 → 自动清理；浏览器无控制台/网络错误，无残留

### Phase 11 — 全量验收与切换（已完成）
- 死代码清理：删除旧后端模块（api_router / auth_store / factory / config / schemas /
  model_service / model_storage / ai_advice_service / knowledge_* / admin_asset_service /
  augmentation_manager / metadata / routes）与旧前端 6 个页面、api/index.js、stores/User.js
- API 验收：`node tools/api_smoke_check.mjs` → **17/17 组通过**
  （覆盖除训练外的全部接口；训练端点已在 Phase 5/9 用 fixture 验证）
- UI 验收：annotation（skip train）/ admin / recognition E2E 全部通过，无浏览器错误
- 生产构建：旧 dist 备份到 `backups/pre-cutover/frontend-dist-20261128-160757`；
  `npm run build` 生成新 dist；**5500 已切换到新前端**
- 生产 E2E（5500 静态 dist + `/api` 代理）：模型 / 识别 / 管理页通过，无错误
- 文档：根 README、`frontend/README.md`、Makefile 更新；新增 `reset-password` CLI
- 清理：测试 DB、E2E 截图、临时 run 目录已移除
- 未验证：Docker（本机无 Docker）；Element Plus 按需引入优化（主包约 1.1 MB，可后续做）

## 当前运行方式（本地开发）
- 后端（正式，新架构）：`http://127.0.0.1:7800`
- 前端（标准 Vue 3 + Vite 开发服务器）：`http://127.0.0.1:5173`
- 启动命令：
  ```powershell
  backend\.venv\Scripts\python.exe -m uvicorn backend.asgi:app --host 127.0.0.1 --port 7800

  cd frontend
  npm run dev
  ```
- 暂不使用 Docker，也不做静态产物部署预览（相关段落已注释）

## 测试数据
- 正式库仅保留 `root` 用户与 `dummy.onnx`
- 测试夹具：`backend/tests/fixtures/`
- 旧代码 / 旧库 / 旧 dist 备份：`legacy/`、`backups/`

## 待完成
<!-- 暂不使用 Docker 部署，先注释掉：
- Docker 构建/compose（本机未安装 Docker）
-->
- 可选优化：Element Plus 按需引入、补充单元测试

## 重要约定
- 旧模块已从 `backend/` 删除，备份在 `legacy/backend/`；旧前端源码在 `legacy/frontend/`。
- 正式库已迁移替换，替换前备份：`backend/plant_auth.db.bak-20261128-153757`。
- 现有接口保持旧版响应形状；`/models/training-bases` 保持 `{success,data}`（无 message）。

## 行为基线修正（用户要求：核心功能不变）

已回退以下与旧版不同的行为：
- `/ai/recommendation` 恢复匿名可用。
- `/models/training-bases` 恢复 `{success,data}`。
- `/models/select` 恢复全局切换（`app_settings.platform_default_model_id`）；解析顺序恢复为「显式 → 全局当前（可访问）→ 第一个可访问」。
- 用户 ID 恢复整数主键；迁移保留原 ID。
- AI 建议恢复真实标签走文本类知识路径。
- 登录限流默认关闭；ONNX/图片校验恢复到旧版宽松度。
- 用户管理接口恢复返回完整 `UsersResponse` 与旧版文案/状态码。

后续 Phase 4 起：公开数据集保持「任何登录用户可写/可删」，不收紧权限。
