"""Install J4168's reviewed operational overlay, preserving analysis and models."""
import hashlib
import json
import os
from pathlib import Path

import host_identity

FILES = ('host_identity.py', 'recover_on_start.py', 'restore_assets_j4168.py', 'restore_runner_j4168.py',
         'install_j4168_operations.py', 'restore_tts_runtime.py',
         'receive_settings.py', 'install_actions_runner.py', 'deploy_source.py',
         'github_deploy.py', 'coordinated_release.py', 'install_startup_hook.py',
         'jupyter_server_config.py', 'start_aws_tunnel.py', 'prepare_restored_runtime.py')


def atomic(path, raw, mode=0o640, gid=10001):
    if path.is_symlink() or path.parent.resolve() != path.parent:
        raise ValueError('J4168_OPERATION_PATH_REJECTED')
    pending = path.with_name(path.name + '.j4168-pending')
    with pending.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    os.chown(pending, 0, gid)
    pending.chmod(mode)
    pending.replace(path)


def main():
    identity = host_identity.require_root()
    if identity.recovery != 'dlpc-j4168-20261129':
        raise ValueError('J4168_OPERATIONS_HOST_REQUIRED')
    os.umask(0o077)
    source = Path(__file__).resolve().parent
    app = Path('/opt/intelligentai/app/deploy/dlpc')
    contents = {}
    for name in FILES:
        path = source / name
        info = path.lstat()
        if (path.is_symlink() or not path.is_file() or info.st_mode & 0o022
                or info.st_uid not in (0, identity.uid)):
            raise ValueError('J4168_OPERATION_SOURCE_REJECTED')
        raw = path.read_bytes()
        compile(raw, name, 'exec')
        contents[name] = raw
    for name, raw in contents.items():
        target = app / name
        if not target.exists() or target.read_bytes() != raw:
            atomic(target, raw)
    ops = Path('/opt/intelligentai/cicd')
    ops.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name in ('host_identity.py', 'deploy_source.py'):
        atomic(ops / name, contents[name], 0o600, 0)
    # The snapshot's runner hook belongs to J406. Only an enrolled J4168 runner
    # receives its own start hook; fresh enrollment installs the remaining files.
    if Path('/var/lib/intelligentai-actions').exists():
        import install_actions_runner
        atomic(ops / 'start_runner.py', install_actions_runner.startup(identity).encode(), 0o600, 0)
    tunnel = identity.home / '.local/share/intelligentai/aws-tunnel'
    tunnel.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chown(tunnel, identity.uid, identity.gid)
    for name in ('host_identity.py', 'start_aws_tunnel.py'):
        atomic(tunnel / name, contents[name], 0o600, identity.gid)
        os.chown(tunnel / name, identity.uid, identity.gid)
    record = dict(hostname=identity.hostname,
                  files={name: hashlib.sha256(raw).hexdigest() for name, raw in contents.items()})
    atomic(ops / 'j4168-operations.json', (json.dumps(record, sort_keys=True) + '\n').encode(), 0o600, 0)
    print('J4168 operational overlay installed; analysis source and model selections preserved')


if __name__ == '__main__':
    main()
