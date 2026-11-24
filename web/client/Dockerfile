# Image de développement du site (Vite)
FROM node:20-slim

WORKDIR /app

# Dépendances installées à partir du lockfile
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
