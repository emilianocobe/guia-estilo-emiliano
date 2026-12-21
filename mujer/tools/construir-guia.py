# -*- coding: utf-8 -*-
"""Construye index.html de la guía de Vicky.

Toma el sistema de marca (CSS, portón, menú, isologo y JS genérico) de la guía
de Emiliano y le monta el cuerpo de src/cuerpo.html con los datos de este
dossier. Uso:  py tools/construir-guia.py
"""
import hashlib, json, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
BASE = os.path.join(os.path.dirname(RAIZ), 'hombre', 'index.html')
# sin CLAVE_GUIA se conserva la clave del molde (la misma que la de Emiliano)
CLAVE = os.environ.get('CLAVE_GUIA')
MEMORIA = 'mc-guia-vicky'

base = open(BASE, encoding='utf-8').read()
cuerpo = open(os.path.join(RAIZ, 'src', 'cuerpo.html'), encoding='utf-8').read()

def entre(s, a, b, desde=0):
    i = s.index(a, desde); j = s.index(b, i + len(a)); return s[i:j + len(b)]

css = entre(base, '<style>', '</style>')
css = css.replace('GUÍA DE ESTILO DE EMILIANO · 2.0', 'GUÍA DE ESTILO DE VICKY · 2.0')
porton = entre(base, '<div id="porton"', '</form>\n  </div>\n</div>')
porton = porton.replace('Guía de estilo de Emiliano', 'Guía de estilo de Vicky')
menu = entre(base, '<header class="menu">', '</header>')
isologo = entre(base, '<div class="hero-face" id="cara">', '</svg>')
isologo = isologo[isologo.index('<svg'):]
fav = re.search(r'<link rel="icon".*', base).group(0)
js_ini = base[base.index('<script>'):base.index('/* ═══ INSTRUMENTOS ═══ */')]
if CLAVE:
    js_ini = re.sub(r"var CLAVE='[0-9a-f]+';", "var CLAVE='%s';" % hashlib.sha256(CLAVE.encode()).hexdigest(), js_ini)
js_ini = js_ini.replace("var MEMORIA='mc-guia-emiliano';", "var MEMORIA='%s';" % MEMORIA)
assert MEMORIA in js_ini
grupo_radio = entre(base, '  function grupoRadio(', '    return sel;\n  }')

# ── la rueda de las 12 estaciones: la tuya pasa a ser otoño cálido ──
rueda = entre(base, '<svg class="mapa"', '</svg>')
rueda = rueda.replace('<g class="est tuya"', '<g class="est"').replace(
    'aria-label="Invierno profundo, Dark Winter, temperatura fría, la tuya"',
    'aria-label="Invierno profundo, Dark Winter, temperatura fría"')
rueda = rueda.replace('cx="104.2" cy="232.9" r="36"/><circle class="disco" cx="104.2" cy="232.9" r="25"',
                      'cx="104.2" cy="232.9" r="31"/><circle class="disco" cx="104.2" cy="232.9" r="20"')
rueda = rueda.replace('<g class="est" role="radio" tabindex="0" aria-checked="true"', '<g class="est" role="radio" tabindex="-1" aria-checked="false"')
rueda = rueda.replace('<g class="est" role="radio" tabindex="-1" aria-checked="false" aria-label="Otoño cálido, True Autumn, temperatura cálida"',
                      '<g class="est tuya" role="radio" tabindex="0" aria-checked="true" aria-label="Otoño cálido, True Autumn, temperatura cálida, la tuya"')
rueda = rueda.replace('cx="151.3" cy="408.7" r="31"/><circle class="disco" cx="151.3" cy="408.7" r="20"',
                      'cx="151.3" cy="408.7" r="36"/><circle class="disco" cx="151.3" cy="408.7" r="25"')
assert rueda.count('est tuya') == 1 and 'la tuya"' in rueda
EST = re.search(r'var EST=(\[.*?\]\]);', base).group(1)

# ── la paleta, medida sobre la grilla del dossier ──
PAL = json.load(open(os.path.join(RAIZ, 'data', 'paleta56.json'), encoding='utf-8'))
FAM = [
 ["Cremas y arenas", "Tus claros: blancos cálidos, arena, durazno, camel claro. Blusas, tejidos, todo lo que va pegado a la cara.", "Cerca de la cara, sin riesgo."],
 ["Tierras y chocolates", "Tu base de inversión: gris cálido, oliva oscuro, óxido, chocolate, borravino. Abrigos, cuero, pantalones.", "De la cara a los pies."],
 ["Azules y petróleos", "Los fríos que tu otoño acepta: turquesa, petróleo, azul profundo, índigo. Son acento, no base.", "Un foco: una blusa, un pañuelo, unos aros."],
 ["Verdes y olivas", "El oliva es tu calma; el verde botella y el esmeralda, el frío vibrante que te ilumina.", "Cerca de la cara: camisas, cárdigans, tejidos."],
 ["Mostazas, ocres y naranjas", "El corazón de tu paleta: mostaza, ocre, canela, ámbar, naranja quemado.", "Cerca de la cara: donde tu paleta paga más."],
 ["Óxidos y corales", "Terracotas encendidas y corales: fuerza y calidez en dosis justa.", "Cerca de la cara y en el make up."],
 ["Rojos y vinos", "Rojos cálidos, ladrillo y bordó. Tu rojo tira al naranja, no a la cereza.", "Foco: labial, zapato, cartera."],
]
def paleta_html():
    out = []
    for f, fila in zip(FAM, PAL):
        sw = ''.join('<figure class="sw"><div class="chip" style="background:%s"></div><figcaption>%s</figcaption></figure>' % (h, h) for h in fila)
        out.append('<div class="fam"><p class="v-datos">%s — %d</p><div class="sw-grid">%s</div></div>' % (f[0], len(fila), sw))
    return '\n'.join(out)
