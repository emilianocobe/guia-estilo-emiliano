#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BARRIDO — recorre el catálogo entero de cada marca y deja las prendas candidatas
================================================================================

Primer paso del ciclo mensual. Lee el perfil (perfil/<cliente>.json), recorre las
tiendas del shop y las afines de data/tres-niveles.json, y para cada prenda decide
con reglas fijas, sin interpretar:

  1. ¿Es del género del perfil? palabras del nombre, tipo y etiquetas
  2. ¿Qué categoría es?        pantalón, buzo, remera… (las 9 del shop)
  3. ¿Está tu talle en stock?  variante por variante, como lo publica la tienda
  4. ¿El color es tuyo?        color medido en la foto contra los 56 tonos (CIEDE2000)

Lo que pasa las cuatro queda en data/ciclo/candidatas.json. Lo interpretativo
(bloque, nivel y el porqué) lo resuelve el paso siguiente, curar.py.

Plataformas: Tienda Nube (listado con variantes), Shopify (/products.json) y
WooCommerce (Store API + ficha). Las demás se anotan como no legibles.

    python tools/ciclo/barrido.py                    # todas las marcas
    python tools/ciclo/barrido.py --solo "Fiera"     # una marca (prueba)
    python tools/ciclo/barrido.py --sin-color        # sin bajar fotos (rápido)
