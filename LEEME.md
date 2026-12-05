# NKY Blog — proyecto

Este proyecto genera el sitio completo de **nky-blog.netlify.app** a partir de las notas.

## Carpetas

- `notas/` — una nota por archivo `.md`. **Es lo único que hace falta tocar para publicar.**
- `plantilla/` — diseño (`estilos.css`), comportamiento (`app.js`) e imágenes (`img/`, con `portada.jpg`).
- `fuentes/` — tipografías para las imágenes de compartir.
- `generar.py` — arma el sitio en `sitio/`.
- `imagenes.py` — arma las tarjetas para compartir y los íconos.
- `sitio/` — el resultado: la carpeta que se sube a Netlify.

## Cómo es una nota

```
---
titulo: La revolución como cena
slug: la-revolucion-como-cena
seccion: Ensayo
fecha: 2026-11-20
firma: Mario Guzmán
bajada: Bitcoin nació para desafiar al poder. Terminó cotizando en su casino.
forma: circulo
orden: 1
---

Primer párrafo.

Segundo párrafo.

## 1. UN SUBTÍTULO NUMERADO

> “Una cita” — Autor
```

- `slug`: la dirección de la nota (`/articulos/<slug>/`). Sin tildes ni espacios. No cambiarlo después de publicar, o el link compartido deja de funcionar.
- `forma`: `circulo` (rojo), `cuadrado` (azul) o `triangulo` (amarillo).
- `firma`: `Mario Guzmán` o `Eri Tulpak`.
- `orden`: desempata notas del mismo día (1 va primero).
- `borrador: si` deja la nota fuera del sitio.

## Publicar

1. `python3 imagenes.py` y `python3 generar.py`.
2. En Netlify: proyecto **nky-blog** → pestaña **Deploys** → arrastrar la carpeta `sitio` a la zona de «Drag and drop».
   No usar app.netlify.com/drop: eso crea un sitio nuevo con otro link.

O pedírselo a Claude: «publicá esta nota en el NKY Blog», con este proyecto a mano.

## Publicación automática (GitHub + Netlify)

El proyecto vive en GitHub (marioguzman-creativeclub/nky-blog) y Netlify publica la carpeta `sitio` en cada cambio de la rama `main`. Para publicar: generar el sitio y subir el cambio a GitHub. `netlify.toml` le dice a Netlify qué carpeta publicar.
