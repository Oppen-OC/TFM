"""Publica `main` como recorte de `develop`: solo borrados, nunca ediciones.

Las funciones puras (qué entra, comprobaciones, huella) van arriba; los
subcomandos `lista`, `publicar` y `resumir`, abajo. Solo biblioteca estándar.
"""

import argparse
import fnmatch
import hashlib
import json
import os
import posixpath
import re
import subprocess
import sys
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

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
    "params.yaml",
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


# --- git y subcomandos ---------------------------------------------------------

HUELLA_JSON = "auditoria/resultados/main.json"
VEREDICTOS = ("detectado", "hueco", "equivalente", "invalido", "ausente")


def _git(*args: str, check: bool = True) -> bytes:
    r = subprocess.run(["git", *args], capture_output=True)
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(args)}: {r.stderr.decode(errors='replace')}")
    return r.stdout


def _txt(*args: str, check: bool = True) -> str:
    return _git(*args, check=check).decode("utf-8").strip()


def _entradas(salida: bytes, col_blob: int) -> list[tuple[str, str]]:
    """(ruta, blob) de `ls-files -s -z` (blob en la columna 1) o `ls-tree -r -z` (en la 2)."""
    res = []
    for e in salida.split(b"\0"):
        if e:
            cab, ruta = e.decode("utf-8").split("\t", 1)
            res.append((ruta, cab.split()[col_blob]))
    return res


def lista(rev: str) -> int:
    _raiz()
    rutas = rutas_z(_git("ls-tree", "-r", "-z", "--name-only", rev))
    for titulo, entra in (("ENTRAN", True), ("SALEN", False)):
        grupos = defaultdict(list)
        for r in rutas:
            if incluido(r) == entra:
                grupos[r.split("/")[0] if "/" in r else "."].append(r)
        print(f"== {titulo}: {sum(map(len, grupos.values()))} ficheros ==")
        for d in sorted(grupos):
            print(f"-- {d} ({len(grupos[d])})")
            for r in sorted(grupos[d]):
                print(f"   {r}")
    return 0


def _raiz() -> None:
    """Trabaja siempre desde la raíz del repo: `git rm` y las rutas son relativas a ella."""
    os.chdir(_txt("rev-parse", "--show-toplevel"))


def _salir(codigo: int, msg: str) -> int:
    print(msg)
    if codigo > 1:
        _git("merge", "--abort", check=False)
    return codigo


def rama_valida(rama: str, ensayo: bool) -> bool:
    """Publicar de verdad, solo en main; el ensayo (sin huella), en cualquiera menos main y develop."""
    return rama != "develop" and (rama != "main") == ensayo


def publicar(ensayo: bool, desde: str) -> int:
    _raiz()
    rama = _txt("branch", "--show-current")
    if not rama_valida(rama, ensayo):
        return _salir(
            1,
            f"rama {rama!r}: publicar exige main; --ensayo, otra rama que no sea main ni develop",
        )
    if _txt("status", "--porcelain"):
        return _salir(1, "el árbol tiene cambios sin commitear")
    if subprocess.run(
        ["git", "rev-parse", "-q", "--verify", f"{desde}^{{commit}}"],
        capture_output=True,
    ).returncode:
        return _salir(1, f"--desde {desde!r} no resuelve a un commit")
    if (
        subprocess.run(["git", "merge-base", "--is-ancestor", desde, "HEAD"]).returncode
        == 0
    ):
        return _salir(1, f"{desde} ya está fusionado en HEAD: nada que publicar")
    corto = _txt("rev-parse", "--short", desde)

    r = subprocess.run(
        ["git", "merge", "--no-ff", "--no-commit", "-X", "no-renames", desde],
        capture_output=True,
    )
    # 1 = conflictos; otro = fusión rechazada. Sin MERGE_HEAD no hay fusión en curso.
    if (
        r.returncode not in (0, 1)
        or subprocess.run(
            ["git", "rev-parse", "-q", "--verify", "MERGE_HEAD"], capture_output=True
        ).returncode
    ):
        return _salir(5, "git rechazó la fusión: " + r.stderr.decode(errors="replace"))
    try:
        return _tras_fusion(ensayo, desde, corto)
    except BaseException:  # nunca dejar la fusión a medias
        _git("merge", "--abort", check=False)
        raise


