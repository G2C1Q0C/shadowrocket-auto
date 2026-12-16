"""Check and record the public Pages release. No credentials required."""
import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import urllib.parse
import urllib.request

TZ = dt.timezone(dt.timedelta(hours=8))
ARTIFACTS = ('sr_google.conf', 'clash_ads.yaml', 'clash_google.yaml')
ROOT = pathlib.Path(__file__).resolve().parent

def sha(data):
    return hashlib.sha256(data).hexdigest()

def fingerprint():
    return sha(b'\0'.join((ROOT / f).read_bytes() for f in
                         ('build.py', 'build_clash.py', 'release_status.py')))

def today():
    return dt.datetime.now(TZ).date().isoformat()

def remote(base, filename, limit=15_000_000):
    url = base.rstrip('/') + '/' + filename + '?check=' + str(dt.datetime.now(dt.timezone.utc).timestamp())
    request = urllib.request.Request(url, headers={'Cache-Control': 'no-cache', 'User-Agent': 'shadowrocket-release-check/1'})
    with urllib.request.urlopen(request, timeout=25) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f'{filename}: response too large')
    return data

def check(base):
    try:
        marker = json.loads(remote(base, 'status.json', 100_000))
        if marker.get('date_utc8') != today() or marker.get('builder_sha256') != fingerprint():
            print('No release for today with the current builder.')
            return False
        for filename in ARTIFACTS:
            if sha(remote(base, filename)) != marker['sha256'][filename]:
                raise ValueError(f'{filename}: published hash mismatch')
        print('Today’s release verified: all three published artifacts match their SHA-256 hashes.')
        return True
    except Exception as exc:
        print(f'Release check could not verify publication: {exc}; rebuild required.')
        return False

def write(dest, source):
    files = {f: (dest / f).read_bytes() for f in ARTIFACTS}
    if any(not v for v in files.values()):
        raise ValueError('Empty output artifact')
    if not all(files[f].startswith(b'payload:\n') for f in ARTIFACTS[1:]):
        raise ValueError('Invalid Clash provider header')
    from build import OPENAI_SUFFIXES
    rules = files['clash_google.yaml'].decode('utf-8')
    for domain in OPENAI_SUFFIXES:
        if f'DOMAIN-SUFFIX,{domain}"' not in rules:
            raise ValueError(f'Missing OpenAI rule: {domain}')
    upstream = source.read_bytes()
    match = re.search(rb'(?im)^#\s*build time:\s*(.+)$', upstream)
    marker = {'date_utc8': today(),
              'built_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(),
              'upstream_build_time': match.group(1).decode('utf-8', 'replace').strip() if match else None,
              'upstream_sha256': sha(upstream),
              'builder_sha256': fingerprint(),
              'source_commit': os.environ.get('GITHUB_SHA', ''),
              'sha256': {f: sha(data) for f, data in files.items()},
              'bytes': {f: len(data) for f, data in files.items()}}
    (dest / 'status.json').write_text(json.dumps(marker, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(marker, ensure_ascii=False))

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='command', required=True)
    c = sub.add_parser('check'); c.add_argument('--base', required=True)
    w = sub.add_parser('write'); w.add_argument('--dest', type=pathlib.Path, required=True); w.add_argument('--source', type=pathlib.Path, required=True)
    a = p.parse_args()
    if a.command == 'check':
        raise SystemExit(0 if check(a.base) else 1)
    write(a.dest, a.source)
