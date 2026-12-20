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
