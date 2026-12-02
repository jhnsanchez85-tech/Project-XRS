"""Pack only manifest-verified originals for a PRIVATE Render secret file."""
import base64
import hashlib
import io
import json
import sys
import tarfile
from pathlib import Path


def package(root, pin, destination):
    root, destination = Path(root).resolve(), Path(destination)
    raw = (root / 'manifest.json').read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError('Trusted manifest pin mismatch')
    manifest = json.loads(raw)
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w:xz', preset=9) as archive:
        for name, sha in {**manifest['files'], 'manifest.json': pin}.items():
            path = (root / name).resolve()
            if not path.is_relative_to(root) or hashlib.sha256(path.read_bytes()).hexdigest() != sha:
                raise ValueError('Scientific file integrity failure')
            archive.add(path, arcname=name, recursive=False)
    encoded = base64.b64encode(buffer.getvalue())
    if len(encoded) > 1_000_000:
        raise ValueError('Package exceeds Render secret-file limit')
    if destination.exists():
        raise ValueError('Refusing to overwrite an existing private package')
    destination.write_bytes(encoded)
    return {'encoded_bytes': len(encoded), 'manifest_sha256': pin}


if __name__ == '__main__':
    print(json.dumps(package(sys.argv[1], sys.argv[2], sys.argv[3])))