def cinta_html():
    out, k = [], 0
    for i, fila in enumerate(PAL):
        for h in fila:
            out.append('<span class="cel" data-f="%d" style="background:%s;--dl:%.3fs"></span>' % (i, h, k * .016)); k += 1
    return ''.join(out)
def chips_html():
    out = []
    for i, (f, fila) in enumerate(zip(FAM, PAL)):
        out.append('<button type="button" class="chip-f" role="radio" aria-checked="%s" tabindex="%d" data-f="%d" aria-label="%s, %d tonos"><span class="pt-f" style="background:%s"></span><span class="nm-f">%s</span><span class="ct-f">%d</span></button>'
                   % ('true' if i == 0 else 'false', 0 if i == 0 else -1, i, f[0], len(fila), fila[5], f[0], len(fila)))
    return ''.join(out)

NEUTROS = [("#F2E4BE", "Crudo", "El claro de tu base: pantalón, blazer o tejido que ilumina sin el frío del blanco."),
           ("#D6AC6A", "Camel", "Tu neutro estrella: tapado, blazer, cuero. Combina con toda tu paleta."),
           ("#977D45", "Gris cálido", "Tu gris: con fondo verdoso y dorado, nunca el gris azulado."),
           ("#674523", "Chocolate", "Tu alternativa al negro cerca de la cara: profundidad sin dureza."),
           ("#7B3E23", "Terracota oscuro", "Un neutro con temperatura: pantalones, cuero, abrigos."),
           ("#2F2415", "Negro cálido", "El negro que te queda: tirando a marrón. El negro puro, lejos de la cara.")]
BLANCOS = [("#FFFFF0", "Marfil", "Camisas y blusas: el blanco más luminoso que te favorece."),
           ("#FFFDD0", "Crema", "Para tejidos y remeras: suave y cálido."),
           ("#FFF8DC", "Blanco amarillento", "El blanco de la camisa clásica, en tu temperatura."),
           ("#FAEBD7", "Natural antiguo", "Lino y algodón crudo: tu blanco más natural."),
           ("#F2E4BE", "Crudo", "Puente entre blanco y neutro: pantalones y sacos."),
           ("#F5E8AA", "Manteca", "Un blanco con color: alegría sin estridencia.")]
def chips_base(lista, pref):
    return ''.join('<button type="button" class="neu" data-h="%s" data-n="%s" data-u="%s" aria-pressed="false" aria-label="%s, %s"><span class="chip-n" style="background:%s"></span></button>'
                   % (h, n, u, n, h, h) for h, n, u in lista)

# ── el probador: cinco marcos con ángulo, dos que repiten la curva ──
cara = entre(base, '<svg class="cara-svg"', '</svg>')
cara = cara[:cara.index('<g class="marco-g"')]
MAR = [("rect", "Rectangular", True, "Suma ángulo a la curva del óvalo: definición sin desequilibrar.", "M94 156h44v26H94zM162 156h44v26h-44zM138 168h24M94 160 84 156M206 160l10-4"),
       ("cuad", "Cuadrado", True, "El contraste más claro contra tus líneas suaves: estructura inmediata.", "M94 152h44v34H94zM162 152h44v34h-44zM138 168h24M94 158 84 154M206 158l10-4"),
       ("way", "Wayfarer", True, "Peso arriba y ángulo abajo: clásico, con presencia, sin dureza.", "M92 154h48l-6 30h-36zM160 154h48l-6 30h-36zM140 160h20M92 158 82 154M208 158l10-4"),
       ("cat", "Cat eye suave", True, "Eleva la mirada hacia la sien, como tu rubor. Tu toque romántico.", "M94 160q22-8 44-2l-4 22h-34zM162 158q22-6 44 2l-6 20h-34zM138 166h24M94 160 84 154M206 160l10-6"),
       ("geo", "Geométrico", True, "Forma reconocible: tu costado artístico, en la cara.", "M104 152h26l14 16-14 16h-26l-14-16zM170 152h26l14 16-14 16h-26l-14-16zM144 168h12M90 164 80 160M210 164l10-4"),
       ("red", "Redondo", False, "Repite la curva de tu rostro y le resta estructura.", "M94 168a22 22 0 1 0 44 0a22 22 0 1 0-44 0ZM162 168a22 22 0 1 0 44 0a22 22 0 1 0-44 0ZM138 166q12-6 24 0M94 164 84 160M206 164l10-4"),
       ("ova", "Ovalado", False, "La misma forma que tu rostro: se pierde definición.", "M92 168a24 14 0 1 0 48 0a24 14 0 1 0-48 0ZM160 168a24 14 0 1 0 48 0a24 14 0 1 0-48 0ZM140 166h20M92 164 82 160M208 164l10-4")]
TACHA = '<path class="tacha" d="M84 138 216 198M216 138 84 198"/>'
def marcos_svg():
    g = ''.join('<g class="marco-g" id="m-%s" data-ok="%d"><path class="fr" d="%s"/>%s</g>' % (i, 1 if ok else 0, d, '' if ok else TACHA) for i, n, ok, t, d in MAR)
    return cara + g + '\n      </svg>'
def marcos_btn():
    b = ''.join('<button type="button" class="btn-marco" data-m="%s" aria-pressed="false" aria-label="Marco %s"><svg viewBox="76 144 148 50" aria-hidden="true"><path class="fr-ico" d="%s"/></svg><span>%s</span></button>' % (i, n, d, n) for i, n, ok, t, d in MAR)
    return '<div class="marcos-lista" role="group" aria-label="Los siete marcos sobre tu óvalo">%s</div>' % b

