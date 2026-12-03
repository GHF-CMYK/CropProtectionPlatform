# Plant

植物病害智能识别项目，包含组件化比赛展示前端、FastAPI 后端、模型管理、数据标注、增强与训练导出能力。

## 现在的结构

```text
plant/
├─ frontend/                  # Vue 3 + TypeScript + Vite + Element Plus
│  ├─ src/
│  │  ├─ api/                 # Axios 客户端与各域接口
│  │  ├─ components/          # layout / common / models / recognize / annotation / admin
│  │  ├─ composables/         # 媒体流、画布、实时识别等
│  │  ├─ stores/              # Pinia：auth / models / datasets / annotation / training / admin
│  │  ├─ router/              # 路由与守卫
│  │  ├─ types/               # TypeScript 类型
│  │  ├─ views/               # 页面
│  │  └─ styles/              # Monet 主题与 Element Plus 覆盖
│  ├─ scripts/                # Playwright E2E
│  ├─ package.json
│  └─ vite.config.ts
├─ backend/
│  ├─ app/                    # 分层应用：core / db / schemas / services / api / workers
│  ├─ alembic/                # 数据库迁移
│  ├─ asgi.py                 # 部署入口（backend.asgi:app）
│  ├─ train_yolo.py           # 训练子进程脚本
│  ├─ augment_yolo.py         # 内置增强子进程脚本
│  └─ ...
├─ deploy/                    # Docker / 反向代理部署文件
├─ tools/                     # API / UI 验收脚本
└─ Makefile
```

## 快速启动

标准结构：`backend/` 为 FastAPI 服务，`frontend/` 为 Vite + Vue 3 前端。
本地开发只需要两个进程，不需要 Docker，也不需要提前构建 `frontend/dist`。

数据库使用 MySQL 8.0+（PyMySQL 驱动）。先建库：

```sql
CREATE DATABASE plant CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
```

然后在 `backend/.env` 中配置 `MYSQL_HOST`、`MYSQL_PORT`、`MYSQL_USER`、
`MYSQL_PASSWORD`、`MYSQL_DATABASE`（或直接配置完整的 `DATABASE_URL`），
并执行一次 `alembic upgrade head` 建表。

先启动后端（在项目根目录执行）：

```powershell
backend\.venv\Scripts\python.exe -m uvicorn backend.asgi:app --host 127.0.0.1 --port 7800
```

再开一个终端，用标准的 Vue 3 + Vite 方式启动前端：

```powershell
cd frontend
npm install
npm run dev
```

启动后访问：

- 前端（Vite 开发服务器）：`http://127.0.0.1:5173`
- 前端代理健康检查：`http://127.0.0.1:5173/api/health`
- 后端健康检查：`http://127.0.0.1:7800/health`
- 后端文档：`http://127.0.0.1:7800/docs`

`npm run dev` 会把 `/api/*` 自动代理到 `http://127.0.0.1:7800`，修改源码后浏览器热更新。

<!-- 暂不使用静态产物预览（属于部署/预览流程，当前先注释掉）：

或者使用构建产物 + 静态代理：

```powershell
python serve_frontend.py --host 127.0.0.1 --port 5500
```

`serve_frontend.py` 会自动把 `/api/*` 请求代理到 `http://127.0.0.1:7800`。
-->


## 本地开发

如果你是第一次拉起这个项目，建议按下面步骤从零初始化。

### 后端

如果只是启动识别 API，不需要训练功能，准备一个基础运行环境即可：

```powershell
cd backend
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U pip
.\.venv\Scripts\python.exe -m pip install fastapi "uvicorn[standard]" onnxruntime onnx numpy pillow python-multipart pydantic python-dotenv SQLAlchemy alembic PyMySQL cryptography
.\.venv\Scripts\python.exe -m alembic -c alembic.ini upgrade head
cd ..
backend\.venv\Scripts\python.exe -m uvicorn backend.asgi:app --host 127.0.0.1 --port 7800
```

Python 3.12+ 均可（当前验证环境为 3.14）。首次启动需要已有数据库结构；
迁移旧库使用 `python -m backend.app.cli migrate-legacy --replace`。

国内网络建议给 pip 加镜像参数，例如 `-i https://pypi.tuna.tsinghua.edu.cn/simple`。
首次启动前必须在 `backend/.env` 中设置 `BOOTSTRAP_ADMIN_PASSWORD`，否则后端会拒绝启动。

