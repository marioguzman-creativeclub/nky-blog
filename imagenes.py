#!/usr/bin/env python3
"""NKY Blog — imágenes para compartir (1200x630) e íconos de la app.

Genera en plantilla/img:
  compartir/<slug>.png   una tarjeta por nota (vista previa en X, WhatsApp, Instagram, Grok)
  compartir/nky-blog.png la tarjeta del blog
  icono-192.png, icono-512.png, apple-touch-icon.png
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import generar as g

FUENTES = g.BASE / "fuentes"
NEGRO, CREMA, ROJO, AZUL, AMARILLO = "#111111", "#F2EBDD", "#E63A1F", "#2747A8", "#F2B705"
SALIDA = g.PLANTILLA / "img"


def fuente(nombre, tam):
    return ImageFont.truetype(str(FUENTES / nombre), tam)


def envolver(draw, texto, f, ancho):
    lineas, actual = [], ""
    for palabra in texto.split():
        prueba = (actual + " " + palabra).strip()
        if draw.textlength(prueba, font=f) <= ancho:
            actual = prueba
        else:
            if actual:
                lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def forma(draw, tipo, color, caja):
    x0, y0, x1, y1 = caja
    if tipo == "circulo":
        draw.ellipse(caja, fill=color)
    elif tipo == "triangulo":
        draw.polygon([(x1, y0), (x1, y1), (x0, y0)], fill=color)
    else:
        draw.rectangle(caja, fill=color)


def tarjeta_nota(n):
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), CREMA)
    d = ImageDraw.Draw(im)
    forma(d, n["forma"], n["color"], (W - 330, -150, W + 150, 330))
    d.rectangle((0, 0, W - 1, H - 1), outline=NEGRO, width=8)

    x, ancho = 72, 760
    etiqueta = fuente("inter-tight-latin-800-normal.ttf", 24)
    rotulo = f'{n["seccion"].upper()}'
    tw = d.textlength(rotulo, font=etiqueta)
    d.rectangle((x, 70, x + tw + 24, 70 + 40), fill=NEGRO)
    d.text((x + 12, 76), rotulo, font=etiqueta, fill=CREMA)
    d.text((x + tw + 44, 76), n["fechaTexto"].upper(), font=etiqueta, fill=NEGRO)

    # Título: achicar hasta que entre en 4 líneas
    fb = fuente("newsreader-latin-400-italic.ttf", 32)
    lineas_b = envolver(d, n["bajada"], fb, ancho)
    if len(lineas_b) > 3:  # bajadas largas: hasta 3 líneas, con puntos suspensivos
        lineas_b = lineas_b[:3]
        lineas_b[-1] = lineas_b[-1].rstrip(" ,.;:") + "…"
    for tam in (78, 70, 62, 56, 50, 44):
        ft = fuente("inter-tight-latin-800-normal.ttf", tam)
        lineas = envolver(d, n["titulo"], ft, ancho)
        if 150 + len(lineas) * int(tam * 1.02) + 18 + len(lineas_b) * 42 <= 500:
            break
    y = 150
    for linea in lineas:
        d.text((x, y), linea, font=ft, fill=NEGRO)
        y += int(tam * 1.02)

    y += 18
    for linea in lineas_b:
        d.text((x, y), linea, font=fb, fill="#333333")
        y += 42

    fpie = fuente("inter-tight-latin-800-normal.ttf", 26)
    fpie2 = fuente("inter-tight-latin-700-normal.ttf", 24)
    d.rectangle((x, H - 92, x + 16, H - 76), fill=n["color"])
    d.text((x + 30, H - 100), n["firma"], font=fpie, fill=NEGRO)
    marca = "NKY Blog"
    d.text((W - 72 - d.textlength(marca, font=fpie), H - 100), marca, font=fpie, fill=NEGRO)
    d.text((W - 72 - d.textlength("nky-blog.netlify.app", font=fpie2), H - 66), "nky-blog.netlify.app", font=fpie2, fill="#555555")
    return im


def tarjeta_blog():
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), CREMA)
    d = ImageDraw.Draw(im)
    d.ellipse((W - 420, -180, W + 120, 360), fill=ROJO)
    d.rectangle((W - 170, H - 250, W, H), fill=AZUL)
    d.rectangle((0, 0, W - 1, H - 1), outline=NEGRO, width=8)
    f1 = fuente("inter-tight-latin-800-normal.ttf", 150)
    d.text((72, 60), "NKY", font=f1, fill=NEGRO)
    d.text((72, 205), "Blog", font=f1, fill=NEGRO)
    f2 = fuente("inter-tight-latin-800-normal.ttf", 54)
    d.text((76, 400), "Pensar el presente", font=f2, fill=NEGRO)
    f3 = fuente("newsreader-latin-400-italic.ttf", 34)
    d.text((76, 470), "Notas sobre la vida contemporánea.", font=f3, fill="#333333")
    f4 = fuente("inter-tight-latin-700-normal.ttf", 24)
    d.text((76, H - 70), "Fundación NKY · nky-blog.netlify.app", font=f4, fill="#555555")
    return im


def icono(tam):
    im = Image.new("RGB", (512, 512), CREMA)
    d = ImageDraw.Draw(im)
    d.ellipse((250, -110, 620, 260), fill=ROJO)
    d.rectangle((392, 352, 512, 512), fill=AZUL)
    f = fuente("inter-tight-latin-800-normal.ttf", 150)
    d.text((62, 170), "NKY", font=f, fill=NEGRO)
    return im.resize((tam, tam), Image.LANCZOS)


def main():
    (SALIDA / "compartir").mkdir(parents=True, exist_ok=True)
    notas = [g.leer_nota(p) for p in sorted(g.NOTAS.glob("*.md"))]
    for n in notas:
        tarjeta_nota(n).save(SALIDA / "compartir" / f'{n["slug"]}.png', optimize=True)
        print("✓ tarjeta", n["slug"])
    tarjeta_blog().save(SALIDA / "compartir" / "nky-blog.png", optimize=True)
    icono(192).save(SALIDA / "icono-192.png")
    icono(512).save(SALIDA / "icono-512.png")
    icono(180).save(SALIDA / "apple-touch-icon.png")
    print("✓ tarjeta del blog e íconos")


if __name__ == "__main__":
    main()
