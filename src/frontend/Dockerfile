ARG BASE_NODE=node:22-alpine
ARG BASE_NGINX=nginx:1.27-alpine

FROM ${BASE_NODE} AS builder
ARG NPM_REGISTRY=https://registry.npmjs.org
WORKDIR /app
COPY src/frontend/package*.json ./
RUN npm config set registry ${NPM_REGISTRY} && npm ci
COPY src/frontend/ ./
RUN npm run build

FROM ${BASE_NGINX}
COPY src/frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
