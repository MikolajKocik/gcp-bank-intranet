FROM node:25-alpine AS builder
WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm install

COPY . .
RUN npm run build

FROM httpd:2.4-alpine

RUN apk upgrade --no-cache

COPY --from=builder /app/dist/ /usr/local/apache2/htdocs/
COPY apache.conf /usr/local/apache2/conf/extra/intranet-vhost.conf

RUN echo "Include conf/extra/intranet-vhost.conf" >> /usr/local/apache2/conf/httpd.conf

EXPOSE 80
