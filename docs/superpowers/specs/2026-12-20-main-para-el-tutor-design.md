# `main` para el tutor: versión reducida y comprobada

Fecha: 2026-12-20 · Estado: borrador para aprobar

## Intención

El autor lleva tiempo sin hablar con su tutor. Le enviará un correo con los
hallazgos y los logros principales, y un enlace a una versión del proyecto que
pueda leer en GitHub. Después habrá una reunión en la que el autor la explique y
justifique en qué difiere de `develop`.

`main` tiene que servir para eso. Que el tutor entienda en una lectura qué se ha
construido y qué resultado hay, y que vea que la base es sólida: que lo que está
en `main` funciona y que lo que afirma está comprobado.

Hoy `main` se quedó en 535d133 (31/08), 345 commits por detrás de `develop`, y
`develop` tiene 524 ficheros, la mayoría material de trabajo.

## Objetivos

1. `main` contiene la cadena entera que responde a la pregunta de investigación:
   captura, identidad del vehículo, etiqueta de retraso, variables, modelo,
   evaluación contra los listones, servido por API y demo en vivo.
2. Todo lo que hay en `main` está comprobado. La CI pasa sobre su árbol. La
   auditoría de mutantes se ha ejecutado sobre ese mismo árbol. Cada cifra del
   README sale de `metrics/` o de una entrada de la bitácora que está en `main`.
3. La diferencia con `develop` se enseña con un comando y se explica con una
   regla: `main` es `develop` con ficheros borrados, ni uno editado.
4. Un README que el tutor lee primero: qué es, qué resultado hay, cómo está
   comprobado, qué limitaciones se conocen y qué queda solo en `develop`.

## No-objetivos

