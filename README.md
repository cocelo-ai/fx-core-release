# fx-core-release

F20 RobStride · Ubuntu 22.04 ARM64 · `f20-core 0.2.0-11`

[Core source](https://github.com/cocelo-ai/f-robot/tree/4f2bb65858da467b31d1072ddfbfa4f7c566851f) · [Rough depth encoder](depth/README.md)

Use this release only with the following motor IDs. The left motor is odd and the right motor is even.

| Axle | Pitch | Roll | Yaw | Leg | Wheel |
|---|---|---|---|---|---|
| Front | 1–2 | 3–4 | 5–6 | 7–8 | 9–10 |
| Rear | 11–12 | 13–14 | 15–16 | 17–18 | 19–20 |

This release replaces the incorrect 9 and 10 layouts. Keep the supplied YAML and ONNX files together. Flat and Custom 2–3 use Flat 65. Custom 1 uses BD3 v24 for simulation review. Physical validation is pending.

## Download
```bash
git clone -b f20-core_0.2.0-11_arm64 --single-branch https://github.com/cocelo-ai/fx-core-release.git
cd fx-core-release
sha256sum -c SHA256SUMS
```

## Install

Back up `/etc/f20_core`, support the chassis and isolate motor power first. Installation replaces the configuration and may restart Core. Check each physical ID, rotation direction and encoder zero before enabling drives.

```bash
sudo apt install ./f20-core_0.2.0-11_arm64.deb
(cd /etc/f20_core && sha256sum -c -) < CORE-CONFIG.sha256
```
