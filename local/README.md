# Visor local de puntos exactos

**No desplegar. No publicar. No subir datos con coordenadas.**

Este visor muestra las ubicaciones exactas de siniestros individuales. Está
separado de la app pública a propósito: la app del repositorio publica
hexágonos de 250 m y oculta porcentajes de celdas con menos de 10 siniestros.
Este visor es solo para análisis local y privado.

## Datos

No incluye datos. Necesita una carpeta local con `base_integrada.csv`, por
ejemplo `datos/procesados/`. Esa carpeta está en `.gitignore` y no debe
versionarse.

Puedes indicar la ruta de dos maneras:

1. Con la variable de entorno `SINIESTROS_DATOS`:

   ```powershell
   $env:SINIESTROS_DATOS = "C:\ruta\a\datos\procesados"
   ```

2. Escribiéndola en la barra lateral del visor.

## Cómo ejecutar

Desde la raíz del repositorio:

```powershell
uv run --no-project --python 3.12 --with-requirements local/requirements.txt python -m streamlit run local/mapa_exacto.py --server.port 8502
```

Se abre en `http://localhost:8502`. La app pública, si está corriendo, sigue en
`http://localhost:8501`.

En Windows también puedes usar `local/ejecutar_mapa_local.bat` y, si quieres,
pasarle la carpeta de datos como primer argumento:

```bat
local\ejecutar_mapa_local.bat "C:\ruta\a\datos\procesados"
```

## Por qué no se publica

Un punto exacto, junto con fecha y hora, puede identificar a víctimas o
conductores, sobre todo en zonas rurales con pocos casos. El proyecto se
comprometió a no publicar siniestros individuales. Este visor existe para
revisión local; no debe integrarse en la app pública ni desplegarse en
Streamlit Community Cloud.

## Qué muestra

- Mapa de puntos exactos, coloreados por gravedad.
- Filtros por año, comuna, zona, tipo de siniestro y gravedad.
- Tabla local con fecha, hora, comuna, tipo, causa y coordenadas.
- Métricas de siniestros visibles, graves y porcentaje.

## Límites

- No corrige por tránsito ni población: no mide riesgo por habitante.
- Describe siniestros registrados, no causas.
- El mapa base necesita internet para cargar las teselas de CARTO/OpenStreetMap.
