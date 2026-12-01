"""Espera a que Cloudflare desbloquee decathlon.es y lanza scrape_es_fast.

Prueba una URL cada 4 minutos (max ~4h). Cuando responde 200 con contenido,
ejecuta el scraper completo. Log en watchdog_es.log.
"""
import json
import time
import scrape_es_fast as s
from curl_cffi import requests as cr

TEST_URL = ("https://www.decathlon.es/es/p/cadena-bicicleta-bmx/"
            "100386/m8333195.json")
LOG = open("watchdog_es.log", "a", encoding="utf-8")


def log(msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    LOG.write(line + "\n")
    LOG.flush()


def desbloqueado():
    try:
        r = cr.get(TEST_URL, impersonate="chrome", timeout=40)
        return r.status_code == 200 and "ld+json" in r.text
    except Exception:
        return False


def main():
    intentos = 0
    while not desbloqueado():
        intentos += 1
        log(f"bloqueado (intento {intentos}), espero 4 min...")
        if intentos > 60:
            log("timeout 4h, abortando")
            return
        time.sleep(240)
    log("DESBLOQUEADO - arrancando scrape")
    s.main()
    log("scrape terminado")


if __name__ == "__main__":
    main()
