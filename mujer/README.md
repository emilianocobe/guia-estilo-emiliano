# Guía de estilo de Vicky (Majo Ciancaglini · septiembre 2026)

Versión para mujeres de la herramienta de Emiliano, armada desde el dossier
«Guía de estilo-Vicky Bermolen.pdf».

- `index.html` — la guía. Se genera con `py tools/construir-guia.py`
  (toma CSS, portón, menú e isologo de `../hombre/index.html` y el cuerpo de `src/cuerpo.html`).
- `assets/` — 127 imágenes extraídas del dossier.
- `data/paleta56.json` — los 56 tonos medidos sobre la grilla del dossier.
- `data/marcas.json` — tiendas de las 35 marcas recomendadas.
- `perfil/vicky.json` — perfil para el ciclo compartido del shop (`tools/ciclo/*.py --raiz mujer --perfil mujer/perfil/vicky.json`).
- `tools/construir-shop.py` — arma `shop.html` con el shop de Emiliano como molde y las prendas que deja el ciclo.

## Portón
Usa la misma clave que el dossier de Emiliano (se puede cambiar con la variable de entorno
`CLAVE_GUIA` al construir). Es una cortina, no una cerradura: el contenido viaja en la página.

## Publicación
Se publica junto con la de Emiliano: home en la raíz del sitio, esta guía en `/mujer/`.
