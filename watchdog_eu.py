"""Espera a que Cloudflare desbloquee un dominio decathlon.* y lanza el scraper.

Uso: python watchdog_eu.py fr|es|de|it|uk
Prueba una URL cada 4 min (max ~12h). Log en watchdog_{pais}.log.
"""
import json
import sys
import time
from pathlib import Path

import scrape_es_fast as s
from curl_cffi import requests as cr

BASE = Path(__file__).parent
PAIS = sys.argv[1] if len(sys.argv) > 1 else "fr"
DOMINIOS = {"fr": "https://www.decathlon.fr",
            "es": "https://www.decathlon.es",
            "de": "https://www.decathlon.de",
            "it": "https://www.decathlon.it",
            "uk": "https://www.decathlon.co.uk",
            "ie": "https://www.decathlon.ie",
            "nl": "https://www.decathlon.nl",
            "pt": "https://www.decathlon.pt",
            "cl": "https://www.decathlon.cl",
            "uy": "https://www.decathlon.com.uy",
            "co": "https://www.decathlon.com.co",
            "pe": "https://www.decathlon.com.pe",
            "py": "https://www.decathlon.com.py",
            "sv": "https://www.decathlon.com.sv",
            "pa": "https://www.decathlon.com.pa",
            "mx": "https://www.decathlon.mx"}
LOCALES = {"fr": "", "es": "/es", "de": "", "it": "", "uk": "", "ie": "", "nl": "", "pt": ""}

LOG = open(BASE / f"watchdog_{PAIS}.log", "a", encoding="utf-8")


def log(msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    LOG.write(line + "\n")
    LOG.flush()


def test_url():
    cands = json.load(open(BASE / f"{PAIS}_candidatas.json", encoding="utf-8"))
    return cands[len(cands) // 2] + ".json"


def desbloqueado():
    try:
        r = cr.get(test_url(), impersonate="chrome", timeout=40)
        return r.status_code == 200 and "ld+json" in r.text
    except Exception:
        return False


def main():
    intentos = 0
    while not desbloqueado():
        intentos += 1
        log(f"bloqueado (intento {intentos}), espero 4 min...")
        if intentos > 180:
            log("timeout 12h, abortando")
            return
        time.sleep(240)
    log("DESBLOQUEADO - arrancando scrape")
    s.main(PAIS)
    log("scrape terminado")


if __name__ == "__main__":
    main()
