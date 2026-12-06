#!/usr/bin/env python3
"""Offline deterministic entry point, Python 3.13 standard library only.

The complete asset is authored by tools/asset_polish.py. A missing or stale asset
is an error, never a silently different fallback render. No package/font needed.
"""
from pathlib import Path
import hashlib
import json
import os
import struct
import zlib

ROOT = Path(__file__).resolve().parent

def output():
    data = json.loads((ROOT / 'research-ledger.json').read_text(encoding='utf-8'))
    rows = data['stories']
    counts = {name: sum(s['tier'] == name and s['verification_status'] == 'accepted' for s in rows)
              for name in ('lead', 'brief')}
    accepted = sum(s['verification_status'] == 'accepted' for s in rows)
    if (accepted, counts['lead'], counts['brief']) != (38, 13, 25):
        raise ValueError('Accepted corpus changed; rebuild and audit the asset')
    manifest = json.loads((ROOT / 'assets/asset-manifest.json').read_text(encoding='utf-8'))
    ledger_sha = hashlib.sha256((ROOT / 'research-ledger.json').read_bytes()).hexdigest()
    if ledger_sha != manifest['ledger_sha256']:
        raise ValueError('Asset and ledger are not the same revision')
    blob = (ROOT / 'assets/entry-polished.png').read_bytes()
    sha = hashlib.sha256(blob).hexdigest()
    if sha != manifest['sha256'] or len(blob) != manifest['bytes']:
        raise ValueError('Checked asset hash/size mismatch')
    if blob[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError('Not a PNG')
    if struct.unpack('>II', blob[16:24]) != (1024, 1024) or len(blob) > 1048576:
        raise ValueError('Image dimensions or byte cap failed')
    dest = Path(os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')) / 'entry.png'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(blob)
    return {'output': str(dest), 'sha256': sha, 'bytes': len(blob),
            'width': 1024, 'height': 1024, 'accepted_story_count': accepted,
            'lead_count': counts['lead'], 'brief_count': counts['brief']}

if __name__ == '__main__':
    print(json.dumps(output(), sort_keys=True))
