#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CURAR — lo interpretativo: Claude mira cada prenda candidata con el perfil delante
=================================================================================

Segundo paso del ciclo mensual. Toma data/ciclo/candidatas.json (lo que ya pasó
talle, género, categoría y color por código) y, para cada prenda que todavía no está
en el shop, le pide a Claude que mire la foto y decida:

  · si entra (color real de la prenda, silueta, coherencia con el universo)
  · en qué bloque del cuerpo trabaja (B1–B4) y en qué nivel (Base, Puente, Expresión)
  · el porqué, en la voz del informe: efecto y decisión, no regla

Respuesta con esquema fijo (structured outputs). Tope de gasto en dólares: al
llegar, deja de pedir y guarda lo hecho. Necesita ANTHROPIC_API_KEY; sin ella sale
sin error y el ciclo sigue sin sumar prendas.

    python tools/ciclo/curar.py                  # hasta 150 prendas, tope US$ 4
    python tools/ciclo/curar.py --maximo 5       # prueba chica
"""
import argparse, base64, concurrent.futures as fut, io, json, os, re, sys, threading, urllib.request
from datetime import datetime, timezone

def _raiz():
    """Carpeta del sitio: por defecto la de este repo; --raiz <carpeta> para correr el ciclo sobre otro shop."""
    if "--raiz" in sys.argv and sys.argv.index("--raiz") + 1 < len(sys.argv):
        return os.path.abspath(sys.argv[sys.argv.index("--raiz") + 1])
    repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    # el dossier de Emiliano vive en hombre/ (la raíz del sitio es la home)
    return os.path.join(repo, "hombre") if os.path.isdir(os.path.join(repo, "hombre")) else repo


RAIZ = _raiz()
CICLO = os.path.join(RAIZ, "data", "ciclo")
MODELO = "claude-opus-5-5"
PRECIO_ENTRADA, PRECIO_SALIDA, PRECIO_CACHE = 4.0, 20.0, 0.20   # US$ por millón de tokens

ESQUEMA = {
    "type": "object",
    "properties": {
        "incluir": {"type": "boolean"},
        "motivo": {"type": "string", "description": "Si no entra, por qué en pocas palabras. Si entra, vacío."},
        "bloque": {"type": "integer", "enum": [0, 1, 2, 3], "description": "0=B1, 1=B2, 2=B3, 3=B4"},
        "nivel": {"type": "integer", "enum": [0, 1, 2], "description": "0=Base, 1=Puente, 2=Expresión"},
        "tono": {"type": "string", "description": "HEX de la paleta más cercano al color real de la prenda"},
        "por_que": {"type": "string"},
    },
    "required": ["incluir", "motivo", "bloque", "nivel", "tono", "por_que"],
    "additionalProperties": False,
}


def leer_pc(ruta):
    doc = open(ruta, encoding="utf-8").read()
    i = doc.index("var PC=") + 7
    pc, _ = json.JSONDecoder().raw_decode(doc[i:])
    return pc


def sistema(perfil, ejemplos):
    pal = {}
    for hx, fam in perfil["paleta"]:
        pal.setdefault(fam, []).append(hx)
    paleta = "\n".join(f"- {fam}: {', '.join(hs)}" for fam, hs in pal.items())
    bloques = "\n".join(f"- {i} = {b[0]} · {b[1]} · {b[2]}: {b[3]}" for i, b in enumerate(perfil["bloques"]))
    niveles = "\n".join(f"- {i} = {n[0]}: {n[1]}" for i, n in enumerate(perfil["niveles"]))
    silueta = "\n".join(f"- {s}" for s in perfil["silueta"])
    ej = "\n".join(f"- {e}" for e in ejemplos)
    evitar = ", ".join(perfil["voz"]["evitar"])
    descartes = perfil.get("descartes", "si contradice la silueta descripta arriba")
    g = perfil.get("genero_texto") or ({"es": "de mujer", "otro": "Si la foto muestra a un hombre o el corte es claramente masculino, no entra."}
                                       if perfil.get("genero") == "mujer" else
                                       {"es": "de hombre", "otro": "Si la foto muestra a una mujer o el corte es claramente femenino, no entra."})
    return f"""Trabajás en el estudio de una asesora de imagen. Para el shop personal de {perfil['cliente']} revisás prendas reales de tiendas argentinas que ya pasaron, por código, su talle, que sean {g['es']} y su categoría. Tu trabajo es la parte que el código no ve: mirar la foto y decidir si la prenda le suma a este guardarropa, ubicarla en su sistema y escribir en una línea por qué.

