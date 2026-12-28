# Tempest Corp

*Even the Impossible Blooms.* Founded by LeYounTempest.

Portafolio de Tempest Corp: sitio estático de una sola página (`index.html`), sin build ni dependencias.

© 2026 LeYounTempest. Todos los derechos reservados (ver [LICENSE](LICENSE)).

## Cómo agregar cosas

- **Imágenes de modelos:** copia un `<article class="mcard">` en la sección *Modelos 3D* de `index.html` y cambia imagen, nombre y rol.
- **Tempest Chronium:** el icono y el fondo del tema Aurelia están en `assets/tempest/`. Para poner una captura del navegador, guárdala ahí y cámbiala en la sección *Tempest Chronium*.
- **Nodo Cero:** las capturas están en `assets/nodo-cero/` (cada una en `.webp` y `.jpg`). Reemplaza el archivo con el mismo nombre para cambiarla.
- **Crystalbound:** las capturas están en `assets/crystalbound/`.
- **Lo nuevo:** cada proyecto tiene una lista `.nuevo`. Agrega un `<li>` arriba con `<time>` para la fecha o versión y borra el más viejo si pasa de cuatro.
- **Marca:** el logo y los iconos de Tempest Corp están en `assets/marca/`. La rosa va en el menú, la pestaña y el pie; el logo completo, en *Servicios*.
- **Kit del logo:** `marca/` guarda todas las versiones de Tempest Corp (color, una tinta, rosa, web y perfil) con su guía en `marca/LEEME.txt`. La página solo usa las copias de `assets/marca/`. Todos los derechos reservados (ver [LICENSE](LICENSE)).
- **Páginas web:** las capturas están en `assets/web/`. Para otro cliente (con su permiso), copia el bloque `.two` y la fila `.web-cel` de la sección *Páginas web*.
- **Música:** el botón de la sección *Música* lleva al video en YouTube. Para otra canción, copia el bloque `.cancion` y cambia título, texto y enlace.
- **Capturas de Alice o del juego:** guarda la imagen en `assets/` y cámbiala en la galería correspondiente.
- **Donadores de Ko-fi:** copia un `<li>` de la lista `.donors` con el nombre (con su permiso) y borra el `<li class="vacio">`.
- **Recortes de Aurelia:** `python3 herramientas/recortes.py` los regenera a partir de las hojas de `assets/`; `herramientas/promo.py` hace lo mismo con las imágenes de Monster Siege.
