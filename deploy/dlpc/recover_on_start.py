"""Persistent-home entry point: AWS private settings + pinned B2 assets.

Invoked in the background by Jupyter's Python configuration. Restore pinned
assets and role settings, then resume production after Backend/readiness gates.
"""
import argparse
import fcntl
import json
import os
import re
from pathlib import Path
import socket
import subprocess
import sys
import time
import host_identity

TOOLS = Path(__file__).resolve().parent
STATE = Path('/run/intelligentai-recovery-state.json')
STEP = 'checking'


def record(status, **fields):
    global STEP
    STEP = status
    tmp = STATE.with_suffix('.tmp')
    admission = True if status == 'production_services_ready' else None
    tmp.write_text(json.dumps(dict(status=status, at=time.time(),
        productionAdmission=admission, **fields)))
    tmp.replace(STATE)


def export(operation):
    identity = host_identity.current()
    argv = (['/usr/sbin/runuser', '-u', identity.operator, '--'] + identity.ssh_base()
            + ['ec2-user@' + identity.aws()['host'], 'dlpc-recovery'])
    result = subprocess.run(argv, input=json.dumps({'operation': operation}).encode(),
                            capture_output=True, timeout=60)
    if result.returncode or not 1 <= len(result.stdout) <= 131072:
        raise ValueError('AWS_EXPORT_UNAVAILABLE')
    json.loads(result.stdout)
    return result.stdout


def released(metadata):
    # Pinned baseline or the Actions-deployed release with its root-only receipt.
    import deployed_release
    try:
        deployed_release.accepted(metadata)
        return True
    except ValueError:
        return False


