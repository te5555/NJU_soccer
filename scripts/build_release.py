from __future__ import annotations

import argparse
import os
from pathlib import Path
import platform
import shutil
import sys


APP_NAME = "SoccerNJUStats"
BUNDLE_ID = "cn.edu.nju.soccerstats"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENTRY_SCRIPT = PROJECT_ROOT / "app.py"
SAMPLE_FILES = ("sample_roster.csv", "README.md")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build release packages for SoccerNJUStats.")
    parser.add_argument("target", choices=("windows", "macos"))
    parser.add_argument(
        "--mac-arch",
        default=os.getenv("MAC_ARCH", "universal2"),
        choices=("x86_64", "arm64", "universal2"),
        help="Target architecture for macOS builds.",
    )
    return parser.parse_args()


def ensure_runtime_dependencies() -> None:
    try:
        import tkinter  # noqa: F401
    except ModuleNotFoundError as error:
        raise SystemExit(
            "当前构建环境缺少 tkinter。请安装带 Tk 的 Python 3 后再打包。"
        ) from error

    try:
        import PyInstaller.__main__  # noqa: F401
    except ModuleNotFoundError as error:
        raise SystemExit(
            "当前构建环境缺少 PyInstaller。请先执行 `python -m pip install -r requirements-build.txt`。"
        ) from error


def ensure_target_platform(target: str) -> None:
    current = platform.system()
    if target == "windows" and current != "Windows":
        raise SystemExit("Windows `.exe` 必须在 Windows 上构建。")
    if target == "macos" and current != "Darwin":
        raise SystemExit("macOS `.app` 必须在 macOS 上构建。")


def clean_path(path: Path, keep_root: bool = False) -> None:
    if not path.exists():
        return
    if not keep_root:
        shutil.rmtree(path)
        return
    for child in path.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()


def copy_support_files(target_dir: Path) -> None:
    for file_name in SAMPLE_FILES:
        source = PROJECT_ROOT / file_name
        if source.exists():
            shutil.copy2(source, target_dir / source.name)


def build_windows() -> Path:
    import PyInstaller.__main__

    dist_dir = PROJECT_ROOT / "release" / "windows"
    work_dir = PROJECT_ROOT / "build" / "pyinstaller" / "windows"
    spec_dir = PROJECT_ROOT / "build" / "spec"

    dist_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    clean_path(dist_dir, keep_root=True)
    clean_path(work_dir, keep_root=True)
    spec_dir.mkdir(parents=True, exist_ok=True)

    PyInstaller.__main__.run(
        [
            str(ENTRY_SCRIPT),
            "--noconfirm",
            "--clean",
            "--onefile",
            "--windowed",
            "--name",
            APP_NAME,
            "--distpath",
            str(dist_dir),
            "--workpath",
            str(work_dir),
            "--specpath",
            str(spec_dir),
        ]
    )

    copy_support_files(dist_dir)
    return dist_dir / f"{APP_NAME}.exe"


def build_macos(mac_arch: str) -> Path:
    import PyInstaller.__main__

    dist_dir = PROJECT_ROOT / "release" / "macos"
    work_dir = PROJECT_ROOT / "build" / "pyinstaller" / "macos"
    spec_dir = PROJECT_ROOT / "build" / "spec"

    dist_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    clean_path(dist_dir, keep_root=True)
    clean_path(work_dir, keep_root=True)
    spec_dir.mkdir(parents=True, exist_ok=True)

    PyInstaller.__main__.run(
        [
            str(ENTRY_SCRIPT),
            "--noconfirm",
            "--clean",
            "--windowed",
            "--name",
            APP_NAME,
            "--distpath",
            str(dist_dir),
            "--workpath",
            str(work_dir),
            "--specpath",
            str(spec_dir),
            "--osx-bundle-identifier",
            BUNDLE_ID,
            "--target-arch",
            mac_arch,
        ]
    )

    copy_support_files(dist_dir)
    return dist_dir / f"{APP_NAME}.app"


def main() -> None:
    args = parse_args()
    ensure_target_platform(args.target)
    ensure_runtime_dependencies()

    if args.target == "windows":
        artifact = build_windows()
    else:
        artifact = build_macos(args.mac_arch)

    print(f"Build complete: {artifact}")


if __name__ == "__main__":
    main()
