"""Verify release-candidate bytes without importing or running GeoSig."""
from pathlib import Path
import hashlib
import json
import sys

root = Path(__file__).resolve().parents[1]
manifest = json.loads((root / 'SHA256SUMS.json').read_text(encoding='utf-8'))
failures = []
for name, expected in manifest.items():
    path = root / name
    if not path.is_file():
        failures.append(name + ': missing')
    elif hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        failures.append(name + ': changed')
for failure in failures:
    print(failure)
print(f'Checked {len(manifest)} files; {len(failures)} failures. No matcher executed.')
sys.exit(bool(failures))
