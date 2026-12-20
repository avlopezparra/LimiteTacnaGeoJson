# -*- coding: utf-8 -*-
"""Arma el repositorio de un conflicto limítrofe a partir de su KML final: una entidad por archivo en GeoJSON y shapefile,
colecciones por categoría, mapa de comprobación y README.
Uso: python armar_repo_conflicto.py laudo|puna   (requiere shapely, pyshp, pyproj y matplotlib)"""
import json, os, re, shutil, sys, unicodedata
import xml.etree.ElementTree as ET
import shapefile
from pyproj import Geod
from shapely.geometry import LineString, Polygon, mapping, shape
from shapely.ops import linemerge, unary_union
from shapely import make_valid

AQUI = os.path.dirname(os.path.abspath(__file__)); KML_USUARIO = r'D:\Mapas KML'
CASOS = {
    'laudo': dict(
        destino=r'D:\Claude\LimiteLaudoDe1902GeoJson', prefijo='laudo1902',
        kml=os.path.join(AQUI, 'laudo', 'Laudo 1902 - Commons + ajustes.kml'),
        fuente=os.path.join(KML_USUARIO, 'Laudo de 1902 entre Argentina y Chile.kml'),
        titulo='Laudo de 1902 entre Argentina y Chile',
        resumen='Líneas reclamadas por Chile (divisoria de aguas) y por Argentina (altas cumbres) en el litigio resuelto por el laudo '
                'arbitral británico de 1902, entre el lago Lácar y el seno Última Esperanza, y las áreas que cada parte reclamó y el laudo dio a la otra.'),
    'puna': dict(
        destino=r'D:\Claude\LimitePunaDeAtacamaGeoJson', prefijo='puna',
        kml=os.path.join(AQUI, 'puna', 'Puna de Atacama - Commons + ajustes.kml'),
        fuente=os.path.join(KML_USUARIO, 'Litigio de la Puna de Atacama entre Argentina y Chile.kml'),
        titulo='Litigio de la Puna de Atacama entre Argentina y Chile',
        resumen='Líneas reclamadas por Chile y por Argentina en la Puna de Atacama en 1898, la línea del laudo de 1899 con sus revisiones '
                'de 1902 y 1904, y las áreas que cada parte reclamó y quedaron para la otra.'),
}
def _caso(repo, prefijo, kml, titulo, resumen, limites):
    """Conflictos que salen directo del KML del autor, sin versión ajustada: `limites` es la expresión que distingue los límites acordados de las líneas reclamadas."""
    return dict(destino='D:\\Claude\\' + repo, prefijo=prefijo, kml=os.path.join(KML_USUARIO, kml), fuente=None, titulo=titulo, resumen=resumen, limites=limites)
CASOS.update(
    beagle=_caso('LimiteCanalBeagleGeoJson', 'beagle', 'Conflicto del Beagle entre Argentina y Chile.kml', 'Conflicto del Beagle entre Argentina y Chile',
        'Líneas reclamadas por Chile y por Argentina en el canal Beagle y el mar austral, el límite del laudo de 1977, el «martillo» del laudo y el límite del Tratado de Paz y Amistad de 1984.',
        r'Límite de 1977|Límite de 1984'),
    palena=_caso('LimiteAltoPalenaGeoJson', 'altopalena', 'Disputa limítrofe del río Encuentro-Alto Palena.kml', 'Disputa limítrofe del río Encuentro-Alto Palena',
        'Líneas reclamadas por Chile y por Argentina entre los hitos 16 y 17 y el límite fijado por el laudo de 1966.', r'Límite nuevo'),
    atacama=_caso('LimiteDesiertoDeAtacamaGeoJson', 'atacama', 'Disputa en el desierto de Atacama entre Bolivia y Chile (1818-1879).kml',
        'Disputa en el desierto de Atacama entre Bolivia y Chile (1818-1879)',
        'Límites reclamados por Bolivia y por Chile en el desierto de Atacama, los paralelos de los tratados de 1866 y 1874 y la zona de beneficios mutuos.', r'Paralelo 24'),
    tacna=_caso('LimiteTacnaGeoJson', 'tacna', 'Límite norte de Chile en la provincia de Tacna (1884-1929).kml', 'Límite norte de Chile en la provincia de Tacna (1884-1929)',
        'Límite norte de Chile entre el Tratado de Ancón y el Tratado de Lima: el río Sama, sus interpretaciones chilena y peruana y el límite tras la entrega de Tarata.',
        r'^Límite norte|^Límite internacional'),
    protocolo1893=_caso('LimiteProtocoloDe1893GeoJson', 'protocolo1893', 'Protocolo de 1893 de Argentina y Chile en Tierra del Fuego.kml',
        'Protocolo de 1893 de Argentina y Chile en Tierra del Fuego', 'Límite de 1881 en la isla Grande de Tierra del Fuego y su corrección por el protocolo de 1893.', r'Límite establecido'),
)
NS = {'k': 'http://www.opengis.net/kml/2.2'}; GEOD = Geod(ellps='WGS84')
WGS84 = 'GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID["WGS_1984",6378137.0,298.257223563]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]]'
TITULOS = {'trazados': 'Trazados (líneas reclamadas por cada parte)', 'limites': 'Límites (laudo, revisiones y frontera acordada)', 'zonas': 'Zonas (áreas entre las líneas)'}

