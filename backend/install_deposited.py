"""Build-only installation from a private Render secret; never fetch or execute code.

Scientific originals may enter the private image, never Git or a public file route.
The independently configured manifest pin covers every original byte.
"""
import base64
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile


def install(source, destination, pin, second=None):
    source, destination = Path(source), Path(destination).resolve()
    sources = [source] + ([Path(second)] if second else [])
    if not any(path.exists() for path in sources):
        return {'installed': False, 'reason': 'Scientific secret not supplied; recommendations stay unavailable.'}
    if not all(path.exists() for path in sources):
        raise ValueError('Incomplete scientific secret parts')
    if not pin or len(pin) != 64:
        raise ValueError('Scientific manifest trust pin required')
    if destination.exists():
        raise ValueError('Refusing to overwrite scientific files')
    if sum(path.stat().st_size for path in sources) > 1_000_000:
        raise ValueError('Scientific secret exceeds upload limit')
    compressed = base64.b64decode(b''.join(path.read_bytes() for path in sources), validate=True)
    with tarfile.open(fileobj=io.BytesIO(compressed), mode='r:xz') as archive:
        members = archive.getmembers()
        if len(members) > 70 or sum(m.size for m in members) > 100_000_000:
            raise ValueError('Scientific archive exceeds bounds')
        if any(not m.isfile() or not (destination / m.name).resolve().is_relative_to(destination) for m in members):
            raise ValueError('Unsafe scientific archive member')
        if len({m.name for m in members}) != len(members):
            raise ValueError('Duplicate scientific archive member')
        raw = archive.extractfile('manifest.json').read()
        if hashlib.sha256(raw).hexdigest() != pin:
            raise ValueError('Scientific manifest trust pin mismatch')
        manifest = json.loads(raw)
        if manifest.get('format') != 'projectxrs-mendeley-v2.1' or manifest.get('version') != '2.1':
            raise ValueError('Wrong scientific package')
        expected = manifest['files']
        if {m.name for m in members} != set(expected) | {'manifest.json'}:
            raise ValueError('Unmanifested scientific material')
        content = {}
        for name, sha in expected.items():
            data = archive.extractfile(name).read()
            if hashlib.sha256(data).hexdigest() != sha:
                raise ValueError('Scientific file integrity mismatch')
            content[name] = data
        content['manifest.json'] = raw
    for name, data in content.items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(0o444)
    for path in sorted(destination.rglob('*'), reverse=True):
        if path.is_dir():
            path.chmod(0o555)
    destination.chmod(0o555)
    return {'installed': True, 'original_files': len(expected), 'manifest_sha256': pin}


if __name__ == '__main__':
    print(json.dumps(install(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None)))