## El perfil
Universo: {perfil['universo']}

Paleta personal ({len(perfil['paleta'])} tonos, {perfil.get('estacion', '')}). {perfil['color'].get('regla', 'Una prenda entra si su color dominante real cae en esta paleta o es pariente cercano.')}
{paleta}

Silueta:
{silueta}

Bloques del cuerpo (respondé el número):
{bloques}

Niveles de intensidad (respondé el número):
{niveles}

## Cómo decidir
- Mirá la prenda, no el fondo ni al modelo. {g['otro']}
- No entra si el color dominante está fuera de la paleta, {descartes}, si es un básico sin nada que decir que ya abunda, o si la foto no deja ver la prenda.
- Ante la duda razonable, entra: el shop es una vidriera amplia y la persona elige.
- bloque: {perfil.get('guia_bloques', 'el bloque del cuerpo donde la prenda hace su trabajo')}.
- nivel: Base si es sastrería, neutro o clásico; Puente si suma un gesto (color de la paleta, textura, forma); Expresión si es color pleno, estampa, volumen o referencia literal.
- tono: el HEX de la paleta más cercano al color real de la prenda.

## Cómo escribir el porqué
Una o dos frases cortas, menos de 140 caracteres. Arrancá por el color o la materia, seguí por el efecto en la silueta o en el sistema. Concreto: nombrá el tono, el corte, el detalle. Hablá de efectos y decisiones, no de reglas. Sin las palabras: {evitar}. Sin signos de exclamación, sin emojis, sin vender.

Así suenan los porqués del shop:
{ej}

