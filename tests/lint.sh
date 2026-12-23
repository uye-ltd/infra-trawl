#!/usr/bin/env bash
# Static checks, side by side, with digest-pinned images so local and CI results match.
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root"

shellcheck=docker.io/koalaman/shellcheck:v0.11.0@sha256:61862eba1fcf09a484ebcc6feea46f1782532571a34ed51fedf90dd25f925a8d
hadolint=docker.io/hadolint/hadolint:v2.14.0@sha256:27086352fd5e1907ea2b934eb1023f217c5ae087992eb59fde121dce9c9ff21e
actionlint=docker.io/rhysd/actionlint:1.7.12@sha256:b1934ee5f1c509618f2508e6eb47ee0d3520686341fec936f3b79331f9315667
zizmor=ghcr.io/zizmorcore/zizmor:1.30.1@sha256:a2eb396d886c053073405c7a980f2139ba2248ec172243cfa3841e57196e8101

# Both are called through start.
# shellcheck disable=SC2329
tool() { docker run --rm --network none -v "$root:/repo:ro" -w /repo "$@"; }
# shellcheck disable=SC2329
compose() { docker compose --env-file /dev/null -f docker/docker-compose.yml "$@" config --quiet; }

names=() pids=()
start() { names+=("$1"); shift; "$@" & pids+=("$!"); }
start 'compose file' compose
start 'smoke test compose file' compose -f tests/smoke.compose.yml
start shellcheck tool "$shellcheck" -x tests/*.sh
start hadolint tool "$hadolint" hadolint docker/trawl/Dockerfile
start actionlint tool --entrypoint /usr/local/bin/actionlint "$actionlint" -no-color
start zizmor tool "$zizmor" --offline --min-severity low .github/workflows

failed=0
for i in "${!pids[@]}"; do
    if wait "${pids[$i]}"; then echo "ok ${names[$i]}"; else echo "FAIL ${names[$i]}" >&2; failed=1; fi
done
exit "$failed"
