#!/usr/bin/env python3
"""Install the matching F20 encoder and DDS adapter on a configured Jetson."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

TOPIC = "vector_obs_f20_e_8e585227"
ENCODER = "8e5852278d72fcb3fc1447ff0a0488243771331debd43c5eededba076c088e6a"
SRC = "usr/lib/f-autonomy/app/src"
MODEL = "etc/f-autonomy/onnx/policy_encoder.onnx"
PROFILE = "etc/f-autonomy/robots/f20/sensors.yaml"
WRITER = SRC + "/interface/latent_vector.py"
DEPTH = SRC + "/sensors/depth_encoder.py"
CLI = SRC + "/__main__.py"
BASE = {
    WRITER: "f70ca571f60b412b7d9d8a7cf75c070ab1985a14098fda3ed877517564067554",
    DEPTH: "3a7d760688f49ab0c1e7918277e386e4de09e60891a303be15cfceaa79b9685b",
}

def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Unsupported f-autonomy code at {old!r}")
    return text.replace(old, new)

def adapt(name, data):
    text = data.decode()
    if name in BASE and sha256(data).hexdigest() != BASE[name]:
        raise ValueError(f"Unexpected f-autonomy version or local edit in {name}")
    if name == WRITER:
        text = replace(text, 'TOPIC = b"vector_obs"', f'TOPIC = b"{TOPIC}"')
        text = replace(text, "LATENT_SIZE = 128", "LATENT_SIZE = 160")
        text = replace(text, "128 finite", "160 finite")
        text = replace(text, "self._dds, self._messages, descriptor = _load_dds()",
                       "self._frame = 0\n        self._dds, self._messages, descriptor = _load_dds()")
        text = replace(text, "values = np.ascontiguousarray(latent)", """# Exact positive integers in float32, including rollover.
        self._frame = self._frame % 16777215 + 1
        values = np.empty(LATENT_SIZE + 1, dtype=np.float32)
        values[:-1] = latent
        values[-1] = self._frame""")
        text = replace(text, "_FloatSequence(LATENT_SIZE, LATENT_SIZE,", "_FloatSequence(values.size, values.size,")
    elif name == DEPTH:
        text = replace(text, "class _DepthImage:", """_MAX_Z = (_DEPTH_MAX_M / np.sqrt(1. + _COLS**2 + _ROWS**2)).astype(np.float32)


class _DepthImage:""")
        text = replace(text, "valid = inside & (output >= _DEPTH_MIN_M) & (output <= _DEPTH_MAX_M)",
                       """if not np.any(inside & (output > 0)):
            raise ValueError("no usable raw depth pixels")
        valid = inside & (output >= _DEPTH_MIN_M) & (output <= _MAX_Z)""")
        text = replace(text, "self.sha256 = sha256(data).hexdigest()",
                       f'''self.sha256 = sha256(data).hexdigest()
        if self.sha256 != "{ENCODER}":
            raise ValueError("F20 encoder does not match {TOPIC}")''')
        text = replace(text, "128 finite", "160 finite")
        text = replace(text, "float32[1,128]", "float32[1,160]")
        text = replace(text, "on native DDS vector_obs", f"on native DDS {TOPIC}")
        text = replace(text, "vector_obs published (%d values)", "vector_obs published (%d values + frame counter)")
    elif name == CLI:
        text = replace(text, "float32[1,128]", "float32[1,160]")
    compile(text, name, "exec")
    return text.encode()

def plan(root, model):
    if sha256(model).hexdigest() != ENCODER:
        raise ValueError("Encoder checksum mismatch")
    paths = [WRITER, DEPTH, CLI, MODEL, PROFILE]
    for name in paths:
        path = root / name
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Expected a regular installed file at {path}")
    profile = (root / PROFILE).read_text()
    field = re.search(r"^depth_encoder:[ \t]*([^#\n]*)", profile, re.M)
    if not field or field[1].strip().strip("'\"") not in ("null", "~", "", "/" + MODEL):
        raise ValueError("Check your custom depth_encoder path before installation")
    # Camera registration, USB ports, enable flags and calibrated transforms stay local.
    profile = profile[:field.start()] + "depth_encoder: /" + MODEL + " " + profile[field.end():]
    current = {name: (root / name).read_bytes() for name in paths}
    if all(sha256(current[k]).hexdigest() == v for k, v in PATCHED.items()):
        updates = {k: current[k] for k in PATCHED}
    else:
        updates = {name: adapt(name, current[name]) for name in BASE}
    if "float32[1,160]" in current[CLI].decode():
        updates[CLI] = current[CLI]
    else:
        updates[CLI] = adapt(CLI, current[CLI])
    updates.update({MODEL: model, PROFILE: profile.encode()})
    return {root / k: v for k, v in updates.items() if v != current[k]}

def check_cameras(profile):
    # The Jetson package ships PyYAML in its private Python directory.
    sys.path.insert(0, "/usr/lib/f-autonomy/python")
    import yaml
    drivers = yaml.safe_load(profile.read_text())["drivers"]
    roles = ("camera_front", "camera_front_lower")
    ports = []
    for role in roles:
        matches = [d for d in drivers if d.get("id") == role and d.get("driver") == "realsense"]
        if len(matches) != 1 or matches[0].get("enabled") is not True or not matches[0].get("usb_port"):
            raise ValueError(f"Register {role} with f-autonomy configure first")
        ports.append(matches[0]["usb_port"])
    if ports[0] == ports[1]:
        raise ValueError("Front and front-lower cameras must have different USB ports")

def write_file(path, data):
    st = path.stat()
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
        os.fchmod(f.fileno(), st.st_mode & 0o777)
        os.fchown(f.fileno(), st.st_uid, st.st_gid)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)

def install(root, changes):
    backup = Path(tempfile.mkdtemp(prefix="f20-depth-", dir=root / "var/backups"))
    print("Backup", backup)
    for path in changes:
        dest = backup / path.relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
    written = []
    try:
        for path, data in changes.items():
            write_file(path, data)
            written.append(path)
    except BaseException:
        for path in reversed(written):
            write_file(path, (backup / path.relative_to(root)).read_bytes())
        raise

PATCHED = {'usr/lib/f-autonomy/app/src/interface/latent_vector.py': '7dc5f707d6f715c457966f72158243bc600852c8decac03b9bc1b605fdc3f00d', 'usr/lib/f-autonomy/app/src/sensors/depth_encoder.py': '91221a1e83ade16f610fc2cccb8a03d7b5653739a7d87e0d6d4adb0e73d6195d'}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write after preflight, with backup")
    args = parser.parse_args()
    root = Path("/")
    model_file = Path(__file__).resolve().with_name("policy_encoder.onnx")
    if not model_file.exists():
        model_file = model_file.parent.parent / "configs/onnx/policy_encoder.onnx"
    check_cameras(root / PROFILE)
    changes = plan(root, model_file.read_bytes())
    print(TOPIC, "domain 1, 160 latent values + counter")
    for path in changes:
        print("Update", path)
    if not changes:
        print("Already installed")
    elif not args.apply:
        print("Dry run. Use --apply with f-autonomy stopped.")
    else:
        if os.geteuid() != 0:
            raise SystemExit("Run --apply with sudo")
        state = subprocess.check_output(["systemctl", "show", "--property=ActiveState", "--value",
                                         "f-autonomy.service"], text=True).strip()
        if state not in ("inactive", "failed"):
            raise SystemExit("Stop f-autonomy.service before applying")
        install(root, changes)
        print("Installed. Run f-autonomy encoder check before service start.")
