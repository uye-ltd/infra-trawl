# infra-trawl

[TRAWL](https://github.com/germondai/trawl) for the UYE network: it opens web pages for other
services, in a browser when plain HTTP is refused. The image is the official one plus our settings.

| | |
|---|---|
| Image | `ghcr.io/uye-ltd/trawl` |
| Address | `http://trawl:8191` on the Docker network `trawl-net`; no port on the host |
| Consumers | uyepress (through uyedig) |
| Metrics | `/metrics`, collected through `telemetry-net` |

**The API has no login and opens internal addresses too.** Whoever reaches it can use it to reach the
home network and to read stored cookies. Put only trusted services on `trawl-net`, and never publish
the port.

## Deployment

```
merge to main → CI: lint, smoke test, build, sign, promote `latest` → uye-deploy picks it up
```

`uye-deploy` (`infra-ansible`, `roles/uye_deploy`) verifies the signature, starts the container, waits
for its health and restores the previous image on failure. **Merging to `main` is a production
deploy.** Limits, networks and the proxy gateway are in `infra-ansible`
(`roles/uye_deploy/files/compose/trawl.yml`); everything else is in `docker/trawl/Dockerfile`.

First installation:

1. Merge this repository, wait for CI, and make the GHCR package public.
2. In <https://proxy.uye.rocks>, create a group with "Use one proxy while it works" and assign it to
   the service `infra-trawl-trawl`.
3. In `infra-ansible`, run `playbooks/trawl.yml` with `--check --diff`, then without.

Dependabot proposes new TRAWL versions. Read their release notes, because nothing else reviews them.
Sessions live in memory: after an update every site is solved again.

## Route of a request

| Tier | What happens | Address the site sees |
|---|---|---|
| 1 | plain HTTP with the TLS fingerprint of Firefox | the server's |
| 2 | browser with the cookies of an earlier solution | that of the solution |
| 3 | fresh browser that solves the challenge | the server's |
| 4 | the same through proxy-service, after a refusal | the proxy's |

A caller limits this with `maxTier` and `skipHttp`. A named session (`sessionId`) keeps the address it
was created with, so it never falls back to Tier 4.

After one refusal TRAWL sets a proxy address aside for 5 minutes, for all sites. `RESIDENTIAL_PROXY_URL`
therefore lists the same gateway eight times with different logins, which the gateway ignores.

## Connecting a service

Join the network and call the native API:

```yaml
services:
  app:
    networks: [default, trawl]
networks:
  trawl:
    external: true
    name: trawl-net
```

```bash
curl -s http://trawl:8191/scrape -H 'Content-Type: application/json' \
  -d '{"url": "https://example.com", "maxTimeout": 90000, "solveEmbeddedCaptchas": false}'
```

Allow 60 to 120 seconds for sites with a challenge. Three browsers serve all consumers; further
requests wait up to 90 seconds for a free one. FlareSolverr clients can use `http://trawl:8191/v1`.

## Is the proxy worth it?

`tests/probe.py` opens the same pages directly and through the proxy and prints what happened:

```bash
ssh uyehome 'docker exec -i uyepress-uyepress-server-1 python - --sites beatport,boomkat' < tests/probe.py
```

It stops after a minute; split the sites into several runs or raise `--deadline` to test all of them.
Requests that did not fit are `unfinished`, not `refused`.

## Development

```bash
make up      # build and start on 127.0.0.1:8191; settings in docker/.env, see docker/.env.example
make test    # linters and the smoke test, as in CI
```

The image needs about 7 GB of disk space.

## License

The files of this repository are under the [MIT license](LICENSE). TRAWL itself is AGPL-3.0 and is
included unmodified; its source is at <https://github.com/germondai/trawl>.
