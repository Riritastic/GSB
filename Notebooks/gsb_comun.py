"""Utilidades compartidas por los notebooks de GSB.

abrir_conexion() abre DuckDB en UTC, detecta la unidad del `timestamp` de los
Parquet (índice de bucket de 5 min = segundos Unix / 300, verificado en el
notebook 01) y crea la vista `prices` con segundos Unix reales (`ts`), `t_utc`
y `fecha` (día UTC).
"""
from pathlib import Path

import duckdb
import pandas as pd


def abrir_conexion(raw, years=None, verbose=True):
    prices = Path(raw) / "prices_5m"
    if not prices.exists():
        raise FileNotFoundError(f"No encuentro {prices}. Descarga el dataset a Data/Raw/ (ver notebook 01).")
    glob_sql = f"{prices.as_posix()}/year=*/month=*/data.parquet"
    filtro = "" if years is None else f"WHERE year IN ({','.join(map(str, years))})"

    con = duckdb.connect()
    con.execute("SET TimeZone='UTC'")

    chk = con.sql(f"""
        SELECT CAST(year AS INTEGER) AS anio, CAST(month AS INTEGER) AS mes,
               min("timestamp")::BIGINT AS ts_min, max("timestamp")::BIGINT AS ts_max
        FROM read_parquet('{glob_sql}', hive_partitioning = true, union_by_name = true)
        {filtro} GROUP BY ALL
    """).df()
    aciertos = {}
    for f in (1, 300):
        mn = pd.to_datetime(chk["ts_min"] * f, unit="s", utc=True, errors="coerce")
        mx = pd.to_datetime(chk["ts_max"] * f, unit="s", utc=True, errors="coerce")
        ok = (mn.dt.year == chk["anio"]) & (mn.dt.month == chk["mes"]) & (mx.dt.year == chk["anio"]) & (mx.dt.month == chk["mes"])
        aciertos[f] = int(ok.sum())
    factor = max(aciertos, key=aciertos.get)
    if aciertos[factor] < len(chk):
        raise RuntimeError(f"El factor de timestamp no es consistente con todas las particiones: {aciertos} de {len(chk)}")
    if verbose:
        print(f"TS_FACTOR = {factor} ({len(chk)} particiones verificadas)")

    con.execute(f"""
    CREATE OR REPLACE VIEW prices AS
    SELECT
        itemId,
        CAST("timestamp" AS BIGINT) * {factor} AS ts,
        CAST(avgHighPrice AS DOUBLE)    AS avgHighPrice,
        CAST(highPriceVolume AS BIGINT) AS highPriceVolume,
        CAST(avgLowPrice AS DOUBLE)     AS avgLowPrice,
        CAST(lowPriceVolume AS BIGINT)  AS lowPriceVolume,
        CAST(year AS INTEGER)  AS anio,
        CAST(month AS INTEGER) AS mes,
        CAST(to_timestamp(CAST("timestamp" AS BIGINT) * {factor}) AT TIME ZONE 'UTC' AS TIMESTAMP) AS t_utc,
        CAST(to_timestamp(CAST("timestamp" AS BIGINT) * {factor}) AT TIME ZONE 'UTC' AS DATE)      AS fecha
    FROM read_parquet('{glob_sql}', hive_partitioning = true, union_by_name = true)
    {filtro}
    """)
    return con, factor
