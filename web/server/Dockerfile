# Image du serveur Web (Express + Socket.IO + SQLite)
# Contexte de build : racine du dépôt (le serveur a besoin de contract/events.schema.json)
FROM node:20-slim

WORKDIR /app

# Dépendances de production seulement, à partir du lockfile
COPY web/server/package.json web/server/package-lock.json ./
RUN npm ci --omit=dev

COPY web/server/src ./src
COPY contract/events.schema.json ./contract/events.schema.json
ENV CONTRACT_DIR=/app/contract

EXPOSE 3000
CMD ["node", "src/index.js"]
