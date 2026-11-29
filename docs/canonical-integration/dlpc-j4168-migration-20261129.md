# DLPC J4168 운영 이전

## 범위와 기준

2026-11-29 J406의 현재 운영 설치를 J4168로 이전한다. 원본 분석 코드의
기준은 `247a58970ee796256be3de6092460e17377ce76a`다. 내부 음성·영상,
익명 문장 연습, 독립 영상·입술 분석, MFA/Native/GOP, GPT 코칭, 독립 TTS,
AWS 진입점, 시작 복구와 GitHub 배포를 포함한다. 연구 데이터 재수집과
기존 모델·점수·threshold 변경은 범위에 포함하지 않는다.

사용자 지시에 따라 테스트·화면 확인·실제 녹음 분석·GPT/TTS 생성은 하지
않는다. 구문·정적 확인, 설치 파일 digest, 자원 및 운영 health를 확인한다.

## 대상과 전송

| 항목 | J4168 관측 |
|---|---|
| 호스트 | `J4168.2020067.notebook.dlpc` |
| 사용자 | `2020067`, UID 120067 / GID 1000 |
| OS / 커널 | Ubuntu 22.04.5 / 5.14.0-687.56.1.el9_8 |
| 자원 | CPU 4개, RAM 16 GiB, RTX A5000 24 GiB 1개 |
| GPU driver | 615.71.09 |
| 루트 디스크 | 50 GiB, 준비 전 여유 52,695,740,416 bytes |
| 자원 프로필 | 원본과 동일한 `dlpc-4cpu` |
| AWS loopback | 관리 41822 / 분석 41880 / TTS 41883, 하나의 자동 복구 터널 |
| 배포 러너 | `intelligentai-dlpc-j4168` 전용 라벨 |

런타임 원본은 `/opt/intelligentai`, `/workspace/intelligentai`,
`/workspace/voice-coaching-tts`다. tools Python 3.12와 영상 분석 venv도
대상 홈으로 복사한다. ffmpeg·ffprobe 바이너리 SHA-256은 원본과 같다.
모델 선택은 현재 CORE/H5를 보존하며 GPT 코칭은 Luna를 유지한다.

비밀 설정·진행 작업 스풀·저장소 테스트 경로를 제외한 런타임 묶음은
18,734,115,408 bytes이며 SHA-256은
`17595ff29b61747bce125d2f13445894344a164b1ba23623a4021ccc4b5f23d8`이다.
4168의 `.local/share/intelligentai/recovery/j4168-runtime/runtime.tar.gz`에
NAS 하드링크로 보관하므로 원본 준비 묶음과 저장 공간을 중복 사용하지 않는다.
NAS의 물리 여유 공간을 사용자 quota로 해석하지 않는다.

## 기동과 배포

`host_identity.py`가 대상의 UID/GID·도구·SSH 키·포트를 명시적으로 확인한다.
Jupyter hook은 대상의 복구 helper를 호출한다. 루트 런타임이 없으면 위
묶음의 digest·경로·용량을 확인하고 설치한다. 기존의 부분 설치는 덮어쓰지
않고 운영자 조정을 요구한다. 비밀 설정은 AWS의 `settings-j4168` 역할에서
받아 root 0600 파일로만 저장한다.

4168은 완성된 현재 런타임과 설치 receipt를 복구한다. J406의 과거 selector를
재실행해 이후 배포를 되돌리지 않는다. `install_j4168_operations.py`는 명시된
배포 helper만 적용하고 분석 구현·CORE/H5는 보존한다. source revision과
운영 helper digest는 별도로 추적한다.

`production-owner`의 값이 실제 호스트와 일치해야 운영을 시작한다. 배포
러너도 같은 조건을 적용한다. 현재 컨테이너의 기존 등록은 재사용하며
GitHub에 중복 등록하지 않는다. 컨테이너 재생성용 `runner-j4168` 역할에는
사용자 승인에 따라 `.runner`, `.credentials`, `.credentials_rsaparams`를
AWS의 `/root/.config/intelligentai/dlpc-recovery-20261006/runner-j4168.json`에
보관했다. 이 설정은 root 소유·0600이며, 암호화된 SSH의 stdin으로만
전달했다. 고정 복구 경로에서 다시 읽어 원본 3개와 바이트 일치를 확인했다.
일반 묶음·공유 홈·Git에는 credential을 저장하지 않는다.

인증된 GitHub API가 반환한 실제 저장소는 `voice-coaching/VC-AI`다.
workflow·배포 controller·등록 URL을 이 값으로 정합화한다. 배포 workflow는
일반 배포 라벨과 `intelligentai-dlpc-j4168` 라벨을 모두 요구한다.

## 전환 순서와 상태

