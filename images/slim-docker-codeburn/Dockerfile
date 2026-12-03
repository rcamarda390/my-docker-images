# syntax=docker/dockerfile:1.7
FROM python:3.12-slim AS prepare
ARG VSIX_VERSION
ARG VSIX_SHA256
ARG VSIX_URL
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/*
COPY prepare.py test-prepare.py security-fixes.json /build/
RUN python /build/test-prepare.py \
    && curl --compressed --fail --location --silent --show-error "${VSIX_URL}" -o /build/codeburn.vsix \
    && printf '%s  %s\n' "${VSIX_SHA256}" /build/codeburn.vsix | sha256sum -c - \
    && python /build/prepare.py "${VSIX_VERSION}" "${VSIX_SHA256}" /build/codeburn.vsix /slim
COPY AGENT.md /slim/AGENT.md
COPY security-fixes.json /slim/metadata/security-fixes.json

FROM node:22.22.0-slim AS verify
COPY --from=prepare /slim /slim
COPY test-runtime.mjs security-fixes.json /checks/
RUN node /checks/test-runtime.mjs /slim/payload/unpacked/codeburn.codeburn-1.0.3/extension/cli

FROM scratch
ARG VSIX_VERSION
LABEL org.opencontainers.image.title="slim-docker-codeburn" \
      org.opencontainers.image.version="${VSIX_VERSION}" \
      org.opencontainers.image.source="https://github.com/rcamarda390/my-docker-images" \
      slim.payload.software="codeburn.codeburn" \
      slim.payload.path="/slim/payload" \
      slim.payload.method="official-marketplace-vsix" \
      slim.payload.docs="/slim/AGENT.md"
COPY --from=verify /slim /slim
