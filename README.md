# F20 Encos Core 0.2.0-2

Ubuntu 22.04 ARM64 · ROS 2 Humble · ROC-RK3588-RT

| 모드 | 정책 | 입력 |
|---|---|---|
| FLAT_DRIVE | SoftStep 3000 · seed 137 · 가감속 제한 적용 | state 70과 h, c 상태 |
| ROUGH_DRIVE | AlignControl (AlignV3) 이중 Depth 학생 | 관측 이력 5022개, 현재 명령 3개, 영상 특징 160개, 수신 확인용 번호 1개 |
| CUSTOM_DRIVE 1–3 | 기존 평지 모델 | FLAT_DRIVE와 동일 |

20축 제어 주기는 50 Hz입니다. 기존 명령 상한은 전후·횡속도 각각 ±0.65 m/s, 요속도 ±1.5 rad/s입니다. 두 기체가 동일한 서비스와 설정 경로를 사용합니다. **Encos 전용 패키지이며 다른 기체용 설치본과 함께 사용할 수 없습니다.**

## 설치 전 확인

```bash
git clone --branch f20-encos-core_0.2.0-2_arm64 --single-branch https://github.com/cocelo-ai/fx-core-release.git
cd fx-core-release
sha256sum -c SHA256SUMS
```

1. **Jetson**에서 험지 주행에 필요한 [두 카메라와 송신기](depth/README.md)를 먼저 준비합니다. 인코더와 설치 도구를 한 세트로 사용하세요. 평지 주행에는 필요하지 않습니다. DDS 도메인 1의 `vector_obs_f20_e_8e585227`에 float32 161개를 보냅니다. 마지막 프레임 번호는 추론에서 제외됩니다.
2. **Core 보드**에서 기체 종류를 확인하고 구동 출력을 차단합니다. 이전 설치본의 설정을 백업하고 아래 명령으로 설치합니다. 기존의 서비스 시작 설정에 따라 설치 중 서비스가 재시작될 수 있습니다.
3. 기존 기체의 MCU 배선, 모터 방향, 영점과 게인을 확인합니다. 로컬에서 수정한 파일이 유지된 경우 `/usr/share/f20_core/factory-defaults`와 비교합니다. 특히 rl.yaml, robot.yaml, middleware.yaml과 ONNX 파일을 같은 버전으로 맞추고 기체 보정값을 보존합니다.

```bash
sudo env CORE_START_ON_INSTALL=0 apt install ./f20-encos-core_0.2.0-2_arm64.deb
f20_core-version --field package_version
(cd /etc/f20_core && sha256sum -c -) < CORE-CONFIG.sha256
```

기체를 지지한 상태에서 정지, 모드 전환과 비상 정지를 확인한 후 주행 시험을 진행합니다. D패드를 중립에 두고 Y를 3초간 누르면 Flat과 Rough가 전환됩니다. Rough 진입 시 캐시된 영상은 무시합니다. 새 프레임이 180 ms 동안 없으면 FREEZE로 전환됩니다.

## 검증 범위

- Ubuntu 22.04 ARM64 에뮬레이션에서 신규 설치와 0.2.0-1 기본 설치본에서의 업그레이드를 검사했습니다. 런타임 라이브러리, YAML 6개, ONNX 6개, AArch64 ELF 130개를 확인했습니다.
- Core ParameterManager 설정 로드와 5개 주행 모드, 재초기화, Flat ↔ Rough 전환, 비정상 및 지연 입력의 FREEZE 전환을 확인했습니다.
- 기체별 합성 입력 512개에서 원본 학생과 변환 모델의 최대 출력 차이는 0이었습니다. ARM64 제어기 256틱의 배율 적용 전 행동은 원본 ONNX와 최대 0.00000191 차이였습니다.
- 격리된 루프백 환경에서 ARM64 Jetson 송신기와 Core의 실제 Cyclone DDS 수신기로 패킷을 대조했습니다. 실제 카메라와 기체, 무선망, 실시간 지연 및 계단·론지 주행은 이 설치본으로 검증하지 않았습니다.

## 빌드 소스

- [f-core · main](https://github.com/cocelo-ai/f-core/commit/b1ba74dd85e83d92e3407e0b03e35032bea98eec)
- [f-robot · f20-encos-dev](https://github.com/cocelo-ai/f-robot/commit/0241cbc3506786e6b1a202e7185e72dba72a5232)
- [f-deb · f20-encos-dev](https://github.com/cocelo-ai/f-deb/commit/5544e3cc0f29de8df8d8e21411ce536ea0ffa9a2)

DEB SHA-256 `6e41afab7e7348b42be23a8a81cba142a535c2cf0213e9cc108ae2461f91c0a7`
