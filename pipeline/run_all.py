"""Run the whole pipeline: python pipeline/run_all.py  (from the repository folder)

Downloads the data if data/raw is empty, then: unzip -> load and repair (SQL) -> census -> groups (SQL)
-> rates (SQL) -> models, tables and figures. Takes under a minute after the download.
"""
import importlib.util
import pathlib
import subprocess
import sys
import zipfile

import duckdb

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def run_sql(con, name):
    con.execute((ROOT / "pipeline" / name).read_text(encoding="utf-8"))
    print(f"ran {name}")


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "pipeline" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    import os
    os.chdir(ROOT)
    if not list(RAW.glob("sr*.zip")):
        subprocess.run([sys.executable, str(ROOT / "pipeline" / "01_download.py")], check=True)
    for z in RAW.glob("sr*.zip"):
        with zipfile.ZipFile(z) as zf:
            for member in zf.namelist():
                if not (RAW / member).exists():
                    zf.extract(member, RAW)

    con = duckdb.connect(str(ROOT / "data" / "toronto_311.duckdb"))
    run_sql(con, "02_load.sql")
    load_module("03_census").main()
    run_sql(con, "04_groups.sql")
    run_sql(con, "05_rates.sql")
    key, _ = load_module("06_analysis").main(con)
    load_module("07_site_data").main(con)
    con.close()
    print("key numbers:", key)


if __name__ == "__main__":
    main()
