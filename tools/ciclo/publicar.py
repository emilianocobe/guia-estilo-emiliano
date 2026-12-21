#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PUBLICAR — lleva el resultado del ciclo a la web
================================================

Tercer paso del ciclo mensual. Después de releer las tiendas (verificar-guardarropa)
y de curar lo nuevo (curar.py):

  1. Bajas: sale lo que la tienda dio de baja (ficha caída) y lo que lleva más de
     un ciclo sin tu talle. Si las bajas pasan de la mitad del shop, algo anda mal
     con la lectura y no se da de baja nada.
  2. Altas: entra lo que Claude aprobó, con su bloque, nivel y porqué.
  3. Looks: cada pieza que salió o se agotó se reemplaza por la más cercana del shop
     (misma categoría y nivel); si hay clave, Claude elige entre las opciones y
     reescribe la tesis y la nota del look para que nombren las prendas nuevas.
  4. Cifras: total de prendas, rango de precios, conteo por nivel, arranque mínimo,
     fecha del relevamiento — en shop.html, index.html y looks.html.
  5. Resumen del mes: data/ciclo/resumen-AAAA-MM.json y data/ciclo/ultimo.json (lo
     que muestra la web: qué entró, qué salió, qué cambió en los looks).

    python tools/ciclo/publicar.py            # aplica
    python tools/ciclo/publicar.py --ensayo   # muestra qué haría, sin tocar nada
