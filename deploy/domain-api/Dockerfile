# The domain API as one container (CR-migrate-domain-trading-api-render-to-oracle-2026-12-18). Build from the REPO ROOT:
#   docker build -f deploy/domain-api/Dockerfile --build-arg RENDER_GIT_COMMIT=<sha> -t domain-api:<sha> .
# RENDER_GIT_COMMIT is only the variable name the app reads for `commit` in /health/ping; on the VM it is the built SHA.
# No key in the image: keys come from the env file at run time (compose.yml).
FROM node:26-slim AS build
WORKDIR /app
COPY package.json package-lock.json tsconfig.json tsconfig.build.json ./
RUN npm ci --include=dev --ignore-scripts --no-audit --no-fund
COPY src ./src
RUN npm run build && npm prune --omit=dev

FROM node:26-slim
ARG RENDER_GIT_COMMIT
ENV NODE_ENV=production HOST=0.0.0.0 PORT=3000 RENDER_GIT_COMMIT=$RENDER_GIT_COMMIT
WORKDIR /app
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
COPY package.json ./
COPY data ./data
COPY shared ./shared
USER node
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD ["node", "-e", "fetch('http://127.0.0.1:'+(process.env.PORT||3000)+'/health/ping').then(r=>process.exit(r.ok?0:1),()=>process.exit(1))"]
CMD ["node", "dist/main.js"]
