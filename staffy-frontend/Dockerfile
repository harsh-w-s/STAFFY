# Build stage: produce the static React app.
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# Same-origin paths: Nginx below proxies them to the backend and the copilot.
ARG VITE_API_URL=/api
ARG VITE_COPILOT_URL=/copilot
ENV VITE_API_URL=$VITE_API_URL VITE_COPILOT_URL=$VITE_COPILOT_URL
RUN npm run build

# Serve stage: Nginx serves the app and routes /api and /copilot.
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