def slug(t):
    s = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')[:70]
def coords(e): return [tuple(float(v) for v in c.split(',')[:2]) for c in e.text.split()]
def geometrias(pm):
    gs = [LineString(coords(c)) for c in pm.iterfind('.//k:LineString/k:coordinates', NS)]
    for p in pm.iterfind('.//k:Polygon', NS):
        ext = coords(p.find('k:outerBoundaryIs//k:coordinates', NS))
        gs.append(Polygon(ext, [coords(c) for c in p.iterfind('k:innerBoundaryIs//k:coordinates', NS)]))
    return gs
def km2(g): return abs(GEOD.geometry_area_perimeter(g)[0]) / 1e6
def km(g): return GEOD.geometry_length(g) / 1000

def lee(ruta, lim=None):
    """Entidades del KML, uniendo los placemarks que comparten carpeta y nombre; la carpeta de respaldo (calcado original) no entra."""
    grupos = {}
    raiz = ET.parse(ruta).getroot(); padre = {h: p for p in raiz.iter() for h in p}
    for pm in raiz.iter('{%s}Placemark' % NS['k']):
        nc = (padre[pm].findtext('k:name', '', NS) or '').strip(); gs = geometrias(pm)
        if nc.startswith('Calcado original') or not gs: continue   # los placemarks de solo puntos (lugares, hitos) quedan en el KML
        nombre = re.sub(r'\s*\([\d.]+ km²\)$', '', re.sub(r'\s+', ' ', pm.findtext('k:name', '', NS)).strip())
        desc = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', pm.findtext('k:description', '', NS) or '')).strip()
        e = grupos.setdefault((nc, nombre), dict(nombre=nombre, grupo=nc, descripcion=desc, partes=[]))
        e['partes'] += gs
    sal = []
    for e in grupos.values():
        pol = [p for p in e['partes'] if p.geom_type == 'Polygon']
        g = make_valid(unary_union([p.buffer(0) for p in pol])) if pol else (e['partes'][0] if len(e['partes']) == 1 else linemerge(unary_union(e['partes'])))
        assert not g.is_empty and g.is_valid and (not pol or len(pol) == len(e['partes'])), e['nombre']
        cat = 'zonas' if pol else ('limites' if e['grupo'].startswith('Laudos') or (lim and re.search(lim, e['nombre'])) else 'trazados')
        pr = dict(nombre=e['nombre'], grupo=e['grupo'])
        if e['descripcion']: pr['descripcion'] = e['descripcion']
        pr['km2' if pol else 'km'] = round(km2(g) if pol else km(g), 1)
        sal.append((cat, slug(e['nombre']), {'type': 'Feature', 'properties': pr, 'geometry': json.loads(json.dumps(mapping(g)))}))
    assert len({(c, s) for c, s, _ in sal}) == len(sal), 'dos entidades con el mismo nombre de archivo'
    return sal

