# CodeBurn Marketplace payload image

Official Microsoft Marketplace CodeBurn VSIX 1.0.3.

- Marketplace: https://marketplace.visualstudio.com/items?itemName=CodeBurn.codeburn
- Upstream: https://github.com/getagentseal/codeburn
- VSIX SHA-256: `afe02dc19ae828307e81068d9eed5c4fb6dc4e0407f2ec028067545b95524c17`
- VS Code engine: `^1.82.0`

## Upstream security state

CodeBurn 1.0.3 bundles versions newer than the former 1.0.2 downstream repack:

| Component | 1.0.2 repack | 1.0.3 upstream |
|---|---:|---:|
| @modelcontextprotocol/sdk | 1.32.0 | 1.32.2 |
| @hono/node-server | 2.1.3 | 2.1.6 |
| hono | 4.13.11 | 4.13.13 |
| ip-address | 10.7.4 | 10.7.5 |
| zod | 4.6.6 | 4.6.7 |

The official archive is preserved byte-for-byte. It is not rebuilt, signed, or
modified, and no npm packages are downloaded into the payload. The prior
downstream remediation script is therefore retired for this upstream release.

## Payload

- VSIX: `/slim/payload/vsix/codeburn.codeburn-1.0.3/codeburn.codeburn-1.0.3.vsix`
- Unpacked: `/slim/payload/unpacked/codeburn.codeburn-1.0.3/`
- Evidence: `/slim/metadata/codeburn.codeburn-1.0.3/`
- Bundled component expectations: `/slim/metadata/security-fixes.json`

The scratch image is a linux/amd64 files-only payload with no shell or runtime
process. The builder downloads the official Marketplace artifact, verifies the
pinned SHA-256 and archive identity, safely extracts it, and regenerates the
CycloneDX SBOM, manifest inventory, file hashes, ELF inventory, and coverage
metadata from the original contents.

Node 22 validation checks the bundled dependency versions, CLI help, extension
stdio readiness, MCP initialization, `tools/list`, `get_usage`, bounded Zod
behavior, and the actual bundled plugin-schema defaults. The Python builder
checks digest rejection, archive preservation, identity, traversal protection,
and component inventory. Builder tools do not enter the final image.

Xray must rescan the published image. Bundled or minified code without package
manifests may still require content analysis beyond the generated SBOM.