如果你还需要训练和导出模型，推荐额外准备 Python 3.12 的训练环境：

```powershell
cd backend
py -3.12 -m venv .venv-train
.\.venv-train\Scripts\python.exe -m pip install -U pip
.\.venv-train\Scripts\python.exe -m pip install -r requirements.txt
cd ..
backend\.venv-train\Scripts\python.exe -m uvicorn backend.asgi:app --host 127.0.0.1 --port 7800
```

如果本机默认 Python 版本对 `torch/ultralytics` 不兼容，优先使用上面的 `.venv-train` 方案。后端会自动优先使用这个解释器执行训练任务。

### 前端

技术栈：Vue 3 + TypeScript + Vite + Vue Router + Pinia + Element Plus + Axios。

```powershell
cd frontend
npm install
npm run dev        # http://127.0.0.1:5173，/api 自动代理到 7800
```

常用脚本：

```powershell
npm run typecheck      # vue-tsc 类型检查
npm run build          # 构建到 frontend/dist
npm run e2e:annotation
npm run e2e:admin
npm run e2e:recognition
```

<!-- 暂不做部署预览，以下静态产物方式先注释掉：

构建产物预览：

```powershell
cd frontend
npm run build
cd ..
python serve_frontend.py --host 127.0.0.1 --port 5500
```

`serve_frontend.py` 会把 `/api/*` 请求代理到 `http://127.0.0.1:7800`，并服务 `frontend/dist`。
后端地址不同可加 `--api-target http://127.0.0.1:7801`。
-->

访问地址：

- 开发前端（Vue 3 开发服务器）：`http://127.0.0.1:5173`
- 后端健康检查：`http://127.0.0.1:7800/health`
- 后端文档：`http://127.0.0.1:7800/docs`

## 环境变量

后端开发环境可以从 `backend/.env.example` 复制：

```bash
cp backend/.env.example backend/.env
```

MySQL 连接配置二选一：

- `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE`
- `DATABASE_URL=mysql+pymysql://user:pass@host:3306/plant?charset=utf8mb4`

用 `MYSQL_PASSWORD` 时特殊字符会自动转义；写进 `DATABASE_URL` 时需要手动 URL 编码
（例如 `#` 写成 `%23`）。`AUTH_DB_PATH` / `KNOWLEDGE_DB_PATH` 现在只用于一次性
导入旧 SQLite 数据。

如果每次新建 MySQL 连接都要等约 10 秒，是服务端在做反向 DNS 解析。在 MySQL
配置（如 `/etc/mysql/mysql.conf.d/mysqld.cnf`）里加 `skip-name-resolve` 后重启即可。

首次空数据库启动前，至少设置管理员密码：

```bash
export BOOTSTRAP_ADMIN_PASSWORD="请改成你自己的强密码"
```

如果数据库里已经有管理员，但你忘了当前密码，`.env` 里的 `BOOTSTRAP_ADMIN_PASSWORD` 不会自动覆盖旧密码。可以用维护命令重置（会同时注销该用户全部会话）：

```powershell
backend\.venv\Scripts\python.exe -m backend.app.cli reset-password --username root --password "新密码"
```

创建新的管理员：

```powershell
backend\.venv\Scripts\python.exe -m backend.app.cli create-admin --username admin2 --password "新密码"
```

如果你需要在部署环境里持久化知识库缓存和增强脚本状态，也建议显式关注这几个变量：

```bash
KNOWLEDGE_DB_PATH=
AUGMENTATION_ALGORITHMS_DIR=
ACTIVE_AUGMENTATION_SCRIPT_RECORD=
```

## Docker 部署

部署文件在 `deploy/`。MySQL 不放进 compose，使用 `deploy/backend.env` 中配置的
外部 MySQL（当前指向 `192.168.100.128:3306/plant`）。

```bash
cd deploy
# 首次部署：按实际情况检查/修改 backend.env 里的 MYSQL_* 与管理员密码
docker compose -f compose.prod.yml up --build -d

# 首次启动或表结构升级后，在容器里执行一次迁移
docker compose -f compose.prod.yml run --rm backend alembic -c /app/backend/alembic.ini upgrade head
```

访问：

- 前端：`http://<宿主机IP>:5500`
- 后端健康检查：`http://<宿主机IP>:7800/health`
- 后端文档：`http://<宿主机IP>:7800/docs`

说明：

- 前端 Nginx 会把 `/api/*` 反代到 `backend:7800`，上传大小上限已调到 512 MB
- `backend/models`、`annotation_datasets`、`training_runs`、`data`、
  `augmentation_algorithms` 通过 volume 持久化
