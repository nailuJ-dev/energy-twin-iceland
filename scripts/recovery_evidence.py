#!/usr/bin/env python3
"""Logical equality evidence for synthetic smoke-test databases, not client exports."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import time
import urllib.request
from backup import TABLES, check_db, read_db


def snapshot(path):
    result = {}
    with closing(read_db(path)) as db:
        db.execute('BEGIN')
        check_db(db, time.monotonic() + 120)
        for table in sorted(TABLES):
            # Migration-defined, fixed table names and PKs; no user SQL identifiers.
            keys = sorted((r[5], r[1]) for r in db.execute(f'PRAGMA table_info({table})') if r[5])
            if not keys:
                raise ValueError(f'No primary key for {table}')
            order = ','.join('"' + key.replace('"', '""') + '"' for _, key in keys)
            h = hashlib.sha256()
            count = 0
            for row in db.execute(f'SELECT * FROM {table} ORDER BY {order}'):
                encoded = json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8')
                h.update(len(encoded).to_bytes(8, 'big'))
                h.update(encoded)
                count += 1
            result[table] = {'count': count, 'sha256': h.hexdigest()}
        studies = [r[0] for r in db.execute('SELECT id FROM studies ORDER BY id')]
    return {'tables': result, 'studies': studies}


def verify_api(expected):
    with urllib.request.urlopen('http://127.0.0.1:8080/api/v1/studies', timeout=5) as response:
        if sorted(s['id'] for s in json.load(response)) != expected['studies']:
            raise ValueError('API study visibility differs from pre-recovery evidence')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('capture', 'verify'))
    parser.add_argument('database', type=Path)
    parser.add_argument('evidence', type=Path)
    args = parser.parse_args()
    actual = snapshot(args.database)
    if args.mode == 'capture':
        if not all(table['count'] > 0 for table in actual['tables'].values()):
            raise ValueError('Incomplete real E2E dataset')
        with args.evidence.open('x', encoding='utf-8') as out:
            json.dump(actual, out, sort_keys=True)
    else:
        expected = json.loads(args.evidence.read_text(encoding='utf-8'))
        if actual != expected:
            raise ValueError('Restored database content differs from original evidence')
        verify_api(expected)


if __name__ == '__main__':
    main()
