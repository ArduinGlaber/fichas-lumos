#!/usr/bin/env python3
"""Build the clean CPython 3.14 payload expected by the recovered Kivy loader.

The Android loader opens assets/private.tar as gzip-compressed tar and extracts
entries directly in the app root directory. This script intentionally packages
only executable app files and certifi; no client database or attachments.
"""
from __future__ import annotations

import argparse
import importlib.util
import os
from pathlib import Path
import py_compile
import shutil
import subprocess
import sys
import tarfile
import tempfile


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    if sys.version_info[:2] != (3, 14):
        raise SystemExit(f"Se requiere CPython 3.14; actual: {sys.version.split()[0]}")

    source = args.source.resolve()
    required = [source / "main.py", source / "estudio.py", source / "index.html"]
    missing = [str(p) for p in required if not p.is_file()]
    if missing:
        raise SystemExit("Faltan archivos fuente: " + ", ".join(missing))

    with tempfile.TemporaryDirectory(prefix="lumos-private-") as td:
        stage = Path(td) / "private"
        applibs = stage / "_applibs"
        stage.mkdir(parents=True)
        applibs.mkdir()

        # Compilar a bytecode nativo del runtime incluido en la APK (3.14).
        for module in ("main", "estudio"):
            py_compile.compile(
                str(source / f"{module}.py"),
                cfile=str(stage / f"{module}.pyc"),
                dfile=f"{module}.py",
                doraise=True,
                optimize=0,
            )

        sitecustomize = source / "sitecustomize.py"
        if not sitecustomize.is_file():
            sitecustomize = source / "recovered" / "sitecustomize.py"
        if not sitecustomize.is_file():
            raise SystemExit("Falta sitecustomize.py recuperado")
        py_compile.compile(
            str(sitecustomize),
            cfile=str(stage / "sitecustomize.pyc"),
            dfile="sitecustomize.py",
            doraise=True,
            optimize=0,
        )
        shutil.copy2(source / "index.html", stage / "index.html")

        # main.py importa certifi; el runtime Android no lo aporta como stdlib.
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--disable-pip-version-check",
             "--no-compile", "--no-deps", "--target", str(applibs), "certifi"],
            check=True,
        )

        # Guardas explícitas contra incluir datos reales o fixtures de prueba.
        forbidden_names = {"clientes.json", "private.tar", "meta.json"}
        for p in stage.rglob("*"):
            if p.is_file() and (p.name in forbidden_names or p.parts[-1] in {"fotos", "planos"}):
                raise SystemExit(f"Archivo no permitido en payload: {p}")

        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(args.output, "w:gz", compresslevel=9, format=tarfile.USTAR_FORMAT) as archive:
            for item in sorted(stage.iterdir()):
                archive.add(item, arcname=item.name)

        # Comprobar la estructura que consumirá AssetExtract (GZIPInputStream + tar).
        with tarfile.open(args.output, "r:gz") as archive:
            names = set(archive.getnames())
        expected = {"main.pyc", "estudio.pyc", "sitecustomize.pyc", "index.html"}
        if not expected.issubset(names):
            raise SystemExit("El TAR generado no contiene todos los puntos de entrada")
        if any(Path(n).name in forbidden_names for n in names):
            raise SystemExit("El TAR generado contiene un nombre prohibido")
        print(f"Payload limpio creado: {args.output} ({args.output.stat().st_size} bytes)")
        print(f"CPython magic: {importlib.util.MAGIC_NUMBER.hex()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
