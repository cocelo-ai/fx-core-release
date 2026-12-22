# F20 ENCOS Core 0.2.0-1

ARM64 for ROC-RK3588-RT with Ubuntu 22.04 and ROS 2 Humble.

Flat, Rough, and Custom 1–3 load the ENCOS SoftStep 3000 flat-ground policy. All five modes use its LSTM interface. The ENCOS posture controller and the 20-axis ENCOS 1.0.3 model settings are included.

## Install

```bash
git clone --branch f20-encos-core_0.2.0-1_arm64 --single-branch https://github.com/cocelo-ai/fx-core-release.git
cd fx-core-release
sudo apt install ./f20-encos-core_0.2.0-1_arm64.deb
```

The package uses the `f20_core` service and `/etc/f20_core` settings. It conflicts with the RobStride `f20-core` package because both packages use those paths. Verify the actual robot's MCU wiring, motor directions, and encoder zeros against its calibrated settings before operation.

## Verification

- ENCOS CoSim completed 58 wake, stand, drive, sleep, lie, idle, and wake-again cycles.
- Ubuntu 22.04 ARM64 passed offline installation, five-mode policy inference, and controller replay.

## Build sources

- f-core/main `b1ba74dd85e83d92e3407e0b03e35032bea98eec`
- f-robot/f20-encos-dev `b01d4a81297ac244d22943378c5d8bfb0064a6d4`
- f-deb/f20-dev `a7337345967b0dcd6c3d7ecf766fbe33548ca991` with ENCOS package identity

SHA-256 `8c5712bce039aac0be4942e5bd24787c0c60d95df21c4deca0ce587fe72a9758`
