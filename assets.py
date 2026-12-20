"""Fetch only the pinned mechanical files, never executable upstream code."""

import hashlib
import json
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = Path(os.getenv("ZG_CACHE", Path.home() / ".cache" / "zerogravity"))
REV = "35e9b94cd60e7b5b34b570e0a8e8e86319216ba7"
URL = (
    f"https://raw.githubusercontent.com/Seeed-Projects/reBot-DevArm/{REV}/Rebot_Arm_description/RS/"
)
URDF = "urdf/ReBot_Arm_RS.urdf"


def fetch():
    files = json.loads((HERE / "robot-files.json").read_text())
    local = os.getenv("ZG_B601_RS")
    base = Path(local) if local else CACHE / REV

    def ensure(name):
        path = base / name

        def valid(b):
            return hashlib.sha1(f"blob {len(b)}\0".encode() + b).hexdigest() == files[name]

        if path.is_file() and valid(path.read_bytes()):
            return
        if local:
            raise ValueError(f"Missing or different B601 asset: {path}")
        path.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(4):
            try:
                with urllib.request.urlopen(URL + name, timeout=60) as src:
                    data = src.read()
                if not valid(data):
                    raise ValueError("Git blob hash mismatch: " + name)
                tmp = path.with_name(f"{path.name}.{os.getpid()}.part")
                tmp.write_bytes(data)
                tmp.replace(path)
                print("Verified", name, flush=True)
                return
            except (OSError, ValueError):
                if attempt == 3:
                    raise
                time.sleep(2**attempt)

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(ensure, files))
    return base / URDF


if __name__ == "__main__":
    print(fetch())
