from __future__ import annotations

import argparse
import zipfile
from pathlib import Path

EXCLUDED_DIRS = {"node_modules", ".venv", "__pycache__", ".pytest_cache", "dist", ".git"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}


def include(path: Path) -> bool:
    if any(part in EXCLUDED_DIRS for part in path.parts):
        return False
    if path.suffix in EXCLUDED_SUFFIXES:
        return False
    if path.name == "MARKET_PILOT_SIMULATOR.zip":
        return False
    return True


def build_zip(project_root: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(project_root.rglob("*")):
            relative = path.relative_to(project_root)
            if path.is_file() and include(relative):
                archive.write(path, project_root.name / relative)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    project_root = Path(__file__).resolve().parents[1]
    output = Path(args.output).resolve() if args.output else project_root / "dist" / "MARKET_PILOT_SIMULATOR.zip"
    build_zip(project_root, output)
    print(output)


if __name__ == "__main__":
    main()
