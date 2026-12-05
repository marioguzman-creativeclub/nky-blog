#!/usr/bin/env python3
"""NKY Blog — generador del sitio.

Lee las notas de ./notas (un archivo .md por nota, con su ficha arriba) y arma
el sitio completo en ./sitio, listo para subir a Netlify.

Uso:  python3 generar.py            (sitio final)
      python3 generar.py --vista    (vista previa: links con index.html explícito)
"""
import datetime as dt
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path

import markdown

# ── Configuración ────────────────────────────────────────────────────────────
SITIO_URL = "https://nky-blog.netlify.app"
NOMBRE = "NKY Blog"
LEMA = "Pensar el presente"
DESCRIPCION = "Notas sobre la vida contemporánea."
EDITOR = "Fundación NKY"
IDIOMA = "es"

FORMAS = {"circulo": "#E63A1F", "cuadrado": "#2747A8", "triangulo": "#F2B705"}
MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]

BASE = Path(__file__).resolve().parent
NOTAS = BASE / "notas"
PLANTILLA = BASE / "plantilla"
SALIDA = BASE / "sitio"

VISTA = "--vista" in sys.argv
e = lambda s: html.escape(str(s), quote=True)


# ── Lectura de notas ─────────────────────────────────────────────────────────
def leer_nota(ruta):
    crudo = ruta.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", crudo, re.S)
    if not m:
        sys.exit(f"✗ {ruta.name}: falta la ficha entre líneas ---")
    ficha = {}
    for linea in m.group(1).splitlines():
        if ":" in linea:
            k, v = linea.split(":", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            ficha[k.strip()] = v
    for campo in ("titulo", "slug", "seccion", "fecha", "firma", "bajada"):
        if not ficha.get(campo):
            sys.exit(f"✗ {ruta.name}: falta «{campo}» en la ficha")
    ficha["fecha_obj"] = dt.date.fromisoformat(ficha["fecha"])
    ficha["fechaTexto"] = f'{ficha["fecha_obj"].day} {MESES[ficha["fecha_obj"].month - 1]} {ficha["fecha_obj"].year}'
    ficha.setdefault("forma", "circulo")
    ficha["color"] = FORMAS.get(ficha["forma"], FORMAS["circulo"])
    ficha["orden"] = int(ficha.get("orden", 0) or 0)
    ficha["cuerpo_md"] = m.group(2).strip()
    ficha["borrador"] = ficha.get("borrador", "").lower() in ("si", "sí", "true")
    return ficha


def cuerpo_html(md_texto):
    h = markdown.markdown(md_texto, extensions=["sane_lists"])
    # Subtítulos numerados: "## 1. EL TERRITORIO" → círculo con número + "El territorio"
    def sub(m):
        texto = m.group(2).strip()
        num = re.match(r"(\d+)\.\s*(.*)", texto)
        if num:
            t = num.group(2)
            t = t[:1] + t[1:].lower() if t.isupper() else t
            return f'<h3><span class="num">{num.group(1)}</span>{t}</h3>'
        return f"<h3>{texto}</h3>"
    h = re.sub(r"<h([2-4])>(.*?)</h\1>", lambda m: sub(m), h)
    # Citas: separar el autor después del " — "
    def cita(m):
        dentro = re.sub(r"</?p>", "", m.group(1)).strip()
        if " — " in dentro:
            texto, autor = dentro.rsplit(" — ", 1)
            return f'<blockquote><p>{texto}</p><span class="autor">— {autor}</span></blockquote>'
        return f"<blockquote><p>{dentro}</p></blockquote>"
    h = re.sub(r"<blockquote>(.*?)</blockquote>", cita, h, flags=re.S)
    # En textos sin subtítulos, una pausa geométrica entre párrafos largos consecutivos
    if "<h3" not in h:
        bloques = re.findall(r"<p>.*?</p>|<blockquote>.*?</blockquote>|<[^>]+>.*?</[^>]+>", h, re.S)
        salida = []
        for i, b in enumerate(bloques):
            salida.append(b)
            sig = bloques[i + 1] if i + 1 < len(bloques) else ""
            largo = len(re.sub(r"<[^>]+>", "", b))
            if b.startswith("<p>") and sig.startswith("<p>") and largo > 600:
                salida.append('<div class="sep" aria-hidden="true"><i></i><i></i><i></i></div>')
        h = "\n".join(salida)
    return h


def texto_plano(h):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))).strip()


