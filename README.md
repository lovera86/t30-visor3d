# Visor 3D · DJI Agras T50

Visor web 3D del dron agrícola **DJI Agras T50 de serie**, modelado en Blender a partir del manual de usuario v1.0 (p. 11 despiece, p. 39 cotas).

## Configuraciones (L × An × Al, mm)

| | Configuración | Medidas |
|---|---|---|
| A | Brazos y palas desplegados | 2800 × 3085 × 820 |
| B | Brazos desplegados, palas plegadas | 1590 × 1900 × 820 |
| C | Plegado de transporte | 1115 × 750 × 900 |

Batallas L1 1710 (delante), L2 1645 (detrás), L3 1425; diagonal 2201; hélices coaxiales de 54" (Ø1375).

## Uso

Girar con el ratón, desplazar con el botón derecho y hacer zoom con la rueda. En el panel: configuración A/B/C, vistas, cotas generales y de detalle, envolvente, medición entre puntos, corte por secciones y descarga en GLB, STL y PNG.

## Archivos

- `index.html`, `css/`, `js/`: visor (three.js en `vendor/three`, sin dependencias externas).
- `modelo/serie/`: GLB por configuración (metros, Y arriba) y `build_t50.py`, el script de Blender que los genera.
- `modelo/texturas/`: scripts e imágenes de las texturas.
- `docs/serie/`: renders de Blender.

## Publicar en GitHub Pages

Settings → Pages → Deploy from a branch → `main` / `(root)`.
