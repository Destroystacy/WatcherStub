# Option A — base on trycua image (recommended)
FROM ghcr.io/trycua/cua:latest AS base

# App-use profiles (scoped desktops)
COPY appuse /opt/appuse

# --- App server layer (REST shim) ---
FROM node:20-slim AS app
WORKDIR /app

# System deps (curl for health checks; tini for clean PID 1)
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl tini \
 && rm -rf /var/lib/apt/lists/*

COPY package.json package-lock.json ./
RUN npm ci --omit=dev

COPY server ./server
COPY client ./client
COPY tsconfig.json ./

# Build server (TS → JS)
RUN npm run build

ENV PORT=8081
EXPOSE 8081

# Copy trycua runtime from base image (binaries & default profiles)
COPY --from=base /usr/local/bin /usr/local/bin
COPY --from=base /usr/local/lib /usr/local/lib
COPY --from=base /opt/appuse /opt/appuse

ENTRYPOINT ["/usr/bin/tini","--"]
CMD ["node","dist/server/index.js"]