# ── el cuerpo en cuatro bloques (silueta de reloj de arena suave) ──
CORTES = [0, 104, 200, 272, 372]
BLO = [["B1", "Del busto hacia arriba", "Escote en V, cuello libre", "Escote en V y prendas que dejen al descubierto el cuello y los hombros. Es también tu zona de color: los tonos que más te favorecen van acá, pegados a la cara."],
       ["B2", "Del busto a la cadera", "La cintura, tu foco natural", "Tu cintura definida arma una línea muy femenina: marcala con un cinto, la blusa adentro del pantalón o una prenda con forma. Es el foco que tu silueta ya trae."],
       ["B3", "De la cadera a las rodillas", "Tiro alto, tu aliado", "Alarga las piernas y acompaña la cintura marcada. Elastizado o rígido, siempre que siga la forma de la cadera y la cola."],
       ["B4", "De las rodillas a los pies", "Largos que no corten", "Tapados a la rodilla o a la pantorrilla; calzado de cuero, clásico y cómodo. Y el lugar ideal para los colores que te gustan pero no van cerca de la cara."]]
def cuerpo_svg():
    bandas = ''.join('<rect class="banda" id="bn-%d" x="14" y="%d" width="172" height="%d" rx="3"/>' % (k, CORTES[k], CORTES[k+1]-CORTES[k]) for k in range(4))
    fig = ('<path class="fig" d="M100 20c-11 0-18 8-18 20s7 21 18 21 18-9 18-21-7-20-18-20Z"/>'
           '<path class="fig" d="M94 60v12c-12 3-22 6-27 14M106 60v12c12 3 22 6 27 14"/>'
           '<path class="fig" d="M67 86c-3 24-6 44-9 66-1 8 8 9 10 2l9-50M133 86c3 24 6 44 9 66 1 8-8 9-10-2l-9-50"/>'
           '<path class="fig" d="M80 96c-2 20 0 36 6 52 4 12-2 30-10 52M120 96c2 20 0 36-6 52-4 12 2 30 10 52"/>'
           '<path class="fig" d="M76 200c-2 40 4 80 8 112 2 16 2 30 2 42M124 200c2 40-4 80-8 112-2 16-2 30-2 42M100 226c-2 30-4 60-6 88-1 14-2 28-2 40M100 226c2 30 4 60 6 88 1 14 2 28 2 40"/>'
           '<path class="fig" d="M86 354h-14M114 354h14"/>'
           '<path class="fig" d="M86 148q14 6 28 0" style="stroke:var(--ultramar)"/>')
    cortes = ''.join('<line class="corte" x1="14" y1="%d" x2="186" y2="%d"/>' % (c, c) for c in CORTES[1:4])
    rot = ''.join('<text class="rot-b" id="rb-%d" x="192" y="%.1f">B%d</text>' % (k, (CORTES[k]+CORTES[k+1])/2+4, k+1) for k in range(4))
    zonas = ''.join('<rect class="zona" role="radio" tabindex="%d" aria-checked="%s" aria-label="Bloque B%d, %s" data-b="%d" x="14" y="%d" width="172" height="%d" fill="transparent"/>'
                    % (0 if k == 0 else -1, 'true' if k == 0 else 'false', k+1, BLO[k][1].lower(), k, CORTES[k], CORTES[k+1]-CORTES[k]) for k in range(4))
    return '<svg class="cuerpo" viewBox="0 0 214 384" role="radiogroup" aria-label="Los cuatro bloques de tu cuerpo">' + bandas + fig + cortes + rot + zonas + '</svg>'

# ── el armonizador: las siete armonías del dossier, con su paleta ──
H = dict(mostaza="#DBA621", terracota="#B97435", oliva="#7B7A3B", oxido="#B64110", petroleo="#097889",
         chocolate="#664223", camel="#D6AC6A", crudo="#F2E4BE")
NOM = dict(mostaza="Mostaza", terracota="Terracota", oliva="Verde oliva", oxido="Óxido", petroleo="Azul petróleo",
           chocolate="Chocolate", camel="Camel", crudo="Crudo")
ARM = [
 ["Análoga", "armonía, suavidad", [("mostaza", 55), ("terracota", 45)], "Dos o tres colores vecinos en el círculo cromático. Combinaciones de bajo riesgo, porque comparten familia.", "arm-analoga", 4],
 ["Complementaria", "contraste, dramatismo", [("oliva", 70), ("oxido", 30)], "Dos colores opuestos en el círculo: el mayor impacto visual. Ideal para un punto de atención —un accesorio, una prenda statement—, sin llevarlo a todo el look.", "arm-comple", 4],
 ["Adyacente", "narrativa, vibración, profundidad", [("mostaza", 45), ("terracota", 40), ("petroleo", 15)], "Dos análogos más un tercero opuesto a uno de ellos. El azul petróleo frente a la terracota: un recurso puntual, no un color de tu base.", "arm-adya", 4],
 ["Tríada", "juego, dinamismo", [("mostaza", 60), ("chocolate", 25), ("oliva", 15)], "Tres colores equidistantes. Funciona mejor si uno domina y los otros dos aparecen en dosis menores.", "arm-triada", 3],
 ["Tétrada", "bajo conflicto, ludicidad", [("camel", 35), ("chocolate", 25), ("oliva", 20), ("terracota", 20)], "Cuatro colores en dos pares de opuestos. Más juego, todavía con calma.", "arm-tetrada", 3],
 ["Monocromática", "autoridad, sobriedad, elegancia silenciosa", [("crudo", 40), ("camel", 35), ("chocolate", 25)], "Un solo color en sus distintas claridades. Alarga la silueta: es la base ideal de tu día a día, la misma lógica de «un solo color de arriba a abajo».", "arm-mono", 4],
 ["Color puente", "de la tensión a la calma", [("terracota", 40), ("mostaza", 20), ("oliva", 40)], "Terracota y oliva pueden tensarse por ser opuestos fuertes. La mostaza, que está justo entre ambos, los conecta y da alivio visual. La armonía no siempre es el objetivo: es una herramienta más.", "arm-analoga", 0],
]
def arm_sel():
    return ''.join('<button type="button" class="arm-b" role="radio" aria-checked="%s" tabindex="%d" data-a="%d">%s</button>' % ('true' if i == 0 else 'false', 0 if i == 0 else -1, i, a[0]) for i, a in enumerate(ARM))
