# `main` para el tutor · plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** publicar en `main` una versión de `develop` con ficheros borrados y
ninguno editado, comprobada por la CI y por la auditoría de mutantes sobre su
propio árbol, con un README para el tutor.

**Architecture:** un script de la biblioteca estándar
(`scripts/publicar_main.py`) lleva la lista de inclusión. Fusiona `develop` en
`main` y borra lo que no entra. Después comprueba tres cosas: que la diferencia
son solo borrados, que el README no tiene enlaces rotos y que lo publicado es lo
auditado (huella). Primero hay un ensayo en una rama local temporal, que es lo
que se audita. La publicación real reutiliza ese resultado.

**Tech Stack:** Python 3.11 (solo stdlib en el script), git (worktrees), pytest,
ruff, `uv`. `auditoria/mutar.py` para los mutantes.

**Spec:** `docs/superpowers/specs/2026-12-20-main-para-el-tutor-design.md`

## Global Constraints

- `main` difiere de `develop` solo en borrados: `git diff --name-status develop main` solo da líneas `D`.
- Ni una edición en `src/` del pipeline: ni código ni dependencias de `dvc.yaml`. `dvc status` tiene que seguir limpio en `develop`.
- El README no menciona herramientas de IA, agentes ni Claude.
- No se tocan los cambios sin commitear del autor en el árbol de `develop` (`estudio/`, `.claude/examenes/`). Los commits se hacen en worktrees o con rutas explícitas.
- No hacer `git checkout` de `metrics/` en la copia con datos: trampa CRLF del #37 (memoria del proyecto).
- `git push` solo con el visto bueno explícito del autor: primero `develop`, después `main`.
- Mutantes nuevos: 246-249. Después, el siguiente libre es el 250.
- Windows + PowerShell; Git Bash disponible. Las rutas de git se leen siempre con `-z`.
- Toda cifra del README se verifica contra su fuente antes de escribirla (trampa 004).

## Review Focus

1. **Rutas con caracteres no ASCII o comillas en la salida de git.** Sin `-z`, git las entrecomilla y las escapa, y el filtro las excluiría en silencio. Se espera que se lean bien. Test: `test_rutas_z_decodifica_utf8_y_deduplica` (tarea 1).
2. **Enlace a un directorio o con ancla** (`src/project/`, `docs/07_decisiones.md#adr-011`). Se espera que sea válido si el directorio tiene algún fichero incluido o si el fichero existe. Tests: `test_enlace_a_directorio_y_con_ancla` (tarea 1).
3. **Publicar desde la rama equivocada o con el árbol sucio.** Se espera que el script se niegue sin tocar nada: código 1. Se comprueba en el humo de la tarea 3.
4. **Conflicto de contenido en un fichero incluido.** Imposible si `main` nunca edita; si aparece, se espera que el script aborte la fusión. Código 5, en la tarea 3.
5. **Un fichero nuevo en `develop` que encaja en un patrón comodín** (un test nuevo de un medidor). Lo detectan las comprobaciones de la CI en el ensayo (tarea 5): el test importaría un módulo que no está.

---

### Tarea 1: funciones puras del recorte y sus mutantes

**Rama:** `feat/main-para-el-tutor`, desde `develop` (43d1aec o posterior). Se trabaja en un worktree propio: `git worktree add ../tfm-feat -b feat/main-para-el-tutor develop` y después `uv sync` dentro. El árbol principal sigue en `develop` con los cambios del autor.

**Files:**
- Create: `scripts/publicar_main.py`
- Create: `tests/test_publicar_main.py`
- Modify: `auditoria/catalogo.toml` (mutantes 246-249, al final)
- Modify: `CLAUDE.md`, sección *Tests*: una viñeta para `test_publicar_main.py` con sus mutantes 246-249; «El siguiente libre es el 250».

