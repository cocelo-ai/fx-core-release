# F20 RobStride Core 0.2.0-8

Ubuntu 22.04 ARM64 · ROS 2 Humble · ROC-RK3588-RT

| 모드 | 모델과 입력 | 외부 영상 |
|---|---|---|
| FLAT_DRIVE | CoSim과 동일한 평지 MLP, `state [1,65]` → `actions [1,20]` | 사용하지 않음 |
| CUSTOM_DRIVE 1–3 | Flat과 동일한 모델, 입력 순서와 배율 | 사용하지 않음 |
| ROUGH_DRIVE | 0.2.0-4의 Anchor30 학생, `state [1,5186]` → 20축 | 전방·전방 하향 Depth |

모든 모드의 제어 주기는 50 Hz입니다. 보행 위상과 LSTM 상태 입력은 없습니다. 전후·횡속도 상한은 각각 ±0.65 m/s, 요속도 상한은 ±1.5 rad/s입니다. Flat과 Custom은 추가 가감속 제한 없이 전후·횡·요속도 명령에 각각 2, 1, 0.25를 곱합니다.

## R14 기립과 눕기

0.2.0-8은 F20 RobStride R14에서 기립과 하강 중 하중을 받는 바퀴가 지면에 수직에 가깝게 놓이도록 다리 궤적과 바퀴 토크를 조정합니다. READY에서 왼쪽 Hip Yaw는 −77.26°, 오른쪽은 +77.26°입니다. 이때 바퀴는 옆을 향하고 다리를 펴면서 전방으로 돌아옵니다. 0.2.0-7의 모터 보호 한계, 제어 제한 시간, YAML, ONNX와 Jetson 인코더를 유지했습니다.

평지 기본 자세의 CoSim 시험에서 첫 Flat 진입까지 7.30초가 걸렸습니다. 바퀴 기울기는 첫 기립 1.34°, 눕기 1.20°, 재기립 1.33°로 측정됐습니다. 바퀴당 수직항력 100 N 이상, 차체 하부 지지력 5 N 미만인 STAND·SIT·LIE 구간에서 수직을 기준으로 측정했습니다. 각 동작 시작점에서 차체가 가장 멀리 이동한 거리는 각각 4.1 cm, 5.2 cm, 4.1 cm입니다. 이전 버전보다 눕는 동안 더 많이 움직일 수 있습니다.

**실기체 검증 전입니다.** READY 목표 자세의 전체 폭은 약 1.235 m입니다. 동작에 필요한 여유 공간을 추가로 확보하고 앞바퀴와 뒤쪽 힙, 배선 간격을 확인하세요. 초기 자세 정렬과 Flat에서 SIT로 전환하는 동안에는 바퀴가 일시적으로 크게 기울 수 있습니다. 경사에서는 속도 명령이 0이어도 밀릴 수 있습니다. 관절 한계로 Wake가 차단되면 기체를 지지하고 구동 출력을 차단한 뒤 자세와 영점을 확인하세요.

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
git clone --branch f20-core_0.2.0-8_arm64 --single-branch https://github.com/cocelo-ai/fx-core-release.git
cd fx-core-release
sha256sum -c SHA256SUMS
```

설치 스크립트가 서비스를 시작할 수 있습니다. `/etc/default/f20_core`에 별도 시작 설정이 있으면 먼저 확인합니다. 구동 출력을 차단한 상태에서 설치 후 실행 파일과 모델을 확인합니다.

```bash
if systemctl is-active --quiet f20_core; then sudo systemctl stop f20_core; fi
sudo env CORE_START_ON_INSTALL=0 apt install ./f20-core_0.2.0-8_arm64.deb
f20_core-version --field package_version
(cd /etc/f20_core && sha256sum -c -) < CORE-CONFIG.sha256
```

MCU 배선, 모터 순서와 방향, 영점, 게인 및 명령 소스를 확인하세요. 기체별 보정이 필요하면 해당 값만 반영합니다. 기존 70차원 평지 설정이나 128개 Depth 설정을 새 모델과 혼용하지 마세요. 기체를 지지한 상태에서 정지, 비상 정지와 모드 전환을 확인합니다. D패드를 중립에 두고 Y를 3초간 누르면 Flat과 Rough가 전환됩니다.

## 검증 범위

- Ubuntu 22.04 ARM64 에뮬레이션에서 오프라인 신규 설치와 0.2.0-7에서의 업그레이드를 확인했습니다. 설치한 모델과 초기화용 설정을 소스와 대조했습니다.
- ARM64 제어기에서 CoSim 기록 14건을 재생해 자세 제어 26,768틱의 출력과 전환 시점을 비교했습니다. Flat·Custom 1~3과 Rough 256틱 추론, 모드 전환, 지연·비정상 패킷의 FREEZE 처리도 확인했습니다.
- R14 CoSim 749건 중 정상 시작 746건이 기립, Flat, 눕기, 무토크 IDLE 12초, 재기립과 Flat 재진입을 완료했습니다. 3건은 초기 자세가 관절 보호 한계를 벗어나 차단됐습니다. 가상 MCU와 Native Core에서도 세 가지 시작 자세를 확인했습니다.
- 5.5° 경사 8방향과 마찰·하중 3조합의 24건을 모두 완료했습니다. 전체 정상 시작 조건 중 22건은 SIT 진입 시 바퀴 기울기가 10°를 넘었습니다. 이 결과로 실기체의 허용 경사를 정할 수 없습니다.

## 빌드 소스

- [f-core · main](https://github.com/cocelo-ai/f-core/commit/b1ba74dd85e83d92e3407e0b03e35032bea98eec)
- [f-robot · f20-dev](https://github.com/cocelo-ai/f-robot/commit/54a6193ac0a5fc188b1600ea938617ec73d51f3f)
- [f-deb · f20-dev](https://github.com/cocelo-ai/f-deb/commit/b35531297a7d9b58b66f4f514d68fa4033389838)

패키지 빌드 시 `REVISION=8`을 사용했습니다.

DEB SHA-256 `d89c3169c58e6f4743d30c16825b4e26df9b946924bae3484fe6e9dcadfe3b5a`
