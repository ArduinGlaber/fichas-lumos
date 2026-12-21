"""Pruebas independientes para el alta nueva; no dependen de asserts pycdc."""
import json
import sys
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import main


@pytest.fixture
def servidor(tmp_path, monkeypatch):
    cache = tmp_path / "clientes.json"
    config = tmp_path / "drive.json"
    cache.write_text(json.dumps({"clientes": [{"id": "existente", "nombre": "Cliente existente", "estado": "en curso"}]}), encoding="utf-8")
    monkeypatch.setattr(main, "CACHE_FILE", str(cache))
    monkeypatch.setattr(main, "DRIVE_CONFIG", str(config))
    monkeypatch.setattr(main, "_BLOQUEO", threading.RLock())
    handler = partial(main.Handler, directory=str(Path(__file__).resolve().parent.parent))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server.server_address[1], cache, config
    server.shutdown()
    server.server_close()
    thread.join(timeout=3)


def post(port, payload):
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/clientes/nuevo",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read().decode("utf-8"))


def read_cache(cache):
    return json.loads(cache.read_text(encoding="utf-8"))


def test_alta_guarda_y_preserva_clientes(servidor):
    port, cache, config = servidor
    status, body = post(port, {"nombre": "  Ana Pérez  ", "contacto": "+53 50000000", "direccion": "Centro"})
    assert status == 201 and body["ok"]
    assert body["cliente"]["nombre"] == "Ana Pérez"
    assert len(body["cliente"]["id"]) == 32
    data = read_cache(cache)["clientes"]
    assert [c["id"] for c in data] == ["existente", body["cliente"]["id"]]
    assert data[0]["nombre"] == "Cliente existente"
    assert body["drive"] is False
    assert json.loads(config.read_text(encoding="utf-8"))["pendiente"] is True


@pytest.mark.parametrize("payload", [
    {"nombre": "   "},
    {"nombre": "Ana", "id": "elegido-por-cliente"},
    {"nombre": "Ana", "estado": "pendiente"},
    {"nombre": "Ana", "trabajos": "no es lista"},
    {"nombre": "Ana", "documentos": [["titulo"]]},
    {"nombre": "Ana", "prioridad": "alta"},
])
def test_rechaza_datos_invalidos(servidor, payload):
    port, cache, _ = servidor
    status, body = post(port, payload)
    assert status == 400 and body["ok"] is False
    assert len(read_cache(cache)["clientes"]) == 1


def test_alta_con_estudio_normalizado(servidor):
    port, cache, _ = servidor
    status, body = post(port, {"nombre": "Solar", "estudio_energetico": {"monto_cup": "33", "equipos": []}})
    assert status == 201
    saved = read_cache(cache)["clientes"][-1]
    assert saved["estudio_energetico"]["monto_cup"] == 33.0
    assert body["cliente"]["estado"] == "en curso"


def test_altas_concurrentes_no_pierden_fichas(servidor):
    port, cache, _ = servidor
    nombres = [f"Concurrente {i}" for i in range(12)]
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(lambda name: post(port, {"nombre": name}), nombres))
    assert all(status == 201 and body["ok"] for status, body in results)
    clientes = read_cache(cache)["clientes"]
    assert len(clientes) == 13
    ids = [c["id"] for c in clientes]
    assert len(ids) == len(set(ids))
    assert {c["nombre"] for c in clientes[1:]} == set(nombres)


def test_reinicio_conserva_el_cliente(servidor):
    port, cache, _ = servidor
    status, body = post(port, {"nombre": "Persistente"})
    assert status == 201
    # Simula que el proceso vuelve a leer el almacenamiento tras reiniciarse.
    reopened = json.loads(cache.read_text(encoding="utf-8"))
    assert any(c["id"] == body["cliente"]["id"] for c in reopened["clientes"])