- No se cambia código ni resultados. Ninguna cifra nueva, ningún reentrenamiento.
- La segunda prueba con noviembre y diciembre (#38) queda aparcada.
- No se arreglan #20 ni #21: cambiarían las etiquetas después de haber usado la
  prueba, y el ADR-021 la reserva para usarse una sola vez.
- No se redacta aquí el correo al tutor; si hace falta, es un encargo aparte.
- Ni memoria ni Quarto.
- No se reescribe la historia de git ni se editan ficheros para borrar el rastro
  del flujo de trabajo (decisión del autor, 20/12).

## Anti-objetivos

Lo que haría fracasar el trabajo aunque `main` se publicase:

- que `main` difiera de `develop` en algo que no sea un borrado;
- que el README dé una cifra que no se pueda rastrear hasta un fichero de `main`;
- que la CI quede en rojo en `main`, o que un test de `main` importe algo que se
  borró;
- que el README presente la demo en vivo o el resultado de la capa 192 como algo
  que no son (la demo no es un resultado; la 192 no aporta).

## Decisiones del autor

- **Opción A.** `main` = `develop`, con toda su historia, más el recorte. Se
  descartó la foto sin historia (B), porque la diferencia ya no se enseña con un
  `git diff` y un único commit parece código volcado de golpe. También se
  descartó `develop` entero con una guía de lectura, porque no es reducida.
- **Andamiaje fuera.** `CLAUDE.md`, `.claude/agents`, `.claude/commands`,
  `.claude/skills`, `.claude/plans`, `.claude/examenes`, `.claude/settings.json`
  y los tests de andamiaje salvo el de las trampas.
- **Las trampas se quedan.** `.claude/trampas/` con
  `.claude/tests/test_trampas.py` y su `_md.py`. El registro de bugs silenciosos
  con guardia es contenido del TFM.
- **El README no menciona herramientas de IA ni agentes.** El flujo de trabajo,
  si acaso, irá en la memoria más adelante. El autor sabe que el rastro sigue
  visible en `main`: 304 de 360 commits llevan una línea de coautor, 14
  comentarios citan `CLAUDE.md` y la carpeta se llama `.claude/`. Lo acepta.
- **La demo en vivo entra**, marcada como demo. Se hizo para enseñársela al tutor
  y tiene tests (#14 cerrado).

## Regla del recorte

`main` se define por una **lista de inclusión**, no de exclusión: un fichero
nuevo en `develop` no llega a `main` sin que alguien lo añada a la lista.

Un fichero entra si cumple alguna de estas condiciones:

1. lo usan `dvc repro` o el servido: código de `src/project/` salvo `analysis/`,
   `dvc.yaml`, `dvc.lock`, `params.yaml`, los punteros `.dvc` del GTFS, `.dvc/`,
   y los resultados que el pipeline versiona en git (`metrics/**`,
   `figuras/shap/**`, `models/*/.gitignore`);
2. lo necesita un test que entra. Por eso entran cinco módulos de `analysis/`:
   `simulacion` y `medir_tracking` (`conftest.py` y el tracker), `elegir_brazo`
   (`test_modelo`), `auditar_supuestos` (`test_tracking_realismo`, `sondas.py`) y
   `medir_completitud`, más `analysis/__init__.py`;
3. es un test que vigila un módulo que entra, o la guardia que cita una trampa.
   `test_completitud` entra por esta vía: guarda la trampa 018, la que sacó el
   13/10 de la prueba;
4. hace falta para comprobar lo anterior: `pyproject.toml`, `uv.lock`, la CI,
   `.gitattributes`, `.gitignore`, `.env.example`, y de `auditoria/` solo
   `mutar.py`, `catalogo.toml`, `sondas.py`, `escenarios.py` y `README.md`;
5. es documentación que sostiene lo que se afirma: `README.md`, `docs/00`,
   `docs/01`, `docs/05`, `docs/06`, `docs/07`, `docs/09`, `docs/11` (la
   auditoría de los tests; la citan 10 ficheros que entran, entre ellos el
   ADR-011, cuatro trampas y dos tests), `docs/bitacora/**` y
   `.claude/trampas/**`;
6. el resultado de la auditoría de mutantes sobre el árbol de `main` (abajo).

**Queda solo en `develop`:**
- los otros medidores de `analysis/` y sus tests (`test_dashboard`,
  `test_diagnose`, `test_medir_asignacion`, `test_medir_marcador`,
  `test_medir_soporte`);
- `auditoria/resultados/` anteriores, `banco_tracker.py` y `candidatos_coste.py`;
- `notebooks/`, `dashboard/`, `deploy_pi/`, `scripts/supervisar.*` y `estudio/`;
- `docs/superpowers/`, `docs/02`, `docs/03`, `docs/04`, `docs/12_*` y
  `docs/fig_*`;
- el andamiaje de `.claude/` y `CLAUDE.md`;
- `Dockerfile`, `docker-compose.yml`, `run.sh` y `.vscode/`: no hay prueba de
  que funcionen hoy.

La lista exacta la cierra el constructor con estas reglas. Ante la duda, fuera.
El plan enseña al autor la lista completa de lo que entra y de lo que sale,
para que la apruebe antes del ensayo.

Las referencias en texto a ficheros que se quedan en `develop` (los comentarios
que citan `CLAUDE.md`, enlaces de la bitácora a notebooks) no se pueden arreglar
sin editar, y se aceptan. El script las lista como aviso, y el apartado de ramas
del README dice que algunas referencias apuntan a material de `develop`.

## Mecanismo

Un script en `develop` (`scripts/publicar_main.py`, solo con la biblioteca
estándar) lleva la lista de inclusión y hace cada publicación. Corre en un
worktree propio de `main`, sin datos: ni el ensayo ni la publicación necesitan
`data/`. El árbol de trabajo de `develop`, con los cambios sin commitear del
autor, no se toca.

1. comprueba que se está en `main`, con el árbol limpio y `develop` al día;
2. `git merge --no-ff --no-commit develop`;
3. `git rm` de todo fichero del índice que no esté en la lista. En las
   publicaciones siguientes, esto resuelve también los conflictos de borrado
   frente a modificación, que serán los únicos posibles porque `main` nunca
   edita;
4. **se detiene** si `git diff --cached --name-status develop` da una línea que
   no sea `D`;
5. **se detiene** si un enlace relativo del `README.md` apunta a un fichero que
   no está; en el resto de `.md` que entran, el enlace roto se lista como aviso;
6. hace el commit («publica develop@SHA en main») y **no empuja**.

Cada publicación es un único commit de fusión que contiene el recorte. En la
reunión, `git diff --stat develop main` enseña la diferencia completa: solo
borrados. El script entra en `main` como un fichero más.

## Qué significa «comprobada»

Sobre el árbol recortado, antes de empujar:

- `uv sync --frozen`, `ruff check`, `ruff format --check`, `uv run pytest` y
  `uv run pytest .claude/tests`: lo mismo que la CI;
- la **auditoría de mutantes** con `auditoria/mutar.py`. La completa no se
  ejecuta desde el 17/09 (bitácora 067): unas 8 h, una noche. 26 de las 246
  entradas del catálogo apuntan a ficheros que no estarán en `main`. El informe separa tres
  grupos:
  - **fuera de `main`**: el fichero que mutan no está; se excluyen y se cuentan;
  - **`invalido` de verdad**: el `buscar` ya no sale una sola vez (bitácora 067);
  - **`hueco` en `main`**: la mutación se aplica y ningún test de `main` cae,
    porque el que la detectaba se quedó en `develop`.

  Lo último es un hallazgo y se declara: esa invariante no está vigilada en
  `main`.

  Según el campo `detector` del catálogo, no se espera ningún hueco por el
  recorte: ningún mutante sobre un fichero de `main` tiene sus detectores solo
  en tests que salen. Si aparece alguno:
  - si es la guardia de una trampa, se para y se investiga antes de publicar,
    porque el fallo también está en `develop`;
  - si no, se declara y se publica.

  `mutar.py` se niega hoy a correr si hay entradas `invalido`, y un fichero
  ausente cuenta como tal. Se le añade en `develop` una clase «ausente» para
  esas entradas.

Orden, porque el resultado de la auditoría tiene que llegar a `main` sin que
`main` edite nada:

1. en `develop`: script, README nuevo y diseño; commit;
2. ensayo de la publicación en un worktree desechable, con el recorte
   commiteado en una rama local temporal: `mutar.py` audita desde `HEAD` y no
   acepta `src/` ni `tests/` sucios. Allí, las comprobaciones de la CI y la
   auditoría;
3. en `develop`: el resultado en `auditoria/resultados/` y su cifra en el README.
   El resultado guarda los hashes de árbol de git de lo auditado: `src/`,
   `tests/`, `.claude/` y `auditoria/` sin `resultados/`;
4. publicación real en `main` con el script. El script **se detiene** si esos
   hashes no coinciden con los del árbol que va a publicar. Así se demuestra que
   lo publicado es lo auditado, aunque el commit del ensayo no exista en GitHub.
   Después, las mismas comprobaciones de la CI;
5. **solo con el visto bueno del autor**: primero `git push origin develop`,
   para que el SHA que cita el commit de `main` exista en GitHub, y después
   `git push origin main`. La CI de GitHub, en verde.

`dvc status` no se puede comprobar en `main`, porque no hay remoto de DVC. El
README dice que estaba limpio en `develop@SHA` en la fecha de publicación (se
cerró con el #37). Cuidado con la trampa CRLF de `metrics/` del #37: no hacer
`git checkout` de `metrics/` en la copia que tiene los datos. El ensayo va en un
worktree aparte.

## README

Se reescribe en `develop`; el mismo fichero sirve en las dos ramas. En español,
para un lector que conoce el ML y no el proyecto. Contenido:

1. qué es y la pregunta de investigación;
2. **el resultado en pocas líneas**: la v2 frente al listón (−3,37 s), la capa
   192 sin aportación en la primaria prerregistrada (con su intervalo), el −5 %
   donde había congestión sobre el 3 % de las filas, la anticipación de 2 a 14
   min (3-4 %), el clasificador como descriptivo;
3. los datos: fuentes, captura continua desde el 15/08, volumen, con enlace a
   `docs/01` (viabilidad) y `docs/05` (calidad medida);
   **lo que las fuentes hacen mal**: cuatro o cinco trampas de la capa de
   fuentes con su cifra (el `gid` que no identifica al vehículo, la convención
   horaria que alterna, el payload de error que parecía un sondeo, el gzip
   cortado), y enlaces a los índices de `.claude/trampas/` y `docs/bitacora/`,
   que son la entrada para leer el resto;
4. cómo se fabrica la etiqueta, que es el núcleo del trabajo;
5. **cómo está comprobado**: tests sin red, flota simulada con verdad conocida,
   trampas con guardia, auditoría de mutantes (cifra del paso 3), split
   temporal, prueba prerregistrada y usada una vez;
6. **limitaciones conocidas** con su cifra y su issue:
   - el pliegue al viaje siguiente (#21: 3-4 % de los viajes, el 52 % de los que
     salen con más de 5 min de retraso) y el giro en cabecera (#20);
   - el 10,9 % del entrenamiento etiquetado con el horario de verano (#33);
   - una sola ventana de prueba de 12 días (#38);
   - el servido en tiempo real pendiente (ADR-016);
7. mapa del repositorio, cómo correr los tests, la API y el guion de la demo
   (sale del README actual);
8. **ramas**: `main` es la versión revisada y `develop` el trabajo en curso; qué
   hay solo en `develop` (medidores de análisis, notebooks, dashboard,
   despliegue de la Raspberry, material de trabajo) y por qué. Sin nombrar
   herramientas de IA.

Toda cifra del README se verifica contra su fuente antes de escribirla
(trampa 004): `metrics/*.json` o la entrada de la bitácora. Si la cifra sale de
una bitácora cuyo medidor queda solo en `develop`, el README lo dice.

## Restricciones

- Windows y PowerShell; Git Bash disponible. El script, en Python.
- El repo es público: `main` y `develop` las ve cualquiera.
- Sin remoto de DVC: el tutor puede leer y ejecutar los tests, pero no `dvc repro`.
- Empujar a `main` es visible y no se deshace limpio: va con confirmación
  explícita del autor.
- El árbol de trabajo de `develop` tiene cambios sin commitear del autor
  (`estudio/`, `.claude/examenes/`): no se tocan ni se incluyen en commits ajenos.

## Lo que queda al constructor

- La lista de inclusión exacta (patrones), dentro de las reglas.
- El detalle del script: interfaz, mensajes, cómo se marcan los avisos de
  enlaces.
- Cómo separa el informe de la auditoría los tres grupos: posproceso del JSON o
  una opción en `mutar.py`, que puede editarse en `develop`.
- La redacción del README, con las cifras verificadas.