**Interfaces:**
- Produces, en `scripts/publicar_main.py`:
  - `INCLUYE: tuple[str, ...]` (valor abajo).
  - `HUELLA_INCLUYE = ("src/", "tests/", "scripts/", ".claude/", "auditoria/", "pyproject.toml", "uv.lock")` y `HUELLA_EXCLUYE = ("auditoria/resultados/",)`.
  - `incluido(ruta: str) -> bool`.
  - `rutas_z(salida: bytes) -> list[str]`.
  - `no_borrados(name_status: str) -> list[str]`.
  - `enlaces_rotos(texto: str, ruta_md: str, existentes: set[str]) -> list[str]`.
  - `huella(entradas: Iterable[tuple[str, str]]) -> str`.

`INCLUYE`, tal cual:

```python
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
)
```

Los tests van con nombre propio, no con comodín. Así, un test nuevo de un medidor
no llega a `main` sin que alguien lo añada. Los comodines quedan para
directorios que son núcleo por definición. Sobre `develop` en 43d1aec esta lista
deja 267 ficheros dentro y 258 fuera, más los que añade este plan.

- [ ] **Paso 1: tests en rojo** en `tests/test_publicar_main.py`. Cargar el script con `importlib.util.spec_from_file_location("publicar_main", RAIZ / "scripts" / "publicar_main.py")`, como hace `.claude/tests/test_catalogo.py` con `mutar.py`.

```python
@pytest.mark.parametrize("ruta, esperado", [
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
])
def test_incluido(ruta, esperado): assert pm.incluido(ruta) is esperado

def test_un_asterisco_no_cruza_directorios():
    assert pm.incluido("src/project/analysis/medir_volumen.py") is False  # "src/project/*.py"

def test_rutas_z_decodifica_utf8_y_deduplica():
    assert pm.rutas_z("a.py\0docs/bitácora.md\0a.py\0".encode()) == ["a.py", "docs/bitácora.md"]
    assert pm.rutas_z(b"") == []

def test_no_borrados():
    assert pm.no_borrados("D\ta\nD\tb\n") == []
    assert pm.no_borrados("D\ta\nM\tb\nA\tc\n") == ["M\tb", "A\tc"]
    assert pm.no_borrados("") == []

def test_enlaces_rotos():
    existentes = {"docs/07_decisiones.md", "src/project/config.py",
                  "docs/bitacora/057-x.md"}
    texto = "[a](docs/07_decisiones.md) [b](CLAUDE.md) [c](https://x.org/y.md)"
    assert pm.enlaces_rotos(texto, "README.md", existentes) == ["CLAUDE.md"]
    assert pm.enlaces_rotos("[n](../../notebooks/EDA/x.ipynb) [v](../07_decisiones.md)",
                            "docs/bitacora/057-x.md", existentes) == ["notebooks/EDA/x.ipynb"]

def test_enlace_a_directorio_y_con_ancla():
    existentes = {"docs/07_decisiones.md", "src/project/config.py"}
    texto = "[d](src/project/) [e](docs/07_decisiones.md#adr-011) [f](#arriba)"
    assert pm.enlaces_rotos(texto, "README.md", existentes) == []

def test_huella():
    a = [("src/x.py", "1"), ("tests/t.py", "2"), ("README.md", "3"),
         ("auditoria/resultados/main.json", "4"), ("uv.lock", "5")]
    h = pm.huella(a)
    assert h == pm.huella(list(reversed(a)))                    # el orden no cuenta
    assert h == pm.huella(a[:2] + [("README.md", "9")] + a[3:])  # README fuera
    assert h == pm.huella(a[:3] + [("auditoria/resultados/main.json", "9")] + a[4:])
    assert h != pm.huella([("src/x.py", "9")] + a[1:])          # cambia un blob
    assert h != pm.huella(a[:4] + [("uv.lock", "9")])           # cambian las dependencias
```

