#!/usr/bin/env bash
# Start the image with production privileges and check every tier, the metrics and a clean stop.
# Usage: tests/smoke.sh <image tag of ghcr.io/uye-ltd/trawl, default: dev>
set -euo pipefail

cd "$(dirname "$0")"
export TRAWL_IMAGE_TAG=${1:-dev}
compose=(docker compose --project-name "trawl-smoke-$$" --project-directory . --env-file /dev/null
    -f ../docker/docker-compose.yml -f smoke.compose.yml)

cleanup() {
    local result=$?
    if (( result != 0 )); then "${compose[@]}" logs --tail 60 >&2 || true; fi
    "${compose[@]}" down --volumes --timeout 1 >/dev/null 2>&1 || true
}
trap cleanup EXIT

# uye-deploy gives a new container 180 seconds.
started=$SECONDS
"${compose[@]}" up --detach --no-build --quiet-pull --wait --wait-timeout 170
echo "ok healthy after $((SECONDS - started)) s"

"${compose[@]}" exec -T web python /checks.py
# The peak includes reclaimable file cache; anon and shmem (profiles in /tmp, /dev/shm) are not.
# shellcheck disable=SC2016 # expanded in the container
"${compose[@]}" exec -T trawl sh -euc '
    cd /sys/fs/cgroup
    mib() { echo "$(($1 / 1048576)) MiB"; }
    field() { sed -n "s/^$1 //p" "$2"; }
    echo "memory: peak $(mib "$(cat memory.peak)"), now anon $(mib "$(field anon memory.stat)")," \
        "shmem $(mib "$(field shmem memory.stat)"), file $(mib "$(field file memory.stat)")"
    echo "pids: peak $(cat pids.peak 2>/dev/null || cat pids.current)"
    kills=$(field oom_kill memory.events)
    if [ "$kills" != 0 ]; then echo "FAIL memory: $kills processes killed" >&2; exit 1; fi'

# A running request finishes, then the container exits by itself.
"${compose[@]}" exec -T web python /checks.py slow & request=$!
sleep 2
started=$SECONDS
"${compose[@]}" stop trawl >/dev/null 2>&1
wait "$request"
code=$(docker inspect --format '{{.State.ExitCode}}' "$("${compose[@]}" ps --all --quiet trawl)")
if [[ $code != 0 ]]; then echo "FAIL stop: exit code $code" >&2; exit 1; fi
echo "ok stopped in $((SECONDS - started)) s"
