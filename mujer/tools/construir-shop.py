#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Arma shop.html de Vicky a partir del shop de Emiliano (../OutFit/shop.html) como molde.

Las prendas (var PC) salen del shop.html de Vicky si ya existe —así se respeta lo que
el ciclo mensual (OutFit/tools/ciclo/publicar.py --raiz OutFit-Vicky) haya dejado—;
si no existe, arranca vacío. Los percheros, la cuenta y los rótulos se recalculan
desde esas prendas cada vez.

    py tools/construir-shop.py
"""
import hashlib, json, os, re

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOLDE = os.path.join(os.path.dirname(AQUI), "hombre", "shop.html")
SALIDA = os.path.join(AQUI, "shop.html")
PERFIL = json.load(open(os.path.join(AQUI, "perfil", "vicky.json"), encoding="utf-8"))

# sin CLAVE_GUIA se conserva la clave del molde (la misma que la de Emiliano)
CLAVE = os.environ.get('CLAVE_GUIA')
ROTULO = {"pantalon": "Pantalones", "falda": "Faldas", "vestido": "Vestidos", "blusa": "Blusas y camisas",
          "remera": "Remeras", "tejido": "Tejidos", "saco": "Sacos y blazers", "abrigo": "Abrigos",
          "calzado": "Calzado", "cartera": "Carteras", "joya": "Joyas", "accesorio": "Accesorios"}
NUM = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve", "diez", "once", "doce"]


def leer_pc(doc):
    i = doc.index("var PC=") + 7
    return json.JSONDecoder().raw_decode(doc[i:])


def cambiar(doc, viejo, nuevo, veces=1):
    assert doc.count(viejo) >= 1, f"no encuentro en el molde: {viejo[:70]}"
    return doc.replace(viejo, nuevo) if veces == 0 else doc.replace(viejo, nuevo, veces)


def main():
    doc = open(MOLDE, encoding="utf-8").read()

    cats = PERFIL["categorias"]
    pc = {"pref": [], "cats": cats, "items": []}
    if os.path.exists(SALIDA):
        previo, _ = leer_pc(open(SALIDA, encoding="utf-8").read())
        if previo.get("cats") == cats:
            pc = previo
    items = pc["items"]
    # el sello "Elegida": las piezas de los looks
    ruta_looks = os.path.join(AQUI, "data", "looks.json")
    en_looks = {u for L in json.load(open(ruta_looks, encoding="utf-8")) for u in L["piezas"]} if os.path.exists(ruta_looks) else set()
    for f in items:
        f[9] = 1 if f[1] in en_looks else 0
    cuenta = [sum(1 for f in items if f[4] == k) for k in range(len(cats))]
    vivas = [k for k in range(len(cats)) if cuenta[k]] or [0]
    n_perch = len(vivas)
    meta = json.load(open(os.path.join(AQUI, "data", "ciclo", "candidatas.json"), encoding="utf-8")) \
        if os.path.exists(os.path.join(AQUI, "data", "ciclo", "candidatas.json")) else {}
    fecha = (meta.get("fecha") or "")[:10]
    fecha_txt = "/".join(reversed(fecha.split("-"))) if fecha else "—"
    if not fecha and os.path.exists(SALIDA):
        # sin candidatas.json (no se publica) se conserva la fecha de la última lectura
        m = re.search(r"relevados el <strong>([0-9/]+)</strong>", open(SALIDA, encoding="utf-8").read())
        fecha_txt = m.group(1) if m else fecha_txt

    # — cabecera, portón, memoria —
    doc = cambiar(doc, "<title>Tu shop a medida · Emiliano</title>", "<title>Tu shop a medida · Vicky</title>")
    doc = re.sub(r'<meta name="description" content="[^"]*">',
                 '<meta name="description" content="El guardarropa de Vicky: prendas de sus marcas que pasan su paleta, '
                 'su silueta y su talle. Majo Ciancaglini, Imagen Personal.">', doc, count=1)
    doc = doc.replace("GUÍA DE ESTILO DE EMILIANO", "GUÍA DE ESTILO DE VICKY")
    doc = cambiar(doc, '<p class="titulo" id="porton-t">Guía de estilo de Emiliano</p>',
                  '<p class="titulo" id="porton-t">Guía de estilo de Vicky</p>')
    if CLAVE:
        doc = re.sub(r"var CLAVE='[0-9a-f]{64}';", "var CLAVE='%s';" % hashlib.sha256(CLAVE.encode()).hexdigest(), doc, count=1)
    doc = cambiar(doc, "var MEMORIA='mc-guia-emiliano';", "var MEMORIA='mc-guia-vicky';")
    doc = cambiar(doc, "var PLACARD='mc-placard-emiliano';", "var PLACARD='mc-placard-vicky';")

    # — portada —
    doc = cambiar(doc, '<p class="corner bl v-datos">Agosto 2026</p>', '<p class="corner bl v-datos">Septiembre 2026</p>')
    doc = cambiar(doc, "tu paleta de invierno profundo, la silueta que te corresponde y tu talle comprable.",
                  "tu paleta de otoño cálido, la silueta que te corresponde y tu talle comprable.")
    doc = cambiar(doc, "9 percheros · tu talle · stock del día", f"{n_perch} percheros · XS y XXS · stock del día")
    lema = "XS · XXS · OTOÑO CÁLIDO · TIRO ALTO · CINTURA MARCADA · ESCOTE EN V · METALES DORADOS &nbsp;·&nbsp;"
    doc = re.sub(r"(<div class=\"mq\" aria-hidden=\"true\"><span>\n)(.*\n)(.*\n)", lambda m: m.group(1) + "  " + lema + "\n  " + lema + "\n", doc, count=1)

    # — percheros —
    doc = cambiar(doc, '<span class="v-datos" data-scramble>Nueve percheros</span>',
                  f'<span class="v-datos" data-scramble>{NUM[n_perch].capitalize()} percheros</span>')
    doc = re.sub(r"relevados el <strong>[0-9/]+</strong>", f"relevados el <strong>{fecha_txt}</strong>", doc, count=1)
    botones = "".join(
        f'<button type="button" role="radio" aria-checked="{"true" if j == 0 else "false"}" tabindex="{0 if j == 0 else -1}" '
        f'data-c="{k}">{ROTULO.get(cats[k], cats[k])}<span class="n">{cuenta[k]}</span></button>'
        for j, k in enumerate(vivas))
    doc = re.sub(r'<div class="perch" role="radiogroup"[^\n]*</div>',
                 f'<div class="perch" role="radiogroup" aria-label="Los percheros de tu guardarropa">{botones}</div>', doc, count=1)
    doc = cambiar(doc, "var cat=0, blo=''", f"var cat={vivas[0]}, blo=''")
    doc = cambiar(doc, "grupoRadio([].slice.call(document.querySelectorAll('.perch button')),function(i){cat=i;repintar();},true);",
                  "var perchas=[].slice.call(document.querySelectorAll('.perch button'));\n"
                  "    grupoRadio(perchas,function(i){cat=+perchas[i].getAttribute('data-c');repintar();},true);")

    # — las cifras —
    precios = [f[3] for f in items if f[3]]
    por_nivel = [sum(1 for f in items if f[6] == k) for k in range(3)]
    pesos = lambda n: "$ " + f"{n:,}".replace(",", ".")
    # arranque mínimo: el pantalón, el saco y el calzado de base más accesibles que hoy están
    def barato(cs):
        ops = [f for f in items if cats[f[4]] in cs and f[6] == 0 and f[3] and not f[10]]
        return min(ops, key=lambda f: f[3]) if ops else None
    trio = [barato(["pantalon"]), barato(["saco"]), barato(["calzado"])]
    arr = (pesos(sum(f[3] for f in trio)), " + ".join(f[0] for f in trio) + ": tu base") if all(trio) \
        else ("—", "pantalón tiro alto + blazer + calzado de cuero: tu base")
    doc = re.sub(r'(<span class="v-datos">Tu arranque mínimo</span><span class="cifra"[^>]*>)[^<]*(</span><span class="unidad">)[^<]*',
                 lambda m: m.group(1) + arr[0] + m.group(2) + arr[1], doc, count=1)
    doc = re.sub(r'(<span class="v-datos">Todo lo que pasa el filtro</span><span class="cifra"[^>]*>)[^<]*(</span><span class="unidad">)[^<]*',
                 lambda m: m.group(1) + str(len(items)) + m.group(2) + f"prendas en {n_perch} percheros"
                 + (f" · de {pesos(min(precios))} a {pesos(max(precios))}" if precios else ""), doc, count=1)
    doc = re.sub(r"(基</span> base · )\d+(<br>.*?橋</span> puente · )\d+(<br>.*?表現</span> expresión · )\d+",
                 lambda m: f"{m.group(1)}{por_nivel[0]}{m.group(2)}{por_nivel[1]}{m.group(3)}{por_nivel[2]}", doc, count=1, flags=re.S)

    # — sin el botón del Worker de Emiliano —
    doc = re.sub(r'\n  <div class="aldia rev">.*?\n  </div>\n(?=</section>)', "\n", doc, count=1, flags=re.S)
    doc = re.sub(r"\n  /\* — ponerlo al día: pide la lectura al Worker.*?\n  \}\)\(\);\n(?=</script>)", "\n", doc, count=1, flags=re.S)
    assert "workers.dev" not in doc and "guia-estilo-emiliano" not in doc

    # — sin los instrumentos de la guía de Emiliano (EST, MAR, CTX, FAM…): solo queda grupoRadio —
    i = doc.index("  /* ═══ INSTRUMENTOS ═══ */")
    j = doc.index("  /* — tu placard")
    g0 = doc.index("  function grupoRadio(", i)
    g1 = doc.index("\n    return sel;\n  }\n", g0) + len("\n    return sel;\n  }\n")
    doc = doc[:i] + doc[g0:g1] + "\n" + doc[j:]

    # — pie —
    doc = cambiar(doc, '<p class="v-datos" style="text-align:right">Tu shop · agosto 2026</p>',
                  f'<p class="v-datos" style="text-align:right">Tu shop · relevado el {fecha_txt}</p>')

    # — las prendas —
    i = doc.index("var PC=") + 7
    _, fin = leer_pc(doc)
    doc = doc[:i] + json.dumps(pc, ensure_ascii=False, separators=(",", ":")) + doc[i + fin:]

    for rastro in ("Emiliano", "emiliano", "invierno profundo", "Aula universitaria"):
        assert rastro not in doc, f"quedó un rastro del molde: {rastro}"
    open(SALIDA, "w", encoding="utf-8", newline="\n").write(doc)
    print(f"shop.html {len(doc)//1024} KB · {len(items)} prendas en {n_perch} percheros")


if __name__ == "__main__":
    main()