1. 대상 런타임·비밀 설정·복구 helper·러너 패키지를 준비한다.
2. 대상 공개 접수는 닫고 분석/TTS를 기동하여 실행 identity와 health를 확인한다.
3. 원본 러너의 진행 작업과 분석 작업을 확인하고 접수를 닫아 drain한 뒤 중지한다.
4. work/journal·direct/영상 스풀을 최종 동기화하고 파일 digest를 대조한다.
5. 대상 운영 소유권을 설정하고 AWS upstream을 41880/41883으로 전환한다.
6. 공개·인증·Backend/TTS 상태를 확인하고 4168 배포 러너를 등록한다.
7. 원본 자동 시작을 차단하고 일시 연결·이전용 credential을 정리한다.

2026-11-29 **07:19:59 UTC** 공개 진입점 전환을 확인했다.

| 확인 항목 | 실제 결과 |
|---|---|
| 전송 상태 파일 | 4,468개, 318,121,894 bytes, digest 불일치 0 |
| 원본 진행 작업 | 음성/direct/영상 모두 0 확인 후 정상 종료 |
| 공개 `/readyz`, `/direct/readyz` | 200, ready |
| 인증 `/health/services`, `/health/deployment` | 200, 원본과 동일한 코드·CORE/H5 |
| 독립 영상·브라우저 영상 | 200, executorConfigured/admissionEnabled true |
| Backend handoff | 200, supported/admissionEnabled true |
| 독립 TTS | 200, `melo-ko-practice-dlpc-r1` |
| 공개 worker | `b4db9fef-d6b2-4fd1-9e40-2f2e17f5123f`, J4168과 일치 |
| GPT 모델 | `gpt-6-luna`, 기존 H5 유지 |
| TTS fingerprint | `e9080fe0f1736d30116355ff88c5259a02b32a3e37953072adba0e75b34b8003` |
| 설치 후 루트 여유 | 20,201,967,616 bytes, 대용량 접수의 14 GiB 기준 이상 |
| GPU 여유 / RAM available | 18,899 MiB / 10,832,876 KiB |
| 자원 계획 | 동시 compute 1, request 4; 4 CPU·단일 GPU에 자동 제한 |
| 배포 러너 | GitHub ID 24, 전용 라벨 포함 online/idle |
| 원본 러너 | ID 23 offline, 원본 분석·TTS·러너 STOPPED |
| 현재 설치의 실제 시작 절차 | `production_and_deployment_ready` 완료 |

nginx reload 직후 첫 공개 조회가 502였으며, reload가 반영된 뒤 새 연결에서
위 상태를 확인했다. 새 분석 주소는 41880, TTS는 41883이다. nginx 설정
SHA-256은 `561ece007b306c3f0c85824e9d70498d59081cdc553660bb3292bad366593adf`다.
이전 설정과 전환 기록은 AWS root 전용
`/root/.config/intelligentai/migration-j4168-20261129/`에 보존한다.

처음 기동 시 독립 영상 스풀의 상위 디렉터리에 서비스 계정 쓰기 권한이
없었다. `prepare_restored_runtime.py`에 알려진 독립 영상 spool/work 두 경로만
추가하여 해결했다. 모델·분석 수식·점수 threshold는 바꾸지 않았다.

Python 구문, Git diff, 프로젝트 제약, Markdown 링크, 저장소 source pin
정적 검사를 통과했다. GitHub 기본 의존성 설치·worker 이미지 빌드도
통과했다. 실제 분석·합성·화면·단위/회귀 테스트는 만들거나 실행하지 않았다.
컨테이너를 지우고 다시 만드는 검증도 하지 않았다.

## 러너 복구 설정 완료

2026-11-29 **07:52:14 UTC** 사용자 승인을 받은 credential 보관을 완료했고,
**07:53:14 UTC** 4168의 운영용 고정 SSH 경로로 읽어 원본과 일치를 확인했다.

| 확인 항목 | 실제 결과 |
|---|---|
| AWS 보관 파일 | root 소유, 0600 |
| 복구 credential | 3개 중 3개 일치 |
| 원본 등록 | ID 24, `intelligentai-dlpc-j4168`, 변경 없음 |
| GitHub 러너 상태 | 4168 online/idle, J406 offline |
| 공개 음성·영상·브라우저 영상·TTS | 모두 200 |
| Backend handoff | 200, supported/admissionEnabled true |
| 공개 worker | `b4db9fef-d6b2-4fd1-9e40-2f2e17f5123f`, 변경 없음 |
| GPT 모델 | `gpt-6-luna`, 변경 없음 |

AWS의 root 전용 `migration-j4168-20261129/runner-backup.json`과 4168의
`/opt/intelligentai/ops/migration-j4168-20261129/summary.json`에 비밀값 없는
설정·확인 결과를 기록했다. 후자의 `runnerCredentialAwsBackup`은 `READY`다.
서비스 재시작·컨테이너 재생성·테스트·실제 분석 또는 합성 요청은 하지 않았다.