Si no entra, por_que va vacío y motivo dice por qué en pocas palabras. Si entra, motivo va vacío."""


class Caja:
    """Lleva la cuenta del gasto y corta al llegar al tope."""
    def __init__(self, tope):
        self.tope, self.gastado, self.lock = tope, 0.0, threading.Lock()

    def sumar(self, u):
        costo = ((u.input_tokens or 0) * PRECIO_ENTRADA + (u.output_tokens or 0) * PRECIO_SALIDA
                 + (getattr(u, "cache_creation_input_tokens", 0) or 0) * PRECIO_ENTRADA * 1.25
                 + (getattr(u, "cache_read_input_tokens", 0) or 0) * PRECIO_CACHE) / 1e6
        with self.lock:
            self.gastado += costo
        return costo

    @property
    def agotada(self):
        return self.gastado >= self.tope


def foto_base64(url):
    from PIL import Image
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 ciclo-shop/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        im = Image.open(io.BytesIO(r.read())).convert("RGB")
    im.thumbnail((1024, 1024))
    b = io.BytesIO(); im.save(b, "JPEG", quality=85)
    return base64.standard_b64encode(b.getvalue()).decode()


def curar_una(cliente, sis, c, caja):
    import anthropic
    if caja.agotada:
        return None
    datos = (f"Marca: {c['marca']}" + (f" (eje {c['eje']})" if c.get("eje") else "") +
             f"\nPrenda: {c['nombre']}\nCategoría: {c['categoria']}\nTalle disponible: {c['talle_txt']}"
             + (f"\nPrecio: $ {c['precio']:,}".replace(",", ".") if c.get("precio") else "")
             + (f"\nColor medido por código: {c['color']['tono']} ({c['color']['familia']}), distancia {c['color']['de']}"
                if (c.get("color") or {}).get("tono") else ""))
    fuentes = [{"type": "url", "url": c["imagen"]}]
    for intento in range(2):
        contenido = [{"type": "image", "source": fuentes[-1]}, {"type": "text", "text": datos}]
        try:
            r = cliente.beta.messages.create(
                model=MODELO, max_tokens=4000,
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                thinking={"type": "adaptive"},
                output_config={"effort": "medium", "format": {"type": "json_schema", "schema": ESQUEMA}},
                system=[{"type": "text", "text": sis, "cache_control": {"type": "ephemeral", "ttl": "1h"}}],
                messages=[{"role": "user", "content": contenido}],
            )
        except anthropic.BadRequestError as e:
            # la tienda no deja que la API baje la foto: la mandamos nosotros
            if intento == 0:
                try:
                    fuentes.append({"type": "base64", "media_type": "image/jpeg", "data": foto_base64(c["imagen"])})
                    continue
                except Exception:
                    pass
            return {"error": f"pedido rechazado: {e.message[:120]}"}
        caja.sumar(r.usage)
        if r.stop_reason == "refusal":
            return {"error": "Claude no respondió (refusal)"}
        if r.stop_reason == "max_tokens":
            return {"error": "respuesta cortada"}
        texto = next((b.text for b in r.content if b.type == "text"), "")
        try:
            return json.loads(texto)
        except json.JSONDecodeError:
            return {"error": "respuesta ilegible"}
    return {"error": "sin foto legible"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", help="carpeta del sitio (por defecto, este repo)")
    ap.add_argument("--perfil", default=os.path.join(RAIZ, "perfil", "emiliano.json"))
    ap.add_argument("--maximo", type=int, default=150, help="prendas nuevas a revisar por ciclo")
    ap.add_argument("--por-marca", type=int, default=12, help="máximo de prendas nuevas por marca")
    ap.add_argument("--tope-usd", type=float, default=4.0, help="gasto máximo del ciclo en dólares")
    ap.add_argument("--hilos", type=int, default=4)
    args = ap.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Sin ANTHROPIC_API_KEY: este ciclo no suma prendas nuevas (el resto sigue igual).")
        json.dump({"fecha": None, "curadas": [], "nota": "sin clave"}, open(os.path.join(CICLO, "curadas.json"), "w", encoding="utf-8"))
        return

    import anthropic
    perfil = json.load(open(args.perfil, encoding="utf-8"))
    cand = json.load(open(os.path.join(CICLO, "candidatas.json"), encoding="utf-8"))["candidatas"]
    ruta_shop = os.path.join(RAIZ, "shop.html")
    pc = leer_pc(ruta_shop) if os.path.exists(ruta_shop) else {"items": []}
    ya = {f[1].rstrip("/").split("?")[0].lower() for f in pc["items"]}

    nuevas = [c for c in cand if c["url"].rstrip("/").lower() not in ya and c.get("imagen") and c.get("grupo") != "afuera"]
    # reparto: una vuelta por marca, rotando categorías, lo de color más cercano primero dentro de cada una.
    # Así el cupo del mes no se lo lleva una sola tienda ni una sola categoría.
    orden = {"tuyo": 0, "pariente": 1, "sin medir": 2}
    colas = {}
    for c in sorted(nuevas, key=lambda c: (orden.get(c.get("grupo"), 3), (c.get("color") or {}).get("de", 99))):
        colas.setdefault(c["marca"], {}).setdefault(c["categoria"], []).append(c)
    giro = {m: 0 for m in colas}
    elegidas, por_marca = [], {m: 0 for m in colas}
    while len(elegidas) < args.maximo and any(colas.values()):
        for m in list(colas):
            cats = [k for k in colas[m] if colas[m][k]]
            if not cats or por_marca[m] >= args.por_marca:
                colas.pop(m); continue
            cat = cats[giro[m] % len(cats)]; giro[m] += 1
            elegidas.append(colas[m][cat].pop(0)); por_marca[m] += 1
            if len(elegidas) >= args.maximo:
                break
    por_marca = {m: n for m, n in por_marca.items() if n}

    # porqués reales del shop como muestra de voz: fijos (orden estable) para que el sistema quede en caché
    ejemplos = perfil.get("ejemplos_por_que") or [f[8] for f in pc["items"] if f[9] and f[8]][:14]
    sis = sistema(perfil, ejemplos)
    cliente = anthropic.Anthropic()
    caja = Caja(args.tope_usd)
    print(f"Candidatas nuevas: {len(nuevas)} · reviso {len(elegidas)} ({len(por_marca)} marcas) · tope US$ {args.tope_usd}", flush=True)

    hechas = []
    with fut.ThreadPoolExecutor(args.hilos) as ex:
        for c, r in zip(elegidas, ex.map(lambda c: curar_una(cliente, sis, c, caja), elegidas)):
            if r is None:
                continue
            c = dict(c, decision=r)
            hechas.append(c)
            marca = "✓" if r.get("incluir") else ("!" if r.get("error") else "·")
            print(f"  {marca} {c['marca'][:18]:18} {c['nombre'][:40]:40} {r.get('por_que') or r.get('motivo') or r.get('error', '')}"[:170], flush=True)

    entran = [c for c in hechas if c["decision"].get("incluir")]
    json.dump({"fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"), "modelo": MODELO,
               "gasto_usd": round(caja.gastado, 3), "revisadas": len(hechas), "curadas": hechas},
              open(os.path.join(CICLO, "curadas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nRevisadas {len(hechas)} · entran {len(entran)} · gasto US$ {caja.gastado:.2f}"
          + (" (tope alcanzado)" if caja.agotada else ""))


if __name__ == "__main__":
    main()
