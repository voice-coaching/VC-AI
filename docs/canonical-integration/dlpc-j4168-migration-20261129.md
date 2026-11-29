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
| AWS loopback | 관리 41822 / 분석 41880 / TTS 41883 |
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
러너도 같은 조건을 적용한다. 재생성 시 등록 credential은 AWS의 별도
`runner-j4168` 역할에서 받고 root 런타임에만 설치한다. 일반 묶음·공유
홈에는 credential을 저장하지 않는다. 현재 컨테이너의 기존 등록은 재사용하며
GitHub에 중복 등록하지 않는다.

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

준비 중이다. 실제 전환 결과·관측 시각·남은 작업은 완료 시 이 절에 기록한다.
원본 설치와 AWS 이전 설정은 운영 전환 확인 전까지 롤백용으로 유지한다.
