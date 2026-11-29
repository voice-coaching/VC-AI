"""Resume only J4168's enrolled runner after production recovery.

Enrollment credentials are held by the fixed AWS exporter, never the runtime
snapshot or persistent shared home. This does not create another registration.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess

import host_identity
import install_actions_runner as installer

NAMES = {'.runner', '.credentials', '.credentials_rsaparams'}


def main():
    identity = host_identity.require_root()
    if identity.recovery != 'dlpc-j4168-20261129':
        raise ValueError('J4168_RUNNER_HOST_REQUIRED')
    owner = identity.home / '.local/share/intelligentai/recovery/production-owner'
    if owner.is_symlink() or owner.read_text() != identity.hostname + '\n':
        raise ValueError('J4168_RUNNER_PRODUCTION_OWNER_REQUIRED')
    os.umask(0o077)
    home = installer.HOME
    if not (home / '.runner').exists():
        if not home.exists():
            # Enrollment markers in the runtime snapshot describe J406. They
            # cannot stand in for J4168's separately restored runner package.
            for name in ('runner-prepared.json', 'runner-supervisord.conf', 'start_runner.py'):
                path = installer.OPS / name
                if path.is_symlink():
                    raise ValueError('J4168_RUNNER_INSTALL_PATH_REJECTED')
                if path.exists():
                    path.rename(path.with_name(name + '.j406-snapshot'))
        raw = (Path(__file__).resolve().parent / 'deploy_source.py').read_bytes()
        installer.prepare(dict(controllerBase64=base64.b64encode(raw).decode(),
                               controllerSha256=hashlib.sha256(raw).hexdigest()))
        result = subprocess.run(identity.ssh_base() + ['ec2-user@' + identity.aws_host, 'dlpc-recovery'],
                                input=b'{"operation":"runner-j4168"}',
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=45)
        if result.returncode or len(result.stdout) > 131072:
            raise ValueError('J4168_RUNNER_CREDENTIALS_UNAVAILABLE')
        body = json.loads(result.stdout)
        if set(body) != NAMES:
            raise ValueError('J4168_RUNNER_CREDENTIALS_SHAPE')
        files = {name: base64.b64decode(value, validate=True) for name, value in body.items()}
        runner = json.loads(files['.runner'])
        if (runner.get('agentName') != identity.runner_name
                or runner.get('gitHubUrl', '').rstrip('/') != 'https://github.com/voice-coaching/VC-AI'):
            raise ValueError('J4168_RUNNER_REGISTRATION_MISMATCH')
        entry = installer.account()
        for name in sorted(NAMES):
            path = home / name
            with path.open('xb') as stream:
                stream.write(files[name])
                stream.flush()
                os.fsync(stream.fileno())
            path.chmod(0o600)
            os.chown(path, entry.pw_uid, entry.pw_gid)
    runner = json.loads((home / '.runner').read_bytes())
    if runner.get('agentName') != identity.runner_name:
        raise ValueError('J4168_RUNNER_REGISTRATION_MISMATCH')
    subprocess.run(['/usr/bin/python3', '-I', str(installer.OPS / 'start_runner.py')],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=45)
    print('J4168 enrolled deployment runner resumed; credentials not displayed')


if __name__ == '__main__':
    main()
