# syntax=docker/dockerfile:1.7

# One recipe for every deployable workspace package.
#   docker build -f infra/docker/service.Dockerfile --build-arg PACKAGE=@alphanatt/web .

FROM node:25-alpine AS build
ARG PACKAGE
ENV CI=true
RUN test -n "${PACKAGE}" || { echo "Set the build argument PACKAGE"; exit 1; }
WORKDIR /repo
RUN corepack enable

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml .npmrc turbo.json tsconfig.base.json ./
COPY packages ./packages
COPY services ./services
COPY scripts ./scripts

RUN pnpm install --frozen-lockfile
RUN pnpm turbo run build --filter="${PACKAGE}"
RUN pnpm --filter="${PACKAGE}" deploy --prod --legacy /release

FROM node:25-alpine AS runtime
ENV NODE_ENV=production
WORKDIR /app
COPY --from=build --chown=node:node /release ./
USER node
EXPOSE 8080
CMD ["node", "--version"]
