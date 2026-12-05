# syntax=docker/dockerfile:1
FROM node:24-bookworm-slim

ENV CI=1
WORKDIR /app
RUN chown node:node /app
USER node

COPY --chown=node:node package*.json ./
RUN --mount=type=cache,target=/home/node/.npm,uid=1000,gid=1000 \
    if [ -f package-lock.json ]; then npm ci --no-audit; else npm install --no-audit; fi
COPY --chown=node:node . .

EXPOSE 8081
CMD ["./node_modules/.bin/expo", "start", "--go", "--host", "lan", "--port", "8081"]