"""
import argparse, json, os, re, sys
from datetime import datetime, timezone, timedelta

def _raiz():
    """Carpeta del sitio: por defecto la de este repo; --raiz <carpeta> para correr el ciclo sobre otro shop."""
    if "--raiz" in sys.argv and sys.argv.index("--raiz") + 1 < len(sys.argv):
        return os.path.abspath(sys.argv[sys.argv.index("--raiz") + 1])
    repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    # el dossier de Emiliano vive en hombre/ (la raíz del sitio es la home)
    return os.path.join(repo, "hombre") if os.path.isdir(os.path.join(repo, "hombre")) else repo


RAIZ = _raiz()
CICLO = os.path.join(RAIZ, "data", "ciclo")
SHOP, GUIA, LOOKS = (os.path.join(RAIZ, n) for n in ("shop.html", "index.html", "looks.html"))
HISTORIAL = os.path.join(CICLO, "historial.json")
DIAS_AGOTADA = 25          # una prenda sin tu talle sale en el ciclo siguiente
NIVEL = {"base": 0, "puente": 1, "expresion": 2, "expresión": 2}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]


def pesos(n):
    return "$ " + f"{int(n):,}".replace(",", ".")


def leer_var(doc, nombre):
    i = doc.index(f"var {nombre}=") + len(f"var {nombre}=")
    obj, fin = json.JSONDecoder().raw_decode(doc[i:])
    return obj, i, i + fin


def escribir_var(doc, nombre, obj):
    _, i, j = leer_var(doc, nombre)
    return doc[:i] + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + doc[j:]


def clave(url):
    return url.rstrip("/").split("?")[0].lower()


def img_url(pref, v):
    return v if isinstance(v, str) else pref[v[0]] + v[1]


# ───────────────────────────── bajas ─────────────────────────────
def bajas(pc, hist, hoy):
    quedan, salen = [], []
    for f in pc["items"]:
        h = hist.setdefault(clave(f[1]), {})
        if f[7] == "Ficha no disponible":
            salen.append((f, "la tienda la dio de baja"))
            continue
        if f[10]:
            desde = h.setdefault("agotada_desde", hoy.date().isoformat())
            if hoy - datetime.fromisoformat(desde).replace(tzinfo=timezone.utc) >= timedelta(days=DIAS_AGOTADA):
                salen.append((f, "sin tu talle desde " + desde))
                continue
        else:
            h.pop("agotada_desde", None)
        quedan.append(f)
    if len(salen) > len(pc["items"]) / 2:
        print(f"ATENCIÓN: saldrían {len(salen)} de {len(pc['items'])}. Parece una falla de lectura: no doy de baja nada.")
        return pc["items"], []
    return quedan, salen


# ───────────────────────────── altas ─────────────────────────────
def altas(pc, hist, hoy):
    ruta = os.path.join(CICLO, "curadas.json")
    if not os.path.exists(ruta):
        return []
    ya = {clave(f[1]) for f in pc["items"]}
    nuevas = []
    for c in json.load(open(ruta, encoding="utf-8")).get("curadas", []):
        d = c.get("decision") or {}
        if not d.get("incluir") or clave(c["url"]) in ya or not d.get("por_que"):
            continue
        ya.add(clave(c["url"]))
        fila = [c["nombre"], c["url"], c["imagen"], c.get("precio") or 0, pc["cats"].index(c["categoria"]),
                int(d["bloque"]), int(d["nivel"]), c["talle_txt"], d["por_que"].strip(), 0, 0, c["marca"],
                c.get("talle_obj") or "", f"{hoy:%Y-%m}"]   # [13] mes en que entró: el shop la muestra como Nueva
        nuevas.append(fila)
        hist.setdefault(clave(c["url"]), {})["alta"] = hoy.date().isoformat()
    return nuevas


# ───────────────────────────── looks ─────────────────────────────
def recomponer_looks(lk, pc, pc_viejo, usar_claude):
    """Reemplaza en cada look lo que salió del shop o se agotó."""
    vivo = {clave(f[1]): f for f in pc["items"]}
    viejo = {clave(f[1]): f for f in pc_viejo["items"]}
    cambios = []
    for L in lk["looks"]:
        niv = NIVEL.get(L.get("niv", "").lower(), 0)
        en_uso = {clave(p[1]) for p in L["piezas"]}
        faltan = []
        for k, p in enumerate(L["piezas"]):
            f = vivo.get(clave(p[1]))
            if f and not f[10]:
                # sigue: se actualizan precio, talle y foto con lo que leyó el verificador
                L["piezas"][k] = [p[0], f[1], img_url(pc["pref"], f[2]), f[3], f[7], f[11], 0]
                continue
            cat = (f or viejo.get(clave(p[1])) or [None] * 5)[4]
            opciones = [g for g in pc["items"] if g[4] == cat and not g[10] and clave(g[1]) not in en_uso]
            # misma intensidad primero, después la de al lado; dentro de eso, la misma marca y el precio más cercano
            opciones.sort(key=lambda g: (abs(g[6] - niv), g[11] != p[5], abs((g[3] or 0) - (p[3] or 0))))
            if not opciones:
                continue
            faltan.append({"k": k, "antes": p, "opciones": opciones[:8]})
        if not faltan:
            continue
        elegidas = None
        if usar_claude:
            try:
                elegidas = claude_recompone(L, faltan)
            except Exception as e:
                print(f"  (Claude no pudo recomponer {L['id']}: {type(e).__name__}; uso la opción más cercana)")
        for i, fa in enumerate(faltan):
            g = fa["opciones"][0]
            if elegidas:
                g = next((o for o in fa["opciones"] if clave(o[1]) == clave(elegidas["urls"][i])), g)
            L["piezas"][fa["k"]] = [g[0], g[1], img_url(pc["pref"], g[2]), g[3], g[7], g[11], 0]
            en_uso.add(clave(g[1]))
            cambios.append({"look": L["n"], "sale": fa["antes"][0], "entra": g[0], "marca": g[11]})
        if elegidas:
            L["tesis"], L["nota"] = elegidas["tesis"], elegidas["nota"]
    for L in lk["looks"]:
        L["total"] = str(sum(int(p[3] or 0) for p in L["piezas"]))
    return cambios


SISTEMA_LOOKS = ("Sos la asesora de imagen que armó estos looks. Recomponés un look cuando una prenda deja de estar "
                 "a la venta, con el mismo criterio de color, silueta y nivel con que se armó.")


def claude_recompone(L, faltan):
    import anthropic
    esquema = {"type": "object", "additionalProperties": False,
               "required": ["urls", "tesis", "nota"],
               "properties": {"urls": {"type": "array", "items": {"type": "string"}},
                              "tesis": {"type": "string"}, "nota": {"type": "string"}}}
    quedan = [p[0] + " (" + p[5] + ")" for k, p in enumerate(L["piezas"]) if k not in {f["k"] for f in faltan}]
    huecos = []
    for n, fa in enumerate(faltan, 1):
        ops = "\n".join(f"   - {o[0]} · {o[11]} · {pesos(o[3])} · {o[1]}\n     porqué: {o[8]}" for o in fa["opciones"])
        huecos.append(f"{n}. Sale: {fa['antes'][0]} ({fa['antes'][5]}). Opciones:\n{ops}")
    pedido = f"""Look "{L['n']}" · contexto: {L['ctx']} · nivel: {L['niv']}.