def run(name, data=None, timeout=180):
    # Root-only diagnostics retain the failing phase without logging stdin.
    with open('/run/intelligentai-recovery.log', 'ab') as log:
        log.write(('\nSTEP ' + name + '\n').encode())
        log.flush()
        result = subprocess.run([host_identity.current().tools_python, str(TOOLS / name)], input=data,
                                stdout=log, stderr=log, timeout=timeout)
    if result.returncode:
        raise ValueError('RECOVERY_STEP_FAILED_' + name.removesuffix('.py').upper())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--restore-only', action='store_true',
                        help='Restore and verify assets/settings without starting services')
    args = parser.parse_args()
    identity = host_identity.require_root()
    os.umask(0o077)
    with open('/run/intelligentai-recovery.lock', 'a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        record('checking')
        assets = [Path(p).exists() for p in ('/opt/intelligentai/app',
                  '/workspace/intelligentai', '/workspace/voice-coaching-tts')]
        if any(assets) and not all(assets):
            raise ValueError('PARTIAL_ASSETS_REQUIRE_OPERATOR')
        restore_state = Path('/opt/intelligentai-b2-restore-20261006/restore-state.json')
        if all(assets) and restore_state.exists():
            if json.loads(restore_state.read_bytes()).get('status') != 'assets_restored_not_started':
                raise ValueError('INCOMPLETE_RESTORE_REQUIRES_OPERATOR')
        from restore_runtime_overlay import SHA256
        if identity.recovery == 'dlpc-j4168-20261129':
            if not any(assets):
                record('restoring_j4168_runtime_snapshot')
                run('restore_assets_j4168.py', timeout=10800)
            record('checking_cuda_libraries')
            from restore_cuda_libraries import verify
            verify()
        elif identity.recovery == 'dlpc-j406-20261016':
            # One verified J406 archive holds the trees, current overlay and cuDNN.
            from restore_assets_j406 import BUNDLE_SHA256, STAGE
            if BUNDLE_SHA256 != SHA256:
                raise ValueError('J406_RECOVERY_BUNDLE_PIN_MISMATCH')
            j406_state = STAGE / 'state.json'
            if all(assets) and j406_state.exists():
                if json.loads(j406_state.read_bytes()).get('status') != 'assets_restored_not_started':
                    raise ValueError('INCOMPLETE_RESTORE_REQUIRES_OPERATOR')
            if not any(assets):
                record('restoring_assets')
                run('restore_assets_j406.py', export('b2-j406'), timeout=10800)
            record('checking_cuda_libraries')
            from restore_cuda_libraries import verify
            verify()
        else:
            if not any(assets):
                record('restoring_assets')
                run('restore_assets.py', export('b2'), timeout=10800)
            metadata = json.loads(Path('/opt/intelligentai/deployment.json').read_bytes())
            if not released(metadata):
                if (not restore_state.exists() or
                        Path('/run/intelligentai/dlpc-supervisor.sock').exists()):
                    raise ValueError('LIVE_OVERLAY_RECONCILIATION_REQUIRED')
                record('restoring_gop_overlay')
                run('restore_runtime_overlay.py', export('b2'), timeout=180)
            record('checking_cuda_libraries')
            run('restore_cuda_libraries.py', export('b2'), timeout=900)
        metadata = json.loads(Path('/opt/intelligentai/deployment.json').read_bytes())
        if not released(metadata):
            raise ValueError('GOP_OVERLAY_RECONCILIATION_REQUIRED')
        files = [Path('/etc/intelligentai') / n for n in ('analysis.env', 'tts-token')]
        if any(p.exists() for p in files) and not all(p.exists() for p in files):
            raise ValueError('PARTIAL_SETTINGS_REQUIRE_OPERATOR')
        if not any(p.exists() for p in files):
            record('receiving_settings')
            operation = 'settings-j4168' if identity.recovery == 'dlpc-j4168-20261129' else 'settings'
            run('receive_settings.py', export(operation))
        coordinated = TOOLS / 'coordinated-source/selected.json'
        if identity.recovery == 'dlpc-j4168-20261129':
            # The current snapshot already includes its CORE/H5 and deployment
            # receipt. Replaying the old host's selector would downgrade later
            # Actions deployments and reconstruct obsolete model selections.
            record('installing_j4168_operations')
            run('install_j4168_operations.py')
        elif coordinated.exists() or coordinated.is_symlink():
            record('restoring_coordinated_main_source')
            run('coordinated_release.py', timeout=300)
        else:
            record('checking_direct_resident_recovery')
            run('restore_direct_resident.py')
            record('checking_resident_process_health')
            run('restore_resident_health.py')
            if identity.recovery == 'dlpc-j406-20261016':
                # The B2 archive predates this patch; reapply it on every recovery.
                record('checking_host_compat')
                run('restore_host_compat.py')
            # A disabled selector permits the previous Luna recovery after explicit rollback.
            selector = TOOLS / 'gpt-latency-20261024/selected'
            selected = selector.read_text() if selector.is_file() and not selector.is_symlink() else None
            if (selector.exists() or selector.is_symlink()) and selected not in {'none\n', 'disabled\n'}:
                raise ValueError('GPT_LATENCY_RECOVERY_SELECTION_INVALID')
            mfa_selector = TOOLS / 'mfa-trace-20261025/selected'
            mfa_selected = mfa_selector.read_text() if mfa_selector.is_file() and not mfa_selector.is_symlink() else None
            if (mfa_selector.exists() or mfa_selector.is_symlink()) and mfa_selected not in {'trace\n', 'disabled\n'}:
                raise ValueError('MFA_TRACE_RECOVERY_SELECTION_INVALID')
            prepared_selector = TOOLS / 'mfa-prepared-20261025-v2/selected'
            prepared_selected = prepared_selector.read_text() if prepared_selector.is_file() and not prepared_selector.is_symlink() else None
            if (prepared_selector.exists() or prepared_selector.is_symlink()) and prepared_selected not in {'prepared\n','disabled\n'}:
                raise ValueError('MFA_PREPARED_RECOVERY_SELECTION_INVALID')
            disambiguation_selector = TOOLS / 'mfa-disambiguation-20261025/selected'
            disambiguation_selected = disambiguation_selector.read_text() if disambiguation_selector.is_file() and not disambiguation_selector.is_symlink() else None
            if (disambiguation_selector.exists() or disambiguation_selector.is_symlink()) and disambiguation_selected not in {'optimized\n','disabled\n'}:
                raise ValueError('MFA_DISAMBIGUATION_RECOVERY_SELECTION_INVALID')
            server_selector = TOOLS / 'seungun-server-20261025/selected'
            server_selected = server_selector.read_text() if server_selector.is_file() and not server_selector.is_symlink() else None
            if (server_selector.exists() or server_selector.is_symlink()) and server_selected not in {'optimized\n','disabled\n'}:
                raise ValueError('SEUNGUN_SERVER_RECOVERY_SELECTION_INVALID')
            pipeline_selector = TOOLS / 'pipeline-latency-20261025/selected'
            pipeline_selected = pipeline_selector.read_text() if pipeline_selector.is_file() and not pipeline_selector.is_symlink() else None
            if (pipeline_selector.exists() or pipeline_selector.is_symlink()) and pipeline_selected not in {'optimized\n','disabled\n'}:
                raise ValueError('PIPELINE_RECOVERY_SELECTION_INVALID')
            sol61_selector = TOOLS / 'sol61-light-20261026/selected'
            sol61_selected = sol61_selector.read_text() if sol61_selector.is_file() and not sol61_selector.is_symlink() else None
            if (sol61_selector.exists() or sol61_selector.is_symlink()) and sol61_selected not in {'light\n','disabled\n'}:
                raise ValueError('SOL61_RECOVERY_SELECTION_INVALID')
            if sol61_selected == 'light\n':
                record('checking_direct_sol61_light')
                run('restore_sol61_model.py')
            elif pipeline_selected == 'optimized\n':
                record('checking_prepared_pipeline')
                run('restore_pipeline_latency.py')
            elif server_selected == 'optimized\n':
                record('checking_direct_seungun_server')
                run('restore_seungun_server.py')
            elif disambiguation_selected == 'optimized\n':
                record('checking_direct_mfa_disambiguation')
                run('restore_mfa_disambiguation.py')
            elif prepared_selected == 'prepared\n':
                record('checking_direct_mfa_prepared')
                run('restore_mfa_prepared.py')
            elif mfa_selected == 'trace\n':
                record('checking_direct_mfa_trace')
                run('restore_mfa_trace.py')
            elif selected == 'none\n':
                record('checking_direct_gpt_latency')
                run('restore_gpt_latency.py')
            elif (TOOLS / 'luna-runtime-20261024').exists():
                record('checking_direct_luna_model')
                run('restore_luna_model.py')
        record('restoring_tts_runtime')
        run('restore_tts_runtime.py')
        if args.restore_only:
            record('production_assets_restored_not_started')
            return
        # Production ownership is explicit per host. Until the cutover writes this
        # host's name here, recovery only starts closed diagnostic services, so a
        # restart cannot admit in parallel with the server that owns the public route.
        owner = identity.home / '.local/share/intelligentai/recovery/production-owner'
        if identity.recovery in {'dlpc-j406-20261016', 'dlpc-j4168-20261129'} and (
                owner.is_symlink() or not owner.is_file() or owner.read_text() != identity.hostname + '\n'):
            record('starting_diagnostic_services_not_production_owner')
            run('bootstrap.py')
            record('diagnostic_services_started_not_production_owner')
            return
        record('starting_production_services')
        run('start_production.py', timeout=3600)
        record('production_services_ready')
        if identity.recovery == 'dlpc-j4168-20261129':
            record('restoring_j4168_deployment_runner')
            run('restore_runner_j4168.py', timeout=900)
            record('production_and_deployment_ready')


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        code = str(error) if isinstance(error, ValueError) and re.fullmatch('[A-Z_]+', str(error)) else type(error).__name__
        record('failed_operator_reconciliation_required', failedStep=STEP, errorCode=code)
        sys.stderr.write('DLPC_RECOVERY_FAILED; inspect private state and prerequisite files\n')
        sys.exit(1)
