"""Regresiones de limpieza y metadata reconstruidas desde bytecode."""
import json
import sys
import threading
import urllib.error
import urllib.request
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import main


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    cache = tmp_path / "clientes.json"
    config = tmp_path / "drive.json"
    meta = tmp_path / "meta.json"
    fotos = tmp_path / "fotos"
    planos = tmp_path / "planos"
    cache.write_text(json.dumps({"clientes": [{"id": "cliente1", "nombre": "Prueba", "estado": "en curso", "fotos": [], "planos": []}]}), encoding="utf-8")
    for key, value in {
        "_CACHE_BASE": str(tmp_path), "CACHE_FILE": str(cache), "DRIVE_CONFIG": str(config),
        "META_FILE": str(meta), "FOTOS_DIR": str(fotos), "PLANOS_DIR": str(planos),
    }.items():
        monkeypatch.setattr(main, key, value)
    handler = partial(main.Handler, directory=str(Path(__file__).resolve().parent.parent))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server.server_address[1], cache, meta, fotos, planos
    server.shutdown()
    server.server_close()
    thread.join(timeout=3)


def post(port, path, payload):
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}", data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def test_error_de_foto_devuelve_400_y_limpia_archivos(entorno):
    port, cache, _, fotos_dir, _ = entorno
    payload = {"fotos": [
        {"nombre": "buena.png", "datos": "data:image/png;base64,aGVsbG8="},
        {"nombre": "mala", "datos": "no-es-data-url"},
    ]}
    status, body = post(port, "/fotos/cliente1", payload)
    assert status == 400 and "foto invalida" in body["error"]
    assert not [p for p in fotos_dir.rglob("*") if p.is_file()] if fotos_dir.exists() else True
    assert json.loads(cache.read_text())["clientes"][0]["fotos"] == []


def test_error_de_plano_devuelve_400_y_limpia_archivos(entorno):
    port, cache, _, _, planos_dir = entorno
    payload = {"planos": [
        {"nombre": "bueno.png", "datos": "data:image/png;base64,aGVsbG8=", "titulo": "Bueno"},
        {"nombre": "malo", "datos": "no-es-data-url"},
    ]}
    status, body = post(port, "/planos/cliente1", payload)
    assert status == 400 and "plano invalido" in body["error"]
    assert not [p for p in planos_dir.rglob("*") if p.is_file()] if planos_dir.exists() else True
    assert json.loads(cache.read_text())["clientes"][0]["planos"] == []


def test_quitar_plano_conserva_los_otros_y_acepta_metadata_legacy(entorno):
    _, _, meta, _, _ = entorno
    meta.write_text(json.dumps({"clientes": {"cliente1": {
        "nombre": "Prueba", "fotos": [],
        "planos": [
            {"archivo": "quitar.png", "titulo": "Quitar", "tipo": "otro"},
            {"archivo": "conservar.png", "titulo": "Conservar", "tipo": "otro"},
            "legacy-string",
        ],
    }}}), encoding="utf-8")
    main.meta_quitar_plano("cliente1", "quitar.png")
    saved = json.loads(meta.read_text())["clientes"]["cliente1"]["planos"]
    assert [p["archivo"] for p in saved if isinstance(p, dict)] == ["conservar.png"]
    assert "legacy-string" in saved
