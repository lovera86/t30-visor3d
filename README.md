# Visor 3D · Hexacóptero agrícola base Agras T30 (custom)

Modelo 3D paramétrico y visor web para revisar el diseño, las cotas y las medidas del dron agrícola customizado, en sus tres configuraciones.

**Visor en línea:** `https://<usuario>.github.io/<repositorio>/` (cuando GitHub Pages esté activado, ver abajo)

![Vista isométrica, configuración A](docs/captura_A.png)

## Medidas del proyecto

| Config | Descripción | Largo × Ancho × Alto (mm) |
|---|---|---|
| A | Brazos y palas desplegados | 2.858 × 2.685 × 790 |
| B | Brazos desplegados, palas plegadas | 2.030 × 1.866 × 790 |
| C | Brazos plegados (transporte) | 1.170 × 670 × 857 |

El visor compara en vivo estas medidas con la envolvente real del modelo 3D (tolerancia ±5 mm). Referencia de serie: [ficha oficial DJI Agras T30](https://ag.dji.com/es/t30/specs).

## Qué se puede hacer en el visor

- Cambiar entre las configuraciones A, B y C (teclas `1` `2` `3`, o `#config=B` en la URL para compartir una configuración concreta).
- Ver las cotas generales (largo, ancho, alto) y las de detalle (fuselaje, tren, distancia libre al suelo, distancias entre ejes de rotores, Ø de hélice).
- Vistas isométrica, alzado, perfil, planta y trasera, en perspectiva u ortográfica.
- **Medir** entre dos puntos cualesquiera del modelo (tecla `M`), con ajuste a vértice y desglose ΔX ΔY ΔZ.
- **Inspeccionar** piezas: clic en una pieza para ver su nombre, descripción, tamaño y posición.
- **Sección**: cortar el modelo por un plano X, Y o Z.
- Lectura de coordenadas bajo el cursor, caja envolvente, barrido de hélices, fuselaje transparente y giro de hélices.
- Descargar el modelo de la configuración activa en GLB o STL y una captura PNG.

## Publicarlo en GitHub Pages

1. Sube el contenido de esta carpeta a la raíz de un repositorio (rama `main`).
2. En el repositorio: **Settings → Pages → Build and deployment → Source: Deploy from a branch**, rama `main`, carpeta `/ (root)`.
3. En uno o dos minutos el visor queda en `https://<usuario>.github.io/<repositorio>/`.

El visor no necesita compilar nada ni depende de CDNs: three.js va incluido en `vendor/`. GitHub también muestra los `.stl` de `modelo/` en su propio visor 3D al abrirlos en el repositorio.

## Verlo en local

Los módulos de JavaScript no funcionan abriendo `index.html` con doble clic. Arranca un servidor en esta carpeta:

```
python -m http.server 8000
```

y abre <http://localhost:8000>.

## Estructura

```
index.html            visor
css/visor.css         estilos
js/modelo.js          modelo paramétrico (todas las medidas y posiciones)
js/main.js            escena, cotas, medición, sección y exportación
modelo/               T30_custom_config_{A,B,C}.glb / .stl  (exportados del visor)
planos/               planos 2D Rev. A: PDF A3 (3 hojas) y DXF 1:1 por configuración
vendor/three/         three.js r187 (licencia MIT)
```

## Convenciones y supuestos

- Unidades: milímetros. Ejes de plano: X = largo (proa hacia +X), Y = ancho, Z = altura; origen en el centro del dron a nivel del suelo.
- GLB en metros con Y arriba (estándar glTF). STL en milímetros con Z arriba, listo para importar en FreeCAD.
- Hexacóptero con hélice Ø965 mm (38"). Rotores M1–M6 en (±946,5, ±504) y (0, ±860) mm, que cuadran la envolvente y la distancia máxima entre ejes de 2.145 mm de la ficha oficial. Son los mismos supuestos que los planos 2D.
- En la configuración A la envolvente de 2.858 × 2.685 la marca el disco barrido por las hélices; el STL y el GLB llevan las palas en posición fija, sin el disco.
- Fuselaje, depósito, tren de aterrizaje y brazos son geometría esquemática de diseño, pendiente de detallar.

Para cambiar el diseño, edita los parámetros de `js/modelo.js` (objeto `P`) y recarga: cotas, comprobación de medidas y exportaciones se recalculan solas.
