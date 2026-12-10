# Scripts

| Archivo | Para qué sirve |
|---|---|
| `descargar_siniestros.py`, `descargar_osm.py` | Descargan los datos crudos de CONASET y OpenStreetMap a `datos/crudos/`. |
| `exportar_app.py` | Copia a `app/datos_app/` las tablas agregadas que lee la app (sin coordenadas por siniestro). |
| `generar_informe.ps1` (+ `informe_cuerpo.py`, `informe_ensamblar.ps1`) | Genera `informe/informe.docx` desde `informe/informe.md` con la plantilla UTA. Requiere Word. |
| `construir_presentacion.js` | Genera `presentacion/presentacion_extendida.pptx` (19 diapositivas, respaldo) con pptxgenjs. La presentación final de 7 diapositivas se entrega como archivo terminado. |
| `generadores/` | Scripts que construyen los notebooks 04, 05 y 06 (ver su README). |

## Regenerar la presentación

`construir_presentacion.js` necesita Node.js y el paquete `pptxgenjs`, que no está en este repositorio. Instálalo en cualquier carpeta y apunta `NODE_PATH` a su `node_modules`. Desde `proyecto/`:

```bash
npm install pptxgenjs --prefix ../herramientas_js
NODE_PATH=../herramientas_js/node_modules node scripts/construir_presentacion.js
```

En PowerShell: `$env:NODE_PATH = "..\herramientas_js\node_modules"; node scripts/construir_presentacion.js`.

- Las rutas se calculan desde la ubicación del script, así que funciona desde cualquier carpeta. Lee las figuras de `informe/figuras/` y las capturas de `presentacion/capturas_app/`, y escribe `presentacion/presentacion_extendida.pptx`. Con un argumento, escribe en esa ruta: `node scripts/construir_presentacion.js salida.pptx`. No sobrescribe `presentacion_final.pptx`, que es la versión de 7 diapositivas para 5 minutos.
- Las cifras del texto de las diapositivas están escritas en el script, tomadas de `informe/informe.md`. Si cambian las cifras del informe, actualízalas también ahí.
- Al final aplica el tema con `apply_theme.js` (de la skill `pptx`). Si ese archivo no está en la ruta por defecto, indica otra con la variable `APPLY_THEME_JS`; si no existe, la presentación se escribe igual, sin ese paso.
