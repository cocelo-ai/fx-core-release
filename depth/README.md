# F20 RobStride · Jetson 이중 Depth

Core와 동일한 기체용 인코더를 사용합니다. f-autonomy ARM64 0.1.0-24 및 0.1.0-25의 송신기와 대조했습니다. f-core-msg 0.2.0-2와 전방 camera_front, 전방 하향 camera_front_lower가 등록된 Jetson이 대상입니다. 카메라 등록은 f-autonomy configure에서 진행합니다.

정지 상태에서 구동 출력을 차단한 후 아래 명령을 Jetson에서 실행합니다. 첫 검사는 파일을 변경하지 않습니다. 설치 도구는 기존 송신기와 모델의 해시를 검사하고 백업 경로를 출력합니다. 카메라별 USB 포트와 보정값은 유지합니다.

```bash
sudo /usr/bin/python3 -I depth/install_depth.py
sudo systemctl stop f-autonomy
sudo /usr/bin/python3 -I depth/install_depth.py --apply
f-autonomy encoder check
```

출력이 float32[1,2,48,64] → float32[1,160]인지 확인합니다. 검사 성공 후에만 `sudo systemctl start f-autonomy`를 실행합니다. f-autonomy를 업데이트했으면 같은 검사를 다시 실행합니다. 설치 파일에 호환되지 않는 변경이 있으면 적용을 중단합니다. 복구 시 서비스를 정지하고 설치 도구가 출력한 백업 디렉터리의 파일을 원래 위치로 복원합니다.

전방, 전방 하향 순으로 75° × 62°의 광선을 샘플링합니다. 광축 깊이 0.2 m 미만 또는 광선 거리 2 m 초과는 0으로 처리하고 유효한 광축 깊이는 2로 나눕니다. 영상 쌍의 최대 시간차는 25 ms, 최대 허용 나이는 120 ms, 송신 주기는 60 ms입니다. DDS domain 1에서 `vector_obs_f20_r_a70dfa98` 토픽의 VectorObs에 float32 특징값 160개와 프레임 번호 1개를 보냅니다. 기존 128개 송신기와 호환되지 않습니다.

Core의 ROUGH_DRIVE는 새 프레임이 180 ms 동안 들어오지 않으면 FREEZE로 전환합니다. 카메라 연결·방향과 수신 주기를 확인한 뒤 지지대에서 전환을 확인하세요. 모델 검사는 실기 보행 검증을 대신할 수 없습니다.