ARM_JS = [[a[0], a[1], [[H[c], NOM[c], p] for c, p in a[2]], a[3], ['assets/%s-%d.jpg' % (a[4], k) for k in range(1, a[5]+1)]] for a in ARM]

# ── el regulador: seis contextos de tu semana ──
CTX = [
 ["Oficina", [2, 2, 1], ["Tu 80%: pantalón tiro alto, blusa de corte tradicional, blazer neutro. Se resuelve en dos minutos y sostiene la reunión que no estaba en agenda.", "Un cárdigan o una blusa de color sobre la base: la alegría entra sola, sin pensar una combinación nueva.", "Un accesorio con color —pañuelo, aros— alcanza. Más que eso empieza a pedir una atención que este contexto no necesita."]],
 ["Depósito", [2, 1, 0], ["Jean o pantalón tiro alto con algo de stretch, calzado de cuero cómodo, abrigo a la rodilla: te movés sin pensar en la ropa.", "Sí, si la pieza de color aguanta el trajín: un chaleco o un sweater, no una blusa delicada.", "Lo que cuelga o se engancha te va a molestar. Guardalo para la vuelta a la oficina."]],
 ["Día con Fran", [1, 2, 1], ["Resuelve, pero es el contexto donde el color entra más fácil y sin costo.", "Tu registro ideal: jean, camisa y un cárdigan de color. Cómodo, lavable, alegre.", "Unas medias de color, un colero, un pañuelo: chiquitos, fáciles de sumar y de sacar."]],
 ["Reunión importante", [2, 1, 1], ["Blazer neutro y monocromo: autoridad tranquila, la atención va a lo que decís.", "Una blusa mostaza o terracota bajo el blazer te ilumina la cara sin restar seriedad.", "Un solo foco —aros dorados o un anillo con presencia—, de a uno."]],
 ["Fin de semana", [1, 2, 2], ["Posible, pero es tu tiempo: aprovechalo para probar.", "Color en prendas con textura: tejidos, chalecos, las camisas fuertes que ya sumaste.", "Acá los accesorios statement juegan solos: pañuelo, cartera de color, zapatos lúdicos."]],
 ["Evento", [0, 1, 2], ["Te deja corta: es el momento que vos misma reservás para pensar el look.", "Un vestido de un color de tu paleta ya es un gran paso, si lo acompañás con un detalle.", "Tu costado romántico tiene la palabra: vestido con detalle, color fuerte, taco y metales dorados con presencia."]],
]
EDO = ["Te resta", "Posible", "Recomendado"]
def ctx_sel():
    return '<div class="ctx-sel" role="radiogroup" aria-label="Los seis contextos de tu semana">' + ''.join(
        '<button type="button" class="ctx" role="radio" aria-checked="%s" tabindex="%d" data-c="%d">%s</button>' % ('true' if i == 0 else 'false', 0 if i == 0 else -1, i, c[0]) for i, c in enumerate(CTX)) + '</div>'
def paradas():
    k = [("80%", "Base"), ("+1", "Puente"), ("★", "Expresión")]
    return '<div class="paradas" role="radiogroup" aria-label="Los tres niveles">' + ''.join(
        '<button type="button" class="parada" role="radio" aria-checked="false" tabindex="-1" data-n="%d"><span class="k" aria-hidden="true">%s</span><span class="nb">%s</span><span class="punto" id="pt-%d" aria-hidden="true"></span><span class="edo" id="ed-%d"></span></button>' % (i, a, b, i, i) for i, (a, b) in enumerate(k)) + '</div>'

# ── focos de atención ──
FOCOS = ["El chaleco estampado", "La remera roja", "El zapato rojo", "La trama a rayas", "El cuello alto", "La bota tejana",
         "El pañuelo rojo", "La cartera de vaca", "El zapato amarillo", "Las medias blancas", "El mocasín rojo", "La cartera de color",
         "El cuello azul", "El camel sobre negro", "El tejido rombos", "El tapado rojo", "La remera naranja", "El saco de cuadros"]
def focos():
    return ''.join('<figure class="marco r34 foco"><img src="assets/foco-%02d.jpg" alt="Look con foco de atención: %s" loading="lazy"><figcaption>Foco: %s</figcaption></figure>' % (i+1, f.lower(), f.lower()) for i, f in enumerate(FOCOS))

CAPSULA = [("Blazer o tapado versátil en neutro", "de buena calidad — camel, crudo o chocolate: tu prenda de inversión."),
           ("2 o 3 pantalones de tiro alto", "neutros: negro, camel, azul marino."),
           ("Blusas y camisas de corte tradicional", "en tus blancos cálidos y en los colores que ya sumaste."),
           ("Un cárdigan o sweater de color", "tu pieza puente: mostaza, oliva o terracota."),
           ("Pañuelos o bufandas de color", "de buena tela: tu comodín de expresión."),
           ("Otros accesorios que te identifiquen", "los que fuimos viendo: aros, anillos, collares, pines, en dorado."),
           ("Zapatos o borcegos de cuero", "de corte clásico y cómodos: aguantan oficina y depósito.")]
