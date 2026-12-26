# F20 RobStride Core 0.2.0-5

Ubuntu 22.04 ARM64 · ROS 2 Humble · ROC-RK3588-RT

| 모드 | 모델과 입력 | 외부 영상 |
|---|---|---|
| FLAT_DRIVE | CoSim과 동일한 평지 MLP, `state [1,65]` → `actions [1,20]` | 사용하지 않음 |
| CUSTOM_DRIVE 1–3 | Flat과 동일한 모델, 입력 순서와 배율 | 사용하지 않음 |
| ROUGH_DRIVE | 0.2.0-4의 Anchor30 학생, `state [1,5186]` → 20축 | 전방·전방 하향 Depth |

모든 모드의 제어 주기는 50 Hz입니다. 보행 위상과 LSTM 상태 입력은 없습니다. 전후·횡속도 상한은 각각 ±0.65 m/s, 요속도 상한은 ±1.5 rad/s입니다. Flat과 Custom은 추가 가감속 제한 없이 전후·횡·요속도 명령에 각각 2, 1, 0.25를 곱합니다.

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
git clone --branch f20-core_0.2.0-5_arm64 --single-branch https://github.com/cocelo-ai/fx-core-release.git
cd fx-core-release
sha256sum -c SHA256SUMS
```

설치 스크립트가 서비스를 시작할 수 있습니다. `/etc/default/f20_core`에 별도 시작 설정이 있으면 먼저 확인합니다. 구동 출력을 차단한 상태에서 설치 후 실행 파일과 모델을 확인합니다.

```bash
sudo systemctl stop f20_core
sudo env CORE_START_ON_INSTALL=0 apt install ./f20-core_0.2.0-5_arm64.deb
f20_core-version --field package_version
(cd /etc/f20_core && sha256sum -c -) < CORE-CONFIG.sha256
```

MCU 배선, 모터 순서와 방향, 영점, 게인 및 명령 소스를 확인하세요. 기체별 보정이 필요하면 해당 값만 반영합니다. 기존 70차원 평지 설정이나 128개 Depth 설정을 새 모델과 혼용하지 마세요. 기체를 지지한 상태에서 정지, 비상 정지와 모드 전환을 확인합니다. D패드를 중립에 두고 Y를 3초간 누르면 Flat과 Rough가 전환됩니다.

## 검증 범위

- Ubuntu 22.04 ARM64 에뮬레이션에서 신규 설치와 0.2.0-3 및 0.2.0-4 업그레이드를 검증했습니다. AArch64 ELF 130개와 설치용 및 초기화용 YAML 6개, ONNX 6개를 대조했습니다.
- ParameterManager에서 세 명령 소스, 0.25초 타임아웃, SET_ZERO, 5초 우선권, 20축과 161개 수신 설정을 확인했습니다.
- 설치 방식별 256틱의 합성 입력에서 Flat과 Custom 세 모드의 출력이 정확히 일치했습니다. 배율 적용 전 행동의 최대 절대 오차는 Flat과 CoSim 모델 간 5.97×10⁻⁷ 미만, Rough와 원본 학생 간 1.91×10⁻⁶ 미만이었습니다.
- Flat과 Rough 전환, 잘못된 입력과 180 ms 지연 시 FREEZE를 확인했습니다. 격리된 루프백에서 ARM64 Jetson 송신기와 Core의 Cyclone DDS 수신기 사이에 패킷 5개를 대조했습니다.
- 실제 카메라, 기체 구동, 무선망 지연과 실시간 보행은 이 패키지로 검증하지 않았습니다.

## 빌드 소스

- [f-core · main](https://github.com/cocelo-ai/f-core/commit/b1ba74dd85e83d92e3407e0b03e35032bea98eec)
- [f-robot · f20-dev](https://github.com/cocelo-ai/f-robot/commit/befd65d1c461e54614465e8fc06715d53acb2772)
- [f-deb · f20-dev](https://github.com/cocelo-ai/f-deb/commit/b35531297a7d9b58b66f4f514d68fa4033389838)

DEB SHA-256 `75074c0f76fe1c2ccedf564d142b3e2f72ef8adc08f5834f7c0435f023a2ffec`
