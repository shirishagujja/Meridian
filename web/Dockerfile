FROM node:22-slim AS build

WORKDIR /app

COPY web/package.json web/package-lock.json ./
RUN npm ci

COPY web/ ./
# Baked in at build time — this is a browser-visible value (not a secret),
# so it's fine to fix at image-build time rather than pass at runtime.
ARG NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}
RUN npm run build

# --- Runtime image: only the standalone server output, no dev deps, ---
# --- no source, no node_modules beyond what standalone bundled.     ---
FROM node:22-slim AS runtime

WORKDIR /app
ENV NODE_ENV=production
RUN useradd --system --uid 1001 nextjs

COPY --from=build --chown=nextjs:nextjs /app/.next/standalone ./
COPY --from=build --chown=nextjs:nextjs /app/.next/static ./.next/static
COPY --from=build --chown=nextjs:nextjs /app/public ./public

USER nextjs
EXPOSE 3000
CMD ["node", "server.js"]
