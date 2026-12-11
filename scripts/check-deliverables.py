"""Read-only deliverable layout/link checks; optionally verify the migration hashes."""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'deliverables'
CATEGORIES = {'01_成果摘要', '02_簡報與交接', '03_實驗資料', '04_程式與部署', '05_組員資料'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--verify-migration', action='store_true')
    args = parser.parse_args()
    migration = json.loads((D/'搬移對照_20261210.json').read_text(encoding='utf-8'))
    pending = migration.get('pending_in_use', [])
    allowed = CATEGORIES | {'README.md', '檔案清單_20261210.csv', '搬移對照_20261210.json',
                            'BLE移動盤點與定位_系統架構與公式說明.pptx',
                            '~$BLE移動盤點與定位_系統架構與公式說明.pptx'}
    allowed.update(Path(p['old']).name for p in pending)
    errors = [f'Unclassified root entry: {p.name}' for p in D.iterdir() if p.name not in allowed]
    for cat in CATEGORIES:
        if not (D/cat).is_dir(): errors.append(f'Missing category: {cat}')
    for target in re.findall(r'\]\(([^)]+)\)', (D/'README.md').read_text(encoding='utf-8')):
        if '://' not in target and not (D/target).exists(): errors.append(f'Broken index link: {target}')
    verified = 0
    if args.verify_migration:
        with (D/'檔案清單_20261210.csv').open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                p = (ROOT/row['new']).resolve()
                if not p.is_relative_to(D.resolve()):
                    errors.append(f'Unsafe catalog path: {row["new"]}'); continue
                if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != row['sha256']:
                    errors.append(f'Missing or changed migration payload: {row["new"]}')
                else: verified += 1
    print(json.dumps({'layout_and_links_passed': not errors, 'migration_files_verified': verified,
                      'pending_in_use': pending, 'errors': errors}, ensure_ascii=False, indent=2))
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
