#!/usr/bin/env python3
"""
Компилирует единый J2ME-движок BibleMidlet.java под CLDC 1.1 / MIDP 2.0,
оптимизирует и выполняет CLDC preverification через ProGuard (-microedition -target 1.1).

Результат: .cache/engine/BibleMidlet.class (major=45, minor=3 — 100% совместимость с Nokia 3110 / S40).
"""
from __future__ import annotations

import os
import shutil
import struct
import subprocess
import zipfile
from pathlib import Path

from setup_tools import ensure_tools


def find_jdk_bin() -> Path:
    candidates = [
        os.environ.get("JAVA_HOME", ""),
        "/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home",
        "/opt/homebrew/opt/openjdk@17",
        "/usr/local/opt/openjdk@17",
        "/usr/lib/jvm/java-17-openjdk-amd64",
        "/usr/lib/jvm/java-11-openjdk-amd64",
        "/usr/lib/jvm/default-java",
    ]
    for c in candidates:
        if not c:
            continue
        b = Path(c) / "bin"
        if (b / "javac").is_file() and (b / "java").is_file():
            return b
    javac = shutil.which("javac")
    if javac:
        return Path(javac).resolve().parent
    raise RuntimeError("JDK (javac) not found. Install OpenJDK 17 or set JAVA_HOME.")


def build_engine(repo_root: Path) -> Path:
    tools_dir = ensure_tools(repo_root)
    jdk_bin = find_jdk_bin()
    java = str(jdk_bin / "java")
    javac = str(jdk_bin / "javac")
    jar_bin = str(jdk_bin / "jar")

    cldc = str(tools_dir / "cldcapi11.jar")
    midp = str(tools_dir / "midpapi20.jar")
    proguard = str(tools_dir / "proguard.jar")

    build_dir = repo_root / ".cache" / "engine"
    cls_dir = build_dir / "raw_cls"
    if build_dir.exists():
        shutil.rmtree(build_dir)
    cls_dir.mkdir(parents=True, exist_ok=True)

    src_file = repo_root / "src" / "BibleMidlet.java"
    raw_jar = build_dir / "raw.jar"
    opt_jar = build_dir / "engine.jar"

    cp_sep = ";" if os.name == "nt" else ":"
    bootcp = f"{cldc}{cp_sep}{midp}"

    subprocess.run(
        [
            javac,
            "-source", "8",
            "-target", "8",
            "-encoding", "UTF-8",
            "-bootclasspath", bootcp,
            "-Xlint:none",
            "-d", str(cls_dir),
            str(src_file),
        ],
        check=True,
    )

    subprocess.run([jar_bin, "cf", str(raw_jar), "-C", str(cls_dir), "."], check=True)

    subprocess.run(
        [
            java,
            "-jar", proguard,
            "-injars", str(raw_jar),
            "-outjars", str(opt_jar),
            "-libraryjars", bootcp,
            "-microedition",
            "-target", "1.1",
            "-overloadaggressively",
            "-keep", "public class BibleMidlet extends javax.microedition.midlet.MIDlet",
            "-dontnote",
        ],
        check=True,
    )

    # Извлекаем все .class файлы из engine.jar и проверяем версию байткода + отсутствие StringBuilder
    out_classes_dir = build_dir / "classes"
    out_classes_dir.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    with zipfile.ZipFile(opt_jar, "r") as zf:
        for info in zf.infolist():
            if not info.filename.endswith(".class"):
                continue
            data = zf.read(info.filename)
            magic, minor, major = struct.unpack(">IHH", data[:8])
            if magic != 0xCAFEBABE or major > 47:
                raise RuntimeError(f"Invalid classfile version for CLDC 1.1: {info.filename} ({major}.{minor})")
            if b"StringBuilder" in data:
                raise RuntimeError(f"Forbidden StringBuilder reference in {info.filename}!")
            dst = out_classes_dir / info.filename
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)
            total_bytes += len(data)
            print(f"  OK {info.filename}: {len(data)} bytes (Java class {major}.{minor}, CLDC 1.1 preverified)")

    print(f"Engine built successfully ({total_bytes} bytes total) -> {out_classes_dir}")
    return out_classes_dir


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    build_engine(root)