- [ ] **Paso 2:** `uv run pytest tests/test_publicar_main.py -q`. Esperado: falla al cargar el módulo, porque aún no existe.
- [ ] **Paso 3: implementar** las cinco funciones. Comportamiento:
  - `incluido`: comparación segmento a segmento con `fnmatch.fnmatchcase`. Un segmento `**` casa con cero o más segmentos y `*` nunca cruza `/`.
  - `rutas_z`: separa por NUL, decodifica en UTF-8, quita vacíos y deduplica conservando el orden. Una ruta en conflicto sale varias veces en `ls-files`.
  - `enlaces_rotos`: enlaces `](destino)` relativos. Se ignoran los que empiezan por `http`, `mailto:` o `#`. Se quita el `#ancla`, se resuelve con `posixpath.normpath` contra el directorio de `ruta_md` y se da por bueno si es un fichero de `existentes` o el prefijo de alguno (directorio). Devuelve las rutas resueltas, en orden de aparición.
  - `huella`: sha256 de las líneas `"<blob> <ruta>\n"` ordenadas. Entran las rutas que empiezan por `HUELLA_INCLUYE` y no por `HUELLA_EXCLUYE`.
- [ ] **Paso 4:** `uv run pytest tests/test_publicar_main.py -q`. Esperado: todo verde.
- [ ] **Paso 5: mutantes 246-249** en `auditoria/catalogo.toml`, con el formato de las entradas vecinas: `capa = "pipeline"`, `fichero = "scripts/publicar_main.py"`. `buscar` y `reemplazar` se escriben sobre el código real:
  - 246: `no_borrados` devuelve siempre `[]`. Detector: `test_no_borrados`.
  - 247: `**` casa con exactamente un segmento. Detector: `test_incluido`.
  - 248: `huella` ignora el blob. Detector: `test_huella`.
  - 249: `enlaces_rotos` no comprueba `existentes`. Detector: `test_enlaces_rotos`.
- [ ] **Paso 6:** `uv run ruff format . && uv run ruff check .`, `uv run pytest -q` y `uv run pytest .claude/tests -q`. Esperado: verde, con 5 xfailed como hoy. `test_catalogo` exige que cada `buscar` salga una sola vez.
- [ ] **Paso 7: commit.** Va antes que la auditoría, porque `mutar.py` audita `HEAD` y se niega con `src/` o `tests/` sucios:

```bash
git add scripts/publicar_main.py tests/test_publicar_main.py auditoria/catalogo.toml CLAUDE.md
git commit -m "feat(publicar): lista de inclusión de main y sus comprobaciones puras; mutantes 246-249"
```

- [ ] **Paso 8:** `uv run python auditoria/mutar.py --solo 246 247 248 249`. Esperado: los cuatro `detectado` y los controles bien. Commitea el `auditoria/resultados/mutantes_<rev>.json` que escribe: `chore(auditoria): mutantes 246-249 detectados sobre <rev>`.

### Tarea 2: `mutar.py --permitir-ausentes`

**Files:**
- Modify: `auditoria/mutar.py`: función nueva, opción nueva y su uso en `main`.
- Test: `.claude/tests/test_catalogo.py`.
- Modify: `CLAUDE.md`, *Comandos*: una línea `uv run python auditoria/mutar.py --permitir-ausentes   # sobre el árbol recortado de main`.

**Interfaces:**
- Produces: `ausentes(catalogo: list[dict], raiz: Path) -> list[dict]`, los mutantes cuyo `fichero` no existe bajo `raiz`. Opción de línea de comandos `--permitir-ausentes` (por defecto, apagada).

Por qué va detrás de una opción: en `develop`, un fichero que desaparece por un
renombrado tiene que seguir parando la auditoría con código 4 (issue #11,
bitácora 067). Solo en el árbol de `main` la ausencia es esperada.

- [ ] **Paso 1: test en rojo** en `.claude/tests/test_catalogo.py`:

```python
def test_ausentes_separa_los_mutantes_sin_fichero(tmp_path):
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    cat = [{"id": "1", "fichero": "a.py", "buscar": "x = 1"},
           {"id": "2", "fichero": "b.py", "buscar": "y"}]
    assert [m["id"] for m in mutar.ausentes(cat, tmp_path)] == ["2"]
```

- [ ] **Paso 2:** `uv run pytest .claude/tests/test_catalogo.py -q`. Esperado: `AttributeError` en `ausentes`.
- [ ] **Paso 3: implementar** `ausentes`. En `main(solo, permitir_ausentes=False)`: con la opción encendida, antes de `invalidos`, se sacan del catálogo los ausentes y cada uno entra en `resultados` como `{"id", "nombre", "fichero", "veredicto": "ausente"}`. Con la opción apagada, nada cambia. La cabecera del módulo documenta la opción.
- [ ] **Paso 4:** `uv run pytest .claude/tests -q`. Esperado: verde.
- [ ] **Paso 5: commit** `feat(auditoria): --permitir-ausentes para auditar el árbol recortado de main`.

### Tarea 3: subcomandos del script y prueba de humo

**Files:**
- Modify: `scripts/publicar_main.py`: `main(argv: list[str] | None = None) -> int` con tres subcomandos.
- Modify: `CLAUDE.md`, *Comandos*: una línea por subcomando.

**Interfaces:**
- Consumes: todo lo de la tarea 1, y `ausentes` y el formato del JSON de `mutar.py` (tarea 2).
- Produces:
  - `uv run python scripts/publicar_main.py lista [--rev develop]` imprime, agrupados por directorio de primer nivel y con su recuento, los ficheros que entran y los que salen. Sale con 0.
  - `uv run python scripts/publicar_main.py publicar [--ensayo] [--desde develop]`, códigos de salida:
    - 0: hecho;
    - 1: precondición (rama, árbol sucio, `--desde` sin fusionar);
    - 2: hay líneas que no son `D`;
    - 3: enlace roto en `README.md`;
    - 4: huella distinta o falta `auditoria/resultados/main.json`;
    - 5: quedan conflictos.
  - `uv run python scripts/publicar_main.py resumir <mutantes.json> [--rev HEAD]` escribe `auditoria/resultados/main.json`:

```json
{"rev": "<sha corto auditado>", "desde": "develop@<sha corto>", "huella": "<sha256>",
 "completo": true,
 "recuento": {"detectado": 0, "hueco": 0, "equivalente": 0, "invalido": 0, "ausente": 0},
 "huecos_nuevos": [{"id": "", "nombre": "", "detector": []}],
 "invalidos": [], "ausentes": [], "mutantes": []}
```

Funcionamiento de `publicar`:
1. **Precondiciones.** La rama es `main`, salvo con `--ensayo`, que acepta cualquier rama menos `develop`. `git status --porcelain` está vacío.
2. `git merge --no-ff --no-commit <desde>`; con conflictos, sigue.
3. `git rm -q -f` de cada ruta de `git ls-files -z` que no pase `incluido`.
4. Se para con código 5 si `git diff --name-only -z --diff-filter=U` no está vacío, y deshace la fusión con `git merge --abort`.
5. Se para con código 2 si `no_borrados(git diff --cached --name-status <desde>)` da algo.
6. Se para con código 3 si hay enlaces rotos en `README.md`. Los de los demás `.md` que entran se imprimen como «aviso».
7. **Huella**, salvo con `--ensayo`: se lee `git show :auditoria/resultados/main.json` y se compara su `huella` con `huella()` sobre `git ls-files -s -z`. Si difiere, o el fichero falta, se para con código 4.
8. `git commit -m "publica <desde>@<sha corto> en main"`. No empuja.

En los códigos 2-5 deshace la fusión con `git merge --abort`.