"""
import argparse, concurrent.futures as fut, html as H, io, json, math, os, re, sys, time
import urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

def _raiz():
    """Carpeta del sitio: por defecto la de este repo; --raiz <carpeta> para correr el ciclo sobre otro shop."""
    if "--raiz" in sys.argv and sys.argv.index("--raiz") + 1 < len(sys.argv):
        return os.path.abspath(sys.argv[sys.argv.index("--raiz") + 1])
    repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    # el dossier de Emiliano vive en hombre/ (la raíz del sitio es la home)
    return os.path.join(repo, "hombre") if os.path.isdir(os.path.join(repo, "hombre")) else repo


RAIZ = _raiz()
SALIDA = os.path.join(RAIZ, "data", "ciclo")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ciclo-shop/1.0"
MAX_PAGINAS = 60


# ─────────────────────────────── red ───────────────────────────────
def bajar(url, timeout=30, intentos=3, binario=False):
    espera = 2
    for n in range(intentos):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es-AR,es;q=0.9"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
                return r.status, data if binario else data.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and n < intentos - 1:
                time.sleep(espera); espera *= 2.5; continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if n < intentos - 1:
                time.sleep(espera); espera *= 2; continue
            raise


def bajar_json(url):
    st, txt = bajar(url)
    return json.loads(txt) if st == 200 else None


# ───────────────────────────── reglas ─────────────────────────────
def sin_tildes(s):
    tabla = str.maketrans("áéíóúüñÁÉÍÓÚÜÑ", "aeiouunAEIOUUN")
    return (s or "").translate(tabla).lower()


MUJER = re.compile(r"\b(mujer|mujeres|dama|damas|women|woman|womens|female|femenin[oa]|nena|nenas|nino|nina|ninos|kids|"
                   r"bebe|baby|infantil|vestido|pollera|falda|blusa|corset|corpino|bikini|malla enteriza|calza|calzas|"
                   r"top|crop|body|lenceria|bombacha|tutu|kimono mujer|sandalia mujer|tacon|taco aguja|stiletto|cartera)\b")
NO_ROPA = re.compile(r"\b(gift ?card|tarjeta de regalo|giftcard|envio|seña|sena|reserva|vale|cupon|muestra|perfume|"
                     r"fragancia|vela|taza|poster|sticker|libro|funda|mate|termo)\b")

# orden importa: lo más específico primero
CATEGORIAS = [
    ("calzado", r"zapatill|zapato|bota\b|botas\b|botin|borcego|mocasin|sneaker|derby|oxford|loafer|alpargata|chelsea|ojota|sandalia|zueco|calzado"),
    ("saco", r"\bsaco\b|blazer|americana"),
    ("abrigo", r"tapado|sobretodo|trench|piloto|gaban|parka|abrigo|montgomery|chesterfield"),
    ("campera", r"campera|chaqueta|bomber|jacket|rompeviento|perfecto|chaleco|anorak|hanten|kimono|haori|varsity|overshirt pesad"),
    ("camisa", r"camisa|sobrecamisa|overshirt|guayabera"),
    ("buzo", r"buzo|hoodie|sweater|sweat|cardigan|cardigan|pullover|sueter|polera|tejido|crewneck|canguro|half ?zip"),
    ("remera", r"remera|t-?shirt|\btee\b|chomba|polo\b|musculosa|camiseta|henley|manga larga|oversize"),
    ("pantalon", r"pantal|jean|chino|jogger|cargo|bermuda|short\b|joggin|baggy|hakama|babucha|monpe|denim\b|corderoy|jogging"),
    ("accesorio", r"cinturon|cinto\b|gorra|gorro|beanie|bolso|mochila|billetera|rinonera|anteojo|lente|medias|soquete|"
                  r"bufanda|pañuelo|panuelo|pin\b|collar|anillo|pulsera|piluso|sombrero|bandolera|tote|morral|corbata|\bmono\b|llavero|guantes"),
]
CATEGORIAS = [(c, re.compile(p)) for c, p in CATEGORIAS]


def categoria(texto):
    t = sin_tildes(texto)
    for c, rx in CATEGORIAS:
        if rx.search(t):
            return c
    return None


HOMBRE = re.compile(r"\b(hombre|hombres|caballero|caballeros|men|mens|man|masculin[oa]|varon|varones|nino|nina|ninos|kids|bebe|baby|infantil)\b")


def otro_genero(perfil, *textos):
    """True si la prenda es para el otro género del perfil (o infantil)."""
    t = sin_tildes(" ".join(x for x in textos if x))
    return bool((HOMBRE if perfil.get("genero") == "mujer" else MUJER).search(t))


def categorizar(perfil, texto):
    """Categorías del perfil: si trae sus propias expresiones ("categorias_regex"), mandan esas."""
    propias = perfil.get("categorias_regex")
    if not propias:
        return categoria(texto)
    t = sin_tildes(texto)
    for c, rx in propias.items():
        if re.search(rx, t):
            return c
    return None


def no_es_ropa(texto):
    return bool(NO_ROPA.search(sin_tildes(texto)))


def fichas(valor):
    """'44 / L' → {'44','L'}: cada palabra de la opción, en mayúsculas."""
    return {x for x in re.split(r"[^0-9A-ZÑ]+", sin_tildes(str(valor or "")).upper()) if x}


UNICO = {"U", "UNICO", "UNICA", "UNIQUE", "ONESIZE", "DEFAULT", "TU"}


LETRAS = {"XXS", "XS", "S", "M", "L", "XL", "XXL", "XXXL", "2XL", "3XL"}


def talle_declarado(texto):
    """Talle que la pieza única anuncia en su nombre u opción ('T.46', 'Talle 44,5', 'XL'), o None."""
    t = sin_tildes(str(texto or "")).upper()
    m = re.search(r"\b(?:T\.?|TALLE|TALLA|NRO\.?|N°)\s*(\d{1,2}(?:[.,]5)?|X{0,3}[SL]|M|[2-3]XL)\b", t)
    return m.group(1).replace(",", ".") if m else None


def talle_disponible(variantes, objetivos, cat, nombre=""):
    """Devuelve (talles_en_stock, objetivo_usado) o (None, None) si tu talle no está.

    variantes: [{"ops": [...], "disp": bool|None, "stock": int|None, "precio": int|None}]
    Producto de una sola variante: esa variante ES el producto (pieza única, talle único).
    """
    if not variantes:
        return None, None
    if cat == "accesorio" or len(variantes) == 1:
        v = next((v for v in variantes if v["disp"] is not False), None)
        # pieza única que anuncia un talle: tiene que ser uno de los tuyos
        if v and cat != "accesorio":
            dicho = talle_declarado(nombre) or next((talle_declarado("T " + o) for o in v["ops"] if talle_declarado("T " + o)), None)
            validos = {p.upper() for o in objetivos for p in o.split(",")}
            if dicho and dicho not in validos and dicho not in UNICO:
                return None, None
        return ([("U", v["stock"])], "U") if v else (None, None)
    for obj in objetivos:
        partes = obj.split(",")
        hay = []
        for p in partes:
            for v in variantes:
                if v["disp"] is False:
                    continue
                f = set().union(*(fichas(o) for o in v["ops"])) if v["ops"] else set()
                if p.upper() in f or (p == "U" and f & UNICO):
                    hay.append((p, v["stock"]))
                    break
        if hay:
            return hay, obj
    return None, None


def etiqueta(hay):
    partes = []
    for t, stock in hay:
        txt = "T. único" if t == "U" else (t if (t.isdigit() and int(t) >= 35) else "T. " + t)
        partes.append(f"{txt}: {stock} u." if isinstance(stock, int) and stock > 0 else txt)
    return " · ".join(partes)


# ───────────────────────────── color ─────────────────────────────
def _lineal(c):
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def a_lab(rgb):
    r, g, b = (_lineal(x) for x in rgb)
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = (0.2126 * r + 0.7152 * g + 0.0722 * b)
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def de2000(l1, l2):
    L1, a1, b1 = l1; L2, a2, b2 = l2
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
    Cm = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360
    h2p = math.degrees(math.atan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dh = h2p - h1p
    if C1p * C2p == 0: dh = 0
    elif dh > 180: dh -= 360
    elif dh < -180: dh += 360
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dh / 2))
    Lm, Cmp = (L1 + L2) / 2, (C1p + C2p) / 2
    if C1p * C2p == 0: hm = h1p + h2p
    elif abs(h1p - h2p) <= 180: hm = (h1p + h2p) / 2
    elif h1p + h2p < 360: hm = (h1p + h2p + 360) / 2
    else: hm = (h1p + h2p - 360) / 2
    T = (1 - 0.17 * math.cos(math.radians(hm - 30)) + 0.24 * math.cos(math.radians(2 * hm))
         + 0.32 * math.cos(math.radians(3 * hm + 6)) - 0.20 * math.cos(math.radians(4 * hm - 63)))
    dth = 30 * math.exp(-(((hm - 275) / 25) ** 2))
    Rc = 2 * math.sqrt(Cmp ** 7 / (Cmp ** 7 + 25 ** 7))
    Sl = 1 + 0.015 * (Lm - 50) ** 2 / math.sqrt(20 + (Lm - 50) ** 2)
    Sc, Sh = 1 + 0.045 * Cmp, 1 + 0.015 * Cmp * T
    Rt = -math.sin(math.radians(2 * dth)) * Rc
    return math.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh))


def hex_rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def imagen_chica(url):
    """Pide la versión liviana de la foto: alcanza para medir el color."""
    if "mitiendanube.com" in url or "tiendanube" in url:
        return re.sub(r"-(\d+)-(\d+)\.(webp|jpg|jpeg|png)", r"-480-0.\3", url)
    if "cdn.shopify.com" in url or "/cdn/shop/" in url:
        return url + ("&" if "?" in url else "?") + "width=480"
    return url


def color_de_foto(url, paleta_lab):
    """Color dominante de la prenda: centro de la foto, sin el fondo, mediana recortada.

    El fondo se estima con el borde de la imagen y se descarta lo que se le parece;
    de lo que queda se toma la mediana de los píxeles entre los percentiles 35 y 90 de
    luminancia (así no manda ni la sombra ni el brillo).
    """
    from PIL import Image
    st, data = bajar(imagen_chica(url), binario=True, timeout=25)
    im = Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((160, 160))
    w, h = im.size
    px = im.load()
    borde = [px[x, y] for x in range(w) for y in (0, 1, h - 2, h - 1)] + \
            [px[x, y] for y in range(h) for x in (0, 1, w - 2, w - 1)]
    borde.sort(key=sum)
    fondo = a_lab(borde[len(borde) // 2])
    centro = [px[x, y] for x in range(int(w * .22), int(w * .78)) for y in range(int(h * .18), int(h * .82))]
    labs = [a_lab(p) for p in centro[::2]]
    prenda = [l for l in labs if de2000(l, fondo) > 10]
    if len(prenda) < len(labs) * 0.15:
        prenda = labs
    prenda.sort(key=lambda l: l[0])
    n = len(prenda)
    tramo = prenda[int(n * .35): max(int(n * .90), int(n * .35) + 1)]
    med = tuple(sorted(c[i] for c in tramo)[len(tramo) // 2] for i in range(3))
    mejor = min(((de2000(med, lab), hx, fam) for hx, fam, lab in paleta_lab), key=lambda t: t[0])
    return {"lab": [round(x, 1) for x in med], "tono": mejor[1], "familia": mejor[2], "de": round(mejor[0], 1)}


# ─────────────────────────── plataformas ───────────────────────────
def leer_shopify(base):
    out = []
    for pag in range(1, MAX_PAGINAS):
        data = bajar_json(f"{base}products.json?limit=250&page={pag}")
        prods = (data or {}).get("products") or []
        if not prods:
            break
        for p in prods:
            nombres = [o.get("name", "") for o in p.get("options", [])]
            vs = []
            for v in p.get("variants", []):
                ops = [v.get(k) for k in ("option1", "option2", "option3") if v.get(k)]
                try:
                    pr = int(round(float(v.get("price") or 0)))
                except ValueError:
                    pr = None
                vs.append({"ops": ops, "disp": v.get("available") if isinstance(v.get("available"), bool) else None,
                           "stock": v.get("inventory_quantity") if isinstance(v.get("inventory_quantity"), int) else None,
                           "precio": pr})
            img = (p.get("images") or [{}])[0].get("src")
            out.append({"nombre": p.get("title", "").strip(), "url": f"{base}products/{p.get('handle')}",
                        "imagen": img, "variantes": vs,
                        "contexto": " ".join([p.get("product_type") or "", " ".join(p.get("tags") or []) if isinstance(p.get("tags"), list) else str(p.get("tags") or ""), " ".join(nombres)])})
        if len(prods) < 250:
            break
    return out


def leer_tiendanube(base, html0):
    out, vistos = [], set()
    for pag in range(1, MAX_PAGINAS):
        url = f"{base}productos/" if pag == 1 else f"{base}productos/page/{pag}/"
        try:
            st, doc = bajar(url)
        except urllib.error.HTTPError:
            break
        tarjetas = list(re.finditer(r'data-variants="([^"]*)"', doc))
        nuevos = 0
        for k, m in enumerate(tarjetas):
            fin = tarjetas[k + 1].start() if k + 1 < len(tarjetas) else m.end() + 8000
            tramo = doc[m.end(): fin]
            link = re.search(r'href="(https?://[^"]*?/productos/[^"/?]+)/?(?:\?[^"]*)?"', tramo)
            if not link:
                continue
            u = link.group(1).rstrip("/")
            if u in vistos:
                continue
            vistos.add(u); nuevos += 1
            try:
                vs_raw = json.loads(H.unescape(m.group(1)))
            except Exception:
                continue
            nombre = re.search(r'(?:title|alt)="([^"]{3,120})"', tramo)
            vs, img = [], None
            for v in vs_raw:
                ops = [v.get(k) for k in ("option0", "option1", "option2") if v.get(k) not in (None, "")]
                st_ = v.get("stock")
                disp = v["available"] if isinstance(v.get("available"), bool) else (st_ > 0 if isinstance(st_, (int, float)) else None)
                pr = v.get("price_number")
                vs.append({"ops": ops, "disp": disp, "stock": st_ if isinstance(st_, int) else None,
                           "precio": int(round(pr)) if isinstance(pr, (int, float)) else None})
                img = img or v.get("image_url")
            if img and img.startswith("//"):
                img = "https:" + img
            out.append({"nombre": H.unescape(nombre.group(1)).strip() if nombre else u.rsplit("/", 1)[-1].replace("-", " "),
                        "url": u, "imagen": img, "variantes": vs, "contexto": ""})
        if not tarjetas or nuevos == 0:
            break
    return out


def leer_woo(base):
    out = []
    for pag in range(1, MAX_PAGINAS):
        try:
            prods = bajar_json(f"{base}wp-json/wc/store/v1/products?per_page=100&page={pag}")
        except urllib.error.HTTPError:
            break
        if not prods:
            break
        for p in prods:
            pr = p.get("prices") or {}
            try:
                precio = int(pr.get("price", 0)) // (10 ** int(pr.get("currency_minor_unit", 0)))
            except (ValueError, TypeError):
                precio = None
            ctx = " ".join(c.get("name", "") for c in p.get("categories", []))
            terms = [t.get("name") for a in p.get("attributes", []) for t in a.get("terms", [])]
            out.append({"nombre": H.unescape(p.get("name", "")).strip(), "url": p.get("permalink", "").rstrip("/"),
                        "imagen": (p.get("images") or [{}])[0].get("src"),
                        # la Store API no publica stock por talle: se confirma en la ficha (ver confirmar_woo)
                        "variantes": [{"ops": [t], "disp": None, "stock": None, "precio": precio} for t in terms]
                                     or [{"ops": [], "disp": bool(p.get("is_in_stock")), "stock": None, "precio": precio}],
                        "contexto": ctx, "woo": True, "en_stock": bool(p.get("is_in_stock"))})
        if len(prods) < 100:
            break
    return out


def confirmar_woo(prenda):
    """Variantes reales (con stock) desde la ficha del producto."""
    try:
        st, doc = bajar(prenda["url"])
    except Exception:
        return None
    m = re.search(r'data-product_variations="(.*?)"', doc, re.S)
    if not m:
        return None
    try:
        vs = json.loads(H.unescape(m.group(1)))
    except Exception:
        return None
    return [{"ops": [x for x in (v.get("attributes") or {}).values() if x], "disp": bool(v.get("is_in_stock")),
             "stock": None, "precio": int(round(float(v["display_price"]))) if v.get("display_price") else None} for v in vs]


def plataforma(base):
    """Shopify, Tienda Nube o WooCommerce, mirando lo que la propia tienda publica."""
    try:
        data = bajar_json(base + "products.json?limit=1")
        if isinstance(data, dict) and "products" in data:
            return "shopify", None
    except Exception:
        pass
    try:
        st, doc = bajar(base)
    except Exception as e:
        return f"caida ({type(e).__name__})", None
    if "mitiendanube" in doc or "tiendanube" in doc or "LS.store" in doc or "nuvemshop" in doc:
        return "tiendanube", doc
    if "woocommerce" in doc or "wp-content" in doc:
        try:
            if isinstance(bajar_json(base + "wp-json/wc/store/v1/products?per_page=1"), list):
                return "woocommerce", doc
        except Exception:
            pass
        return "wordpress sin tienda legible", doc
    if "cdn.shopify.com" in doc or "Shopify.theme" in doc:
        return "shopify", doc
    return "no legible", doc


# ─────────────────────────── recorrido ───────────────────────────
def tiendas(perfil):
    lista = [{"marca": m, "base": u, "origen": "shop", "eje": None} for m, u in perfil.get("tiendas_shop", {}).items()]
    # marcas propias del perfil: [{"marca"|"nombre"|"n", "url"|"u"}], ruta relativa a la raíz
    if perfil.get("marcas_archivo"):
        data = json.load(open(os.path.join(RAIZ, perfil["marcas_archivo"]), encoding="utf-8"))
        for m in (data if isinstance(data, list) else data.get("marcas") or data.get("tiendas") or []):
            u = m.get("url") or m.get("u")
            if u:
                lista.append({"marca": m.get("marca") or m.get("nombre") or m.get("n") or urllib.parse.urlparse(u).netloc,
                              "base": u if u.endswith("/") else u + "/", "origen": "perfil", "eje": m.get("eje") or m.get("e")})
    ruta = os.path.join(RAIZ, perfil.get("afines_archivo", "data/tres-niveles.json"))
    if os.path.exists(ruta):
        for a in json.load(open(ruta, encoding="utf-8")).get("afines", []):
            u = a["u"] if a["u"].endswith("/") else a["u"] + "/"
            lista.append({"marca": re.sub(r"\s*\(.*?\)", "", a["n"]).strip(), "base": u, "origen": "afin",
                          "eje": a.get("e"), "ancla": a.get("a")})
    vistos, out = set(), []
    for t in lista:
        clave = urllib.parse.urlparse(t["base"]).netloc.replace("www.", "")
        if clave not in vistos:
            vistos.add(clave); out.append(t)
    return out


def recorrer_tienda(t, perfil):
    plat, doc = plataforma(t["base"])
    t = dict(t, plataforma=plat)
    try:
        if plat == "shopify":
            prendas = leer_shopify(t["base"])
        elif plat == "tiendanube":
            prendas = leer_tiendanube(t["base"], doc)
        elif plat == "woocommerce":
            prendas = leer_woo(t["base"])
        else:
            return t, [], {"leidas": 0}
    except Exception as e:
        t["plataforma"] = f"{plat} (error: {type(e).__name__})"
        return t, [], {"leidas": 0}

    cuenta = {"leidas": len(prendas), "mujer_o_no_ropa": 0, "sin_categoria": 0, "sin_talle": 0, "pasan": 0}
    aprendido = perfil.get("talles_por_tienda", {}).get(t["marca"], {})
    candidatas = []
    for p in prendas:
        if otro_genero(perfil, p["nombre"], p["contexto"]) or no_es_ropa(p["nombre"]):
            cuenta["mujer_o_no_ropa"] += 1; continue
        cat = categorizar(perfil, p["nombre"]) or categorizar(perfil, p["contexto"])
        if not cat:
            cuenta["sin_categoria"] += 1; continue
        objetivos = ([aprendido[cat]] if cat in aprendido and aprendido[cat] != "U" else []) + perfil["talles"].get(cat, [])
        if cat == "calzado" and len(perfil["talles"].get("calzado", [])) > 1:
            # dos números de calzado: vale cualquiera de los dos
            objetivos = [",".join(perfil["talles"]["calzado"])] + perfil["talles"]["calzado"]
        variantes = p["variantes"]
        if p.get("woo"):
            if not p.get("en_stock"):
                cuenta["sin_talle"] += 1; continue
            variantes = confirmar_woo(p) or variantes
        hay, obj = talle_disponible(variantes, objetivos, cat, p["nombre"])
        if not hay:
            cuenta["sin_talle"] += 1; continue
        precios = [v["precio"] for v in variantes if v.get("precio")]
        candidatas.append({"marca": t["marca"], "origen": t["origen"], "eje": t.get("eje"), "nombre": p["nombre"],
                           "url": p["url"], "imagen": p["imagen"], "categoria": cat,
                           "precio": min(precios) if precios else None,
                           "talle_txt": etiqueta(hay), "talle_obj": obj})
        cuenta["pasan"] += 1
    return t, candidatas, cuenta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", help="carpeta del sitio (por defecto, este repo)")
    ap.add_argument("--perfil", default=os.path.join(RAIZ, "perfil", "emiliano.json"), help="perfil del cliente (JSON)")
    ap.add_argument("--solo", help="solo la marca con este nombre (prueba)")
    ap.add_argument("--sin-color", action="store_true", help="no bajar las fotos")
    ap.add_argument("--hilos", type=int, default=8)
    args = ap.parse_args()

    perfil = json.load(open(args.perfil, encoding="utf-8"))
    paleta_lab = [(hx, fam, a_lab(hex_rgb(hx))) for hx, fam in perfil["paleta"]]
    lista = tiendas(perfil)
    if args.solo:
        lista = [t for t in lista if args.solo.lower() in t["marca"].lower()]
    print(f"Recorriendo {len(lista)} marcas…", flush=True)

    informe, candidatas = [], []
    with fut.ThreadPoolExecutor(args.hilos) as ex:
        for t, cands, cuenta in ex.map(lambda t: recorrer_tienda(t, perfil), lista):
            informe.append(dict(t, **cuenta))
            candidatas += cands
            print(f"  {t['marca'][:28]:28} {t['plataforma'][:26]:26} leídas {cuenta.get('leidas', 0):4}  pasan {cuenta.get('pasan', 0):4}", flush=True)

    if not args.sin_color:
        print(f"Midiendo el color de {len(candidatas)} fotos…", flush=True)
        def medir(c):
            try:
                c["color"] = color_de_foto(c["imagen"], paleta_lab) if c.get("imagen") else None
            except Exception as e:
                c["color"] = {"error": type(e).__name__}
            return c
        with fut.ThreadPoolExecutor(args.hilos) as ex:
            candidatas = list(ex.map(medir, candidatas))
        lim = perfil["color"]
        for c in candidatas:
            de = (c.get("color") or {}).get("de")
            c["grupo"] = "sin medir" if de is None else ("tuyo" if de < lim["tuyo"] else "pariente" if de < lim["pariente"] else "afuera")

    os.makedirs(SALIDA, exist_ok=True)
    fecha = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json.dump({"fecha": fecha, "tiendas": informe, "candidatas": candidatas},
              open(os.path.join(SALIDA, "candidatas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    grupos = {}
    for c in candidatas:
        grupos[c.get("grupo", "sin medir")] = grupos.get(c.get("grupo", "sin medir"), 0) + 1
    print(f"\nListo: {len(candidatas)} prendas pasan talle, género y categoría · por color: {grupos}")
    legibles = sum(1 for t in informe if t["plataforma"] in ("shopify", "tiendanube", "woocommerce"))
    print(f"Marcas leídas: {legibles} de {len(informe)}")


if __name__ == "__main__":
    main()
