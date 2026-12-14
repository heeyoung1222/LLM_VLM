"""Hash staged Git file bytes, independent of Windows checkout line endings."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    prefix = subprocess.check_output(['git', 'rev-parse', '--show-prefix'], cwd=root).decode().strip()
    names = subprocess.check_output(
        ['git', 'ls-files', '-z'], cwd=root).decode('utf-8').split('\0')
    result = {
        name: hashlib.sha256(subprocess.check_output(['git', 'show', ':' + prefix + name], cwd=root)).hexdigest()
        for name in sorted(set(names))
        if name and name != 'SOURCE-MANIFEST.json' and (root / name).is_file()
    }
    destination = root / 'SOURCE-MANIFEST.json'
    if args.check:
        previous = json.loads(destination.read_text(encoding='utf-8'))
        if result != previous:
            raise SystemExit('Manifest differs; run python scripts/update_manifest.py')
        print(f'Manifest verified: {len(result)} staged Git files')
    else:
        destination.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n',
                               encoding='utf-8', newline='\n')
        print(f'Manifest updated: {len(result)} files')


if __name__ == '__main__':
    main()
