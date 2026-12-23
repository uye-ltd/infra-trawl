# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A signed wrapper around the official TRAWL image for the UYE home server. See README.md for the route
of a request, deployment and how to connect a service.

**Merging to `main` is a production deploy**: CI signs the image and `uye-deploy` on the server applies
it. The production manifest, networks and playbook live in `infra-ansible`, the alerts in
`infra-observability`. Never deploy by hand.

## Commands

```bash
tests/lint.sh         # Compose, shellcheck, hadolint, actionlint, zizmor; side by side
make smoke            # build, then tests/smoke.sh: every tier with production privileges
```

## Structure

- `docker/trawl/Dockerfile`: upstream version and all settings
- `docker/docker-compose.yml`: local run; the same privileges and limits as
  `infra-ansible/roles/uye_deploy/files/compose/trawl.yml`. Change both together
- `tests/smoke.sh`: `smoke.compose.yml` adds test sites and a proxy (`web.py`) on a network without
  internet, `checks.py` sends the requests
- `tests/probe.py`: real sites, by hand only, never in CI

## Rules

- The repository is public: no proxy addresses or passwords. TRAWL gets proxies only from proxy-service.
- `uye-deploy` allows 180 seconds to become healthy, and 180 seconds for a stop and start together. Keep
  `BROWSER_LAUNCH_TIMEOUT_MS` and `stop_grace_period` well below that, and `stop_grace_period` at least
  30 seconds above `BROWSER_SHUTDOWN_DRAIN_MS`.
- Keep `BROWSER_VIRTUAL_DISPLAY=true` while `BROWSER_HEADFUL_POOL_SIZE=0`: otherwise nothing can serve
  DataDome's headful checks.
- Do not set `PROXY_URL`: it sends every Tier 3 request through the proxy and switches off the reuse of
  solved challenges over HTTP.
- Leave `BROWSER_LOCALE` unset (`en-US`): the parsers of uyedig expect English pages.
- MCP, the MITM proxy and the dashboard stay off.
