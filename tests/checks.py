"""Requests of tests/smoke.sh, run inside the test network. Prints one line per check."""
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

API = 'http://trawl:8191'


def scrape(url, **fields):
    data = json.dumps({'url': url, 'maxTimeout': 60000, 'solveEmbeddedCaptchas': False, **fields}).encode()
    request = urllib.request.Request(f'{API}/scrape', data, {'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=70) as reply:
            return json.load(reply)
    except urllib.error.HTTPError as error:
        return json.load(error)


def expect(name, result, tier, *texts):
    html = result.get('html', '')
    if result.get('tier') != tier or not all(text in html for text in texts):
        result['html'] = html[:300]
        sys.exit(f'FAIL {name}: expected tier {tier}: {json.dumps(result)[:1500]}')
    print(f'ok {name}: tier {tier}, {result["totalMs"]} ms')


def http_and_browser():
    expect('plain HTTP', scrape('http://page.test/'), 1, 'Welcome')
    expect('browser', scrape('http://page.test/', skipHttp=True), 3, 'Welcome', 'data-js="ran"')


def fallback():
    # Refusals through the gateway must not take the fallback away from other sites.
    for url in ('http://refused.test/', 'http://refused2.test/'):
        result = scrape(url)
        tiers = [step['tier'] for step in result.get('timings', [])]
        if 'html' in result or 4 not in tiers:
            sys.exit(f'FAIL refusal of {url}: {json.dumps(result)[:1500]}')
        print(f'ok refusal of {url}: tiers {tiers}')
    expect('fallback to the proxy', scrape('http://walled.test/'), 4, 'Welcome')


def metrics():
    with urllib.request.urlopen(f'{API}/metrics', timeout=10) as reply:
        text = reply.read().decode()
    for line in ('trawl_pool_size 3', 'trawl_pool_stalled 0', 'trawl_pool_exhausted_total 0'):
        if line not in text.splitlines():
            sys.exit(f'FAIL metrics: no line {line!r}')
    print('ok metrics')


if sys.argv[1:] == ['slow']:
    expect('request during a stop', scrape('http://page.test/slow'), 1, 'Welcome')
else:
    with ThreadPoolExecutor() as pool:
        for check in [pool.submit(http_and_browser), pool.submit(fallback), pool.submit(metrics)]:
            check.result()
