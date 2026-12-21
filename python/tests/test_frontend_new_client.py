"""Checks estáticos del formulario recuperado; no simulan un navegador real."""
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML = ROOT / "index.html"


def test_interfaz_tiene_entrada_y_formulario_de_alta():
    html = HTML.read_text(encoding="utf-8")
    assert 'id="btnNuevoCliente"' in html
    assert "function mostrarNuevoCliente()" in html
    assert 'id="nuevoNombre"' in html
    assert 'id="nuevoContacto"' in html
    assert 'id="nuevoDireccion"' in html
    assert 'id="nuevoResumen"' in html
    assert "fetch('clientes/nuevo'" in html
    assert "clientes.push(res.j.cliente)" in html
    assert "btn.disabled = true" in html


def test_javascript_extraido_pasa_node_check(tmp_path):
    node = shutil.which("node")
    if not node:
        return
    html = HTML.read_text(encoding="utf-8")
    match = re.search(r"<script>(.*?)</script>", html, re.S)
    assert match, "no se encontró el script principal"
    js = tmp_path / "app.js"
    js.write_text(match.group(1), encoding="utf-8")
    subprocess.run([node, "--check", str(js)], check=True, capture_output=True, text=True)
