"""Download the raw data from the City of Toronto Open Data portal (CKAN API).

Usage:  python pipeline/01_download.py [--years 2024 2025 2026] [--out data/raw]

Writes each file to the output folder and records URL, download date, size and SHA-256
in data/sources.csv, so every number in this project can be traced to its source.
Contains information licensed under the Open Government Licence - Toronto.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import pathlib
import urllib.request

CKAN = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/package_show?id="
SR_PACKAGE = "311-service-requests-customer-initiated"
WARD_PACKAGE = "ward-profiles-25-ward-model"
BOUNDARY_PACKAGE = "city-wards"
UA = {"User-Agent": "toronto-311-equity (open-data research script)"}


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)


def resources(package_id):
    return get_json(CKAN + package_id)["result"]["resources"]


def download(url, dest):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r:
        data = r.read()
    dest.write_bytes(data)
    return len(data), hashlib.sha256(data).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs="+", default=["2024", "2025", "2026"])
    ap.add_argument("--out", default="data/raw")
    args = ap.parse_args()
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    wanted = []
    for r in resources(SR_PACKAGE):
        name = r["name"].lower()
        if "readme" in name or any(name.endswith(y) for y in args.years):
            wanted.append((SR_PACKAGE, r))
    for r in resources(WARD_PACKAGE):
        wanted.append((WARD_PACKAGE, r))
    for r in resources(BOUNDARY_PACKAGE):
        if r["name"].endswith("4326.geojson"):  # ward boundaries, latitude/longitude
            wanted.append((BOUNDARY_PACKAGE, r))

    log = pathlib.Path("data/sources.csv")
    new = not log.exists()
    with log.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["package", "resource", "file", "url", "downloaded_utc", "bytes", "sha256"])
        for pkg, r in wanted:
            fname = r["url"].rsplit("/", 1)[-1]
            size, sha = download(r["url"], out / fname)
            now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            w.writerow([pkg, r["name"], fname, r["url"], now, size, sha])
            print(f"{fname:60s} {size/1e6:6.1f} MB")


if __name__ == "__main__":
    main()
