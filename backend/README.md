# Plant Backend

## 目标

这个目录负责：

- 用户认证与会话
- 植物病害识别接口
- 模型上传、切换与下载
- 标注数据集管理
- 数据增强与训练导出
- AI 处理建议生成

## 当前组织方式

- `app.py`：兼容性入口
- `factory.py`：创建 FastAPI 实例
- `asgi.py`：部署入口
- `__main__.py`：`python -m backend`
- `api_router.py`：当前集中路由与处理逻辑
- `config.py`：环境变量和路径配置
- `metadata.py`：应用名称与描述
- `model_service.py`：ONNX 推理
- `app/db/`：SQLAlchemy 2.0（MySQL）模型、仓库、会话与引擎
- `ai_advice_service.py`：AI 建议生成

## 数据库

主数据库为 MySQL 8.0+（PyMySQL 驱动）。在 `.env` 中配置 `MYSQL_*` 或完整的
`DATABASE_URL`，然后执行：

```powershell
.\.venv\Scripts\python.exe -m alembic -c alembic.ini upgrade head
```

`AUTH_DB_PATH` / `KNOWLEDGE_DB_PATH` 仅用于 `copy-data` / `migrate-legacy`
一次性导入旧 SQLite 数据。

## 启动

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -U pip
.\.venv\Scripts\python.exe -m pip install fastapi "uvicorn[standard]" onnxruntime onnx numpy pillow python-multipart pydantic python-dotenv
.\.venv\Scripts\python.exe -m uvicorn asgi:app --host 127.0.0.1 --port 7800
```

`requirements.txt` 额外包含 `torch`、`torchvision`、`ultralytics`，仅训练/导出模型时需要；只跑识别 API 不必安装。

如果本机默认 Python 版本过新，导致 `torch/ultralytics` 无法安装，建议额外准备一个专供训练任务使用的 Python 3.12 环境：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
uv python install 3.12
uv venv --python 3.12 .venv-train
uv pip install --python .venv-train/bin/python -r requirements.txt
```

后端会优先自动探测 `backend/.venv-train`（Windows 下为 `backend\.venv-train\Scripts\python.exe`）作为训练子进程解释器；也可以通过 `TRAINING_PYTHON_PATH` 显式指定。

也可以直接运行：

```bash
python3 -m backend
```

如果默认端口 `7800` 已被占用，`python -m backend` 会自动回退到下一个可用端口。

## 环境变量

建议从 `backend/.env.example` 开始：

```bash
cp .env.example .env
```

必须关注的变量：

- `BOOTSTRAP_ADMIN_PASSWORD`
- `ALLOWED_ORIGINS`
- `MODELS_DIR`
- `MYSQL_HOST` / `MYSQL_PORT` / `MYSQL_USER` / `MYSQL_PASSWORD` / `MYSQL_DATABASE`
  （或 `DATABASE_URL`）
- `ANNOTATION_DATASETS_ROOT`
- `TRAINING_RUNS_DIR`

## 后续建议

当前最大的后续拆分点仍然是 `api_router.py`。
推荐下一阶段按下面顺序继续拆：

1. `auth`
2. `models`
3. `annotation`
4. `admin`
5. `predict`


