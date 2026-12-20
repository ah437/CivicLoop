"""Save a dated copy of the City of Toronto 311 file each time it is refreshed.

Why: the public file has no closed date, no request ID and no history. Dated copies
show how each year's requests change status, and they cannot be recovered later.

Data: "311 Service Requests - Customer Initiated", City of Toronto Open Data,
Open Government Licence - Toronto. This project is not affiliated with the City.
"""
import argparse
import datetime as dt
import hashlib
import http.client
import io
import json
import pathlib
import re
import time
import urllib.request
import zipfile

API = ("https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action/"
       "package_show?id=311-service-requests-customer-initiated")


def get(url, tries=4, timeout=180):
    """Download a URL, retrying slowly because the portal can take over a minute."""
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "student-311-study"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except (OSError, http.client.HTTPException):  # includes cut-off downloads
            if attempt == tries:
                raise
            time.sleep(2 ** attempt)


def pick(package, years):
    """Return {year: download_url} for the yearly ZIP files requested."""
    found = {}
    for res in package["result"]["resources"]:
        m = re.search(r"(20\d\d)", res["name"])
        if m and res["format"].upper() == "ZIP" and int(m[1]) in years:
            found[int(m[1])] = res["url"]
    return found


def check_zip(body):
    """Stop before saving an error page or a damaged file as if it were data."""
    try:
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            if z.testzip() or not any(n.lower().endswith(".csv") for n in z.namelist()):
                raise ValueError("ZIP is damaged or holds no CSV")
    except zipfile.BadZipFile:
        raise ValueError("Download is not a ZIP file") from None


def run(years, out, api=API, today=None):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else []
    today = today or dt.date.today().isoformat()
    saved = []
    found = pick(json.loads(get(api)), years)
    if not found:
        raise ValueError(f"No yearly ZIP files found for {sorted(years)}; has the portal changed?")
    for year, url in sorted(found.items()):
        body = get(url)
        check_zip(body)
        digest = hashlib.sha256(body).hexdigest()
        if any(m["year"] == year and m["sha256"] == digest for m in manifest):
            print(f"{year}: unchanged, nothing saved")
            continue
        name = f"sr{year}_{today}.zip"
        (out / name).write_bytes(body)
        manifest.append({"year": year, "file": name, "captured": today,
                         "sha256": digest, "bytes": len(body), "source": url})
        saved.append(name)
        print(f"{year}: saved {name} ({len(body):,} bytes)")
    manifest_path.write_text(json.dumps(manifest, indent=2))
    return saved


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    this_year = dt.date.today().year
    p.add_argument("--years", type=int, nargs="+", default=[this_year - 1, this_year])
    p.add_argument("--out", default="data/snapshots")
    a = p.parse_args()
    run(set(a.years), a.out)
