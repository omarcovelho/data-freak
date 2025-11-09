import requests
from pathlib import Path
import json
from datetime import datetime

RAW_DATA_PATH = Path(__file__).parent.parent / "data" / "raw"
RAW_DATA_PATH.mkdir(parents=True, exist_ok=True)

# Banco Central series
SOURCES = {
    "ipca":       {"code": 433,  "freq": "M"},  # IPCA mensal
    "selic_meta": {"code": 432,  "freq": "D"},  # Selic Meta (daily format)
    "selic_over": {"code": 1178, "freq": "D"},  # Selic Over (daily effective rate)
    "usd":        {"code": 3696, "freq": "M"},  # PTAX média mensal
    "ipca_meta":  {"code": 13521, "freq": "Y"}  # Meta IPCA anual
}

MAX_YEAR_CHUNK = 10
REQUEST_TIMEOUT = 60 #seconds

def safe_get(url: str):
    r = requests.get(url, timeout=REQUEST_TIMEOUT)
    if r.status_code == 404:
        print(f"Skipping missing data (404): {url}")
        return None
    r.raise_for_status()  # raises for all 4xx/5xx except 404 above
    return r.json()

def fetch_sgs_series_by_chunks(code: int,  start_date: str = "01/01/1900", end_date: str = None):
    
    end_date = end_date or datetime.now().strftime("%d/%m/%Y")
    url_base = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados?formato=json"
    data = []

    start_year = int(start_date.split("/")[-1])
    end_year = int(end_date.split("/")[-1])

    if end_year - start_year > MAX_YEAR_CHUNK:
        for y0 in range(start_year, end_year + 1, MAX_YEAR_CHUNK):
            y1 = min(y0 + 9, end_year)
            url = f"{url_base}&dataInicial=01/01/{y0}&dataFinal=31/12/{y1}"
            print(f"Fetching chunk {y0}-{y1} for series {code} ... [{url}]")
            chunk = safe_get(url)
            if chunk:
                data.extend(chunk)
    else:
        # Single request
        url = f"{url_base}&dataInicial={start_date}&dataFinal={end_date}"
        print(f"Fetching full range {start_year}-{end_year} for series {code} ...")
        chunk = safe_get(url)
        if chunk:
            data = chunk

    return data


def main():
    for name, meta in SOURCES.items():
        code = meta["code"]
        freq = meta["freq"].upper()

        # Daily series may require chunking
        if freq == "D":
            data = fetch_sgs_series_by_chunks(code, start_date="01/01/1900")
        else:
            url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados?formato=json"
            print(f"📦 Fetching full {freq}-series {name} ({code}) ...")
            r = requests.get(url, timeout=REQUEST_TIMEOUT)
            r.raise_for_status()
            data = r.json()

        out_file = RAW_DATA_PATH / f"{name}.json"
        with out_file.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"✅ Saved {name}.json ({len(data)} records)")

if __name__ == "__main__":
    main()

        
