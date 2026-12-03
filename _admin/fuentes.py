#!/usr/bin/env python3
"""Aloja localmente Inter y JetBrains Mono: quita a Google de cada visita.

Decision que importa: se piden los pesos SUELTOS (400;500;600;700), no el rango
variable. Google sirve EL MISMO fichero variable en los dos casos, pero declarado
en pesos discretos el navegador redondea 550/620/650/680/720 al mas cercano --que
es exactamente lo que pasa hoy--. Pedir el rango haria que esos pesos
intermedios se renderizaran de verdad, y eso cambiaria el aspecto del sitio sin
que nadie lo haya pedido. Se replica el comportamiento actual, bit a bit.
"""
import re, subprocess, sys
from pathlib import Path

RAIZ = Path.home() / "r0mato.github.io"
FUENTES = RAIZ / "assets/fonts"
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")
SUBSETS = {"latin"}                      # medido: 0 caracteres del sitio necesitan latin-ext
PEDIDO = "family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap"

def curl(url, binario=False):
    r = subprocess.run(["curl", "-sS", "-A", UA, url], capture_output=True)
    if r.returncode != 0:
        sys.exit(f"fallo al pedir {url}: {r.stderr.decode()[:200]}")
    return r.stdout if binario else r.stdout.decode()

css = curl(f"https://fonts.googleapis.com/css2?{PEDIDO}")
FUENTES.mkdir(parents=True, exist_ok=True)

# El CSS de Google va: /* subset */ seguido de su @font-face
bloques = re.findall(r"/\*\s*([\w-]+)\s*\*/\s*(@font-face\s*\{.*?\})", css, re.S)
if not bloques:
    sys.exit("no se reconocio el formato del CSS de Google")

salida, descargados, omitidos = [], {}, 0
for subset, bloque in bloques:
    if subset not in SUBSETS:
        omitidos += 1
        continue
    fam = re.search(r"font-family:\s*'([^']+)'", bloque).group(1)
    peso = re.search(r"font-weight:\s*([0-9]+)", bloque).group(1)
    url = re.search(r"url\((https://[^)]+\.woff2)\)", bloque).group(1)

    nombre = f"{fam.lower().replace(' ', '-')}-{peso}-{subset}.woff2"
    if url not in descargados:
        (FUENTES / nombre).write_bytes(curl(url, binario=True))
        descargados[url] = nombre
    local = descargados[url]          # el MISMO woff2 se reutiliza entre pesos

    nuevo = bloque.replace(url, f"/assets/fonts/{local}")
    salida.append(f"/* {fam} {peso} · {subset} */\n{nuevo}")

cab = """/* Tipografias alojadas aqui, no en Google.
 *
 * Antes cada visitante hacia dos peticiones a fonts.googleapis.com y
 * fonts.gstatic.com, y Google veia su IP en cada carga de pagina. Ahora no sale
 * nada del dominio, y el CSP ya no necesita permitir esos dos origenes.
 *
 * Generado por _admin/fuentes.py desde la MISMA peticion que habia en head.html,
 * con los pesos SUELTOS a proposito (no el rango variable): ver el comentario de
 * cabecera del script.
 *
 * Solo el subset latin. Medido sobre el sitio compilado: de los 112 caracteres
 * distintos que usa, los unicos fuera de latin son -> <- ─ ✅ ⚠, y esos tampoco
 * los cubre latin-ext, asi que ya hoy caen en fuente del sistema. latin-ext eran
 * 94 KB para 1166 puntos de codigo que no aparecen en ninguna pagina.
 *
 * Inter y JetBrains Mono son SIL Open Font License 1.1.
 * Licencias completas en assets/fonts/OFL-*.txt
 */

"""
(RAIZ / "assets/css/fuentes.css").write_text(cab + "\n".join(salida) + "\n", encoding="utf-8")

total = sum((FUENTES / n).stat().st_size for n in set(descargados.values()))
print(f"  {len(set(descargados.values()))} ficheros woff2 · {total/1024:.0f} KB en total")
print(f"  {len(salida)} bloques @font-face · {omitidos} bloques de otros subsets omitidos")
for n in sorted(set(descargados.values())):
    print(f"    {n:38} {(FUENTES/n).stat().st_size/1024:5.1f} KB")
