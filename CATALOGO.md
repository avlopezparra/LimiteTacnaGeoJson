# Catálogo: qué usar según lo que se quiera mostrar

| Si quieres mostrar… | Usa |
| --- | --- |
| La línea que reclamaba cada país | `geojson/tacna_trazados.geojson`, o cada línea suelta en `geojson/trazados/` |
| La línea que fijó el laudo y sus revisiones | `geojson/tacna_limites.geojson` si existe; si no, el borde de las zonas del lado del laudo |
| Cuánto territorio reclamó cada parte y quedó para la otra | `geojson/tacna_zonas.geojson` (propiedad `km2`) |
| Todo junto en Google Earth, con carpetas y colores | `kml/tacna.kml` |
| Lo mismo en QGIS o ArcGIS | la carpeta `shp/`, con la misma organización que `geojson/` |

Propiedades: `nombre`, `grupo`, `descripcion` y `km` (líneas) o `km2` (áreas). En los shapefiles: `nombre`, `grupo` y `medida`.