def capsula():
    out = []
    for i, (a, b) in enumerate(CAPSULA):
        borde = ';border-bottom:none' if i == len(CAPSULA) - 1 else ''
        out.append('<li class="barra" style="grid-template-columns:44px 1fr;align-items:start%s"><span class="num" style="font-family:var(--display);font-weight:600;color:var(--ultramar)">%02d</span><div><strong>%s</strong> — %s</div></li>' % (borde, i+1, a, b))
    return ''.join(out)

# ── marcas, por rubro (con la tienda si el relevamiento la encontró) ──
MARCAS = [
 ("Ropa", [("Demiracolo", "Cortes contemporáneos, buena calidad de tela; marca puente por excelencia."), ("Las Pepas", "Básicos versátiles, denim y tapados de buena relación calidad-precio."),
           ("Vero Alfie", "Piezas con encanto nostálgico y vivido, inspiración andaluza."), ("Lulu Martins", "Diseño femenino, prints propios, buena sastrería en varios talles."),
           ("Kempel", "Slow fashion, piezas atemporales con print propio distintivo."), ("Justa Petra", "Texturas y prints experimentales con impronta minimalista."),
           ("Levanzo", "Piezas atemporales y versátiles, raíz argentina."), ("Melocoton", "Básicos accesibles de precio medio."),
           ("Mottai Vintage", "Vintage y slow fashion, piezas con historia (solo Instagram)."), ("Santa Clara Tejidos", "Tejidos artesanales, aire nostálgico y hecho a mano."),
           ("Chad BA", "Urbano contemporáneo con textiles vintage recuperados."), ("Floppy Kenny", "Versátil, detalles de eco-cuero y encaje, varios talles."),
           ("Mono Denim", "Casual urbano, colores vibrantes y patrones geométricos."), ("Limay Denim", "Denim especializado, street style, colores lúdicos."),
           ("Nina Carmesí", "Streetwear con estampas de cultura pop: remeras, totes, gorras, pañuelos.")]),
 ("Calzado", [("Donné", "Neutros —negro, chocolate, beige— con acentos de color."), ("OMM", "Diseño minimalista, tonos neutros y joya, indumentaria y calzado."),
              ("Rakhi", "Calzado artesanal, buena calidad a precio accesible."), ("Simona Shoes", "Diseños modernos e innovadores, precio accesible."),
              ("Jessica Kessel", "Calzado y accesorios lúdicos y statement."), ("Mishka", "Calzado, carteras y cuero eco-consciente, urbano y sofisticado.")]),
 ("Joyas", [("Amor Amarillo Accesorios", "Línea en dorado, ideal para tus metales cálidos."), ("Club Seis", "Accesorios artesanales, elegantes y femeninos."),
            ("Concepto C Joyas", "Joyería contemporánea, piezas statement."), ("De la Guardia Studio", "Joyería de diseño, sensibilidad artística."),
            ("EGO Accesorios", "Piedras naturales y perlas con diseño moderno."), ("Mamba Rosa", "Bijou colorido y lúdico: cubrebotones, prendedores, aros.")]),
 ("Accesorios y cuero", [("MYM Cueros", "Cuero premium, siluetas clásicas con detalle moderno."), ("Humo Estudio", "Mochilas y carteras zero waste, diseño minimalista."),
                         ("Kodigo Cueros", "Especializada en camperas de cuero."), ("Tauro Cuer", "Cuero con espíritu motero y urbano, más rebelde.")]),
 ("Anteojos", [("Griot Club", "Clásico y moderno en acetato italiano."), ("Infinit Eyewear", "Sol y receta, colores audaces y lentes degradé.")]),
 ("Ropa interior y medias", [("Las Mil Venus", "Ropa interior y básicos con impronta sensual y de amor propio."), ("FoquiFoquito", "Medias de diseño, lúdicas y coloridas.")]),
]
def marcas():
    enlaces = {}
    ruta = os.path.join(RAIZ, 'data', 'marcas.json')
    if os.path.exists(ruta):
        for m in json.load(open(ruta, encoding='utf-8')):
            u = m.get('url') or ''
            if not u.startswith('http'):
                u = m.get('instagram') or ''
                if u and not u.startswith('http'): u = 'https://instagram.com/' + u.lstrip('@')
            if u: enlaces[m['marca'].lower()] = u
    out = []
    for rubro, lista in MARCAS:
        items = []
        for n, d in lista:
            u = enlaces.get(n.lower())
            nom = '<a href="%s" target="_blank" rel="noopener">%s ↗</a>' % (u, n) if u else n
            items.append('<li><b>%s</b><span>%s</span></li>' % (nom, d))
        out.append('<section class="rubro"><h4>%s <span>%d</span></h4><ul>%s</ul></section>' % (rubro, len(lista), ''.join(items)))
    return '<div class="rubros">' + ''.join(out) + '</div>'
N_MARCAS = sum(len(l) for _, l in MARCAS)

