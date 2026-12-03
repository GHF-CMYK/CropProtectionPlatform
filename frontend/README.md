# Plant Frontend

Vue 3 + TypeScript + Vite + Vue Router + Pinia + Element Plus + Axios。

## 启动

```powershell
npm install
npm run dev
```

- 开发地址：`http://127.0.0.1:5173`
- `/api/*` 自动代理到 `http://127.0.0.1:7800`（并去掉 `/api` 前缀）

## 脚本

```powershell
npm run typecheck      # vue-tsc 类型检查
npm run build          # 类型检查 + 构建到 dist
npm run build:only     # 只构建
npm run e2e:annotation # 标注/增强/训练 E2E（需后端与 Edge）
npm run e2e:admin      # 管理台 E2E
npm run e2e:recognition# 识别/模型 E2E
```

E2E 使用 `playwright-core` 驱动本机 Edge（可用 `EDGE_PATH` 覆盖路径），
后端需运行在 7800，前端 dev 运行在 5173。
`E2E_SKIP_TRAIN=1` 可跳过标注 E2E 中的训练步骤。

## 结构

```text
src/
  api/           # Axios 实例与 auth/models/datasets/training/admin 接口
  components/    # layout / common / models / recognize / annotation / admin
  composables/   # 媒体流、画布、实时识别、截图等
  router/        # routes + guards
  stores/        # auth/models/datasets/annotation/training/admin
  types/         # API 与领域类型
  utils/         # 格式化与错误处理
  views/         # 页面
  styles/        # Monet 主题与 Element Plus 覆盖
scripts/         # Playwright E2E
```

<!-- 暂不做部署预览，以下静态产物方式先注释掉：

## 生产预览

```powershell
npm run build
cd ..
python serve_frontend.py --host 127.0.0.1 --port 5500
```

`serve_frontend.py` 服务 `frontend/dist` 并把 `/api/*` 代理到 `http://127.0.0.1:7800`。
-->
