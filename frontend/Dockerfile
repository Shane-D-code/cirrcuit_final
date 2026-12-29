# CIRCUIT frontend image.
# Multi-stage: build with Node, serve with nginx.
FROM node:20-alpine AS builder

WORKDIR /app
ENV NODE_ENV=production

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ .
RUN npm run build

FROM nginx:1.27-alpine AS runtime

COPY --from=builder /app/dist /usr/share/nginx/html

# Production nginx config for the SPA: security headers, CSP, routing fallback.
COPY docker/nginx/circuit.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