# ── estilos propios de esta guía ──
CSS_VICKY = r"""
/* ═══ Guía de Vicky: piezas propias ═══ */
figure.marco.contiene img{object-fit:contain;background:var(--papel)}
.base-caja{align-content:start}
.base-muestra{width:min(260px,100%);aspect-ratio:1;border-radius:50%;display:grid;place-content:center;text-align:center;gap:4px;
  background:var(--c,#D6AC6A);color:var(--t,#202020);transition:background .45s ease,color .45s ease;border:1px solid var(--g06)}
.base-hex{font-family:var(--display);font-size:29px;font-variant-numeric:tabular-nums}
.base-nom{font-family:var(--display);font-weight:600;font-size:10.5px;letter-spacing:.2em;text-transform:uppercase}
.neu{width:44px;height:44px}
#base-uso span{text-transform:none;letter-spacing:0;font-weight:400;font-size:14px;color:var(--g75)}
.metales-tira{display:flex;gap:6px;margin-top:20px}
.metales-tira span{flex:1;height:44px;border-radius:2px}
.metales-tira .fuera{opacity:.35}
.pelo-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px}
.pasos{list-style:none;display:grid;gap:12px;padding:0;font-size:15px;counter-reset:p}
.pasos li{position:relative;padding-left:34px}
.pasos li::before{counter-increment:p;content:counter(p,decimal-leading-zero);position:absolute;left:0;top:2px;
  font-family:var(--display);font-weight:600;font-size:10px;letter-spacing:.14em;color:var(--ultramar)}
.labios{display:flex;gap:8px;margin-top:22px}
.labios span{width:46px;height:46px;border-radius:50%}
.capas{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:clamp(18px,3vw,34px)}
.capa{display:flex;flex-direction:column}
.capa h3{margin-top:4px}
.capa-fotos{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:auto;padding-top:16px}
.niveles-c{list-style:none;padding:0;margin-top:40px;border-top:1px solid var(--tinta)}
.niveles-c>li{display:grid;grid-template-columns:64px 1fr;gap:14px;padding-block:24px;border-bottom:1px solid var(--g25)}
.niveles-c .nc{font-family:var(--display);font-weight:600;font-size:clamp(26px,3.4vw,40px);line-height:1;color:var(--ultramar)}
.niveles-c b{font-size:clamp(19px,2.2vw,24px);font-weight:600;display:block}
.niveles-c i{font-style:normal;display:block;color:var(--g75);font-size:14px;margin-top:2px}
.niveles-c p{font-size:15px;margin-top:10px;max-width:66ch}
.ejes{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-top:16px}
.ejes>div{background:var(--g06);padding:14px;border-radius:2px;display:grid;gap:4px}
.ejes strong{font-size:18px;font-weight:600}
.ejes em{font-style:normal;font-size:13px;color:var(--g75);line-height:1.4}
.arm-sel{display:flex;flex-wrap:wrap;gap:7px;margin-top:6px}
.arm-b{font:inherit;font-size:13px;font-weight:600;border:1px solid var(--g25);background:var(--papel);color:var(--g75);padding:8px 14px;border-radius:999px;cursor:pointer;transition:all .25s}
.arm-b[aria-checked="true"]{border-color:var(--tinta);background:var(--tinta);color:var(--papel)}
.arm-cuerpo{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:clamp(18px,3vw,36px);margin-top:22px;align-items:start}
.arm-barra{display:flex;height:120px;border-radius:2px;overflow:hidden}
.arm-barra span{display:flex;align-items:flex-end;padding:10px;font-family:var(--display);font-weight:600;font-size:10px;letter-spacing:.14em;text-transform:uppercase;
  transition:flex-grow .5s ease;min-width:0;white-space:nowrap;overflow:hidden}
.arm-lec{margin-top:16px;font-size:15px;line-height:1.5;min-height:96px}
.arm-lec b{display:block;font-family:var(--display);font-weight:600;font-size:10.5px;letter-spacing:.24em;text-transform:uppercase;color:var(--ultramar);margin-bottom:6px}
.arm-lec .ef{display:block;font-size:clamp(20px,2.4vw,26px);font-weight:600;line-height:1.2;margin-bottom:8px}
.arm-fotos{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:8px}
.arm-fotos img{width:100%;aspect-ratio:3/4;object-fit:cover;border-radius:2px;background:var(--g06);animation:aparece .45s ease both}
@keyframes aparece{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
.emociones{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:0 22px;margin-top:22px;border-top:1px solid var(--g25)}
.emociones>div{display:grid;grid-template-columns:34px 1fr;gap:2px 12px;padding:12px 0;border-bottom:1px solid var(--g06);align-items:center}
.emociones i{width:34px;height:34px;border-radius:50%;grid-row:span 2}
.emociones b{font-weight:600;font-size:15px}
.emociones span{font-size:13px;color:var(--g75);line-height:1.35}
.parada .k{font-family:var(--display);font-weight:600}
.focos{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:12px;margin-top:22px}
.focos .foco img{transition:filter .35s ease}
@media (hover:hover){.focos:hover .foco img{filter:grayscale(.85) opacity(.55)}.focos .foco:hover img{filter:none}}
.regla603010{display:flex;height:84px;border-radius:2px;overflow:hidden;font-size:12px}
.regla603010 span{display:flex;flex-direction:column;justify-content:flex-end;padding:10px;color:var(--papel);text-shadow:0 1px 3px rgba(0,0,0,.75)}
.regla603010 b{font-size:20px;font-weight:600;line-height:1}
.regla603010 .r60{flex:6;background:repeating-linear-gradient(45deg,#7B3E23 0 8px,#B97435 8px 16px)}
.regla603010 .r30{flex:3;background:radial-gradient(circle,rgba(242,228,190,.55) 1.5px,transparent 2px) 0 0/10px 10px,#674523}
.regla603010 .r10{flex:1;background:#DBA621;color:var(--tinta);text-shadow:none}
.rubros{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:26px 34px;margin-top:22px}
.rubro h4{font-family:var(--display);font-weight:600;font-size:10.5px;letter-spacing:.24em;text-transform:uppercase;border-bottom:1px solid var(--tinta);padding-bottom:8px}
.rubro h4 span{color:var(--g50);margin-left:6px}
.rubro ul{list-style:none;padding:0}
.rubro li{padding:10px 0;border-bottom:1px solid var(--g06);display:grid;gap:2px}
.rubro li b{font-weight:600;font-size:15px}
.rubro li a{text-decoration:none;color:var(--tinta)}
.rubro li a:hover{color:var(--ultramar)}
.rubro li span{font-size:13px;color:var(--g75);line-height:1.4}
@media (prefers-reduced-motion:reduce){.arm-fotos img{animation:none}.arm-barra span{transition:none}}
"""

