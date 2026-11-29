"""Restore J4168's pinned runtime snapshot from its own persistent home.

The snapshot contains code, environments and models, never role credentials.
Hash it before extraction. Existing or partial installations need an operator;
this helper never overwrites them or starts a service.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tarfile

import host_identity

ARCHIVE_SHA256 = '17595ff29b61747bce125d2f13445894344a164b1ba23623a4021ccc4b5f23d8'
RAW_BYTES = 32 * 1024**3
TREES = ('opt/intelligentai', 'workspace/intelligentai', 'workspace/voice-coaching-tts')


def main():
    identity = host_identity.require_root()
    if identity.recovery != 'dlpc-j4168-20261129' or len(ARCHIVE_SHA256) != 64:
        raise ValueError('J4168_SNAPSHOT_PIN_REQUIRED')
    archive = identity.home / '.local/share/intelligentai/recovery/j4168-runtime/runtime.tar.gz'
    if archive.is_symlink() or not archive.is_file():
        raise ValueError('J4168_SNAPSHOT_REQUIRED')
    os.umask(0o077)
    with open('/run/intelligentai-asset-restore.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if any(os.path.lexists('/' + tree) for tree in TREES):
            raise ValueError('EXISTING_INSTALLATION_REQUIRES_RECONCILIATION')
        if shutil.disk_usage('/').free < RAW_BYTES + 14 * 1024**3:
            raise ValueError('J4168_RESTORE_DISK_HEADROOM_REQUIRED')
        digest = hashlib.sha256()
        with archive.open('rb') as stream:
            for block in iter(lambda: stream.read(4 * 1024**2), b''):
                digest.update(block)
        if digest.hexdigest() != ARCHIVE_SHA256:
            raise ValueError('J4168_SNAPSHOT_DIGEST_MISMATCH')
        total = 0
        with tarfile.open(archive, 'r|gz') as stream:
            for member in stream:
                path = PurePosixPath(member.name)
                if (path.is_absolute() or '..' in path.parts
                        or not any(member.name == tree or member.name.startswith(tree + '/')
                                   for tree in TREES)
                        or not (member.isfile() or member.isdir() or member.issym() or member.islnk())):
                    raise ValueError('J4168_SNAPSHOT_MEMBER_REJECTED')
                total += member.size
                if total > RAW_BYTES:
                    raise ValueError('J4168_SNAPSHOT_SIZE_EXCEEDED')
        # Absolute venv symlinks are part of the verified snapshot. GNU tar
        # restores those links without following them when creating files.
        subprocess.run(['/usr/bin/tar', '-C', '/', '--keep-old-files', '--same-owner',
                        '--numeric-owner', '-xzpf', str(archive)], check=True)
        from restore_assets_j406 import service_account
        service_account()
        print(json.dumps(dict(assetsRestored=True, archiveSha256=ARCHIVE_SHA256,
                              privateSettingsRequired=True, servicesStarted=False)))


if __name__ == '__main__':
    main()
