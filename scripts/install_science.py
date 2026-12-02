"""Install the author-provided frozen package locally without publishing its files.

Usage: python scripts/install_science.py ORIGINAL_ZIP NEW_PRIVATE_DIRECTORY
The printed manifest pin is not a credential. Mount the result read-only at runtime.
"""
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZipFile

ARCHIVE_SHA = '18a1be2c5a39fde737d285eb663a81013a7ebbe68d9300a8d447e0f6f8e06013'
PREFIX = 'ProjectXRS_Mendeley_Data_v2_1/'


def install(archive, destination):
    archive, destination = Path(archive), Path(destination).resolve()
    if destination.exists():
        raise ValueError('Choose a new directory; existing scientific files are never overwritten.')
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA:
        raise ValueError('Archive differs from the author-provided verified v2.1 package.')
    with ZipFile(archive) as package:
        files = {}
        for line in package.read(PREFIX + 'CHECKSUMS_SHA256.txt').decode().splitlines():
            sha, name = line.split(None, 1)
            name = name.strip()
            path = (destination / name).resolve()
            if not path.is_relative_to(destination):
                raise ValueError('Unsafe scientific artifact path')
            raw = package.read(PREFIX + name)
            if hashlib.sha256(raw).hexdigest() != sha:
                raise ValueError('Deposited checksum mismatch')
            files[name] = sha
        if len(files) != 59:
            raise ValueError('Incomplete deposited package')
        checksum = package.read(PREFIX + 'CHECKSUMS_SHA256.txt')
        files['CHECKSUMS_SHA256.txt'] = hashlib.sha256(checksum).hexdigest()
        destination.mkdir(parents=True)
        for name in files:
            target = destination / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(package.read(PREFIX + name))
    manifest = {'version': '2.1', 'format': 'projectxrs-mendeley-v2.1',
                'archive_sha256': ARCHIVE_SHA, 'files': files}
    raw = (json.dumps(manifest, sort_keys=True, indent=2) + '\n').encode()
    (destination / 'manifest.json').write_bytes(raw)
    return {'artifact_directory': str(destination), 'artifact_manifest_sha256': hashlib.sha256(raw).hexdigest(),
            'original_files': 60, 'original_files_modified': False}


if __name__ == '__main__':
    print(json.dumps(install(sys.argv[1], sys.argv[2]), indent=2))