JS_VICKY = r"""
  /* ═══ INSTRUMENTOS · Vicky ═══ */
  var EST=__EST__;
  var tocados={},nTocados=0;
__GRUPO__

  /* — 1. la rueda — */
  var lecEst=document.getElementById('lec-est');
  var ests=[].slice.call(document.querySelectorAll('.est'));
  var cont=document.getElementById('cont-color');
  if(ests.length&&lecEst){
    grupoRadio(ests,function(i){
      var e=EST[i];
      lecEst.innerHTML='<b>'+e[1]+'</b><span>'+e[0]+' · temp. '+e[2]+
        (i===7?' · <span class="tuya-tag">la tuya</span>':'')+'</span>';
    })(7,false);
  }

  /* — neutros y blancos — */
  var muestra=document.getElementById('base-muestra'),bHex=document.getElementById('base-hex'),
      bNom=document.getElementById('base-nom'),bUso=document.getElementById('base-uso');
  function luz(h){var r=parseInt(h.substr(1,2),16),g=parseInt(h.substr(3,2),16),b=parseInt(h.substr(5,2),16);return (r*299+g*587+b*114)/1000;}
  var neus=[].slice.call(document.querySelectorAll('.neu'));
  neus.forEach(function(b){
    function activar(){
      neus.forEach(function(o){o.setAttribute('aria-pressed','false');});
      b.setAttribute('aria-pressed','true');
      var h=b.getAttribute('data-h');
      if(muestra){muestra.style.setProperty('--c',h);muestra.style.setProperty('--t',luz(h)>140?'#202020':'#FFFFFF');}
      if(bHex)bHex.textContent=h; if(bNom)bNom.textContent=b.getAttribute('data-n');
      if(bUso)bUso.innerHTML='<b>'+b.getAttribute('data-n')+'</b><span>'+b.getAttribute('data-u')+'</span>';
      if(!tocados[h]){tocados[h]=1;nTocados++;if(cont)cont.textContent=(nTocados<10?'0':'')+nTocados;}
    }
    b.addEventListener('click',activar); b.addEventListener('mouseenter',activar);
  });
  if(neus[1])neus[1].click();

  /* — la proporción — */
  var FAM=__FAM__;
  var chips=[].slice.call(document.querySelectorAll('.chip-f'));
  var celdas=[].slice.call(document.querySelectorAll('.cel'));
  var propLec=document.getElementById('prop-lec');
  if(chips.length){
    grupoRadio(chips,function(i){
      celdas.forEach(function(c){c.classList.toggle('apagada',c.getAttribute('data-f')!==String(i));});
      var f=FAM[i];
      if(propLec)propLec.innerHTML='<b>'+f[0]+' · 8 de 56</b>'+f[1]+'<i>'+f[2]+'</i>';
    })(4,false);
  }

  /* — 2. el probador — */
  var MAR=__MAR__;
  var ver=document.getElementById('ver-marcos'),contM=document.getElementById('cont-marcos');
  var probados={},nProb=0;
  [].slice.call(document.querySelectorAll('.btn-marco')).forEach(function(b){
    b.addEventListener('click',function(){
      var id=b.getAttribute('data-m'),d=MAR[id];
      document.querySelectorAll('.btn-marco').forEach(function(o){o.setAttribute('aria-pressed','false');});
      document.querySelectorAll('.marco-g').forEach(function(g){g.classList.remove('puesto');});
      b.setAttribute('aria-pressed','true');
      var g=document.getElementById('m-'+id);
      if(g){void g.offsetWidth;g.classList.add('puesto');}
      if(ver){ver.className='veredicto '+(d[1]?'si':'no');
        ver.innerHTML='<b>'+(d[1]?'Te suma · ':'Te resta · ')+d[0]+'</b>'+d[2];}
      if(!probados[id]){probados[id]=1;nProb++;if(contM)contM.textContent=nProb;}
    });
  });

  /* — 3. un solo foco — */
  var BLO=__BLO__;
  var zonas=[].slice.call(document.querySelectorAll('.zona'));
  if(zonas.length){
    grupoRadio(zonas,function(i){
      for(var k=0;k<4;k++){
        var bn=document.getElementById('bn-'+k),rb=document.getElementById('rb-'+k);
        if(bn)bn.classList.toggle('foco',k===i);
        if(rb)rb.classList.toggle('foco',k===i);
      }
      var b=BLO[i], q=function(id){return document.getElementById(id);};
      if(q('bl-cod')){q('bl-cod').textContent=b[0];q('bl-tit').textContent=b[2];
        q('bl-zona').textContent=b[1];q('bl-txt').textContent=b[3];}
    })(1,false);
  }

  /* — 4. el armonizador — */
  var ARM=__ARM__;
  var armB=[].slice.call(document.querySelectorAll('.arm-b'));
  var barra=document.getElementById('arm-barra'),armLec=document.getElementById('arm-lec'),
      armFotos=document.getElementById('arm-fotos'),armCont=document.getElementById('arm-cont'),armVistas={},nArm=0;
  if(armB.length){
    grupoRadio(armB,function(i){
      var a=ARM[i];
      if(barra)barra.innerHTML=a[2].map(function(c){
        return '<span style="flex-grow:'+c[2]+';background:'+c[0]+';color:'+(luz(c[0])>140?'#202020':'#FFFFFF')+'">'+c[1]+'</span>';}).join('');
      if(armLec)armLec.innerHTML='<b>'+a[0]+'</b><span class="ef">'+a[1].charAt(0).toUpperCase()+a[1].slice(1)+'</span>'+a[3];
      if(armFotos)armFotos.innerHTML=a[4].map(function(s){return '<img src="'+s+'" alt="Ejemplo de armonía '+a[0].toLowerCase()+'" loading="lazy">';}).join('');
      if(!armVistas[i]){armVistas[i]=1;nArm++;if(armCont)armCont.textContent=nArm;}
    },true)(0,false);
  }

  /* — 5. el regulador — */
  var CTX=__CTX__, EDO=__EDO__;
  var ctxs=[].slice.call(document.querySelectorAll('.ctx'));
  var paradas=[].slice.call(document.querySelectorAll('.parada'));
  var aguja=document.getElementById('reg-aguja'), regLec=document.getElementById('reg-lec');
  var regCont=document.getElementById('reg-cont'), vistas={}, nVistas=0;
  var cActual=0, nActual=0, riel=document.querySelector('#inst-regulador .riel');
  function ubicarPista(){
    if(!aguja||!paradas.length)return;
    var pi=aguja.parentNode.getBoundingClientRect();
    if(!pi.width)return;
    function ctr(k){var r=paradas[k].getBoundingClientRect();return (r.left+r.width/2-pi.left)/pi.width*100;}
    aguja.style.left=ctr(nActual).toFixed(3)+'%';
    if(riel){riel.style.left=ctr(0).toFixed(3)+'%';riel.style.right=(100-ctr(paradas.length-1)).toFixed(3)+'%';}
  }
  function pintarNiveles(c){
    for(var i=0;i<3;i++){
      var e=CTX[c][1][i], pt=document.getElementById('pt-'+i), ed=document.getElementById('ed-'+i);
      if(pt)pt.className='punto'+(e===2?' lleno':e===1?' medio':'');
      if(ed)ed.textContent=EDO[e];
    }
  }
  function mostrar(c,n){
    cActual=c; pintarNiveles(c);
    paradas.forEach(function(p,k){p.setAttribute('aria-checked',k===n?'true':'false');p.setAttribute('tabindex',k===n?'0':'-1');});
    nActual=n; ubicarPista();
    var e=CTX[c][1][n];
    if(regLec){
      regLec.className='reg-lec'+(e===0?' evitar':'');
      regLec.innerHTML='<b>'+EDO[e]+' · '+CTX[c][0]+' en '+['base','puente','expresión'][n]+'</b>'+CTX[c][2][n];
    }
    var clave=c+'-'+n;
    if(!vistas[clave]){vistas[clave]=1;nVistas++;if(regCont)regCont.textContent=(nVistas<10?'0':'')+nVistas;}
  }
  function recomendado(c){var e=CTX[c][1],m=0;for(var i=1;i<3;i++){if(e[i]>e[m])m=i;}return m;}
  if(ctxs.length&&paradas.length){
    grupoRadio(ctxs,function(i){mostrar(i,recomendado(i));});
    grupoRadio(paradas,function(i){mostrar(cActual,i);});
    mostrar(0,recomendado(0));
    window.addEventListener('resize',ubicarPista);
    if(document.fonts&&document.fonts.ready)document.fonts.ready.then(ubicarPista);
  }
  }
})();
</script>
"""

