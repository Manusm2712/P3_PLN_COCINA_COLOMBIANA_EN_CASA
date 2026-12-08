"""Descarga el corpus (PDF, HTML y TXT) y genera corpus/inventario.csv.

Uso, desde la raíz del proyecto:
    python scripts/descargar_corpus.py

Lee corpus/fuentes.csv. Los documentos que ya existan no se vuelven a descargar.
También descarga el registro FoodKeeper (USDA FSIS, en español) a datos/foodkeeper_es.json.
"""
import csv
import json
import re
import sys
import time
import unicodedata
from datetime import date
from pathlib import Path

import requests

RAIZ = Path(__file__).resolve().parent.parent
CORPUS = RAIZ / "corpus"
DATOS = RAIZ / "datos"
API_WIKI = "https://es.wikipedia.org/w/api.php"
CABECERAS = {
    "User-Agent": "Practica3-PLN-UNAL/1.0 (proyecto academico; Universidad Nacional de Colombia)",
}
URLS_FOODKEEPER = [
    "https://www.fsis.usda.gov/shared/data/ES/foodkeeper.json",
    "http://www.fsis.usda.gov/shared/data/ES/foodkeeper.json",
]
HOY = date.today().isoformat()
PAUSA_WIKIPEDIA = 3  # segundos entre solicitudes, para no recibir el error 429

sesion = requests.Session()
sesion.headers.update(CABECERAS)


def slug(texto):
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "_", texto).strip("_").lower()[:50]


def pedir(url, intentos=6, **kwargs):
    for intento in range(1, intentos + 1):
        try:
            r = sesion.get(url, timeout=60, **kwargs)
            if r.status_code == 429:
                espera = max(int(r.headers.get("Retry-After", 0) or 0), 15 * intento)
                print(f"   Wikipedia pide esperar (429): {espera} s…")
                time.sleep(espera)
                continue
            r.raise_for_status()
            return r
        except requests.HTTPError:
            raise
        except requests.RequestException as error:
            print(f"   reintento {intento}: {error}")
            time.sleep(5 * intento)
    raise RuntimeError(f"sin respuesta después de {intentos} intentos: {url}")


def descargar_pdf(fuente, destino):
    r = pedir(fuente["url_o_pagina"])
    if not r.content.startswith(b"%PDF"):
        raise ValueError("la respuesta no es un PDF")
    destino.write_bytes(r.content)
    return fuente["fecha_version"] or r.headers.get("Last-Modified", "s.f.")


def descargar_wiki_html(fuente, destino):
    params = {
        "action": "parse", "page": fuente["url_o_pagina"], "prop": "text|revid|displaytitle",
        "redirects": 1, "disableeditsection": 1, "disabletoc": 1,
        "format": "json", "formatversion": 2,
    }
    datos = pedir(API_WIKI, params=params).json()
    if "error" in datos:
        raise ValueError(datos["error"].get("info", "página no encontrada"))
    pagina = datos["parse"]
    titulo = re.sub("<[^>]+>", "", pagina["displaytitle"])
    url = f"https://es.wikipedia.org/wiki/{pagina['title'].replace(' ', '_')}"
    html = (
        "<!DOCTYPE html>\n<html lang=\"es\"><head><meta charset=\"utf-8\">"
        f"<title>{titulo}</title><meta name=\"source\" content=\"{url}\"></head>"
        f"<body><h1>{titulo}</h1>\n{pagina['text']}\n</body></html>"
    )
    destino.write_text(html, encoding="utf-8")
    return f"revisión {pagina['revid']} (descargado {HOY})"


def descargar_wiki_txt(fuente, destino):
    params = {
        "action": "query", "prop": "extracts|revisions", "titles": fuente["url_o_pagina"],
        "explaintext": 1, "exsectionformat": "wiki", "redirects": 1,
        "rvprop": "ids|timestamp", "format": "json", "formatversion": 2,
    }
    pagina = pedir(API_WIKI, params=params).json()["query"]["pages"][0]
    if pagina.get("missing") or not pagina.get("extract"):
        raise ValueError("página no encontrada o vacía")
    revision = pagina["revisions"][0]
    destino.write_text(f"{pagina['title']}\n\n{pagina['extract']}", encoding="utf-8")
    return f"revisión {revision['revid']} ({revision['timestamp'][:10]})"


DESCARGADORES = {
    "pdf_url": descargar_pdf,
    "wikipedia_html": descargar_wiki_html,
    "wikipedia_txt": descargar_wiki_txt,
}


def descargar_foodkeeper():
    destino = DATOS / "foodkeeper_es.json"
    if destino.exists():
        print("FoodKeeper: ya existe.")
        return
    for url in URLS_FOODKEEPER:
        try:
            datos = pedir(url).json()
            destino.write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
            print("FoodKeeper: descargado.")
            return
        except Exception as error:
            print(f"FoodKeeper: falló {url} ({error})")
    print("FoodKeeper: descárguelo a mano (ver README, paso 3).")


def main():
    DATOS.mkdir(exist_ok=True)
    fuentes = list(csv.DictReader(open(CORPUS / "fuentes.csv", encoding="utf-8")))
    inventario, fallidos = [], []
    for fuente in fuentes:
        carpeta = CORPUS / fuente["formato"]
        carpeta.mkdir(exist_ok=True)
        destino = carpeta / f"{fuente['id']}_{slug(fuente['titulo'])}.{fuente['formato']}"
        try:
            if destino.exists():
                version = fuente["fecha_version"] or "ya descargado"
                previo = CORPUS / "inventario.csv"
                if previo.exists():
                    for fila in csv.DictReader(open(previo, encoding="utf-8")):
                        if fila["id"] == fuente["id"]:
                            version = fila["fecha_version"]
                print(f"{fuente['id']} ya existe")
            else:
                version = DESCARGADORES[fuente["tipo_fuente"]](fuente, destino)
                print(f"{fuente['id']} OK  {destino.name}")
                time.sleep(PAUSA_WIKIPEDIA if fuente["tipo_fuente"].startswith("wikipedia") else 0.5)
            inventario.append({
                "id": fuente["id"],
                "titulo": fuente["titulo"],
                "formato": fuente["formato"],
                "origen": fuente["origen"],
                "url": fuente["url_o_pagina"] if fuente["tipo_fuente"] == "pdf_url"
                else f"https://es.wikipedia.org/wiki/{fuente['url_o_pagina'].replace(' ', '_')}",
                "fecha_version": version,
                "archivo": str(destino.relative_to(RAIZ)).replace("\\", "/"),
                "tamano_kb": round(destino.stat().st_size / 1024, 1),
            })
        except Exception as error:
            fallidos.append(fuente["id"])
            print(f"{fuente['id']} FALLÓ: {error}")
            if destino.exists():
                destino.unlink()

    with open(CORPUS / "inventario.csv", "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(inventario[0].keys()))
        escritor.writeheader()
        escritor.writerows(inventario)

    descargar_foodkeeper()
    conteo = {f: sum(1 for d in inventario if d["formato"] == f) for f in ("pdf", "html", "txt")}
    print(f"\nDocumentos descargados: {len(inventario)} {conteo}")
    if fallidos:
        print("Fallaron:", ", ".join(fallidos), "→ vea el README (reemplazar fuentes).")
    if len(inventario) < 50:
        print("ATENCIÓN: hay menos de 50 documentos; agregue fuentes en corpus/fuentes.csv.")
        sys.exit(1)


if __name__ == "__main__":
    main()