#!/usr/bin/env python3
"""
Загружает зависимости для сборки и тестирования J2ME (CLDC 1.1 / MIDP 2.0):
  - cldcapi11.jar      (org.microemu:cldcapi11:2.0.4)
  - midpapi20.jar      (org.microemu:midpapi20:2.0.4)
  - proguard.jar       (net.sf.proguard:proguard-base:6.2.2 — сжатие + CLDC preverify)
  - microemulator.jar  (org.microemu:microemulator:2.0.4 — для локального теста)
"""
from __future__ import annotations

import shutil
import subprocess
import urllib.request
from pathlib import Path

TOOLS = {
    "cldcapi11.jar": "https://repo1.maven.org/maven2/org/microemu/cldcapi11/2.0.4/cldcapi11-2.0.4.jar",
    "midpapi20.jar": "https://repo1.maven.org/maven2/org/microemu/midpapi20/2.0.4/midpapi20-2.0.4.jar",
    "proguard.jar": "https://repo1.maven.org/maven2/net/sf/proguard/proguard-base/6.2.2/proguard-base-6.2.2.jar",
    "microemulator.jar": "https://repo1.maven.org/maven2/org/microemu/microemulator/2.0.4/microemulator-2.0.4.jar",
}


def ensure_tools(repo_root: Path) -> Path:
    tools_dir = repo_root / ".cache" / "tools"
    tools_dir.mkdir(parents=True, exist_ok=True)
    for name, url in TOOLS.items():
        dst = tools_dir / name
        if dst.is_file() and dst.stat().st_size > 1024:
            continue
        print(f"Downloading {name} ...")
        if shutil.which("curl"):
            subprocess.run(["curl", "-fsSL", "--retry", "3", url, "-o", str(dst)], check=True)
        else:
            urllib.request.urlretrieve(url, dst)
    return tools_dir


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    d = ensure_tools(root)
    print(f"Tools ready in {d}")