Tesis actual: {L['tesis']}
Nota actual: {L['nota']}

Piezas que siguen: {', '.join(quedan)}

Piezas que salieron del shop y hay que reemplazar (elegí una opción por hueco, en orden, y devolvé su URL exacta):
{chr(10).join(huecos)}

Después reescribí la tesis y la nota para que hablen de las prendas que quedan en el look. Mismo largo y mismo tono que las actuales: efecto y decisión, no reglas; castellano rioplatense, segunda persona. Si la tesis sigue siendo cierta, dejala igual."""
    r = anthropic.Anthropic().beta.messages.create(
        model="claude-opus-5-5", max_tokens=6000,
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        thinking={"type": "adaptive"},
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": esquema}},
        system=SISTEMA_LOOKS,
        messages=[{"role": "user", "content": pedido}],
    )
    if r.stop_reason != "end_turn":
        raise RuntimeError(r.stop_reason)
    d = json.loads(next(b.text for b in r.content if b.type == "text"))
    if len(d["urls"]) != len(faltan):
        raise ValueError("cantidad de urls")
    return d


def pintar_looks(doc, lk):
    for L in lk["looks"]:
        sec = re.search(r'(<section class="look obs" id="look-%s">)(.*?)(</section>)' % re.escape(L["id"]), doc, re.S)
        if not sec:
            continue
        cuerpo = sec.group(2)
        cuerpo = re.sub(r'(<p class="tesis[^"]*">).*?(</p>)', lambda m: m.group(1) + L["tesis"] + m.group(2), cuerpo, count=1, flags=re.S)
        cuerpo = re.sub(r'(<p class="nota[^"]*">).*?(</p>)', lambda m: m.group(1) + L["nota"] + m.group(2), cuerpo, count=1, flags=re.S)
        n = len(L["piezas"])
        cuerpo = re.sub(r"<span>\d+ piezas?</span>", f"<span>{n} pieza{'s' if n != 1 else ''}</span>", cuerpo, count=1)
        cuerpo = re.sub(r"(El look completo · <b>)\$ [\d.]+(</b>)", lambda m: m.group(1) + pesos(L["total"]) + m.group(2), cuerpo, count=1)
        doc = doc[:sec.start(2)] + cuerpo + doc[sec.end(2):]
    return doc


# ───────────────────────────── cifras ─────────────────────────────
def arranque(pc):
    """Pasos 01 a 03 de la ruta: pantalón, saco y calzado de base, el más accesible de cada uno."""
    partes, total = [], 0
    for cat, evitar in (("pantalon", r"bermuda|short|parachute|jogger|cargo|deportiv|baggy|babucha|jogging"),
                        ("saco", None), ("calzado", r"zapatilla|sneaker|ojota|sandalia")):
        if cat not in pc["cats"]:
            return None
        ci = pc["cats"].index(cat)
        ops = [f for f in pc["items"] if f[4] == ci and not f[10] and f[3] and f[6] == 0
               and not (evitar and re.search(evitar, f[0], re.I))]
        if not ops:
            ops = [f for f in pc["items"] if f[4] == ci and not f[10] and f[3]]
        if not ops:
            return None
        f = min(ops, key=lambda f: f[3])
        total += f[3]
        talle = (f[12] if len(f) > 12 else "").replace(",", "/")
        nombre = re.sub(r"\s+-\s+.*$", "", f[0]).strip()
        nombre = " ".join(nombre.split()[:3])
        # palabras en mayúscula sostenida (SACO GREGORY, PEDRO) → Saco Gregory, Pedro
        nombre = " ".join(w.capitalize() if w.isupper() and len(w) > 1 else w for w in nombre.split())
        partes.append(nombre + (f" {talle}" if talle and talle != "U" else ""))
    return total, " + ".join(partes)


def cifras(doc_shop, doc_guia, pc, hoy):
    n = len(pc["items"])
    precios = [f[3] for f in pc["items"] if f[3]]
    por_nivel = [sum(1 for f in pc["items"] if f[6] == k) for k in range(3)]
    s = doc_shop
    s = re.sub(r'(Todo lo que pasa el filtro</span><span class="cifra"[^>]*>)\d+(</span><span class="unidad">prendas en \d+ percheros · de )\$ [\d.]+ a \$ [\d.]+',
               lambda m: f"{m.group(1)}{n}{m.group(2)}{pesos(min(precios))} a {pesos(max(precios))}", s, count=1)
    for k, nombre in enumerate(("base", "puente", "expresión")):
        s = re.sub(r"(</span> %s · )\d+" % nombre, lambda m: m.group(1) + str(por_nivel[k]), s, count=1)
    s = re.sub(r"cada una de las \d+ prendas", f"cada una de las {n} prendas", s)
    s = re.sub(r"(Precios y stock relevados el <strong>)[\d/]+(</strong>)", lambda m: m.group(1) + hoy.strftime("%d/%m/%Y") + m.group(2), s, count=1)
    a = arranque(pc)
    if a:
        def poner(m):
            viejo = m.group(3)
            # se conserva la coletilla de cada shop: " — los pasos 01 a 03…" o ": tu base"
            cola = viejo[viejo.index(" — "):] if " — " in viejo else (viejo[viejo.rindex(": "):] if ": " in viejo else "")
            return m.group(1) + pesos(a[0]) + m.group(2) + a[1] + cola
        s = re.sub(r'(Tu arranque mínimo</span><span class="cifra"[^>]*>)[^<]*(</span><span class="unidad">)([^<]*)', poner, s, count=1)
    g = re.sub(r"\d+ prendas de estas marcas que pasan tu análisis", f"{n} prendas de estas marcas que pasan tu análisis", doc_guia)
    return s, g


def armador(ar, pc):
    """La copia que usa el armador de looks.html: misma lista, sin los porqués."""
    ar["pref"], ar["cats"] = pc["pref"], pc["cats"]
    ar["items"] = [[f[0], f[1], f[2], f[3], f[4], f[5], f[6], f[7], f[10], f[11]] for f in pc["items"]]


# ───────────────────────────── main ─────────────────────────────
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", help="carpeta del sitio (por defecto, este repo)")
    ap.add_argument("--ensayo", action="store_true")
    ap.add_argument("--perfil", default=os.path.join(RAIZ, "perfil", "emiliano.json"), help="perfil del cliente (JSON)")
    args = ap.parse_args()
    global SISTEMA_LOOKS
    hoy = datetime.now(timezone.utc)
    os.makedirs(CICLO, exist_ok=True)
    if args.perfil and os.path.exists(args.perfil):
        pf = json.load(open(args.perfil, encoding="utf-8"))
        SISTEMA_LOOKS = (f"Sos la asesora de imagen que armó estos looks para {pf['cliente']} ({pf.get('estacion', '')}; "
                         f"{pf.get('universo', '')}). " + " ".join(pf.get("silueta", [])[:5]) +
                         " Recomponés un look cuando una prenda deja de estar a la venta, con el mismo criterio.")
    hist = json.load(open(HISTORIAL, encoding="utf-8")) if os.path.exists(HISTORIAL) else {}

    shop = open(SHOP, encoding="utf-8").read()
    # looks.html e index.html son opcionales: otro shop puede no tenerlos
    looks = open(LOOKS, encoding="utf-8").read() if os.path.exists(LOOKS) else ""
    guia = open(GUIA, encoding="utf-8").read() if os.path.exists(GUIA) else ""
    pc, _, _ = leer_var(shop, "PC")
    pc_viejo = json.loads(json.dumps(pc))
    antes = len(pc["items"])

    pc["items"], salen = bajas(pc, hist, hoy)
    entran = altas(pc, hist, hoy)
    # lo nuevo entra al final de su perchero: el shop ya ordena lo disponible primero
    pc["items"] += entran
    if entran:
        pc["ciclo"] = f"{hoy:%Y-%m}"

    usar_claude = bool(os.environ.get("ANTHROPIC_API_KEY")) and not args.ensayo
    cambios_looks = []
    if "var LK=" in looks:
        lk, _, _ = leer_var(looks, "LK")
        cambios_looks = recomponer_looks(lk, pc, pc_viejo, usar_claude)
    if "var AR=" in looks:
        ar, _, _ = leer_var(looks, "AR")
        armador(ar, pc)

    print(f"Antes {antes} · salen {len(salen)} · entran {len(entran)} · quedan {len(pc['items'])}")
    for f, por in salen[:12]:
        print(f"  − {f[11][:18]:18} {f[0][:44]:44} {por}")
    for f in entran[:12]:
        print(f"  + {f[11][:18]:18} {f[0][:44]:44} {f[8][:60]}")
    for c in cambios_looks:
        print(f"  ↻ {c['look']}: sale {c['sale'][:34]} · entra {c['entra'][:34]} ({c['marca']})")
    if args.ensayo:
        print("\nEnsayo: no se tocó nada.")
        return

    shop = escribir_var(shop, "PC", pc)
    shop, guia = cifras(shop, guia, pc, hoy)
    if "var LK=" in looks:
        looks = pintar_looks(escribir_var(looks, "LK", lk), lk)
    if "var AR=" in looks:
        looks = escribir_var(looks, "AR", ar)
    for ruta, doc in ((SHOP, shop), (LOOKS, looks), (GUIA, guia)):
        if doc:
            open(ruta, "w", encoding="utf-8", newline="\n").write(doc)

    gasto = 0.0
    ruta_cur = os.path.join(CICLO, "curadas.json")
    if os.path.exists(ruta_cur):
        gasto = json.load(open(ruta_cur, encoding="utf-8")).get("gasto_usd") or 0.0
    marcas_nuevas = sorted({f[11] for f in entran} - {f[11] for f in pc_viejo["items"]})
    resumen = {
        "fecha": hoy.isoformat(timespec="seconds"),
        "mes": f"{MESES[hoy.month - 1]} {hoy.year}",
        "antes": antes, "despues": len(pc["items"]),
        "entran": [{"nombre": f[0], "marca": f[11], "url": f[1], "precio": f[3], "por_que": f[8]} for f in entran],
        "salen": [{"nombre": f[0], "marca": f[11], "motivo": por} for f, por in salen],
        "looks": cambios_looks, "marcas_nuevas": marcas_nuevas, "gasto_usd": gasto,
    }
    json.dump(resumen, open(os.path.join(CICLO, f"resumen-{hoy:%Y-%m}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    corto = dict(resumen, entran=len(entran), salen=len(salen), muestra=[
        {"nombre": f[0], "marca": f[11], "url": f[1]} for f in entran[:6]])
    json.dump(corto, open(os.path.join(CICLO, "ultimo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(hist, open(HISTORIAL, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
    print("Publicado en shop.html, looks.html e index.html.")


if __name__ == "__main__":
    main()
