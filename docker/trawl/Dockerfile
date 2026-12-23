# Upstream TRAWL plus the UYE configuration. uye-deploy accepts only images signed by this
# repository's CI. Dependabot proposes new versions; tests/smoke.sh must pass before a merge.
# TRAWL is AGPL-3.0 and is not modified here: https://github.com/germondai/trawl
FROM ghcr.io/germondai/trawl:2.0.1@sha256:75f2a84f57b366666cfa27b641927308312c8348f7b7531ca17cfe7c20e0f6d9

LABEL org.opencontainers.image.source="https://github.com/uye-ltd/infra-trawl" \
      org.opencontainers.image.title="trawl" \
      org.opencontainers.image.description="TRAWL with the UYE configuration" \
      org.opencontainers.image.licenses="AGPL-3.0-only"

# The proxy gateway is a property of the server: RESIDENTIAL_PROXY_URL is set in infra-ansible.
#
# Browsers run behind a virtual display, so the pool also serves DataDome's headful checks and no
# separate headful pool is needed. A launch must fail before uye-deploy stops waiting (180 s).
# Callers wait for a free browser up to 90 s, within the deadline of their request.
ENV BROWSER_POOL_SIZE=3 \
    BROWSER_HEADFUL_POOL_SIZE=0 \
    BROWSER_VIRTUAL_DISPLAY=true \
    BROWSER_LAUNCH_TIMEOUT_MS=90000 \
    BROWSER_ACQUIRE_TIMEOUT_MS=90000 \
    BROWSER_RECYCLE_AFTER_CONTEXTS=8 \
    BROWSER_SHUTDOWN_DRAIN_MS=60000

# The session cache keeps solved challenges for 6 hours at most; a cookie's own expiry still applies.
# REDIS_SESSION_TTL_SECONDS is also the lifetime of the memory cache.
ENV SESSION_CACHE_DRIVER=memory \
    REDIS_SESSION_TTL_SECONDS=21600 \
    TIER1_TRANSPORT=wreq \
    SCRAPE_MAX_TIMEOUT_MS=120000

USER 1001:1001

HEALTHCHECK --interval=30s --timeout=10s --retries=3 --start-period=170s --start-interval=3s \
    CMD ["curl", "-sf", "-o", "/dev/null", "http://127.0.0.1:8191/health"]
