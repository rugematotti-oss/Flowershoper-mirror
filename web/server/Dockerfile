# Image du serveur Web (Express + Socket.IO + SQLite)
FROM node:20-slim

WORKDIR /app

# Dépendances de production seulement, à partir du lockfile
COPY package.json package-lock.json ./
RUN npm ci --omit=dev

COPY src ./src

EXPOSE 3000
CMD ["node", "src/index.js"]
