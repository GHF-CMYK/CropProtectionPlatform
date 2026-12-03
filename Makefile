.PHONY: backend frontend build smoke

backend:
	cd backend && python -m uvicorn asgi:app --host 127.0.0.1 --port 7800

frontend:
	cd frontend && npm install && npm run dev

build:
	cd frontend && npm run typecheck && npm run build

smoke:
	node tools/api_smoke_check.mjs

# 暂不使用 Docker 部署，需要时再取消注释：
# docker-up:
# 	cd deploy && cp -n backend.env.example backend.env && docker compose -f compose.prod.yml up --build
