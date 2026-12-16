# Stage 1: Build React + Vite bundle
FROM node:22-alpine AS builder
WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm install

COPY . .
RUN npm run build

# Stage 2: Serve static SPA + proxy /api via Apache HTTP Server
FROM httpd:2.4-alpine

COPY --from=builder /app/dist/ /usr/local/apache2/htdocs/
COPY apache.conf /usr/local/apache2/conf/extra/intranet-vhost.conf

RUN echo "Include conf/extra/intranet-vhost.conf" >> /usr/local/apache2/conf/httpd.conf

EXPOSE 80
