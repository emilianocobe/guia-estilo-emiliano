#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Arma looks.html de Vicky con la página de looks de Emiliano (../OutFit/looks.html) como molde.

Los looks salen de data/looks.json ({id, n, ctx, niv, tesis, nota, piezas:[url…]}); cada pieza
se busca por URL en las prendas del shop de Vicky (shop.html, var PC), así que primero va
construir-shop.py. El armador (var AR) es la misma lista del shop sin los porqués.
El probador con foto queda apagado: necesita un Worker propio.

    py tools/construir-looks.py
"""
import hashlib, html, json, os, re

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOLDE = os.path.join(os.path.dirname(AQUI), "hombre", "looks.html")
SALIDA = os.path.join(AQUI, "looks.html")
# sin CLAVE_GUIA se conserva la clave del molde (la misma que la de Emiliano)
CLAVE = os.environ.get('CLAVE_GUIA')
KANJI = ["基", "橋", "表現"]
NIVN = ["base", "puente", "expresión"]
NUM = ["cero", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho"]
CONTEXTOS = ["Oficina", "Depósito", "Día con Fran", "Reunión importante", "Fin de semana", "Evento"]


def leer_var(doc, nombre):
    i = doc.index(f"var {nombre}=") + len(nombre) + 5
    obj, fin = json.JSONDecoder().raw_decode(doc[i:])
    return obj, i, i + fin


def poner_var(doc, nombre, obj):
    _, i, j = leer_var(doc, nombre)
    return doc[:i] + json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + doc[j:]


def cambiar(doc, viejo, nuevo):
    assert viejo in doc, f"no encuentro en el molde: {viejo[:80]}"
    return doc.replace(viejo, nuevo)


def pesos(n):
    return "$ " + f"{n:,}".replace(",", ".")


def main():
    doc = open(MOLDE, encoding="utf-8").read()
    pc, _, _ = leer_var(open(os.path.join(AQUI, "shop.html"), encoding="utf-8").read(), "PC")
    img = lambda v: v if isinstance(v, str) else pc["pref"][v[0]] + v[1]
    por_url = {f[1]: f for f in pc["items"]}
    looks_in = json.load(open(os.path.join(AQUI, "data", "looks.json"), encoding="utf-8"))

    looks = []
    for L in looks_in:
        piezas = []
        for u in L["piezas"]:
            f = por_url.get(u)
            assert f, f"la pieza no está en el shop: {u}"
            piezas.append([f[0], f[1], img(f[2]), f[3], f[7], f[11], f[10]])
        looks.append({"id": L["id"], "n": L["n"], "ctx": L["ctx"], "niv": NIVN[L["niv"]], "k": KANJI[L["niv"]],
                      "tesis": L["tesis"], "nota": L["nota"], "total": sum(p[3] or 0 for p in piezas), "piezas": piezas})
    n_looks, n_piezas = len(looks), sum(len(L["piezas"]) for L in looks)

    # — cabecera, portón, memorias —
    doc = cambiar(doc, "<title>Tus looks · Emiliano</title>", "<title>Tus looks · Vicky</title>")
    doc = re.sub(r'<meta name="description" content="[^"]*">',
                 '<meta name="description" content="Looks armados con prendas del shop de Vicky, uno por contexto de su semana. '
                 'Majo Ciancaglini, Imagen Personal.">', doc, count=1)
    doc = doc.replace("GUÍA DE ESTILO DE EMILIANO", "GUÍA DE ESTILO DE VICKY")
    doc = cambiar(doc, "Guía de estilo de Emiliano</p>", "Guía de estilo de Vicky</p>")
    if CLAVE:
        doc = re.sub(r"var CLAVE='[0-9a-f]{64}';", "var CLAVE='%s';" % hashlib.sha256(CLAVE.encode()).hexdigest(), doc, count=1)
    for a, b in (("mc-guia-emiliano", "mc-guia-vicky"), ("mc-placard-emiliano", "mc-placard-vicky"),
                 ("mc-foto-emiliano", "mc-foto-vicky"), ("mc-registro-emiliano", "mc-registro-vicky")):
        doc = cambiar(doc, a, b)
    doc = re.sub(r"var VESTIDOR='[^']*';", "var VESTIDOR='';", doc, count=1)

    # — portada —
    doc = cambiar(doc, '<p class="corner bl v-datos">Agosto 2026</p>', '<p class="corner bl v-datos">Septiembre 2026</p>')
    doc = cambiar(doc, 'Tus<br>seis <span class="ac">looks</span>', f'Tus<br>{NUM[n_looks]} <span class="ac">looks</span>')
    doc = cambiar(doc, "6 looks · 28 piezas · tu talle", f"{n_looks} looks · {n_piezas} piezas · XS y XXS")
    lema = "基 BASE · 橋 PUENTE · 表現 EXPRESIÓN · UN FOCO A LA VEZ · TIRO ALTO · CINTURA MARCADA · DORADO CERCA DE LA CARA &nbsp;·&nbsp;"
    doc = re.sub(r"(<div class=\"mq\" aria-hidden=\"true\"><span>\n)(.*\n)(.*\n)",
                 lambda m: m.group(1) + "  " + lema + "\n  " + lema + "\n", doc, count=1)
    doc = cambiar(doc, "todo sale de tu invierno profundo", "todo sale de tu otoño cálido")
    doc = cambiar(doc, "el tiro y el largo que te corresponden", "la cintura y el largo que te corresponden")

    # — las secciones de cada look —
    secs = []
    for k, L in enumerate(looks, 1):
        n = len(L["piezas"])
        secs.append(
            f'<section class="look obs" id="look-{L["id"]}"><div class="look-cab"><div><p class="look-num">Look {k:02d} / {n_looks:02d}</p>'
            f'<h2 class="rev">{html.escape(L["n"])}</h2><div class="marco-ctx rev d1"><span class="niv" lang="ja">{L["k"]}</span>'
            f'<span>{L["niv"]}</span><span>{html.escape(L["ctx"])}</span></div></div><div>'
            f'<p class="tesis rev d1">{L["tesis"]}</p><p class="nota rev d2">{L["nota"]}</p>'
            f'<p class="cierre rev d2"><span>{n} pieza{"s" if n != 1 else ""}</span><span>El look completo · <b>{pesos(L["total"])}</b></span></p>'
            f'</div></div><div class="prod-grid rev d3" data-look="{L["id"]}"></div></section>')
    doc = re.sub(r'(<section class="look obs" id="look-[^"]+">.*?</section>\n)+', "\n".join(secs) + "\n", doc, count=1, flags=re.S)

    # — el armador: las categorías de Vicky —
    doc = re.sub(r"var PERCH=\{[^}]*\};",
                 "var PERCH={pantalon:'Pantalones',falda:'Faldas',vestido:'Vestidos',blusa:'Blusas y camisas',remera:'Remeras',"
                 "tejido:'Tejidos',saco:'Sacos y blazers',abrigo:'Abrigos',calzado:'Calzado',cartera:'Carteras',joya:'Joyas',accesorio:'Accesorios'};",
                 doc, count=1)
    doc = re.sub(r"var SLOTS=\[.*?\n    \];",
                 "var SLOTS=[\n"
                 "     {id:'capa',    n:'Capa',             cats:['saco','abrigo'],                      opt:true},\n"
                 "     {id:'arriba',  n:'Arriba o vestido', cats:['blusa','remera','tejido','vestido'],  opt:false},\n"
                 "     {id:'abajo',   n:'Abajo',            cats:['pantalon','falda'],                   opt:false},\n"
                 "     {id:'calzado', n:'Calzado',          cats:['calzado'],                            opt:false},\n"
                 "     {id:'foco',    n:'Foco',             cats:['joya','accesorio','cartera'],         opt:true}\n"
                 "    ];", doc, count=1, flags=re.S)
    doc = cambiar(doc, "var faltan=SLOTS.filter(function(S){return !S.opt && puesto[S.id]===undefined;})",
                  "var conVestido=puesto.arriba!==undefined && CAT[IT[puesto.arriba][4]]==='vestido';\n"
                  "      var faltan=SLOTS.filter(function(S){return !S.opt && puesto[S.id]===undefined && !(S.id==='abajo'&&conVestido);})")
    doc = cambiar(doc, "'<b>Completo.</b> Arriba, pantalón y calzado, los tres puestos.'",
                  "(conVestido?'<b>Completo.</b> Vestido y calzado: la base ya está.':'<b>Completo.</b> Arriba, abajo y calzado, los tres puestos.')")
    doc = cambiar(doc, "en los mismos nueve percheros", "en los mismos percheros")
    doc = cambiar(doc, "y ordenado en los mismos nueve percheros", "y ordenado en los mismos percheros del shop") \
        if "y ordenado en los mismos nueve percheros" in doc else doc

    # — el registro —
    doc = cambiar(doc, "qué tan cómodo estuviste", "qué tan cómoda estuviste")
    doc = cambiar(doc, "en qué contextos te sentís cómodo mostrando más de tu lado dramático",
                  "en qué contextos te sentís cómoda mostrando más de tu costado dramático y artístico")
    doc = cambiar(doc, "Qué tan cómodo estuviste", "Qué tan cómoda estuviste")
    doc = cambiar(doc, "estuviste más cómodo en", "estuviste más cómoda en")
    doc = cambiar(doc, 'placeholder="alumnos, clientes, amigos…"', 'placeholder="equipo, clientes, familia, amigas…"')
    opciones = "".join(f'<option value="{L["id"]}" data-n="{NIVN.index(L["niv"])}" data-c="{html.escape(L["ctx"])}">'
                       f'{html.escape(L["n"])} · {html.escape(L["ctx"])}</option>' for L in looks)
    doc = re.sub(r'(<option value="" disabled selected>Elegí un look</option>\n\s*)<option value="aula".*?(\n\s*<option value="percha")',
                 lambda m: m.group(1) + opciones + m.group(2), doc, count=1, flags=re.S)
    doc = re.sub(r'<select name="contexto" required>.*?</select>',
                 '<select name="contexto" required>' + "".join(f"<option>{c}</option>" for c in CONTEXTOS) + "<option>Otro</option></select>",
                 doc, count=1, flags=re.S)

    # — pie —
    doc = cambiar(doc, 'Seis son el <span class="ac">arranque</span>.', f'{NUM[n_looks].capitalize()} son el <span class="ac">arranque</span>.')
    doc = re.sub(r"Cuando los tengas andando, mezclalos:.*?</p>",
                 "Cuando los tengas andando, mezclalos: el blazer de la oficina sobre el vestido del evento, el pañuelo del "
                 "fin de semana atado al cinto del depósito. Ya tenés el criterio para saber cuál combinación se sostiene.</p>",
                 doc, count=1, flags=re.S)
    doc = cambiar(doc, "Tus looks · agosto 2026", "Tus looks · septiembre 2026")

    # — sin los instrumentos de la guía de Emiliano: solo queda grupoRadio —
    i = doc.index("  /* ═══ INSTRUMENTOS ═══ */")
    fin_prop = "    })(0,false);\n  }\n"   # cierre del último instrumento (la proporción), antes del cierre de iniciar()
    j = doc.rindex(fin_prop, i, doc.index("  /* — las fichas de cada look")) + len(fin_prop)
    g0 = doc.index("  function grupoRadio(", i)
    g1 = doc.index("\n    return sel;\n  }\n", g0) + len("\n    return sel;\n  }\n")
    doc = doc[:i] + doc[g0:g1] + "\n" + doc[j:]

    # — los datos —
    doc = poner_var(doc, "LK", {"pref": [], "looks": looks})
    doc = poner_var(doc, "AR", {"pref": pc["pref"], "cats": pc["cats"],
                                "items": [[f[0], f[1], f[2], f[3], f[4], f[5], f[6], f[7], f[10], f[11]] for f in pc["items"]]})

    for rastro in ("Emiliano", "emiliano", "invierno profundo", "Aula universitaria", "workers.dev", "cómodo estuviste", "más cómodo en"):
        assert rastro not in doc, f"quedó un rastro del molde: {rastro} … {doc[max(0, doc.find(rastro) - 120):doc.find(rastro) + 40]}"
    open(SALIDA, "w", encoding="utf-8", newline="\n").write(doc)
    print(f"looks.html {len(doc)//1024} KB · {n_looks} looks · {n_piezas} piezas")


if __name__ == "__main__":
    main()
