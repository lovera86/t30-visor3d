# Visor 3D · Dron agrícola portatepes (base DJI Agras T50, custom)

Modelo 3D paramétrico y visor web del dron customizado a partir del Agras T50, con tres configuraciones, para revisar el diseño, las cotas y las medidas. En lugar de tren de aterrizaje lleva **soportes verticales para transportar tepes de sedum de 500 × 500 mm**.

**Visor en línea:** https://lovera86.github.io/t30-visor3d/ (cuando GitHub Pages esté activado, ver abajo)

![Vista isométrica, configuración A](docs/captura_A.png)

## Medidas del proyecto

| Config | Descripción | Largo × Ancho × Alto (mm) |
|---|---|---|
| A | Brazos y palas desplegados | 2.858 × 2.685 × 790 |
| B | Brazos desplegados, palas plegadas | 2.030 × 1.866 × 790 |
| C | Brazos plegados (transporte) | 1.170 × 670 × 857 |

El visor compara en vivo estas medidas con la envolvente real del modelo 3D, con una tolerancia de ±5 mm. Las tres cuadran con un margen de 2 mm o menos.

## Modelos del visor (Rev. C)

El visor tiene un selector de 4 modelos, cada uno con sus configuraciones A, B y C:

1. **T50 original (manual DJI)**: modelado en Blender a partir del manual de usuario v1.0 (p. 11 despiece, p. 39 cotas). Archivos en `modelo/serie/` (GLB en metros, Y arriba, y el script `build_t50.py`); renders en `docs/serie/`. Envolventes iguales a las oficiales: A 2800 × 3085 × 820, B 1590 × 1900 × 820, C 1115 × 750 × 900 mm.
2. **T50 con modificaciones**: el T50 de serie sin tren y con soportes portatepes verticales (tubo Ø30, patín 800, vía 600, dentro de la barriga 857 × 670), bandeja 530 × 530 y tepe 500 × 500 × 80. Holgura mínima 19 mm entre el tepe y las bombas. Archivos en `modelo/mod/` y renders en `docs/mod/`.
3. **T50 modificado con las medidas del proyecto** (2858 × 2685 × 790 / 2030 × 1866 × 790 / 1170 × 670 × 857): brazos más largos y hélices de Ø1000 (≈39"), depósito 30 mm más bajo y rótulas de plegado en L supuestas. Archivos en `modelo/mod39/`.
4. **T30 original (manual DJI v1.4)** y **T30 con portatepes**: hexacóptero con M1 delante y M4 detrás, diagonal 2145, hélices 38" (Ø965). Envolventes = ficha (DJI pone primero el ancho): A 2685 × 2858 × 790, B 1862 × 2035 × 790 (±5), C 1168 × 668 × 857. Portatepes: patín 680, vía 420, barriga 740 × 444, tepe 500 × 500 × 80. Archivos en `modelo/t30/` (script `build_t30.py`, ejecutable en Blender con `abrir_en_blender.py`) y renders en `docs/t30/`. Fuselaje, tren y plegado C estimados a partir de los dibujos del manual.
4. Pendiente.

Enlace directo a un modelo: `index.html#modelo=serie&config=A` (`serie`, `mod` o `mod39`).

## Customización: soportes portatepes (sustituyen al tren)

| Elemento | Valor | Condición |
|---|---|---|
| Barriga (base inferior) | 857 × 670 mm | base propuesta por el proyecto |
| Patín | 800 mm | menor que 857 ✓ |
| Vía (entre ejes de patines) | 600 mm (630 por fuera) | menor que 670 ✓ |
| Ángulo de las patas respecto a la barriga | 90° | patas verticales ✓ |
| Hueco libre entre patines | 570 mm | tepe de 500 + 35 mm por lado ✓ |
| Bandeja portatepes | 530 × 530 mm, con borde de 20 mm | sobre 2 travesaños |
| Altura de soporte (suelo → barriga) | 250 mm | |
| Holgura tepe → barriga | 120 mm | con un tepe de 80 mm de espesor |
| Distancia del disco de hélice a la barriga | 255 mm | los soportes quedan fuera del flujo de los rotores ✓ |

Todo el conjunto (patas, patines, bandeja y tepe) queda dentro de la proyección en planta de la barriga.

## Supuestos pendientes de confirmar

- **Hélice de 38" (Ø965), coaxial, 2 por brazo.** El T50 de serie lleva 54" (Ø1.375), pero con 54" no se pueden cumplir a la vez las envolventes A y B. Con la hélice de 38", la diagonal entre ejes es de 2.558 mm, frente a los 2.200 del T50 de serie.
- **Barriga de 857 mm de largo por 670 mm de ancho.**
- **Plegado de transporte con los brazos girados a vertical**, motores arriba (857 mm).
- **Tepe de 80 mm de espesor.**
- El aspecto (módulo frontal, radar, depósito, góndolas, motores, hélices con perfil y torsión, materiales) está inspirado en el T50, pero modelado a mano sin planos de DJI: las formas son aproximadas. Referencia de serie: [ficha oficial DJI Agras T50](https://ag.dji.com/t50/specs).

## Qué se puede hacer en el visor

- Cambiar entre las configuraciones A, B y C con las teclas `1` `2` `3`. También se puede abrir una concreta con `#config=B` en la URL.
- Ver las cotas generales y las de detalle: barriga, patín, vía, soporte a 90°, tepe, holgura, ejes de rotores, diagonal, separación hélice–barriga y Ø de la hélice.
- Cambiar de vista (isométrica, alzado, perfil, planta y trasera), en perspectiva u ortográfica.
- **Medir** entre dos puntos del modelo (tecla `M`), con ajuste a vértice y desglose ΔX ΔY ΔZ.
- **Inspeccionar** piezas: con un clic se ven su nombre, descripción, tamaño y posición.
- **Sección**: cortar el modelo por un plano X, Y o Z.
- Botón **Presentación**: vista limpia del dron, sin cotas ni rejilla.
- Mostrar u ocultar el tepe, el barrido de las hélices y la caja envolvente, poner el fuselaje transparente o hacer girar las hélices.
- Descargar el modelo de la configuración activa en GLB o STL, o una captura PNG.

## Publicarlo en GitHub Pages

En el repositorio, ve a **Settings → Pages → Build and deployment → Source: Deploy from a branch** y elige la rama `main` y la carpeta `/ (root)`. En uno o dos minutos el visor queda publicado en la dirección de arriba. No hay que compilar nada: three.js va incluido en `vendor/`. Además, los `.stl` de `modelo/` se pueden ver en 3D directamente en GitHub.

## Verlo en local

```
python -m http.server 8000
```

y abre <http://localhost:8000>. Si abres `index.html` con doble clic no funciona, porque usa módulos de JavaScript.

## Estructura

```
index.html            visor
css/visor.css         estilos
js/modelo.js          modelo paramétrico (objeto P: todas las medidas)
js/main.js            escena, cotas, medición, sección y exportación
modelo/               T50_custom_config_{A,B,C}.glb / .stl (exportados del visor)
vendor/three/         three.js r187 (licencia MIT)
```

Convenciones: milímetros; X = largo (proa +X), Y = ancho, Z = altura; origen en el centro a nivel del suelo. El GLB va en metros con Y arriba (glTF) y el STL en milímetros con Z arriba, listo para FreeCAD. El STL y el GLB no incluyen los discos de barrido, así que en la configuración A miden menos que la envolvente.

Para cambiar el diseño, edita `P` en `js/modelo.js` y recarga la página: cotas, comprobación y exportaciones se recalculan solas.