# ── Piezas compartidas ───────────────────────────────────────────────────────
ICONOS = {
    "inicio": '<svg width="26" height="26" viewBox="0 0 24 24" aria-hidden="true"><path class="lleno" d="M3 11L12 3l9 8v10h-6v-6H9v6H3z" fill="#111" stroke="none"/></svg>',
    "buscar": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/></svg>',
    "guardados": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="2.2" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12v18l-6-5-6 5z"/></svg>',
    "acerca": '<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="8" r="4.5"/><path d="M3.5 21c1.2-4.5 4.5-6.5 8.5-6.5s7.3 2 8.5 6.5"/></svg>',
}
ACTUAL = ' aria-current="page"'
SECCIONES_TABS = [("inicio", "Inicio", ""), ("buscar", "Buscar", "buscar/"), ("guardados", "Guardados", "guardados/"), ("acerca", "Acerca", "acerca/")]


def enlace(raiz, ruta):
    """Link relativo a una carpeta del sitio. En la vista previa agrega index.html."""
    if VISTA:
        return raiz + ruta + "index.html"
    return (raiz + ruta) or "./"


def cabeza(raiz, titulo, descripcion, url, imagen, tipo="website", extra=""):
    return f"""<!DOCTYPE html>
<html lang="{IDIOMA}" data-raiz="{raiz}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descripcion)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:site_name" content="{e(NOMBRE)}">
<meta property="og:locale" content="es_AR">
<meta property="og:type" content="{tipo}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descripcion)}">
<meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(imagen)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(titulo)}">
<meta name="twitter:description" content="{e(descripcion)}">
<meta name="twitter:image" content="{e(imagen)}">
{extra}<meta name="theme-color" content="#F2EBDD">
<meta name="apple-mobile-web-app-title" content="NKY Blog">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<link rel="manifest" href="{raiz}manifest.webmanifest">
<link rel="icon" href="{raiz}img/icono-192.png" type="image/png">
<link rel="apple-touch-icon" href="{raiz}img/apple-touch-icon.png">
<link rel="alternate" type="application/rss+xml" title="{e(NOMBRE)}" href="{SITIO_URL}/feed.xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@500;700;800&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{raiz}estilos.css?v={VERSION}">
</head>
<body>
<div class="phone">
"""


def menu(raiz):
    return f"""<div class="panel" role="dialog" aria-label="Menú">
  <div class="fondo" data-menu></div>
  <div class="hoja">
    <button class="cerrar" data-menu aria-label="Cerrar menú">✕</button>
    <ul>
      <li><a href="{enlace(raiz, '')}">Inicio</a></li>
      <li><a href="{enlace(raiz, 'buscar/')}">Buscar</a></li>
      <li><a href="{enlace(raiz, 'guardados/')}">Guardados</a></li>
      <li><a href="{enlace(raiz, 'acerca/')}">Acerca</a></li>
      <li><a href="{enlace(raiz, 'seguir/')}">Seguir</a></li>
    </ul>
    <p class="chico">{e(NOMBRE)} · {e(EDITOR)}<br>{e(DESCRIPCION)}</p>
  </div>
</div>
"""


def encabezado(raiz):
    return f"""<header><h1><a href="{enlace(raiz, '')}">NKY<br>Blog</a></h1><button class="menu" data-menu aria-label="Menú" aria-expanded="false"><i></i><i></i><i></i></button></header>
"""


def pie_y_tabs(raiz, activa):
    tabs = "\n".join(
        f'    <a href="{enlace(raiz, ruta)}"{ACTUAL if clave == activa else ""}>{ICONOS[clave]}{nombre}</a>'
        for clave, nombre, ruta in SECCIONES_TABS
    )
    return f"""<footer class="pie">{e(NOMBRE)} es una publicación de la {e(EDITOR)}. · <a href="{enlace(raiz, 'seguir/')}">Seguir el blog</a></footer>
<nav class="tabs" aria-label="Secciones">
{tabs}
</nav>
</div>
<script src="{raiz}app.js?v={VERSION}" defer></script>
</body>
</html>
"""


def tarjeta(raiz, n):
    return (f'<a class="card" href="{enlace(raiz, "articulos/" + n["slug"] + "/")}"><span>{e(n["seccion"])} • {e(n["fechaTexto"])}</span>'
            f'<h4>{e(n["titulo"])}</h4><p>{e(n["bajada"])}</p><b class="firma">{e(n["firma"])}</b></a>')


