ARG DEBIAN_BASE
FROM ${DEBIAN_BASE}
LABEL org.opencontainers.image.source="https://github.com/rcamarda390/my-docker-images"

ARG WINE_VERSION
RUN . /etc/os-release && test "$VERSION_CODENAME" = trixie \
  && dpkg --add-architecture i386 \
  && apt-get update \
  && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --with-new-pkgs \
  && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    ca-certificates curl fonts-liberation unzip xauth xvfb \
  && curl --fail --silent --show-error --location \
    https://dl.winehq.org/wine-builds/winehq.key -o /usr/share/keyrings/winehq.asc \
  && echo 'd965d646defe94b3dfba6d5b4406900ac6c81065428bf9d9303ad7a72ee8d1b8  /usr/share/keyrings/winehq.asc' \
    | sha256sum -c - \
  && echo 'deb [arch=amd64,i386 signed-by=/usr/share/keyrings/winehq.asc] https://dl.winehq.org/wine-builds/debian/ trixie main' \
    > /etc/apt/sources.list.d/winehq.list \
  && apt-get update \
  && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    "winehq-stable=${WINE_VERSION}" "wine-stable-amd64=${WINE_VERSION}" "wine-stable-i386:i386=${WINE_VERSION}" \
  && apt-get clean \
  && rm -rf /var/lib/apt/lists/*

LABEL org.opencontainers.image.authors="Tobias Gruetzmacher <tobias-docker@23.gs>"

ENV WINEDEBUG=-all
ENV WINEPREFIX=/opt/wineprefix

COPY wine-init.sh SHA256SUMS.txt /tmp/helper/
COPY mkuserwineprefix /opt/
COPY --chmod=755 entrypoint.sh runtime-smoke.sh /opt/
COPY --chmod=755 wlwine-run /usr/local/bin/wlwine-run

# Prepare environment
RUN wlwine-run sh /tmp/helper/wine-init.sh

# renovate: datasource=github-tags depName=python/cpython versioning=pep440
ARG PYTHON_VERSION=3.14.10
# renovate: datasource=github-releases depName=upx/upx versioning=loose
ARG UPX_VERSION=5.2.1

RUN --mount=from=ghcr.io/sigstore/cosign/cosign:v3.1.6@sha256:7d08ec40d6f6fd9ced81a498c367ee6d4dd90d73218f58a791f78661bdbef769,source=/ko-app/cosign,target=/usr/bin/cosign \
  umask 0 && cd /tmp/helper && \
  curl --fail-with-body -LOO \
    "https://www.python.org/ftp/python/${PYTHON_VERSION}/python-${PYTHON_VERSION}-amd64.exe{,.sigstore}" \
    https://github.com/upx/upx/releases/download/v${UPX_VERSION}/upx-${UPX_VERSION}-win64.zip \
  && \
  cosign verify-blob --certificate-oidc-issuer https://github.com/login/oauth --certificate-identity-regexp='@python.org$' \
    --bundle python-${PYTHON_VERSION}-amd64.exe.sigstore python-${PYTHON_VERSION}-amd64.exe && \
  sha256sum -c SHA256SUMS.txt && \
  wlwine-run wine python-${PYTHON_VERSION}-amd64.exe /quiet TargetDir=C:\\Python \
    Include_doc=0 InstallAllUsers=1 PrependPath=1 && \
  unzip upx*.zip && \
  mv -v upx*/upx.exe ${WINEPREFIX}/drive_c/windows/ && \
  cd .. && rm -Rf helper

# Install some python software
ARG PIP_VERSION
ARG SETUPTOOLS_VERSION
ARG PYINSTALLER_VERSION
RUN umask 0 \
  && wlwine-run wine 'C:\Python\python.exe' -m pip install --no-cache-dir --upgrade --only-binary=:all: "pip==${PIP_VERSION}" \
  && wlwine-run wine 'C:\Python\python.exe' -m pip install --no-cache-dir --only-binary=:all: \
    "setuptools==${SETUPTOOLS_VERSION}" "pyinstaller==${PYINSTALLER_VERSION}" \
  && wlwine-run wine 'C:\Python\python.exe' -m pip check \
  && wlwine-run wine 'C:\Python\python.exe' -c 'import importlib.metadata as m, sys; assert [m.version(p) for p in ("pip", "setuptools", "pyinstaller")] == sys.argv[1:]' \
    "$PIP_VERSION" "$SETUPTOOLS_VERSION" "$PYINSTALLER_VERSION"

ENTRYPOINT ["/opt/entrypoint.sh"]
