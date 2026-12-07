# TRIZ — Matriz de Contradicciones y Catálogo 40×40

Aplicación web autocontenida e interactiva para consulta de la **Matriz de Contradicciones de Altshuller (39×39)**, los **40 principios inventivos**, **12 casos guiados** y el **catálogo 40×40 con 1,600 ejemplos** aplicados al diseño mecánico.

## Uso rápido

- **Modo local (sin servidor):** abre [`matriz-triz.html`](matriz-triz.html) directamente con doble clic en cualquier navegador moderno. Todos los datos están embebidos y funcionan sin conexión.
- **Modo web / servidor estático:** sirve la raíz del repositorio (por ejemplo con GitHub Pages o `python3 -m http.server`) y accede a `matriz-triz.html`.

## Funcionalidades principales

1. **Resolver contradicción:** selecciona el parámetro que **mejora**, el que **empeora** y opcionalmente un **dominio mecánico (`D01`–`D40`)** para ver tanto los principios de la matriz (`mejora-empeora`) como su materialización exacta `Pxx-Dxx` y los casos guiados asociados.
2. **Matriz 39×39:** tabla interactiva con orientación estándar de Altshuller (**Filas = Mejora**, **Columnas = Empeora**).
3. **40 Principios:** buscador sobre definiciones, sub-principios y los 1,600 registros del catálogo, con selector de dominio y desplegable de las 40 aplicaciones por principio.
4. **39 Parámetros:** referencia filtrable por parámetro, categoría y aplicación típica.
5. **Ejemplos de aplicación:**
   - **Casos guiados (12):** escenarios completos con trazabilidad `dominioN` y marca de principios complementarios, con enlace directo al resolvedor y al catálogo 40×40.
   - **Catálogo 40×40 (1,600):** explorador filtrable por principio, dominio y texto libre con paginación incremental.
6. **Datos JSON:** visor y descarga directa de los 5 bloques JSON embebidos.

## Estructura del repositorio

```text
TRIZ/
├── matriz-triz.html              # Aplicación web autocontenida (generada/sincronizada con build.py)
├── triz_1600_ejemplos.md         # Versión documental en Markdown del catálogo 40×40
├── data/                         # Fuentes de verdad canónicas en JSON
│   ├── triz_parametros.json      # 39 parámetros de ingeniería
│   ├── triz_principios.json      # 40 principios inventivos
│   ├── triz_matriz.json          # 1,246 celdas (clave "mejora-empeora")
│   ├── triz_ejemplos_casos.json  # 12 casos guiados (con dominioN y enMatriz)
│   └── triz_1600_ejemplos.json   # 1,600 ejemplos (40 principios × 40 dominios)
└── scripts/
    ├── build.py                  # Sincroniza data/*.json <-> bloques embebidos en matriz-triz.html
    └── validate_data.py          # Validación integral de esquemas, paridad JSON/MD/HTML y JS
```

## Flujo de mantenimiento

Edita siempre los archivos dentro de `data/` y ejecuta:

```bash
# Reinyectar data/*.json en matriz-triz.html
python3 scripts/build.py --build

# Verificar integridad completa (esquemas, matriz, 1,600 registros, MD, HTML y sintaxis JS)
python3 scripts/validate_data.py
```
