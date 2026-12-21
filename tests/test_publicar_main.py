"""Guardia de `scripts/publicar_main.py`: qué entra en `main` y sus comprobaciones puras."""

import importlib.util
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "publicar_main", RAIZ / "scripts" / "publicar_main.py"
)
pm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pm)


@pytest.mark.parametrize(
    "ruta, esperado",
    [
        ("src/project/features.py", True),
        ("src/project/analysis/simulacion.py", True),
        ("src/project/analysis/diagnose.py", False),
        ("tests/test_vivo.py", True),
        ("tests/test_dashboard.py", False),
        ("metrics/horizontes/h5/eval.json", True),
        ("figuras/shap/h5/resumen.png", True),
        ("data/raw/gtfs/emt_google_transit.zip.dvc", True),
        ("data/raw/gtfs/versiones/google_transit2026-09-18.zip.dvc", True),
        (".claude/trampas/004-sort-inestable-en-snapshot.md", True),
        (".claude/examenes/README.md", False),
        (".claude/tests/test_memoria.py", False),
        ("CLAUDE.md", False),
        ("auditoria/resultados/main.json", True),
        ("auditoria/resultados/mutantes_2cc17cc.json", False),
        ("docs/superpowers/specs/2026-12-20-main-para-el-tutor-design.md", False),
        ("docs/bitacora/README.md", True),
        ("deploy_pi/pull_data.sh", False),
    ],
)
def test_incluido(ruta, esperado):
    assert pm.incluido(ruta) is esperado


def test_un_asterisco_no_cruza_directorios():
    assert (
        pm.incluido("src/project/analysis/medir_volumen.py") is False
    )  # "src/project/*.py"


def test_rutas_z_decodifica_utf8_y_deduplica():
    assert pm.rutas_z("a.py\0docs/bitácora.md\0a.py\0".encode()) == [
        "a.py",
        "docs/bitácora.md",
    ]
    assert pm.rutas_z(b"") == []


def test_no_borrados():
    assert pm.no_borrados("D\ta\nD\tb\n") == []
    assert pm.no_borrados("D\ta\nM\tb\nA\tc\n") == ["M\tb", "A\tc"]
    assert pm.no_borrados("") == []


def test_enlaces_rotos():
    existentes = {
        "docs/07_decisiones.md",
        "src/project/config.py",
        "docs/bitacora/057-x.md",
    }
    texto = "[a](docs/07_decisiones.md) [b](CLAUDE.md) [c](https://x.org/y.md)"
    assert pm.enlaces_rotos(texto, "README.md", existentes) == ["CLAUDE.md"]
    assert pm.enlaces_rotos(
        "[n](../../notebooks/EDA/x.ipynb) [v](../07_decisiones.md)",
        "docs/bitacora/057-x.md",
        existentes,
    ) == ["notebooks/EDA/x.ipynb"]


def test_enlace_a_directorio_y_con_ancla():
    existentes = {"docs/07_decisiones.md", "src/project/config.py"}
    texto = "[d](src/project/) [e](docs/07_decisiones.md#adr-011) [f](#arriba)"
    assert pm.enlaces_rotos(texto, "README.md", existentes) == []


def test_huella():
    a = [
        ("src/x.py", "1"),
        ("tests/t.py", "2"),
        ("README.md", "3"),
        ("auditoria/resultados/main.json", "4"),
        ("uv.lock", "5"),
    ]
    h = pm.huella(a)
    assert h == pm.huella(list(reversed(a)))  # el orden no cuenta
    assert h == pm.huella(a[:2] + [("README.md", "9")] + a[3:])  # README fuera
    assert h == pm.huella(a[:3] + [("auditoria/resultados/main.json", "9")] + a[4:])
    assert h != pm.huella([("src/x.py", "9")] + a[1:])  # cambia un blob
    assert h != pm.huella(a[:4] + [("uv.lock", "9")])  # cambian las dependencias


def test_rama_valida():
    assert pm.rama_valida("main", False)
    assert not pm.rama_valida("main", True)  # el ensayo no comprueba la huella
    assert not pm.rama_valida("develop", True)
    assert not pm.rama_valida("develop", False)
    assert pm.rama_valida("humo", True)
    assert not pm.rama_valida("humo", False)


def test_huecos_nuevos_incluye_el_equivalente_con_detector():
    det = {"1": ["t::a"], "2": ["t::b"], "3": ["t::c"], "4": [], "5": ["t::e"]}
    ms = [
        {
            "id": "1",
            "nombre": "a",
            "veredicto": "equivalente",
        },  # sondas=[]: ya nadie lo ve
        {"id": "2", "nombre": "b", "veredicto": "detectado", "esperado_cae": True},
        {"id": "3", "nombre": "c", "veredicto": "detectado", "esperado_cae": False},
        {
            "id": "4",
            "nombre": "d",
            "veredicto": "equivalente",
        },  # previsto: sin detector
        {"id": "5", "nombre": "e", "veredicto": "ausente"},
    ]
    assert [h["id"] for h in pm.huecos_nuevos(ms, det)] == ["1", "3"]


def test_resumir_escribe_huecos_nuevos(tmp_path, monkeypatch):
    (tmp_path / "auditoria").mkdir()
    (tmp_path / "auditoria" / "catalogo.toml").write_text(
        '[[mutante]]\nid = "1"\ndetector = ["t::a"]\n', encoding="utf-8"
    )
    mj = tmp_path / "m.json"
    mj.write_text(
        '{"completo": true, "mutantes": [{"id": "1", "nombre": "a", "veredicto": "equivalente"}]}',
        encoding="utf-8",
    )
    monkeypatch.setattr(pm, "_raiz", lambda: None)
    monkeypatch.setattr(pm, "_txt", lambda *a, **k: "abc")
    monkeypatch.setattr(pm, "_git", lambda *a, **k: b"")
    monkeypatch.chdir(tmp_path)
    pm.resumir(str(mj), "HEAD")
    import json

    out = json.loads((tmp_path / pm.HUELLA_JSON).read_text(encoding="utf-8"))
    assert [h["id"] for h in out["huecos_nuevos"]] == ["1"]
