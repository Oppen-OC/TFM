"""Definición y parseo de las fuentes en tiempo real de València.

Todas las fuentes se normalizan a un DataFrame con una columna `ts_utc`
(instante real del dato, en UTC) y `ts_ingest_utc` (cuándo lo capturamos
nosotros). Esa separación es la que permite luego medir la latencia de la
fuente, y es imprescindible para no mentirle al modelo.

Convención horaria (trampa 002): el campo `fecha` de la capa de buses de la
EMT viene en epoch-ms, pero NO siempre en la misma convención. De un sondeo al
siguiente alterna entre UTC real y hora local de Madrid leída como si fuera
UTC (342 cambios en 1.236 sondeos en 10 h 40 min, bitácora 053). Un desfase
fijo deja el 20 % de las filas dos horas desplazadas: `resolver_convencion`
decide POR SONDEO con la latencia contra el instante de captura.
`local_naive_epoch_to_utc` es la conversión de desfase fijo y el pipeline no la
usa.

`fechaActualizacion` de Renfe sí es siempre un ISO naive en hora local:
`local_naive_iso_to_utc`.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import math
import zipfile
import zlib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

from project.config import settings

TZ_LOCAL = settings.zona_horaria

ARCGIS = "https://geoportal.valencia.es/server/rest/services"
EMT_LAYER = f"{ARCGIS}/EMT/Seguimiento_EMT/MapServer/384"
TRAFICO = f"{ARCGIS}/OPENDATA/Trafico/MapServer"
RENFE = "https://tiempo-real.renfe.com/renfe-visor/flota.json"

QUERY_ARGS = "where=1%3D1&outFields=*&outSR=4326&f=json"


# --------------------------------------------------------------------------- #
# Utilidades de tiempo
# --------------------------------------------------------------------------- #
def local_naive_epoch_to_utc(epoch_ms: float | None) -> pd.Timestamp | None:
    """Convierte un epoch-ms que en realidad codifica hora local naive a UTC real."""
    if epoch_ms is None or (isinstance(epoch_ms, float) and math.isnan(epoch_ms)):
        return None
    # El valor, leído como UTC, ES la hora de pared local.
    wall = datetime.fromtimestamp(epoch_ms / 1000, tz=timezone.utc).replace(tzinfo=None)
    # Se reinterpreta esa hora de pared en Europe/Madrid y se pasa a UTC.
    return pd.Timestamp(wall.replace(tzinfo=TZ_LOCAL).astimezone(timezone.utc))


def local_naive_iso_to_utc(s: str | None) -> pd.Timestamp | None:
    if not s:
        return None
    wall = datetime.fromisoformat(s)
    return pd.Timestamp(wall.replace(tzinfo=TZ_LOCAL).astimezone(timezone.utc))


def now_utc() -> pd.Timestamp:
    return pd.Timestamp(datetime.now(timezone.utc))


# Latencia plausible de una fuente que refresca cada ~30 s. Fuera de esta
# horquilla, la interpretación horaria elegida es la equivocada.
LAT_MIN_S, LAT_MAX_S = -180.0, 900.0


def resolver_convencion(
    epoch_ms: pd.Series,
    ts_ingest: pd.Timestamp,
    lat_max: float = LAT_MAX_S,
    agg: str = "median",
    decidir: pd.Series | None = None,
) -> tuple[pd.Series, str]:
    """Decide, POR SNAPSHOT, si el timestamp viene en UTC o en local naive.

    Medido sobre las primeras 10 h 40 min de captura real (bitácora 053): el
    servicio de la EMT **alterna entre las dos convenciones de un sondeo al
    siguiente** (342 cambios en 1.236 snapshots, con rachas de mediana 2). La
    explicación más probable es un balanceador con varios nodos detrás mal
    configurados: unos sellan en hora de Madrid y otros en UTC.

    Fijar la conversión a una de las dos deja el 20 % de los datos desplazados
    dos horas, lo que destruye cualquier etiqueta de retraso. La solución es
    no asumir: probar las dos interpretaciones y quedarse con la que produce
    una latencia plausible. Se autocalibra además en el cambio de hora.

    La capa 157 decide con `agg="min"` porque mezcla estaciones que llegan con
    más de una hora de retraso. `decidir` (máscara de filas) restringe a ellas la
    latencia agregada; la conversión se aplica a todas. Máscara vacía: DUDOSA.
    """
    crudo = pd.to_datetime(epoch_ms, unit="ms", utc=True)  # leído tal cual
    # Reinterpretar esa hora de pared en Europe/Madrid y volver a UTC.
    naive = crudo.dt.tz_localize(None)
    local = naive.dt.tz_localize(
        TZ_LOCAL, ambiguous=True, nonexistent="shift_forward"
    ).dt.tz_convert("UTC")

    lat_utc = (ts_ingest - crudo).dt.total_seconds()
    lat_loc = (ts_ingest - local).dt.total_seconds()
    if decidir is not None:
        lat_utc, lat_loc = lat_utc[decidir], lat_loc[decidir]
    med_utc = float(getattr(lat_utc, agg)())
    med_loc = float(getattr(lat_loc, agg)())

    ok_utc = LAT_MIN_S <= med_utc <= lat_max
    ok_loc = LAT_MIN_S <= med_loc <= lat_max

    if ok_loc and not ok_utc:
        return local, "LOCAL_NAIVE"
    if ok_utc and not ok_loc:
        return crudo, "YA_EN_UTC"
    if ok_utc and ok_loc:  # sólo si el desfase fuese 0
        return (
            (crudo, "YA_EN_UTC")
            if abs(med_utc) <= abs(med_loc)
            else (local, "LOCAL_NAIVE")
        )
    # Ninguna cuadra: dato rancio o reloj desajustado. Se marca y no se descarta.
    return (local, "DUDOSA") if abs(med_loc) < abs(med_utc) else (crudo, "DUDOSA")


# --------------------------------------------------------------------------- #
# Definición de fuentes
# --------------------------------------------------------------------------- #
# Horas locales sin Cercanías en València: del 15/08 al 20/10 el último tren del
# núcleo 40 se vio como pronto a las 23:44 y el primero como tarde a las 05:48.
MADRUGADA = range(0, 7)


@dataclass(frozen=True)
class Source:
    url: str
    period_s: int
    notes: str
    parser: Callable[[dict, pd.Timestamp], pd.DataFrame]
    # Edad de `ultimo_ok` a partir de la cual `collect --status` da la fuente
    # por caída. No son N periodos: es el silencio legítimo más largo medido del
    # 15/08 al 20/10 (la fuente contesta, pero sin nada nuevo), con margen para
    # un fallo aislado y su retroceso. `analysis/medir_silencios`, bitácora 061.
    silencio_max_s: int
    tags: tuple[str, ...] = ()
    # Capas cuya geometría no cambia nunca: se descarga una vez a reference/ y
    # a partir de ahí se piden sin geometría. En la capa 192 eso es el 90 % del
    # payload, y era el 74 % del disco de toda la captura.
    geometria_estatica: bool = False
    # El de `MADRUGADA`, si la fuente calla entonces por diseño.
    silencio_madrugada_s: int | None = None

    def silencio_tolerado(self, ahora: pd.Timestamp) -> int:
        """Segundos sin un sondeo bueno que son normales en `ahora`."""
        # ponytail: mira la hora de `ahora`, no las que cubre el silencio. Una
        # caída de Renfe que empieza de tarde sale VIVO de madrugada, cuando no
        # hay trenes que perder; si hace falta el aviso continuo, descontar del
        # silencio la parte de madrugada y comparar con `silencio_max_s`.
        if self.silencio_madrugada_s and ahora.tz_convert(TZ_LOCAL).hour in MADRUGADA:
            return self.silencio_madrugada_s
        return self.silencio_max_s

    @property
    def url_sin_geometria(self) -> str:
        if not self.geometria_estatica:
            return self.url
        return self.url.replace("&outSR=4326", "&outSR=4326&returnGeometry=false")


# --------------------------------------------------------------------------- #
# Parsers  (payload crudo -> DataFrame normalizado)
# --------------------------------------------------------------------------- #
# Lo que se guarda una vez en reference/ de las capas de geometría estática.
COLS_GEOMETRIA = (
    "idtramo",
    "denominacion",
    "des_tramo",
    "fiwareid",
    "lat",
    "lon",
    "geom_wkt",
)


def _wkt_paths(paths: list) -> str:
    """Polilínea de ArcGIS -> WKT. Necesario para el join espacial punto-tramo."""
    partes = [
        ", ".join(f"{p[0]:.6f} {p[1]:.6f}" for p in path) for path in paths if path
    ]
    if not partes:
        return ""
    if len(partes) == 1:
        return f"LINESTRING ({partes[0]})"
    return "MULTILINESTRING (" + ", ".join(f"({p})" for p in partes) + ")"


def _solo_existentes(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    return df[[c for c in cols if c in df.columns]]


def _arcgis_rows(payload: dict) -> list[dict]:
    out = []
    for f in payload.get("features", []) or []:
        row = dict(f.get("attributes") or {})
        geom = f.get("geometry") or {}
        if "x" in geom:
            row["lon"], row["lat"] = geom["x"], geom["y"]
        elif "paths" in geom and geom["paths"]:
            path = geom["paths"][0]
            row["lon"], row["lat"] = path[0][0], path[0][1]
            row["n_vertices"] = sum(len(p) for p in geom["paths"])
            # La geometría de los tramos es ESTÁTICA: el colector la separa a un
            # fichero de referencia y no la repite en cada snapshot.
            row["geom_wkt"] = _wkt_paths(geom["paths"])
        out.append(row)
    return out


def parse_emt(payload: dict, ts_ingest: pd.Timestamp) -> pd.DataFrame:
    df = pd.DataFrame(_arcgis_rows(payload))
    if df.empty:
        return df
    df["ts_utc"], convencion = resolver_convencion(df["fecha"], ts_ingest)
    df["tz_convencion"] = convencion
    df["ts_ingest_utc"] = ts_ingest
    # gid NO identifica al vehículo: es un autoincrement de la tabla, que se
    # trunca y reinserta entera en cada refresco. Sí identifica el refresco.
    df["snapshot_id"] = int(df["gid"].min())
    df["latencia_s"] = (df["ts_ingest_utc"] - df["ts_utc"]).dt.total_seconds()
    return df[
        [
            "snapshot_id",
            "gid",
            "linea",
            "trayecto",
            "lat",
            "lon",
            "ts_utc",
            "ts_ingest_utc",
            "latencia_s",
            "tz_convencion",
        ]
    ]


def parse_trafico_estado(payload: dict, ts_ingest: pd.Timestamp) -> pd.DataFrame:
    df = pd.DataFrame(_arcgis_rows(payload))
    if df.empty:
        return df
    df["ts_ingest_utc"] = ts_ingest
    df["ts_utc"] = ts_ingest  # la capa no publica timestamp propio
    # Medido el 16/08: ~35 de las 446 filas por snapshot son huecos sin
    # idtramo, sin geometría y sin estado. No son tramos con estado
    # desconocido: no son tramos. Contarlos como nulos falsea el % de datos
    # que faltan.
    df = df[df["idtramo"].notna()]
    # Tras el primer sondeo se pide sin geometría: lat/lon/geom_wkt no vienen.
    return _solo_existentes(
        df,
        [
            "idtramo",
            "denominacion",
            "estado",
            "fiwareid",
            "lat",
            "lon",
            "n_vertices",
            "geom_wkt",
            "ts_utc",
            "ts_ingest_utc",
        ],
    )


def parse_trafico_intensidad(payload: dict, ts_ingest: pd.Timestamp) -> pd.DataFrame:
    df = pd.DataFrame(_arcgis_rows(payload))
    if df.empty:
        return df
    df["ts_ingest_utc"] = ts_ingest
    df["ts_utc"] = ts_ingest
    df["lectura"] = pd.to_numeric(df["lectura"], errors="coerce")
    df.loc[df["lectura"] < 0, "lectura"] = pd.NA  # -1 = sin dato
    df = df[df["idtramo"].notna()]  # filas hueco, ver capa 192
    return _solo_existentes(
        df,
        [
            "idtramo",
            "des_tramo",
            "lectura",
            "tipo_vehiculo",
            "fiwareid",
            "lat",
            "lon",
            "geom_wkt",
            "ts_utc",
            "ts_ingest_utc",
        ],
    )


def parse_valenbisi(payload: dict, ts_ingest: pd.Timestamp) -> pd.DataFrame:
    df = pd.DataFrame(_arcgis_rows(payload))
    if df.empty:
        return df
    # Valenbisi sólo refresca cada ~10 min: su latencia legítima llega a
    # varios cientos de segundos, así que la horquilla se ensancha.
    df["ts_utc"], _ = resolver_convencion(df["update_jcd"], ts_ingest, lat_max=2400)
    df["ts_ingest_utc"] = ts_ingest
    df["abierta"] = df["open"].eq("T")
    return df[
        [
            "number",
            "name",
            "address",
            "abierta",
            "available",
            "free",
            "total",
            "lat",
            "lon",
            "ts_utc",
            "ts_ingest_utc",
        ]
    ]


# Las de AEMET llegan 51-91 min tarde: con hora local, su lectura como UTC cae
# dentro de la horquilla y desplazaría el sondeo +1 h. Solo estas deciden.
ESTACIONES_MUNICIPALES = ("W01", "W02")


def parse_meteo(payload: dict, ts_ingest: pd.Timestamp) -> pd.DataFrame:
    df = pd.DataFrame(_arcgis_rows(payload))
    if df.empty:
        return df
    df["ts_utc"], convencion = resolver_convencion(
        df["fecha_carg"],
        ts_ingest,
        lat_max=2400,
        agg="min",
        decidir=df["fiwareid"].str.startswith(ESTACIONES_MUNICIPALES, na=False),
    )
    df["tz_convencion"] = convencion
    df["ts_ingest_utc"] = ts_ingest
    df["latencia_s"] = (df["ts_ingest_utc"] - df["ts_utc"]).dt.total_seconds()
    return df[
        [
            "fiwareid",
            "nombre",
            "lat",
            "lon",
            "fecha_carg",
            "temperatur",
            "humedad_re",
            "presion_ba",
            "viento_vel",
            "viento_dir",
            "precipitac",
            "ts_utc",
            "ts_ingest_utc",
            "latencia_s",
            "tz_convencion",
        ]
    ]


CLAVES_RENFE = [
    "tripId",
    "codTren",
    "codLinea",
    "retrasoMin",
    "codEstAct",
    "codEstSig",
    "horaLlegadaSigEst",
    "codEstOrig",
    "codEstDest",
    "porAvanc",
    "via",
    "latitud",
    "longitud",
]


def parse_renfe(
    payload: dict, ts_ingest: pd.Timestamp, nucleo: str = "40"
) -> pd.DataFrame:
    # OJO: la raíz es un objeto {fechaActualizacion, trenes:[...]}, no un array.
    trenes = payload.get("trenes", []) if isinstance(payload, dict) else payload
    df = pd.DataFrame(trenes)
    if df.empty:
        return df
    if nucleo:
        df = df[df["nucleo"] == nucleo].copy()
    # Renfe omite la clave que no tiene valor, nunca la manda a null: si ningún
    # tren de la flota la trae, la columna no existe (issue #4). Se completa a
    # nulo para que todos los días tengan las mismas columnas. `nucleo` no:
    # completada, el filtro daría 0 filas sin error (trampa 003).
    # ponytail: el tipo no se fija; un día entero sin la clave en València la
    # escribe como null o double. Si importa, esquema Arrow al escribir, como
    # `prepare.ESQUEMAS`.
    df = df.reindex(columns=CLAVES_RENFE)
    df["ts_utc"] = (
        local_naive_iso_to_utc(payload.get("fechaActualizacion"))
        if isinstance(payload, dict)
        else ts_ingest
    )
    df["ts_ingest_utc"] = ts_ingest
    df["retraso_min"] = pd.to_numeric(df["retrasoMin"], errors="coerce")
    df["eta_sig_est_utc"] = df["horaLlegadaSigEst"].map(
        local_naive_iso_to_utc, na_action="ignore"
    )
    df = df.rename(columns={"latitud": "lat", "longitud": "lon"})
    return df[
        [
            "tripId",
            "codTren",
            "codLinea",
            "retraso_min",
            "codEstAct",
            "codEstSig",
            "eta_sig_est_utc",
            "codEstOrig",
            "codEstDest",
            "porAvanc",
            "via",
            "lat",
            "lon",
            "ts_utc",
            "ts_ingest_utc",
        ]
    ]


# El catálogo va detrás de los parsers: cada fuente guarda el suyo.
SOURCES: dict[str, Source] = {
    "emt_buses": Source(
        url=f"{EMT_LAYER}/query?{QUERY_ARGS}",
        period_s=30,
        notes="Posición GPS de la flota EMT. Refresco medido ~29 s. Sin id de vehículo.",
        parser=parse_emt,
        # Cada día, hacia las 05 h locales, sirve el mismo sondeo hasta 17 min.
        silencio_max_s=30 * 60,
        tags=("tiempo_real", "nucleo"),
    ),
    "trafico_estado": Source(
        url=f"{TRAFICO}/192/query?{QUERY_ARGS}",
        # 60 s era la cadencia inicial. En agosto, en 2.033 sondeos solo 8
        # tramos cambiaron de estado, y se bajó a 5 min. En periodo lectivo la
        # capa se anima: congestión en unos 43 tramos por laborable, con picos a
        # las 8 y a las 18 h (bitácoras 031 y 052). La cadencia no se ha vuelto a
        # evaluar con ese dato.
        period_s=300,
        notes="Estado de congestión por tramo (410 útiles). Sin timestamp propio. Casi estático en agosto; con perfil de punta en periodo lectivo.",
        parser=parse_trafico_estado,
        # Nunca repite sondeo; un fallo aislado, con su retroceso, son 15 min.
        silencio_max_s=30 * 60,
        geometria_estatica=True,
        tags=("tiempo_real", "nucleo"),
    ),
    "trafico_intensidad": Source(
        url=f"{TRAFICO}/188/query?{QUERY_ARGS}",
        # Medido: 1 solo cambio del agregado en 294 sondeos a lo largo de 42 h.
        period_s=900,
        notes="Intensidad por tramo (354 con lectura). lectura=-1 = sin dato. Prácticamente estática.",
        parser=parse_trafico_intensidad,
        # Nunca repite sondeo; un fallo aislado, con su retroceso, son 45 min.
        silencio_max_s=60 * 60,
        geometria_estatica=True,
        tags=("tiempo_real",),
    ),
    "valenbisi": Source(
        url=f"{TRAFICO}/228/query?{QUERY_ARGS}",
        period_s=300,
        notes="273 estaciones. La fuente sólo refresca cada ~10 min: no pollear a 30 s.",
        parser=parse_valenbisi,
        # Repite sondeo hasta 10 min; un fallo aislado, con su retroceso, 15.
        silencio_max_s=30 * 60,
        tags=("tiempo_real",),
    ),
    "renfe_cercanias": Source(
        url=RENFE,
        period_s=30,
        notes="Flota nacional; filtrar nucleo=='40' para València. Trae retrasoMin YA calculado.",
        parser=parse_renfe,
        # Sin trenes del núcleo 40, `parse_renfe` da vacío: de día, hasta 20 min;
        # de madrugada, hasta 5 h 59 min, y la ventana acaba a las 7 h.
        silencio_max_s=30 * 60,
        silencio_madrugada_s=8 * 3600,
        tags=("tiempo_real", "etiqueta_gratis"),
    ),
    "meteo_estaciones": Source(
        url=f"{ARCGIS}/OPENDATA/MedioAmbiente/MapServer/157/query?{QUERY_ARGS}",
        period_s=300,
        notes="5 estaciones (W01-W04, W06). W01/W02 cada 10 min; W03/W04/W06 (AEMET) una vez por hora, 51-91 min tarde. Sin histórico.",
        parser=parse_meteo,
        # Provisional: sin medir de noche. Recalibrar con
        # `analysis/medir_silencios` (S4 del spec).
        silencio_max_s=30 * 60,
        tags=("tiempo_real",),
    ),
}


def parse(source: str, payload: dict, ts_ingest: pd.Timestamp) -> pd.DataFrame:
    return SOURCES[source].parser(payload, ts_ingest)


def clave_sondeo(df: pd.DataFrame, ts_ingest: pd.Timestamp) -> int | str:
    """Lo que identifica un sondeo ya parseado, para no guardarlo dos veces.

    Las fuentes sirven a veces el mismo sondeo en varias capturas, y no siempre
    con el mismo contenido: la EMT puede servir primero el bloque a medio
    reinsertar (bitácora 019). Qué captura se guarda lo decide quien llama.
    EMT: el `snapshot_id` (gid mínimo del bloque, trampa 001). Renfe y Valenbisi:
    su propia marca de tiempo, `fechaActualizacion` y el `update_jcd` más
    reciente. Tráfico no publica marca: su `ts_utc` es el instante de captura y
    la clave no se repite nunca. Capa 157: el conjunto (estación, marca), porque
    las de AEMET publican con una marca anterior al máximo y la clave por el
    máximo las tiraría como duplicado.

    La comparten el colector y `reprocesar`. Con dos copias, el curated
    reconstruido deja de ser el del colector (bitácora 019).
    """
    if "snapshot_id" in df.columns:
        return int(df["snapshot_id"].iloc[0])
    # `fecha_carg` y no `fiwareid`: el tráfico también trae `fiwareid` (~410 filas).
    if "fecha_carg" in df.columns:
        return str(sorted(zip(df["fiwareid"], df["ts_utc"])))
    if "ts_utc" in df.columns and df["ts_utc"].notna().any():
        return str(df["ts_utc"].max())
    return str(ts_ingest)


# --------------------------------------------------------------------------- #
# Geodesia mínima (sin dependencias pesadas)
# --------------------------------------------------------------------------- #
def haversine_m(lat1, lon1, lat2, lon2):
    """Distancia en metros. Acepta escalares o arrays de numpy/pandas."""
    import numpy as np

    r = 6371008.8
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp = p2 - p1
    dl = np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


# --------------------------------------------------------------------------- #
# Persistencia cruda: NDJSON gzip, particionado por fuente y día
# --------------------------------------------------------------------------- #
def append_raw(root: Path, source: str, payload: dict, ts_ingest: pd.Timestamp) -> Path:
    """Guarda SIEMPRE el payload crudo. Si mañana descubres que parseabas mal,
    puedes reprocesar; lo que no puedes es volver a capturar el pasado."""
    day = ts_ingest.strftime("%Y-%m-%d")
    path = root / "raw" / f"source={source}" / f"date={day}" / "payloads.ndjson.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(
        {"ts_ingest_utc": ts_ingest.isoformat(), "payload": payload},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    with gzip.open(path, "at", encoding="utf-8") as fh:
        fh.write(line + "\n")
    return path


CABECERA = b"\x1f\x8b\x08"
BLOQUE = 1 << 16


def _un_miembro(datos: memoryview, pos: int) -> tuple[bytes, int] | None:
    """Descomprime el miembro que empieza en `pos`. None si está roto."""
    d = zlib.decompressobj(wbits=31)
    trozos, leido = [], 0
    try:
        while not d.eof and pos + leido < len(datos):
            trozo = datos[pos + leido : pos + leido + BLOQUE]
            trozos.append(d.decompress(trozo))
            leido += len(trozo)
    except zlib.error:
        return None
    if not d.eof:
        return None
    return b"".join(trozos), leido - len(d.unused_data)


def miembros_gzip(bruto: bytes):
    """Recorre un crudo de `append_raw` miembro gzip a miembro (trampa 023).

    Da `("miembro", contenido, False)`, `("hueco", bytes, al_final)` para lo que
    hay entre miembros sin cabecera (un corte de luz deja el bloque a ceros) y
    `("roto", None, al_final)` para un miembro que no descomprime. Tras uno roto
    se sigue desde la siguiente cabecera que descomprima con CRC válido: las que
    caen dentro de sus bytes comprimidos son falsas. `al_final` dice que no queda
    ningún miembro íntegro detrás: es la cola que el colector está escribiendo.
    """
    datos = memoryview(bruto)
    pos = 0
    while pos < len(bruto):
        if bruto[pos : pos + 3] != CABECERA:
            siguiente = bruto.find(CABECERA, pos + 1)
            fin = len(bruto) if siguiente < 0 else siguiente
            yield "hueco", datos[pos:fin], siguiente < 0
            pos = fin
            continue
        r = _un_miembro(datos, pos)
        if r is None:
            siguiente = bruto.find(CABECERA, pos + 1)
            while siguiente >= 0 and _un_miembro(datos, siguiente) is None:
                siguiente = bruto.find(CABECERA, siguiente + 1)
            yield "roto", None, siguiente < 0
            if siguiente < 0:
                return
            pos = siguiente
            continue
        contenido, consumido = r
        yield "miembro", contenido, False
        pos += consumido


def read_raw(path: Path, danos: dict | None = None):
    """(ts_ingest, payload) de cada línea del crudo, miembro a miembro.

    `gzip.open` sobre el fichero entero se para con `zlib.error` en el primer
    miembro cortado y pierde el resto del día (trampa 023). Aquí un miembro
    roto o un bloque a ceros a mitad de fichero se salta y se cuenta en `danos`
    (`cortados`, que incluye la basura no nula entre miembros, y `ceros`); uno
    roto al final es la cola: `EOFError`.
    """
    for tipo, valor, al_final in miembros_gzip(path.read_bytes()):
        if tipo == "miembro":
            # `split`, no `splitlines`: U+2028 o U+0085 dentro de un texto no
            # cortan la línea, y el JSON va con `ensure_ascii=False`.
            for line in valor.decode("utf-8").split("\n"):
                if line:
                    rec = json.loads(line)
                    yield pd.Timestamp(rec["ts_ingest_utc"]), rec["payload"]
            continue
        ceros = tipo == "hueco" and valor.tobytes().count(0) == len(valor)
        if al_final and not ceros:
            raise EOFError(f"{path}: miembro gzip cortado al final del fichero")
        if danos is not None:
            clave = "ceros" if ceros else "cortados"
            danos[clave] = danos.get(clave, 0) + 1


# --------------------------------------------------------------------------- #
# GTFS estático: una copia de cada versión publicada
# --------------------------------------------------------------------------- #
# No es tiempo real, pero tampoco guarda histórico: la EMT lo republica casi a
# diario en VLCi y cada versión sustituye a la anterior, a veces reescribiendo
# días ya pasados (bitácora 042). Lo que no se guarde el día que se publica
# sólo queda en Transitland, de pago. No se parsea: el zip es el crudo.
GTFS_FUENTE = "gtfs_emt"
GTFS_PAQUETE = (
    "https://opendata.vlci.valencia.es/api/3/action/package_show"
    "?id=google-transit-lines-stops-bus-schedules"
)
GTFS_PERIODO_S = 6 * 3600


def gtfs_url(paquete: dict) -> tuple[str, str | None]:
    """URL del zip y su `last_modified`, de la respuesta de `package_show`."""
    r = next(
        r
        for r in paquete["result"]["resources"]
        if str(r.get("format", "")).upper() == "ZIP"
    )
    return r["url"], r.get("last_modified")


def guardar_gtfs(
    root: Path,
    contenido: bytes,
    url: str,
    ts_ingest: pd.Timestamp,
    last_modified: str | None = None,
) -> Path | None:
    """Guarda el zip si es un GTFS y su sha1 no está ya en disco; None si ya estaba.

    Va a `raw/source=gtfs_emt/date=<día>/`, que `pull_data.sh` trae al PC, y NO
    a `settings.gtfs_dir`, del que el etiquetado elige horario: una versión
    nueva se revisa antes de usarla (bitácora 042, ADR-014).
    """
    try:
        with zipfile.ZipFile(io.BytesIO(contenido)) as z:
            nombres = z.namelist()
    except zipfile.BadZipFile as exc:  # p. ej. una página de mantenimiento
        raise ValueError(f"no es un zip: {contenido[:60]!r}") from exc
    if "stop_times.txt" not in nombres:
        raise ValueError("zip sin stop_times.txt: no es un GTFS")
    sha1 = hashlib.sha1(contenido).hexdigest()
    base = root / "raw" / f"source={GTFS_FUENTE}"
    if any(base.glob(f"date=*/{sha1[:12]}_*.zip")):
        return None
    destino = (
        base
        / f"date={ts_ingest.strftime('%Y-%m-%d')}"
        / f"{sha1[:12]}_{Path(urlparse(url).path).name}"
    )
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".tmp")
    tmp.write_bytes(contenido)
    tmp.replace(destino)  # atómico: un corte no deja un zip a medias
    linea = json.dumps(
        {
            "ts_ingest_utc": ts_ingest.isoformat(),
            "url": url,
            "last_modified": last_modified,
            "sha1": sha1,
            "bytes": len(contenido),
        },
        ensure_ascii=False,
    )
    with open(destino.parent / "capturas.ndjson", "a", encoding="utf-8") as fh:
        fh.write(linea + "\n")
    return destino