En `resumir`:
- `huella` se calcula sobre `git ls-tree -r -z <rev>`;
- `desde` sale de `git rev-parse --short <rev>^2`;
- `huecos_nuevos` son los `hueco` cuyo mutante tiene `detector` no vacío en `catalogo.toml`. Los de detector vacío ya eran huecos previstos.

- [ ] **Paso 1: humo de `lista`** en el worktree de la rama: `uv run python scripts/publicar_main.py lista`. Esperado: unos 270 dentro y unos 258 fuera. Ningún `src/project/analysis/` salvo los cinco y su `__init__.py`.
- [ ] **Paso 2: humo de `publicar --ensayo`**, en un worktree desechable. El script solo usa la biblioteca estándar, así que se lanza con `python` y la ruta del worktree de la rama, con el directorio de trabajo en el de humo:

```bash
git worktree add ../tfm-humo -b humo-main main
cd ../tfm-humo
python ../tfm-feat/scripts/publicar_main.py publicar --ensayo --desde feat/main-para-el-tutor
```

  Esperado: código 0, un commit nuevo, y `git diff --name-status feat/main-para-el-tutor HEAD` solo con `D`.
- [ ] **Paso 3: humo de los rechazos:**
  - En `../tfm-feat`, sin `--ensayo`, la rama no es `main`: sale con 1 sin tocar nada.
  - Con un fichero sucio en `../tfm-humo`: sale con 1.
  - Conflicto de contenido. En `../tfm-humo`, `git reset --hard main`; edita `pyproject.toml` y commitea; lanza `publicar --ensayo --desde feat/main-para-el-tutor`. Esperado: sale con 5, y después `git status` limpio y sin fusión a medias.
- [ ] **Paso 4: limpiar.** `git worktree remove ../tfm-humo` y `git branch -D humo-main`.
- [ ] **Paso 5:** `uv run ruff format . && uv run ruff check .` y `uv run pytest -q`: verde.
- [ ] **Paso 6: commit** `feat(publicar): subcomandos lista, publicar y resumir`.

**Puesto de control del autor:** se le enseña la salida de `lista` completa y se
espera su visto bueno a lo que entra y lo que sale. Si quiere cambios, se tocan
`INCLUYE` y `test_incluido` antes de seguir.

### Tarea 4: README para el tutor y guion de la demo aparte

**Files:**
- Modify: `README.md`, reescrito entero.
- Create: `docs/13_guion_demo.md`, que se queda fuera de `main`.
- Modify: `CLAUDE.md`, *Estado*, demo en vivo: «guion en `README.md`» pasa a «guion en `docs/13_guion_demo.md`».

**Interfaces:**
- Consumes: la tarea 1, para comprobar los enlaces.

**Pasos:**

- [ ] **Paso 1: mover el guion.** Los pasos 1-5 de «Demo en vivo por parada» del README actual (líneas 159-242) pasan tal cual a `docs/13_guion_demo.md`, con un título y una línea de contexto. En el README, la demo se queda en un párrafo: qué hace, que **es una demo y no un resultado**, sus endpoints, y un enlace absoluto `https://github.com/Oppen-OC/TFM/blob/develop/docs/13_guion_demo.md`.

- [ ] **Paso 2: escribir el README.** Las secciones y el orden son los del diseño, apartado *README*. Las cifras salen de esta tabla. Verifica cada una con su fuente antes de escribirla: el comando es leer la clave con `python -c "import json; ..."`. Si una no cuadra, para y repórtalo.

