#!/bin/sh
# Requires a reviewed, installed Syft binary. No external installer is executed.
set -eu
cd "$(dirname "$0")/.."
command -v syft >/dev/null || { echo 'BLOCKED: install and review Syft before generating the SBOM' >&2; exit 3; }
for f in services/api/Cargo.lock apps/web/package-lock.json; do
  test -f "$f" || { echo "BLOCKED: missing $f" >&2; exit 3; }
done
# Container image must be built and identified by the operator. Its SBOM captures
# installed Python/OS packages as well as shipped binaries; source locks add build graph evidence.
image=${1:?usage: generate_sbom.sh <reviewed-local-image-id> <new-output-dir>}
out=${2:?usage: generate_sbom.sh <reviewed-local-image-id> <new-output-dir>}
mkdir -m 700 "$out"
syft scan dir:services/api -o "cyclonedx-json=$out/rust-source.cdx.json"
syft scan dir:apps/web -o "cyclonedx-json=$out/web-source.cdx.json"
syft scan "docker:$image" -o "cyclonedx-json=$out/runtime-image.cdx.json"
echo 'SBOM files generated; verify package coverage, license inventory and vulnerability scan separately.'
