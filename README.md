# Límite norte de Chile en la provincia de Tacna (1884-1929)

Límite norte de Chile entre el Tratado de Ancón y el Tratado de Lima: el río Sama, sus interpretaciones chilena y peruana y el límite tras la entrega de Tarata.

Todo en WGS 84 (EPSG:4326), coordenadas en orden longitud, latitud. Cada entidad está en GeoJSON y en shapefile, sola y dentro de la colección de su categoría; `kml/` trae el KML completo, con sus carpetas y estilos.

![Mapa de comprobación](comprobaciones/mapa.png)

## Trazados (líneas reclamadas por cada parte)

Colección: `geojson/tacna_trazados.geojson` y `shp/tacna_trazados.*`.

| Archivo (`geojson/trazados/` y `shp/trazados/`) | Entidad | Grupo | Medida |
| --- | --- | --- | --- |
| `rio_sama` | Río Sama | Definido como límite en el tratado de Ancón. | 115 km |
| `interpretacion_del_peru_del_rio_sama_en_el_rio_ticalaco_montanas` | Interpretación del Perú del río Sama en el río Ticalaco + montañas | Interpretación del límite por parte de Perú del río Ticalaco como continuidad del Sama y límite internacional. Los indicios expresan de que fue el límite de facto de la zona. | 71 km |
| `interpretacion_de_chile_del_rio_sama_en_el_rio_yabroco_o_cano` | Interpretación de Chile del río Sama en el río Yabroco o Cano | Interpretación del límite por parte de Chile del río Yabroco o Cano como continuidad del Sama. | 46 km |

## Límites (laudo, revisiones y frontera acordada)

Colección: `geojson/tacna_limites.geojson` y `shp/tacna_limites.*`.

| Archivo (`geojson/limites/` y `shp/limites/`) | Entidad | Grupo | Medida |
| --- | --- | --- | --- |
| `limite_norte` | Límite norte | Límite norte de Chile en la provincia de Tacna (1884-1929).kml | 60 km |
| `limite_internacional_tras_la_entrega_de_tarata_1925_1929` | Límite internacional tras la entrega de Tarata (1925-1929) | En 1925 se entrega Tarata y esta parte pasa a ser el límite internacional en reemplazo del anterior. | 88 km |

Las medidas son geodésicas sobre el elipsoide WGS 84 y se calculan de las geometrías de este repositorio; miden estos contornos, no son cifras oficiales.

## Fuentes y método

- `kml/tacna.kml` es el KML original del autor, tal como lo trazó; no se ajustó al relieve ni a otra base cartográfica.
- GeoJSON y shapefile se exportan de ese KML sin modificar la geometría; los puntos (lugares, hitos) quedan solo en el KML.

Las geometrías son una reconstrucción cartográfica y no tienen valor oficial.

## Regenerar

`scripts/armar_repo_conflicto.py` lee el KML y escribe todo lo demás, comprobando que cada shapefile se lea de vuelta igual. Sus rutas apuntan a la carpeta de trabajo original.

## Licencia

Apache 2.0.
