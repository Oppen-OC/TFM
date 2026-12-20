"""Publica `main` como recorte de `develop`: solo borrados, nunca ediciones.

Este módulo guarda las funciones puras (qué entra, comprobaciones, huella).
"""

import fnmatch
import hashlib
import posixpath
import re
from collections.abc import Iterable

INCLUYE = (
    ".dvc/**", ".dvcignore", ".env.example", ".gitattributes", ".gitignore",
    ".github/workflows/ci.yml", "README.md", "pyproject.toml", "uv.lock",
    "dvc.yaml", "dvc.lock", "params.yaml",
    "data/*/.gitkeep", "data/raw/**/*.dvc", "models/.gitkeep", "models/*/.gitignore",
    "metrics/**", "figuras/shap/**",
    "src/project/*.py", "src/project/api/**", "src/project/services/**",
    "src/project/ui/**", "src/project/ingest/**",
    "src/project/analysis/__init__.py", "src/project/analysis/simulacion.py",
    "src/project/analysis/medir_tracking.py", "src/project/analysis/elegir_brazo.py",
    "src/project/analysis/auditar_supuestos.py", "src/project/analysis/medir_completitud.py",
    "tests/conftest.py", "tests/fixtures.json",
    "tests/test_api.py", "tests/test_completitud.py", "tests/test_config.py",
    "tests/test_etiquetado.py", "tests/test_explicar.py", "tests/test_features.py",
    "tests/test_ingest.py", "tests/test_mapmatching.py", "tests/test_modelo.py",
    "tests/test_persistencia.py", "tests/test_publicar_main.py", "tests/test_servicio.py",
    "tests/test_tracking.py", "tests/test_tracking_abscisa.py",
    "tests/test_tracking_fragmentacion.py", "tests/test_tracking_identidad.py",
    "tests/test_tracking_realismo.py", "tests/test_trafico.py", "tests/test_ui.py",
    "tests/test_vivo.py",
    ".claude/trampas/*.md", ".claude/tests/_md.py", ".claude/tests/test_trampas.py",
    "auditoria/mutar.py", "auditoria/catalogo.toml", "auditoria/sondas.py",
    "auditoria/escenarios.py", "auditoria/README.md", "auditoria/resultados/main.json",
    "docs/00_tema_y_alcance.md", "docs/01_viabilidad_fuentes_valencia.md",
    "docs/05_hallazgos_primera_captura.md", "docs/06_veredicto_capas_trafico.md",
    "docs/07_decisiones.md", "docs/09_gtfs_emt.md", "docs/11_auditoria_tests.md",
    "docs/bitacora/*.md", "scripts/publicar_main.py",
)  # fmt: skip

HUELLA_INCLUYE = (
    "src/",
    "tests/",
    "scripts/",
    ".claude/",
    "auditoria/",
    "pyproject.toml",
    "uv.lock",
)
HUELLA_EXCLUYE = ("auditoria/resultados/",)


def _casa(patron: list[str], ruta: list[str]) -> bool:
    if not patron:
        return not ruta
    if patron[0] == "**":
        return any(_casa(patron[1:], ruta[i:]) for i in range(len(ruta) + 1))
    return (
        bool(ruta)
        and fnmatch.fnmatchcase(ruta[0], patron[0])
        and _casa(patron[1:], ruta[1:])
    )


def incluido(ruta: str) -> bool:
    """`*` no cruza `/`; un segmento `**` casa con cero o más segmentos."""
    partes = ruta.split("/")
    return any(_casa(p.split("/"), partes) for p in INCLUYE)


def rutas_z(salida: bytes) -> list[str]:
    """Rutas de `git ... -z`, sin vacíos ni repetidas (un conflicto sale varias veces)."""
    rutas = (r.decode("utf-8") for r in salida.split(b"\0"))
    return list(dict.fromkeys(r for r in rutas if r))


def no_borrados(name_status: str) -> list[str]:
    """Líneas de `git diff --name-status` que no son un borrado."""
    lineas = name_status.splitlines()
    return [linea for linea in lineas if linea and not linea.startswith("D\t")]


def enlaces_rotos(texto: str, ruta_md: str, existentes: set[str]) -> list[str]:
    """Rutas resueltas de los enlaces relativos que no apuntan a nada incluido."""
    rotos = []
    for destino in re.findall(r"\]\(([^)\s]+)\)", texto):
        if destino.startswith(("http", "mailto:", "#")):
            continue
        ruta = posixpath.normpath(
            posixpath.join(posixpath.dirname(ruta_md), destino.split("#")[0])
        )
        dentro = ruta.rstrip("/") + "/"
        if ruta in existentes or any(e.startswith(dentro) for e in existentes):
            continue
        rotos.append(ruta)
    return rotos


def huella(entradas: Iterable[tuple[str, str]]) -> str:
    """sha256 de `"<blob> <ruta>"` ordenado, sobre lo que el modelo del README puede romper."""
    lineas = sorted(
        f"{blob} {ruta}\n"
        for ruta, blob in entradas
        if ruta.startswith(HUELLA_INCLUYE) and not ruta.startswith(HUELLA_EXCLUYE)
    )
    return hashlib.sha256("".join(lineas).encode()).hexdigest()
