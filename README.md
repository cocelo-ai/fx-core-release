# F20 RobStride Core 0.2.0-7

Ubuntu 22.04 ARM64 · ROS 2 Humble · ROC-RK3588-RT

| 모드 | 모델과 입력 | 외부 영상 |
|---|---|---|
| FLAT_DRIVE | CoSim과 동일한 평지 MLP, `state [1,65]` → `actions [1,20]` | 사용하지 않음 |
| CUSTOM_DRIVE 1–3 | Flat과 동일한 모델, 입력 순서와 배율 | 사용하지 않음 |
| ROUGH_DRIVE | 0.2.0-4의 Anchor30 학생, `state [1,5186]` → 20축 | 전방·전방 하향 Depth |

모든 모드의 제어 주기는 50 Hz입니다. 보행 위상과 LSTM 상태 입력은 없습니다. 전후·횡속도 상한은 각각 ±0.65 m/s, 요속도 상한은 ±1.5 rad/s입니다. Flat과 Custom은 추가 가감속 제한 없이 전후·횡·요속도 명령에 각각 2, 1, 0.25를 곱합니다.

## R14 기립과 눕기

0.2.0-7은 F20 RobStride R14의 기립·하강 중 차체가 앞뒤로 밀리는 거리를 줄입니다. 다리 움직임에 맞춰 바퀴 속도를 보정하고, 경사에 따라 앞바퀴 정렬 시점과 뒷무릎 지지를 조절합니다. 0.2.0-6의 모터 보호 한계, 제어 제한 시간, YAML, ONNX와 Jetson 인코더는 유지했습니다.

평지 기본 자세의 CoSim 시험에서 각 동작 시작점 기준 최대 수평 이동량은 첫 기립 26.9 → 3.2 cm, 눕기 20.2 → 3.5 cm, 재기립 26.8 → 3.0 cm였습니다. 첫 Flat 진입 시간은 8.12초에서 8.88초로 늘었습니다.

**실기체 검증 전입니다.** 경사에서는 Flat 진입 후 속도 명령이 0이어도 기체가 밀릴 수 있습니다. 기체를 지지하고 다리가 펼쳐질 공간과 앞바퀴·뒤쪽 힙·배선 사이의 간격을 확인하세요. 관절 한계로 Wake가 차단되면 구동 출력을 차단하고 자세와 영점을 점검하세요.

## 명령과 Depth 설정

`/etc/f20_core/yaml/command_iface.yaml`과 초기화용 파일에 다음 설정이 들어갑니다.

```yaml
allow_command_source: ["JOYSTICK", "AUTOPILOT", "USER_CORE"]
cmd_priority_hold_sec: 5.0
cmd_packet_timeout_sec: 0.25
cmd_packet_timeout_mode: "SET_ZERO"
```

조이스틱, 자동주행, USER_CORE 순으로 우선권이 있습니다. 선택된 소스의 패킷이 0.25초 넘게 끊기면 속도 명령을 0으로 설정합니다. 하위 소스는 상위 소스의 5초 우선권이 끝난 뒤에 명령할 수 있습니다.

Rough에서는 Core가 관절 및 IMU 관측과 직전 행동 62개씩 81프레임을 쌓고 현재 명령 3개를 붙입니다. Jetson은 [이 릴리스의 인코더와 송신기](depth/README.md)를 사용하여 DDS 도메인 1의 `vector_obs_f20_r_a70dfa98`에 float32 특징값 160개와 프레임 번호 1개를 전송합니다. 프레임 번호는 수신 확인에만 사용합니다. 기존 `vector_obs` 128개 송신기와 호환되지 않습니다.

Rough 진입 시 캐시된 프레임은 무시합니다. 새 프레임이 180 ms 동안 없거나 패킷이 잘못되면 FREEZE로 전환합니다. 송신 상태가 정상으로 돌아온 뒤 Rough에 다시 진입하세요.

## 설치 전 확인

**RobStride 전용입니다.** Encos 패키지와 서비스 및 경로를 공유하므로 동시에 설치할 수 없습니다. 구동 출력을 차단하고 기체를 지지한 상태에서 작업합니다. 현재 설정과 보정값을 백업하세요. 설치 시 `/etc/f20_core`의 패키지 소유 YAML과 ONNX가 교체됩니다.

```bash
git clone --branch f20-core_0.2.0-7_arm64 --single-branch https://github.com/cocelo-ai/fx-core-release.git
cd fx-core-release
sha256sum -c SHA256SUMS
```

설치 스크립트가 서비스를 시작할 수 있습니다. `/etc/default/f20_core`에 별도 시작 설정이 있으면 먼저 확인합니다. 구동 출력을 차단한 상태에서 설치 후 실행 파일과 모델을 확인합니다.

```bash
if systemctl is-active --quiet f20_core; then sudo systemctl stop f20_core; fi
sudo env CORE_START_ON_INSTALL=0 apt install ./f20-core_0.2.0-7_arm64.deb
f20_core-version --field package_version
(cd /etc/f20_core && sha256sum -c -) < CORE-CONFIG.sha256
```

MCU 배선, 모터 순서와 방향, 영점, 게인 및 명령 소스를 확인하세요. 기체별 보정이 필요하면 해당 값만 반영합니다. 기존 70차원 평지 설정이나 128개 Depth 설정을 새 모델과 혼용하지 마세요. 기체를 지지한 상태에서 정지, 비상 정지와 모드 전환을 확인합니다. D패드를 중립에 두고 Y를 3초간 누르면 Flat과 Rough가 전환됩니다.

## 검증 범위

- Ubuntu 22.04 ARM64 에뮬레이션에서 오프라인 신규 설치와 0.2.0-6 업그레이드를 검증했습니다. 설치한 모델과 초기화용 설정의 체크섬을 대조했습니다.
- ARM64 빌드의 제어기 오브젝트로 CoSim 기록 14건을 재생해 자세 제어 28,902틱의 출력과 전환 시점을 비교했습니다. Flat·Custom 1~3과 Rough 256틱 추론, 모드 전환, 지연·비정상 패킷의 FREEZE 처리도 확인했습니다.
- CoSim 533건 중 530건이 기립, Flat, 눕기, 무토크 IDLE 12초, 재기립을 완료했습니다. 3건은 초기 자세가 관절 보호 한계를 벗어나 차단됐습니다. 별도로 가상 MCU를 연결한 Native Core에서 세 가지 초기 자세를 확인했습니다.
- 추가 경사 시험은 기본 접힘 자세에서 8방향과 하중·마찰 조합 3종으로 진행했습니다. 5.5°에서 24건 모두 완주했고, 5.75°에서는 하중 7.5 kg을 추가한 대각선 내리막 2건에서 기립이 중단됐습니다. 실기체의 운용 한계는 별도 검증이 필요합니다.

## 빌드 소스

- [f-core · main](https://github.com/cocelo-ai/f-core/commit/b1ba74dd85e83d92e3407e0b03e35032bea98eec)
- [f-robot · f20-dev](https://github.com/cocelo-ai/f-robot/commit/ac2b0561daf31033ed9113512f5359a98a2df334)
- [f-deb · f20-dev](https://github.com/cocelo-ai/f-deb/commit/b35531297a7d9b58b66f4f514d68fa4033389838)

패키지 빌드 시 `REVISION=7`을 사용했습니다.

DEB SHA-256 `a64f0b8cf7bf28b7a0da727c95b56fb5a13b6437f86ab9c0d836831916e2cb93`