def versiones(ents):
    """Chile y Argentina según cada posición: al país que reclama se le suma la zona que reclamó y no obtuvo, y se le resta al otro.
    Base: países del fork corregido de Natural Earth 1:10 M (límite vigente)."""
    B = json.load(open(os.path.join(AQUI, 'natural_earth_fix', 'out', 'chl_arg_10m_poligonos.geojson'), encoding='utf8'))['features']
    base = {f['properties']['SOVEREIGNT']: shape(f['geometry']).buffer(0) for f in B if f['properties']['SOVEREIGNT'] in ('Chile', 'Argentina', 'Southern Patagonian Ice Field')}
    tierra = unary_union(list(base.values())); total = sum(g.area for g in base.values())
    rot = {'Chile': 'Chile', 'Argentina': 'Argentina', 'Southern Patagonian Ice Field': 'Campo de Hielo Patagónico Sur (límite pendiente de demarcar)'}
    def feats(d): return [{'type': 'Feature', 'properties': {'nombre': rot[k], 'km2': round(km2(g), 1)}, 'geometry': json.loads(json.dumps(mapping(g)))} for k, g in d.items() if not g.is_empty]
    sal = [('limite_vigente', 'Límite vigente', feats(base))]
    for pais in ('Chile', 'Argentina'):
        z = [shape(f['geometry']) for k, _, f in ents if k == 'zonas' and f['properties']['nombre'].startswith('Área reclamada por ' + pais)]
        if not z: continue
        z = z[0].intersection(tierra); cerca = base[pais].intersection(z.buffer(0.1)); u = unary_union([z, cerca])
        # el borde de la zona del lado del laudo no calza al metro con la frontera de la base: las rendijas de hasta ~1 km entre ambos se cierran
        rend = u.buffer(0.01).buffer(-0.01).difference(u).intersection(tierra)
        gana = make_valid(unary_union([base[pais], z] + [q for q in getattr(rend, 'geoms', [rend]) if q.geom_type == 'Polygon' and q.distance(z) < 1e-6]))
        d = {k: (gana if k == pais else make_valid(g.difference(gana))) for k, g in base.items()}
        d = {k: unary_union([q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon']) for k, g in d.items()}
        assert abs(sum(g.area for g in d.values()) - total) < 1e-6 and d[pais].area > base[pais].area, pais   # se reparte la misma tierra, sin solapes ni huecos
        sal.append(('posicion_' + slug(pais), 'Posición de ' + pais, feats(d)))
    return sal

def escribe_shp(base, feats):
    with shapefile.Writer(base, encoding='utf-8') as w:
        w.field('nombre', 'C', 200); w.field('grupo', 'C', 200); w.field('medida', 'N', 12, 1)   # km² en las áreas, km en las líneas
        for f in feats:
            p = f['properties']; w.shape(f['geometry']); w.record(p['nombre'], p.get('grupo', ''), p.get('km2', p.get('km')))
    open(base + '.prj', 'w').write(WGS84); open(base + '.cpg', 'w').write('UTF-8')
    r = shapefile.Reader(base, encoding='utf-8'); assert len(r) == len(feats), base   # lo escrito se lee de vuelta completo
    for f, s in zip(feats, r.shapes()):
        a, b = shape(f['geometry']), shape(s.__geo_interface__); assert abs(a.area - b.area) < 1e-9 + 1e-9 * a.area and abs(a.length - b.length) < 1e-9 * a.length, f['properties']['nombre']

def mapa(ruta, ents, titulo):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    col = plt.get_cmap('tab10'); fig, ax = plt.subplots(figsize=(9, 13))
    for i, (cat, _, f) in enumerate(ents):
        g = shape(f['geometry']); c = col(i % 10)
        for q in getattr(g, 'geoms', [g]):
            if q.geom_type == 'Polygon': ax.fill(*q.exterior.xy, color=c, alpha=0.35, lw=0)
            else: ax.plot(*q.xy, color=c, lw=1.6 if cat == 'trazados' else 1.0, ls='-' if cat == 'trazados' else '--')
        ax.plot([], [], color=c, lw=6 if cat == 'zonas' else 2, alpha=0.5 if cat == 'zonas' else 1, label=f['properties']['nombre'][:60])
    import math; y0, y1 = ax.get_ylim(); ax.set_aspect(1 / math.cos(math.radians((y0 + y1) / 2)));ax.set_title(titulo); ax.legend(fontsize=7, loc='lower left', bbox_to_anchor=(1.02, 0)); ax.grid(alpha=0.3)
    fig.savefig(ruta, dpi=110, bbox_inches='tight'); plt.close(fig)

def catalogo(c):
    p = c['prefijo']
    return '\n'.join(['# Catálogo: qué usar según lo que se quiera mostrar', '', '| Si quieres mostrar… | Usa |', '| --- | --- |',
        '| La línea que reclamaba cada país | `geojson/%s_trazados.geojson`, o cada línea suelta en `geojson/trazados/` |' % p,
        '| La línea que fijó el laudo y sus revisiones | `geojson/%s_limites.geojson` si existe; si no, el borde de las zonas del lado del laudo |' % p,
        '| Cuánto territorio reclamó cada parte y quedó para la otra | `geojson/%s_zonas.geojson` (propiedad `km2`) |' % p,
        '| Un mapa de Chile y Argentina tal como los veía cada parte | `geojson/versiones/posicion_chile.geojson` y `posicion_argentina.geojson` |',
        '| El mapa con el límite de hoy | `geojson/versiones/limite_vigente.geojson` |',
        '| Todo junto en Google Earth, con carpetas y colores | `kml/%s.kml` |' % p,
        '| Lo mismo en QGIS o ArcGIS | la carpeta `shp/`, con la misma organización que `geojson/` |',
        '| El trazado original antes de ajustarlo al relieve | `fuentes/` y la carpeta de respaldo dentro del KML |', '',
        'Propiedades: `nombre`, `grupo`, `descripcion` y `km` (líneas) o `km2` (áreas). En los shapefiles: `nombre`, `grupo` y `medida`.', ''])

def readme(c, ents, vers):
    L = ['# ' + c['titulo'], '', c['resumen'], '', 'Todo en WGS 84 (EPSG:4326), coordenadas en orden longitud, latitud. Cada entidad está en GeoJSON y en shapefile, '
         'sola y dentro de la colección de su categoría; `kml/` trae el KML completo, con sus carpetas y estilos.', '', '![Mapa de comprobación](comprobaciones/mapa.png)', '']
    for cat in ('trazados', 'limites', 'zonas'):
        fs = [(s, f) for k, s, f in ents if k == cat]
        if not fs: continue
        L += ['## ' + TITULOS[cat], '', 'Colección: `geojson/%s_%s.geojson` y `shp/%s_%s.*`.' % (c['prefijo'], cat, c['prefijo'], cat), '',
              '| Archivo (`geojson/%s/` y `shp/%s/`) | Entidad | Grupo | Medida |' % (cat, cat), '| --- | --- | --- | --- |']
        for s, f in fs:
            p = f['properties']; m = ('%s km²' % format(round(p['km2']), ',d').replace(',', '.')) if 'km2' in p else ('%s km' % format(round(p['km']), ',d').replace(',', '.'))
            L.append('| `%s` | %s | %s | %s |' % (s, p['nombre'], p.get('descripcion') or p['grupo'], m))
        L.append('')
    L += ['## Versiones (países según cada posición)', '', 'En `geojson/versiones/` y `shp/versiones/`: Chile y Argentina completos tal como quedarían con cada línea. '
          'La base es el límite vigente de Natural Earth 1:10.000.000 corregido; a quien reclama se le suma la zona que reclamó y no obtuvo, y se le resta al otro.', '',
          '| Archivo | Versión | Chile | Argentina |', '| --- | --- | --- | --- |']
    for s, n, fs in vers:
        a = {f['properties']['nombre']: format(round(f['properties']['km2']), ',d').replace(',', '.') + ' km²' for f in fs}
        L.append('| `%s` | %s | %s | %s |' % (s, n, a['Chile'], a['Argentina']))
    L += ['', 'Las superficies de país incluyen todo su territorio continental e insular de la base, sin la Antártica. Ver también [CATALOGO.md](CATALOGO.md).', '']
    L += ['Las medidas son geodésicas sobre el elipsoide WGS 84 y se calculan de las geometrías de este repositorio; miden estos contornos, no son cifras oficiales. '
          'Los nombres dentro del KML llevan km² calculados antes con otro método y difieren en menos de 1 %.', '',
          '## Fuentes y método', '',
          '- `fuentes/` trae el KML original del autor con los trazados de partida.',
          '- `kml/%s.kml` es la versión trabajada: calcado de la cartografía del caso publicada en Wikimedia Commons, con las líneas ajustadas al relieve '
          '(divisoria de aguas para la posición chilena, altas cumbres para la argentina). Su carpeta «Calcado original del mapa Commons (respaldo)» conserva el calcado sin ajustar y no se exporta a GeoJSON ni a shapefile.' % c['prefijo'],
          '- Las áreas son el espacio entre la línea reclamada por cada parte y la línea del laudo.', '',
          'Las geometrías son una reconstrucción cartográfica y no tienen valor oficial.', '',
          '## Regenerar', '', '`scripts/armar_repo_conflicto.py` lee el KML y escribe todo lo demás, comprobando que cada shapefile se lea de vuelta igual. '
          'Sus rutas apuntan a la carpeta de trabajo original.', '', '## Licencia', '', 'Apache 2.0.', '']
    if not vers:
        i = L.index('## Versiones (países según cada posición)'); del L[i:next(n for n, x in enumerate(L) if x.startswith('Las medidas'))]
    if not c.get('fuente'):
        i, j = L.index('## Fuentes y método'), L.index('## Regenerar'); k = next(n for n, x in enumerate(L) if x.startswith('Las medidas'))
        L[i + 2:j] = ['- `kml/%s.kml` es el KML original del autor, tal como lo trazó; no se ajustó al relieve ni a otra base cartográfica.' % c['prefijo'],
                      '- GeoJSON y shapefile se exportan de ese KML sin modificar la geometría; los puntos (lugares, hitos) quedan solo en el KML.', '',
                      'Las geometrías son una reconstrucción cartográfica y no tienen valor oficial.', '']
        L[k] = L[k].split(' Los nombres dentro del KML')[0]
    return '\n'.join(L)

if __name__ == '__main__':
    c = CASOS[sys.argv[1]]; D = c['destino']; ents = lee(c['kml'], c.get('limites'))
    for d in ('geojson', 'shp', 'kml', 'fuentes', 'comprobaciones', 'scripts'):   # solo se rehacen las carpetas generadas; .git y LICENSE quedan
        shutil.rmtree(os.path.join(D, d), ignore_errors=True); os.makedirs(os.path.join(D, d))
    for cat in sorted({k for k, _, _ in ents}):
        fs = [f for k, _, f in ents if k == cat]
        for d in ('geojson', 'shp'): os.makedirs(os.path.join(D, d, cat))
        json.dump({'type': 'FeatureCollection', 'features': fs}, open(os.path.join(D, 'geojson', '%s_%s.geojson' % (c['prefijo'], cat)), 'w', encoding='utf8'), ensure_ascii=False)
        escribe_shp(os.path.join(D, 'shp', '%s_%s' % (c['prefijo'], cat)), fs)
        for k, s, f in ents:
            if k == cat:
                json.dump({'type': 'FeatureCollection', 'features': [f]}, open(os.path.join(D, 'geojson', cat, s + '.geojson'), 'w', encoding='utf8'), ensure_ascii=False)
                escribe_shp(os.path.join(D, 'shp', cat, s), [f])
    shutil.copyfile(c['kml'], os.path.join(D, 'kml', c['prefijo'] + '.kml'))
    if c.get('fuente'): shutil.copyfile(c['fuente'], os.path.join(D, 'fuentes', os.path.basename(c['fuente'])))
    shutil.copyfile(os.path.abspath(__file__), os.path.join(D, 'scripts', 'armar_repo_conflicto.py'))
    json.dump([dict(f['properties'], categoria=k, archivo=s) for k, s, f in ents], open(os.path.join(D, 'comprobaciones', 'resumen.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    mapa(os.path.join(D, 'comprobaciones', 'mapa.png'), ents, c['titulo'])
    vers = versiones(ents) if any(f['properties']['nombre'].startswith('Área reclamada por') for _, _, f in ents) else []   # sin zonas de reclamo no hay países que rearmar
    for d in ('geojson', 'shp'): os.makedirs(os.path.join(D, d, 'versiones'))
    for s, n, fs in vers:
        json.dump({'type': 'FeatureCollection', 'features': fs}, open(os.path.join(D, 'geojson', 'versiones', s + '.geojson'), 'w', encoding='utf8'), ensure_ascii=False)
        escribe_shp(os.path.join(D, 'shp', 'versiones', s), fs)
        print('versión   %-20s %s' % (s, {f['properties']['nombre'][:9]: f['properties']['km2'] for f in fs}))
    open(os.path.join(D, 'README.md'), 'w', encoding='utf8').write(readme(c, ents, vers))
    open(os.path.join(D, 'CATALOGO.md'), 'w', encoding='utf8').write('\n'.join(
        x for x in catalogo(c).split('\n') if (vers or ('versiones/' not in x)) and (c.get('fuente') or 'fuentes/' not in x)))
    for k, s, f in ents: print('%-9s %-62s %s' % (k, s, {x: v for x, v in f['properties'].items() if x in ('km', 'km2')}))