- 容器必须能访问 `MYSQL_HOST`；MySQL 在 Docker 宿主机上时，`MYSQL_HOST`
  要填宿主机内网 IP，不能填 `127.0.0.1`
- 后端镜像包含 `torch/ultralytics`，体积较大，首次构建会比较慢


## 接入实验室大模型

项目现在支持把识别图片和本地识别结果一起发送到 OpenAI 兼容接口。如果远端模型支持视觉输入，会返回基于图片本身的智能分析；如果远端只支持文本，则自动退回为“识别结果 + 大模型建议”；如果完全未配置，则继续使用内置建议。

常用环境变量：

```bash
AI_API_URL=
AI_API_BASE_URL=
AI_API_CHAT_PATH=/v1/chat/completions
AI_API_KEY=
AI_API_MODEL=
AI_API_TIMEOUT=25
AI_API_MAX_IMAGE_BYTES=6291456
AI_API_IMAGE_DETAIL=auto
```

说明：

- `AI_API_URL`：直接填写完整的聊天补全地址时使用，例如 `http://lab-server:8000/v1/chat/completions`
- `AI_API_BASE_URL`：如果你只拿到服务根地址，可以填写这个，例如 `http://lab-server:8000`
- `AI_API_CHAT_PATH`：和 `AI_API_BASE_URL` 组合成最终请求地址，默认是 `/v1/chat/completions`
- `AI_API_KEY`：可选，实验室内网服务如果不校验鉴权可以留空
- `AI_API_MODEL`：实验室服务暴露出来的模型名
- `AI_API_MAX_IMAGE_BYTES`：发送给多模态模型前允许的最大图片体积，超过会自动尝试压缩

如果你们实验室提供的是视觉模型，例如 `Qwen-VL`、`Qwen2.5-VL` 一类，前端“病害识别”页会直接显示基于图片的智能分析；如果是纯文本模型，则只会根据本地识别结果生成建议，不能真正看图。

## 验收与测试

先把管理员密码放进环境变量（脚本不再内置密码）：

```powershell
$env:SMOKE_ADMIN_PASS="你的管理员密码"
$env:E2E_ADMIN_PASSWORD="你的管理员密码"
```

后端需先运行在 `7800`：

```powershell
node tools/api_smoke_check.mjs
```

前端需运行 `npm run dev`（5173），并安装 Edge：

```powershell
cd frontend
npm run typecheck
npm run e2e:annotation
npm run e2e:admin
npm run e2e:recognition
```

说明：

- E2E 使用 `playwright-core` 驱动已安装的 Edge，不会额外下载浏览器。
- E2E/冒烟脚本通过 `E2E_ADMIN_PASSWORD`、`SMOKE_ADMIN_PASS` 读取管理员密码。
- 标注 E2E 默认包含训练；如果没有训练环境，可设置 `E2E_SKIP_TRAIN=1` 跳过训练步骤。
- 训练流程可用 `fake_train.py` + `TRAINING_ENV_CHECK=0` 做无 torch 验证。

## 数据库维护

```powershell
# 创建/升级 MySQL 表结构
backend\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head

# 把现有 SQLite 数据一次性复制到 MySQL（目标库需为空，或加 --force 清空）
backend\.venv\Scripts\python.exe -m backend.app.cli copy-data
backend\.venv\Scripts\python.exe -m backend.app.cli copy-data --dry-run

# 登记历史模型文件
backend\.venv\Scripts\python.exe -m backend.app.cli reconcile-storage

# 仅用于非常老的 SQLite 结构 -> 当前 SQLite 结构
backend\.venv\Scripts\python.exe -m backend.app.cli migrate-legacy
```

## 说明

- 后端已重构为 `backend/app` 分层架构（core / db / schemas / services / api / workers），
  `backend.asgi:app` 与 `python -m backend` 保持兼容。
- 前端已重构为 `Vue 3 + TypeScript + Element Plus`，页面拆分到组件与 composables，统一 Axios 与 Pinia。
- 数据库使用 MySQL 8.0+ + SQLAlchemy 2.0（PyMySQL），Alembic 管理迁移；
  SQLite 仅用于旧数据导入和测试。
- 旧版本代码与数据库备份分别在 `legacy/`、`backups/`，可回滚。
- 模型文件、数据集、知识库数据库和训练结果属于运行数据，不纳入版本管理。