def _tras_fusion(ensayo: bool, desde: str, corto: str) -> int:
    todas = rutas_z(_git("ls-files", "-z"))
    sobran = [r for r in todas if not incluido(r)]
    for i in range(0, len(sobran), 100):
        _git("rm", "-q", "-f", "--", *sobran[i : i + 100])

    if rutas_z(_git("diff", "--name-only", "-z", "--diff-filter=U")):
        return _salir(5, "quedan conflictos tras la fusión")
    if malos := no_borrados(_txt("diff", "--cached", "--name-status", desde)):
        return _salir(2, "líneas que no son borrados:\n" + "\n".join(malos))

    existentes = set(rutas_z(_git("ls-files", "-z")))
    hay_roto = False
    for md in sorted(r for r in existentes if r.endswith(".md")):
        texto = _git("show", f":{md}").decode("utf-8")
        for roto in enlaces_rotos(texto, md, existentes):
            if md == "README.md":
                hay_roto = True
                print(f"enlace roto en README.md: {roto}")
            else:
                print(f"aviso: enlace roto en {md}: {roto}")
    if hay_roto:
        return _salir(3, "README.md tiene enlaces rotos")

    if not ensayo:
        r = subprocess.run(["git", "show", f":{HUELLA_JSON}"], capture_output=True)
        if r.returncode:
            return _salir(4, f"falta {HUELLA_JSON}")
        try:
            esperada = json.loads(r.stdout).get("huella")
        except (ValueError, AttributeError):
            return _salir(4, f"{HUELLA_JSON} no es un JSON con huella")
        real = huella(_entradas(_git("ls-files", "-s", "-z"), 1))
        if esperada != real:
            return _salir(4, f"huella distinta: {esperada} != {real}")

    _git("commit", "-q", "-m", f"publica {desde}@{corto} en main")
    print(f"publicado {desde}@{corto}")
    return 0


def huecos_nuevos(ms: list[dict], detector: dict[str, list[str]]) -> list[dict]:
    """Detectores perdidos: con detector en el catálogo y sin caer, o sin caer el esperado.

    `mutar.py` solo da `hueco` si cambian las sondas; con `sondas = []` un mutante que
    ya nadie detecta sale `equivalente`, de modo que aquí cuentan ambos.
    """
    return [
        {"id": m["id"], "nombre": m["nombre"], "detector": detector.get(m["id"], [])}
        for m in ms
        if m["veredicto"] != "ausente"
        and (
            (detector.get(m["id"]) and m["veredicto"] != "detectado")
            or m.get("esperado_cae") is False
            or m.get("guardia_ficha_cae") is False
        )
    ]


def resumir(mutantes: str, rev: str) -> int:
    import tomllib  # 3.11+; el resto del script corre en 3.10

    _raiz()
    datos = json.loads(Path(mutantes).read_text(encoding="utf-8"))
    catalogo = tomllib.loads(
        Path("auditoria/catalogo.toml").read_text(encoding="utf-8")
    )
    detector = {m["id"]: m.get("detector", []) for m in catalogo["mutante"]}
    ms = datos["mutantes"]
    recuento = {v: sum(m["veredicto"] == v for m in ms) for v in VEREDICTOS}
    ids = lambda v: [m["id"] for m in ms if m["veredicto"] == v]  # noqa: E731
    salida = {
        "rev": _txt("rev-parse", "--short", rev),
        "desde": "develop@" + _txt("rev-parse", "--short", f"{rev}^2"),
        "huella": huella(_entradas(_git("ls-tree", "-r", "-z", rev), 2)),
        "completo": bool(datos.get("completo")) and not datos.get("solo"),
        "recuento": recuento,
        "huecos_nuevos": huecos_nuevos(ms, detector),
        "invalidos": ids("invalido"),
        "ausentes": ids("ausente"),
        "mutantes": ms,
    }
    destino = Path(HUELLA_JSON)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"escrito {destino}: {recuento}")
    return 0


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(
        encoding="utf-8"
    )  # rutas con tilde, también en consolas cp1252
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("lista", help="qué entra y qué sale")
    s.add_argument("--rev", default="develop")
    s = sub.add_parser("publicar", help="fusiona desde develop y recorta")
    s.add_argument("--ensayo", action="store_true")
    s.add_argument("--desde", default="develop")
    s = sub.add_parser("resumir", help="escribe auditoria/resultados/main.json")
    s.add_argument("mutantes")
    s.add_argument("--rev", default="HEAD")
    a = p.parse_args(argv)
    if a.cmd == "lista":
        return lista(a.rev)
    if a.cmd == "publicar":
        return publicar(a.ensayo, a.desde)
    return resumir(a.mutantes, a.rev)


if __name__ == "__main__":
    raise SystemExit(main())