# ── Páginas ──────────────────────────────────────────────────────────────────
def pagina_inicio(notas, portada_src):
    raiz = ""
    primera = notas[0] if notas else None
    leer = f'<a class="leer" href="{enlace(raiz, "articulos/" + primera["slug"] + "/")}">Leer →</a>' if primera else ""
    lista = "\n".join(tarjeta(raiz, n) for n in notas) or '<p class="vacio">Pronto, las primeras notas.</p>'
    return (cabeza(raiz, f"{NOMBRE} — {LEMA}", DESCRIPCION, SITIO_URL + "/", SITIO_URL + "/img/compartir/nky-blog.png")
            + menu(raiz) + encabezado(raiz) + f"""<main>
  <div class="hero">
    <div class="sol"></div>
    <div class="bloque"></div>
    <div class="portada"><img src="{portada_src}" alt="Arquitectura en blanco y negro" width="652" height="396"></div>
    <div class="hero-text">
      <h2>Pensar<br>el presente</h2>
      <p>{e(DESCRIPCION)}</p>
      {leer}
    </div>
  </div>
  <section class="section">
    <h3>Últimos artículos</h3>
    {lista}
  </section>
</main>
""" + pie_y_tabs(raiz, "inicio"))


def pagina_nota(n, siguiente):
    raiz = "../../"
    url = f'{SITIO_URL}/articulos/{n["slug"]}/'
    palabras = len(texto_plano(n["html"]).split())
    minutos = max(1, round(palabras / 200))
    ld = {
        "@context": "https://schema.org", "@type": "Article", "headline": n["titulo"], "description": n["bajada"],
        "datePublished": n["fecha"], "author": {"@type": "Person", "name": n["firma"]},
        "publisher": {"@type": "Organization", "name": EDITOR}, "image": f'{SITIO_URL}/img/compartir/{n["slug"]}.png',
        "mainEntityOfPage": url, "inLanguage": IDIOMA,
    }
    extra = (f'<meta property="article:published_time" content="{n["fecha"]}">\n'
             f'<meta property="article:section" content="{e(n["seccion"])}">\n'
             f'<meta name="author" content="{e(n["firma"])}">\n'
             f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n')
    sig = ""
    if siguiente and siguiente["slug"] != n["slug"]:
        sig = (f'<a class="siguiente" href="{enlace(raiz, "articulos/" + siguiente["slug"] + "/")}"><div><small>Seguir leyendo</small>'
               f'<b>{e(siguiente["titulo"])}</b></div><span class="flecha">→</span></a>')
    texto_x = f'{n["titulo"]} — {n["bajada"]}'
    return (cabeza(raiz, f'{n["titulo"]} — {NOMBRE}', n["bajada"], url, f'{SITIO_URL}/img/compartir/{n["slug"]}.png', "article", extra)
            + menu(raiz) + f"""<main class="lectura">
  <div class="barra">
    <a class="volver" href="{enlace(raiz, '')}">← Volver</a>
    <div class="acciones">
      <button data-guardar="{n['slug']}" aria-pressed="false" aria-label="Guardar nota"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="2.2" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12v18l-6-5-6 5z"/></svg></button>
      <button data-compartir aria-label="Compartir nota"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#111" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 15V3M7 8l5-5 5 5M5 13v8h14v-8"/></svg></button>
      <a class="marca" href="{enlace(raiz, '')}">NKY</a>
    </div>
    <div id="progreso"></div>
  </div>
  <article style="--c:{n['color']}">
    <div class="art-head">
      <div class="forma {n['forma']}"></div>
      <div class="meta"><span class="cat">{e(n['seccion'])}</span><span class="dato"><time datetime="{n['fecha']}">{e(n['fechaTexto'])}</time></span><span class="dato">· {minutos} min de lectura</span></div>
      <h2>{e(n['titulo'])}</h2>
      <p class="bajada">{e(n['bajada'])}</p>
      <p class="autoria"><i></i>{e(n['firma'])}</p>
    </div>
    <div class="cuerpo">
{n['html']}
    </div>
    <span class="fin"></span>
    <div class="compartir">
      <button data-compartir>Compartir</button>
      <button class="sec" data-copiar>Copiar link</button>
      <a class="sec" href="https://x.com/intent/post?text={e(_urlq(texto_x))}&amp;url={e(_urlq(url))}" target="_blank" rel="noopener">Publicar en X</a>
    </div>
    {sig}
  </article>
</main>
""" + pie_y_tabs(raiz, ""))


def _urlq(s):
    from urllib.parse import quote
    return quote(s, safe="")


def pagina_simple(ruta, titulo, descripcion, activa, cuerpo, raiz=None):
    if raiz is None:
        raiz = "../" * ruta.count("/")
    return (cabeza(raiz, f"{titulo} — {NOMBRE}", descripcion, f"{SITIO_URL}/{ruta}", SITIO_URL + "/img/compartir/nky-blog.png")
            + menu(raiz) + encabezado(raiz) + f'<main class="pagina">\n{cuerpo}\n</main>\n' + pie_y_tabs(raiz, activa))


def acerca_html():
    sectores = [
        ("NKY Labs", "Experimentar lo posible: IA, prototipos, desarrollo, computación, dispositivos e investigación.", "#E63A1F", "50%"),
        ("NKY Studio", "Dar forma a las ideas: diseño, audiovisual, imagen, sonido, publicaciones y experiencias.", "#2747A8", "0"),
        ("NKY Usina", "Pensar lo que viene: filosofía, prospectiva, política, cultura, estudios del futuro y formación.", "#F2B705", "0"),
    ]
    tarjetas = "\n".join(f'<div class="sector"><b><i style="background:{c};border-radius:{r}"></i>{n}</b><span>{t}</span></div>' for n, t, c, r in sectores)
    return f"""<h2>Acerca</h2>
<p class="intro">{e(NOMBRE)} es el espacio de ensayos y artículos de la {e(EDITOR)}.</p>
<div class="texto">
<p>La Fundación existe para investigar, experimentar y producir conocimiento, tecnologías y expresiones creativas que amplíen las posibilidades de acción y pensamiento.</p>
<h3>Tres sectores</h3>
</div>
<div class="sectores">
{tarjetas}
</div>
<div class="texto">
<h3>Quiénes firman</h3>
<p><b>Mario Guzmán</b>, presidente y autor. <b>Eri Tulpak</b>, autor.</p>
</div>"""


def seguir_html():
    feed = f"{SITIO_URL}/feed.xml"
    return f"""<h2>Seguir el blog</h2>
<p class="intro">Recibí cada nota nueva apenas sale, sin depender de las redes.</p>
<div class="texto">
<h3>Con una app lectora de noticias</h3>
<p>Copiá esta dirección y pegala en tu app (Feedly, Reeder, NetNewsWire, Inoreader o la que uses). Es el RSS del blog: cada vez que se publica una nota, aparece ahí con su texto completo.</p>
</div>
<div class="feed-caja"><code>{feed}</code><button data-copiar-texto="{feed}">Copiar</button></div>
<div class="texto">
<h3>En el celular, como una app</h3>
<p><b>iPhone:</b> abrí el blog en Safari, tocá Compartir y elegí «Agregar a pantalla de inicio».</p>
<p><b>Android:</b> abrí el blog en Chrome, tocá el menú de los tres puntos (⋮) y elegí «Agregar a la pantalla principal» o «Instalar app».</p>
<p>En los dos casos queda como una app más, con el ícono NKY y a pantalla completa.</p>
<h3>En redes</h3>
<p>Las notas también se anuncian en X e Instagram.</p>
</div>"""


# ── Archivos extra ───────────────────────────────────────────────────────────
def rss(notas):
    items = []
    for n in notas[:30]:
        url = f'{SITIO_URL}/articulos/{n["slug"]}/'
        fecha = dt.datetime.combine(n["fecha_obj"], dt.time(12, 0), dt.timezone(dt.timedelta(hours=-3))).strftime("%a, %d %b %Y %H:%M:%S %z")
        items.append(f"""  <item>
    <title>{e(n['titulo'])}</title>
    <link>{url}</link>
    <guid isPermaLink="true">{url}</guid>
    <pubDate>{fecha}</pubDate>
    <dc:creator>{e(n['firma'])}</dc:creator>
    <category>{e(n['seccion'])}</category>
    <description>{e(n['bajada'])}</description>
    <content:encoded><![CDATA[{n['html']}]]></content:encoded>
  </item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<?xml-stylesheet type="text/css" href="/feed.css"?>
<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>{e(NOMBRE)}</title>
  <link>{SITIO_URL}/</link>
  <description>{e(LEMA)}. {e(DESCRIPCION)}</description>
  <language>es-AR</language>
  <atom:link href="{SITIO_URL}/feed.xml" rel="self" type="application/rss+xml"/>
{chr(10).join(items)}
</channel>
</rss>
"""


def sitemap(notas):
    urls = [f"{SITIO_URL}/", f"{SITIO_URL}/acerca/", f"{SITIO_URL}/seguir/"] + [f'{SITIO_URL}/articulos/{n["slug"]}/' for n in notas]
    filas = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{filas}\n</urlset>\n'


def manifiesto():
    return json.dumps({
        "name": NOMBRE, "short_name": "NKY Blog", "description": f"{LEMA}. {DESCRIPCION}", "lang": "es",
        "start_url": "/", "scope": "/", "display": "standalone", "background_color": "#F2EBDD", "theme_color": "#F2EBDD",
        "icons": [{"src": "/img/icono-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "/img/icono-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}],
    }, ensure_ascii=False, indent=2)


# ── Armado ───────────────────────────────────────────────────────────────────
def escribir(ruta, contenido):
    destino = SALIDA / ruta
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(contenido, encoding="utf-8")


def main():
    global VERSION
    notas = [leer_nota(p) for p in sorted(NOTAS.glob("*.md"))]
    notas = [n for n in notas if not n["borrador"]]
    slugs = [n["slug"] for n in notas]
    if len(slugs) != len(set(slugs)):
        sys.exit("✗ Hay dos notas con el mismo slug")
    notas.sort(key=lambda n: (-n["fecha_obj"].toordinal(), n["orden"]))
    for n in notas:
        n["html"] = cuerpo_html(n["cuerpo_md"])

    css = (PLANTILLA / "estilos.css").read_text(encoding="utf-8")
    js = (PLANTILLA / "app.js").read_text(encoding="utf-8")
    VERSION = hashlib.sha1((css + js).encode()).hexdigest()[:8]

    if SALIDA.exists():
        shutil.rmtree(SALIDA)
    SALIDA.mkdir()
    shutil.copytree(PLANTILLA / "img", SALIDA / "img")
    portada = PLANTILLA / "img" / "portada.jpg"
    if portada.exists():
        portada_src = "img/portada.jpg"
    elif VISTA:
        portada_src = SITIO_URL + "/img/portada.jpg"
        print("! Falta plantilla/img/portada.jpg: la vista previa usa la del sitio publicado")
    else:
        sys.exit("✗ Falta plantilla/img/portada.jpg. Sin ella el sitio publicado quedaría sin foto de portada.")

    escribir("estilos.css", css)
    escribir("app.js", js)
    escribir("feed.css", (PLANTILLA / "feed.css").read_text(encoding="utf-8"))
    escribir("index.html", pagina_inicio(notas, portada_src))
    for i, n in enumerate(notas):
        escribir(f'articulos/{n["slug"]}/index.html', pagina_nota(n, notas[(i + 1) % len(notas)]))
    escribir("buscar/index.html", pagina_simple("buscar/", "Buscar", "Buscar en las notas de NKY Blog.", "buscar",
             '<h2>Buscar</h2>\n<input id="buscador" class="buscador" type="search" placeholder="Palabra, tema o autor" aria-label="Buscar" autocomplete="off">\n<div class="resultados" id="resultados"></div>'))
    escribir("guardados/index.html", pagina_simple("guardados/", "Guardados", "Tus notas guardadas en NKY Blog.", "guardados",
             '<h2>Guardados</h2>\n<p class="intro">Las notas que marcaste para leer después. Quedan guardadas en este dispositivo.</p>\n<div class="resultados" id="guardados"></div>'))
    escribir("acerca/index.html", pagina_simple("acerca/", "Acerca", f"{NOMBRE}, publicación de la {EDITOR}.", "acerca", acerca_html()))
    escribir("seguir/index.html", pagina_simple("seguir/", "Seguir el blog", "Cómo recibir las notas nuevas de NKY Blog.", "", seguir_html()))
    escribir("404.html", pagina_simple("", "Página no encontrada", "Esta página no existe.", "",
             f'<h2>Acá no hay nada</h2>\n<p class="intro">La página que buscás no existe o cambió de lugar.</p>\n<a class="leer" href="{SITIO_URL}/">Ir al inicio →</a>', raiz="/"))
    escribir("notas.json", json.dumps([{
        "slug": n["slug"], "titulo": n["titulo"], "seccion": n["seccion"], "fecha": n["fecha"], "fechaTexto": n["fechaTexto"],
        "bajada": n["bajada"], "firma": n["firma"], "texto": texto_plano(n["html"])} for n in notas], ensure_ascii=False))
    escribir("feed.xml", rss(notas))
    escribir("sitemap.xml", sitemap(notas))
    escribir("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITIO_URL}/sitemap.xml\n")
    escribir("manifest.webmanifest", manifiesto())

    faltan = [n["slug"] for n in notas if not (SALIDA / "img" / "compartir" / f'{n["slug"]}.png').exists()]
    if faltan:
        print("! Faltan imágenes para compartir de:", ", ".join(faltan), "→ correr imagenes.py")
    print(f"✓ Sitio armado en {SALIDA} con {len(notas)} notas" + (" (vista previa)" if VISTA else ""))


VERSION = ""
if __name__ == "__main__":
    main()
