"""Compare the direct route and the proxy route of a running TRAWL on real sites.

Run by hand from a container on trawl-net; sends one request per site and route:

    ssh uyehome 'docker exec -i uyepress-uyepress-server-1 python - --sites beatport,boomkat' < tests/probe.py

Requests that do not fit into --deadline are reported as unfinished, not as refused.
"""
import argparse
import json
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

# site: page, text that only the real page has
SITES = {
    'beatport': ('https://www.beatport.com/release/nothing-left-to-lose/4075859', 'Nothing Left To Lose'),
    'allmusic': ('https://www.allmusic.com/album/ok-computer-mw0000024289', 'OK Computer'),
    'aoty': ('https://www.albumoftheyear.org/album/362-radiohead-ok-computer.php', 'OK Computer'),
    'boomkat': ('https://boomkat.com/artists/burial/releases/rpwizvhj/untrue-c8630b', 'Untrue'),
    'norman': ('https://www.normanrecords.com/records/94267-burial-untrue', 'Untrue'),
    'forcedexposure': ('https://www.forcedexposure.com/Catalog/andy-stott-late-loop-lp/LOVE.154LP.html', 'Andy Stott'),
    'phonica': ('https://www.phonicarecords.com/product/burial-truant-rough-sleeper-hyperdub/111124', 'Burial'),
    'ra': ('https://ra.co/reviews/4920', 'Resident Advisor'),
    'bandcamp': ('https://radiohead.bandcamp.com/track/paranoid-android', 'Paranoid Android'),
}

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument('--api', default='http://trawl:8191')
parser.add_argument('--proxy', default='http://probe:x@proxy-service:3128')
parser.add_argument('--sites', default=','.join(SITES), help='comma-separated names')
parser.add_argument('--routes', default='direct,proxy')
parser.add_argument('--timeout', type=float, default=45, help='seconds per request')
parser.add_argument('--deadline', type=float, default=60, help='seconds for the whole run')
args = parser.parse_args()
end = time.monotonic() + args.deadline


def probe(job):
    site, route = job
    url, marker = SITES[site]
    seconds = min(args.timeout, end - time.monotonic() - 3)
    if seconds < 10:
        return site, route, 'unfinished', '-', '-', 'not started before the deadline'
    # skipHttp avoids comparing a plain request with a browser; Tier 3 is the same browser on both routes.
    body = {'url': url, 'maxTimeout': int(seconds * 1000), 'maxTier': 3, 'skipHttp': True, 'solveEmbeddedCaptchas': False}
    if route == 'proxy':
        body['proxy'] = args.proxy
    request = urllib.request.Request(f'{args.api}/scrape', json.dumps(body).encode(), {'Content-Type': 'application/json'})
    started = time.monotonic()
    try:
        with urllib.request.urlopen(request, timeout=seconds + 3) as reply:
            result = json.load(reply)
    except urllib.error.HTTPError as error:
        try:
            result = json.load(error)
        except ValueError:
            result = {'error': f'HTTP {error.code}'}
    except (OSError, ValueError) as error:
        result = {'error': type(error).__name__}
    took = f'{time.monotonic() - started:.1f}s'
    steps = result.get('timings') or []
    html = result.get('html')
    if html is not None:
        title = re.search(r'<title[^>]*>([^<]*)', html)
        outcome = 'ok' if marker.lower() in html.lower() else 'wrong page'
        return site, route, outcome, result.get('tier'), took, f'{len(html)} chars, {(title[1] if title else "").strip()[:60]}'
    reason = next((step['reason'] for step in reversed(steps) if step.get('reason')), None) or str(result.get('error'))
    if 'deadline' in str(result.get('error', '')).lower() or 'TimeoutError' in str(result.get('error')):
        return site, route, 'unfinished', steps[-1]['tier'] if steps else '-', took, reason[:90]
    return site, route, 'refused', steps[-1]['tier'] if steps else '-', took, reason[:90]


unknown = set(args.sites.split(',')) - set(SITES)
if unknown:
    parser.error(f'unknown sites: {", ".join(sorted(unknown))}')
jobs = [(site, route) for site in args.sites.split(',') for route in args.routes.split(',')]
print(f'{"site":15} {"route":7} {"result":11} {"tier":5} {"time":7} details', flush=True)
# As many requests at once as TRAWL has browsers.
with ThreadPoolExecutor(3) as pool:
    for row in pool.map(probe, jobs):
        print(f'{row[0]:15} {row[1]:7} {row[2]:11} {row[3]!s:5} {row[4]:7} {row[5]}', flush=True)