이번 이전에 남은 설정은 없다. 컨테이너 재생성 후 전체 복구 동작은 실행하지
않았으며, 현재 등록과 운영 상태 및 credential 복구 경로의 일치까지 확인했다.
J406의 기존 설치·결과는 아래 연결 해제 후 오프라인 자료로 보존한다.

## J406 운영 연결 완전 해제

2026-11-29 **08:30:33 UTC**, 사용자의 완전 연결 해제 요청에 따라 J406의
운영 연결과 자동 재연결 경로를 폐기했다. J406의 기존 터널은 이전 중
롤백을 위해 남아 있었으나 현재는 종료했다.

| 확인 항목 | 실제 결과 |
|---|---|
| J406 → 운영 AWS의 established 연결 | 0 |
| J406 분석/TTS 리스너 8080/8083 | 없음 |
| J406 서비스 계정 프로세스 | 0 |
| 전용 supervisor | 분석/TTS·러너·AWS 터널 감시기 3개 종료, 자동 시작·재시작 비활성 |
| Jupyter 자동 시작 | 프로젝트 hook 2개 비활성, 저장소 템플릿에서도 J406 제외 |
| 호스트 정책 | `retired=True`, AWS transport 없음, root/operator 기동 거부 |
| 설치된 호스트 정책 | 활성 설치·controller·복구·터널 경로 4개 모두 새 코드와 일치 |
| AWS의 J406 전용 SSH 권한 | 키 4종, 인증 항목 6개 철회 |
| AWS 구 전달 포트 | 28022/28080/28083 리스너·허용 제거 |
| J406 임시 관리 리스너 | 22133 종료, systemd unit inactive/masked |
| J406 복구 export | `b2-j406` 제공 종료, 기존 B2 자료는 보존 |
| GitHub 등록 | J406 ID 23 제거, 4168 ID 24 online/idle 유지 |
| 4168 연결 | 41822/41880/41883 유지, 공개 worker 일치 |
| 운영 상태 | 공개 음성·영상·TTS·Backend handoff 모두 200 |
| 개인 PC 관리 접속 | 기존 공개키와 정상 SSH 포트 22 보존 |

기존 인증 자료를 파괴하지 않고 실행 경로에서 분리했다. 서비스·러너·백업의
활성 인증 파일 7개는 각 설정 위치의 root 전용 `retired-j406/`로 이동했다.
J406 전용 SSH 키 5쌍은 `.ssh/retired-intelligentai-j406/`로 이동했다.
비활성 디렉터리는 root 소유·0700, 파일은 root 소유·0600이며 값을 출력하거나
일반 묶음·Git에 넣지 않았다. 개인 SSH 키는 유지했다. 4168과 공유하는 API
자격증명을 전역 폐기하여 새 운영에 영향을 주는 방식은 사용하지 않았다.

AWS의 관리 unit·설정도 삭제 대신 root 전용 비활성 위치로 이동하고 마스크했다.
권한 철회 작업을 마치기 위한 임시 SSH 세션은 마지막 확인 후 종료했다.
설정과 확인 근거는 AWS의
`/root/.config/intelligentai/decommission-j406-20261129/`와 J406의
`/opt/intelligentai/ops/decommission-j406-20261129/`에 비밀값 없이 기록했다.

모델·기존 분석 결과·사용자 계정의 다른 프로젝트를 삭제하지 않았다.
J406을 다시 운영에 쓰려면 호스트 정책과 서버 권한을 명시적으로 변경하고
러너를 재등록해야 한다. 단순 재부팅이나 Jupyter 시작으로 재연결되지 않는다.
테스트·실제 분석·합성·화면 검증은 생성하거나 실행하지 않았다.

연결 해제 변경의 CI에서 worker 이미지가 코드 복사 전 Ubuntu 패키지 인덱스
다운로드에 실패했다. 재시도와 HTTPS 전환 후에도 기본 archive/security 서버의
연결 거부·시간 초과가 반복됐고 NVIDIA의 HTTPS 저장소는 응답했다.
Ubuntu의 Azure 미러에서는 noble·noble-security의 공개 InRelease가 모두
200으로 응답했다. worker Dockerfile은
`https://azure.archive.ubuntu.com/ubuntu`를 사용하고, 인덱스 오류 시 설치를
계속하지 않도록 `apt-get update --error-on=any`를 적용했다. 이 미러의
archive/security 사용은 [Microsoft의 Ubuntu 이미지 절차](https://github.com/MicrosoftDocs/azure-compute-docs/blob/main/articles/virtual-machines/linux/create-upload-ubuntu.md)에도 명시돼 있다.
Ubuntu archive keyring·서명/TLS 검증, 패키지 목록·기본 이미지 digest와
4168 실행 중인 환경은 변경하지 않았다.