j = lambda o: json.dumps(o, ensure_ascii=False)
js = (JS_VICKY.replace('__EST__', EST).replace('__GRUPO__', grupo_radio)
      .replace('__FAM__', j(FAM)).replace('__MAR__', j({i: [n, ok, t] for i, n, ok, t, d in MAR}))
      .replace('__BLO__', j(BLO)).replace('__ARM__', j(ARM_JS)).replace('__CTX__', j(CTX)).replace('__EDO__', j(EDO)))

pieces = {
 'ISOLOGO': isologo, 'RUEDA': rueda, 'NEUTROS': chips_base(NEUTROS, 'n'), 'BLANCOS': chips_base(BLANCOS, 'b'),
 'PALETA': paleta_html(), 'CINTA': cinta_html(), 'CHIPS': chips_html(), 'CARA': marcos_svg(), 'MARCOS': marcos_btn(),
 'CUERPO': cuerpo_svg(), 'ARMSEL': arm_sel(), 'CTXSEL': ctx_sel(), 'PARADAS': paradas(), 'FOCOS': focos(),
 'CAPSULA': capsula(), 'MARCAS': marcas(),
}
for k, v in pieces.items():
    assert '<!--@%s-->' % k in cuerpo, k
    cuerpo = cuerpo.replace('<!--@%s-->' % k, v)
cuerpo = cuerpo.replace('{{N_MARCAS}}', str(N_MARCAS))
assert '<!--@' not in cuerpo

menu_v = menu.replace('Majo Ciancaglini, inicio', 'Majo Ciancaglini, inicio')
head = ('<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<title>Guía de Estilo · Vicky</title>\n'
        '<meta name="description" content="Guía de estilo de Vicky — tu color, tu rostro, tu cuerpo, tu estilo y tu sistema para vestirte. Majo Ciancaglini, Imagen Personal.">\n'
        '<meta name="robots" content="noindex, nofollow, noarchive, noimageindex">\n'
        '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        '<link href="https://fonts.googleapis.com/css2?family=Antonio:wght@400&family=Poppins:wght@400;600;700&display=swap" rel="stylesheet">\n'
        + fav + '\n' + css.replace('</style>', CSS_VICKY + '</style>') + '\n</head>\n')
html = (head + '<body class="trabado">\n\n' + porton + '\n\n<div id="cur" aria-hidden="true"></div>\n<div id="cur-ring" aria-hidden="true"></div>\n\n'
        + menu_v + '\n\n' + cuerpo + '\n' + js_ini + js + '</body>\n</html>\n')
open(os.path.join(RAIZ, 'index.html'), 'w', encoding='utf-8', newline='\n').write(html)
print('index.html', len(html.encode('utf-8')) // 1024, 'KB')