| Afirmación | Fuente | Valor al 20/12 |
|---|---|---|
| v2 frente al listón (persistencia del tramo), *h* = 5, prueba | `metrics/horizontes/h5/eval.json` → `global.modelo_menos_remuestreando_dias.persistencia_tramo` | −3,37 s, IC por días [−3,77, −2,92]; MAE 55,04 frente a 58,41 s |
| Capa 192, primaria, *h* = 5 | `metrics/horizontes/h5/trafico.json` → `con_sensor` | −0,13 s, IC por días [−0,30, +0,01]; control `sin_sensor` −0,12 s |
| Donde se veía congestión | mismo fichero → `con_congestion_observada` (relativa) y `filas` / `conjunto.filas` | −4,95 %; 12.426 de 383.836 filas (3,2 %) |
| Antelación en la prueba | `metrics/horizontes/h{2,3,5,10}/eval.json` → `global`, modelo frente a `persistencia_tramo` | −5,3 %, −5,6 %, −5,8 % y −6,1 % |
| Antelación en validación | bitácora 047 | −2,9 % a −4,2 % («3-4 %») |
| Días de la prueba | `metrics/trafico.json` → `dias`, `prueba` | 12 días, 07-19/10, sin el 13/10 (trampa 018) |
| Pliegue al viaje siguiente | bitácora 038, #21 | 3-4 % de los viajes; el 52 % de los que salen con más de 5 min de retraso |
| Horario de verano | bitácora 037, #33 | 10,9 % del entrenamiento |
| Volumen | `metrics/prepare.json` → `dias`, `posiciones`, `pasos`; bitácora 056 | 121 días, 29,5 M posiciones, 3,12 M pasos; 32 M de filas en 57 días |
| Pipeline al día | #37; `uv run dvc status` en la copia con datos | `Data and pipelines are up to date.` en `develop@<sha>`, con la fecha |
| Tests | salida de `uv run pytest` en el ensayo (tarea 5) | se rellena en la tarea 6 |
| Auditoría de mutantes | `auditoria/resultados/main.json` | se rellena en la tarea 6 |

  Si el README cita el «3-4 %» de antelación, tiene que decir que es la validación, y que en la prueba sale un 5-6 %. `CLAUDE.md` (*Estado*) da hoy el 3-4 % sin decir de qué población sale. Si es una mezcla, corrige esa frase en este mismo commit y cítalo en el mensaje.

  Las dos filas que dependen de la tarea 5 se escriben como `<!-- tarea 6: ... -->`, con el texto alrededor ya redactado.

  El apartado de datos cuenta lo que las fuentes hacen mal con las trampas 001, 002, 018 y 023 (y la 014 si cabe), cada una con la cifra de su ficha tal cual, y enlaza `.claude/trampas/README.md`, `docs/bitacora/README.md`, `docs/01_viabilidad_fuentes_valencia.md` y `docs/05_hallazgos_primera_captura.md`. Es lo que el autor quiere que el tutor lea: viabilidad, tratamiento del dato, problemas de la API y resultado.

  Tres requisitos más:
  - Sin mencionar herramientas de IA ni agentes.
  - El apartado de ramas dice que algunas referencias apuntan a material que solo está en `develop`.
  - Los enlaces relativos solo pueden apuntar a ficheros de `INCLUYE`.

- [ ] **Paso 3: comprobar los enlaces:**

```bash
uv run python -c "import importlib.util as u,pathlib as p; s=u.spec_from_file_location('pm','scripts/publicar_main.py'); m=u.module_from_spec(s); s.loader.exec_module(m); import subprocess as sp; ex={r for r in m.rutas_z(sp.run(['git','ls-files','-z'],capture_output=True).stdout) if m.incluido(r)}; print(m.enlaces_rotos(p.Path('README.md').read_text(encoding='utf-8'),'README.md',ex))"
```

  Esperado: `[]`.

- [ ] **Paso 4:** `uv run pytest .claude/tests -q`. Esperado: verde. `test_memoria` comprueba las rutas citadas en `docs/13_guion_demo.md` y en `CLAUDE.md`.
- [ ] **Paso 5: commit** `docs(readme): README para el tutor; el guion de la demo pasa a docs/13`.

### Tarea 5: cierre de la rama y ensayo auditado

