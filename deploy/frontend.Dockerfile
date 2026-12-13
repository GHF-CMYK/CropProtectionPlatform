# 使用本机预构建的 frontend/dist，避免构建时拉取 Node 镜像和 npm 依赖。
# 先在本机执行：cd frontend && npm run build
FROM nginx:1.30.8

COPY frontend/dist /usr/share/nginx/html
COPY deploy/nginx.default.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