- [ ] **Paso 1:** skill `pre-merge` sobre `feat/main-para-el-tutor`. Después, `git merge --no-ff feat/main-para-el-tutor` en el árbol principal, que está en `develop`. Los cambios sin commitear del autor (`estudio/`, `.claude/examenes/`) no comparten fichero con la rama. Si git se niega a fusionar, para y pregunta: nada de `stash` ni `checkout` sobre ellos. Comprueba que `uv run dvc status` sigue `Data and pipelines are up to date.`: el recorte no toca dependencias. Borra después `../tfm-feat` y la rama local.
- [ ] **Paso 2: ensayo.** `git worktree add ../tfm-ensayo -b ensayo-main main`. Dentro de `../tfm-ensayo`, `python ../TFM/scripts/publicar_main.py publicar --ensayo --desde develop`. Esperado: código 0 y solo `D`. Anota los avisos de enlaces de los `.md` que no son el README.
- [ ] **Paso 3: comprobaciones de la CI** en `../tfm-ensayo`: `uv sync --frozen`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run pytest -q` y `uv run pytest .claude/tests -q`. Esperado: todo verde. Anota el recuento de passed y xfailed para el README.
- [ ] **Paso 4: auditoría**, unas 8 h. En `../tfm-ensayo`, en segundo plano: `uv run python auditoria/mutar.py --permitir-ausentes`. Esperado:
  - `completo: true`;
  - 26 `ausente` (`dashboard_ingesta`, `medir_asignacion`, `medir_soporte`, `medir_marcador_vivo`);
  - 0 `invalido`.
- [ ] **Paso 5: resumen.** `uv run python scripts/publicar_main.py resumir auditoria/resultados/mutantes_<rev>.json`. Revisa `huecos_nuevos`:
  - Si alguno es la guardia de una trampa (su id sale en una ficha, o su detector es el `test:` de una), **para** y repórtalo al autor: el fallo también está en `develop`.
  - Si no, se declara en el README.

### Tarea 6: el resultado a `develop`

- [ ] **Paso 1:** copia el `main.json` del worktree de ensayo (en `auditoria/resultados/`) y `mutantes_<rev>.json` a `auditoria/resultados/` de `develop`.
- [ ] **Paso 2:** rellena en el README las dos marcas de la tarea 4 con el recuento de tests del ensayo y el de `main.json`: detectados sobre los mutantes en `main`, huecos previstos, huecos nuevos y ausentes, con el SHA corto de `desde`.
- [ ] **Paso 3: commit** en `develop`, con rutas explícitas: `chore(auditoria): mutantes sobre el árbol de main; cifras en el README`. Entre `desde` y este commit no puede haber cambios en las rutas de la huella. Si los hay, la publicación se para con código 4 y la auditoría se repite.

### Tarea 7: publicación

- [ ] **Paso 1:** `git worktree add ../tfm-main main`. Dentro, `python ../TFM/scripts/publicar_main.py publicar --desde develop`, sin `--ensayo`. Esperado: código 0, con la huella coincidiendo.
- [ ] **Paso 2:** las mismas comprobaciones de la CI que en la tarea 5, paso 3, en `../tfm-main`.
- [ ] **Paso 3:** enséñale al autor `git diff --stat develop main` (solo borrados), `git log --oneline -3 main` y el README tal como queda. **Para y espera su visto bueno.**
- [ ] **Paso 4:** con su visto bueno, `git push origin develop` y después `git push origin main`. Comprueba con `gh run list --branch main --limit 1` que la CI termina en `success`.
- [ ] **Paso 5: limpiar.** `git worktree remove ../tfm-ensayo` y `../tfm-main`, y `git branch -D ensayo-main`. La huella de `main.json` ya no depende de esa rama.
- [ ] **Paso 6:** ofrece `/examen scripts/publicar_main.py` y fichar en la bitácora el resultado de la auditoría completa. Es la primera desde el 17/09.
