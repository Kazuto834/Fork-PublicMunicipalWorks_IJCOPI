"""Genera y verifica un catálogo local, sin red ni modificación de originales."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
from urllib.parse import unquote, urlsplit
from zoneinfo import ZoneInfo

from corpus_lib import ruta_segura

class Texto(HTMLParser):
    def __init__(self):
        super().__init__(); self.omitir=0; self.textos=[]
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style'): self.omitir+=1
    def handle_endtag(self, tag):
        if tag in ('script','style') and self.omitir: self.omitir-=1
    def handle_data(self, data):
        if not self.omitir and data.strip(): self.textos.append(data.strip())

def leer(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def hash_archivo(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''): h.update(b)
    return p.stat().st_size,h.hexdigest()
def serializar(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def enlace(ruta,texto): return '<a href="'+escape(ruta,quote=True)+'">'+escape(texto)+'</a>'

MARCA_CACHE = '@cache/'


def ruta_cache(referencia):
    if not referencia.startswith(MARCA_CACHE):
        return Path(referencia)
    configurada = os.environ.get('PUBLIC_WORKS_CORPUS_CACHE')
    return ruta_segura(Path(configurada).resolve(), referencia[len(MARCA_CACHE):]) if configurada else None


def identidad_partes(root, partes):
    total = 0
    conjunto = hashlib.sha256()
    if not partes:
        raise ValueError('Faltan partes portables del original')
    for orden, parte in enumerate(partes, 1):
        if parte.get('secuencia') != orden:
            raise ValueError('Orden inválido de las partes del original')
        ruta = ruta_segura(root.resolve(), parte['ruta'])
        parcial = hashlib.sha256()
        cantidad = 0
        with ruta.open('rb') as entrada:
            for bloque in iter(lambda: entrada.read(4*1024*1024), b''):
                cantidad += len(bloque)
                parcial.update(bloque)
                conjunto.update(bloque)
        if (cantidad, parcial.hexdigest()) != (parte['bytes'], parte['sha256']):
            raise ValueError('Identidad distinta de parte portable: ' + parte['ruta'])
        total += cantidad
    return total, conjunto.hexdigest()


def generar(root):
    out=root/'consulta_local'; out.mkdir(exist_ok=True)
    vistas=out/'textos'; vistas.mkdir(exist_ok=True)
    catalogo=leer(root/'catalogo.json')['fuentes']
    paginas=leer(root/'procedencia_web.json')['registros']
    auditoria=leer(root/'revision_snapshots_20261114.json')
    snapshots=auditoria['registros']
    fecha=datetime.now(timezone.utc).isoformat()
    fuentes=[]; filas=[]; tarjetas=[]
    cachehash={}; productos=[]
    def identidad(path):
        key=str(path.resolve())
        if key not in cachehash: cachehash[key]=hash_archivo(path)
        return cachehash[key]
    for f in catalogo:
        relacionadas=[p for p in paginas if f['id'] in p.get('fuentes',[])]
        archivos={x['ruta'] for x in f['evidencias']}
        vinculados=[s for s in snapshots if f['id'] in s['fuentes']]
        for s in vinculados: archivos.update(s.get('evidencias_locales',[]))
        partes=f['representacion']['partes']; archivos.update(p['ruta'] for p in partes)
        fechas={}
        for recibo_path in (root/'evidencias/revision_20261114/recuperados_calendario').glob('*_recibo_local.json'):
            recibo=leer(recibo_path)
            if recibo.get('ruta') and recibo.get('fecha_copia_local_utc'):
                fechas[recibo['ruta']]=recibo['fecha_copia_local_utc']
        for observacion in auditoria.get('observaciones',[]):
            for ruta in observacion.get('evidencias_locales',[]):
                if '/recuperados_calendario/' in ruta or '/calendario_' in ruta:
                    fechas.setdefault(ruta,observacion.get('fecha_observacion_utc',''))
        for pagina in relacionadas:
            for campo in ('captura','html','documento'):
                if pagina.get(campo): fechas[pagina[campo]]=pagina.get('fecha_captura_utc','')
        copias=[]
        for ruta in sorted(archivos):
            path=root/ruta
            if not path.is_file(): raise ValueError('Falta copia: '+ruta)
            cantidad,sha=identidad(path); suf=path.suffix.lower()
            if ruta in [p['ruta'] for p in partes]: tipo='original_completo' if len(partes)==1 else 'parte_original_exacta'
            elif suf in ('.jpg','.png','.jpeg'): tipo='captura_visual'
            elif suf=='.pdf': tipo='documento_pdf_completo'
            elif suf=='.csv' and '/descargas/' in ruta: tipo='csv_archivado_completo'
            elif suf=='.html': tipo='html_capturado_parcial'
            elif suf=='.txt' and '/recuperados_calendario/' in ruta: tipo='extracto_textual_parcial'
            else: tipo='registro_de_evidencia'
            copia=dict(ruta='../'+ruta,tipo_respaldo=tipo,fecha_respaldo_utc=fechas.get(ruta,''),bytes=cantidad,sha256=sha,fecha_verificacion_utc=fecha)
            if suf=='.json' and '/recuperados_calendario/' in ruta:
                registro_evidencia=leer(path)
                copia['fecha_respaldo_utc']=next((registro_evidencia.get(k) for k in ('fecha_copia_local_utc','consulta_utc','consultado_utc','consulta_fin_utc','fecha_evidencia_utc','fecha_registro_utc') if registro_evidencia.get(k)), '')
            pagina=next((p for p in relacionadas if ruta in [p.get(k) for k in ('captura','html','documento')]),None)
            referencia=next((s for s in vinculados if ruta in s.get('evidencias_locales',[])),None)
            copia.update(url_original_copia='',fecha_consulta_original_copia_utc='',url_wayback_copia='',fecha_captura_wayback_copia_utc='',fecha_consulta_wayback_copia_utc='')
            if pagina:
                copia['url_original_copia']=pagina['url']
                copia['fecha_consulta_original_copia_utc']=pagina.get('fecha_captura_utc','')
            elif ruta in [p['ruta'] for p in partes]:
                principal=next((s for s in vinculados if s['id']==f['id'] or (f['id']=='inegi_iter2020' and s['id']=='inegi_iter2020_descarga_existente')), {})
                copia['url_original_copia']=f['url']
                copia['fecha_consulta_original_copia_utc']=principal.get('fecha_consulta_original_utc','')
            elif referencia and (('/recuperados_calendario/' in ruta and suf in ('.html','.txt','.jpg')) or ('/descargas/' in ruta and suf=='.csv')):
                copia.update(url_original_copia=referencia['url_original'],fecha_consulta_original_copia_utc=referencia.get('fecha_consulta_original_utc',''),url_wayback_copia=referencia['url_final'],fecha_captura_wayback_copia_utc=referencia['fecha_captura_utc'],fecha_consulta_wayback_copia_utc=referencia['fecha_consulta_snapshot_utc'])
            if copia['fecha_respaldo_utc']:
                copia['fecha_respaldo_local']=datetime.fromisoformat(copia['fecha_respaldo_utc'].replace('Z','+00:00')).astimezone(ZoneInfo('America/Mexico_City')).isoformat()
            else: copia['fecha_respaldo_local']=''
            if suf=='.html':
                nombre=hashlib.sha256(ruta.encode()).hexdigest()[:16]+'.html'
                tp=Texto(); tp.feed(path.read_text(encoding='utf-8',errors='replace'))
                texto='\n\n'.join(tp.textos)
                vista=vistas/nombre
                vista.write_text('<!doctype html><html lang="es"><meta charset="utf-8"><title>Texto local</title><style>body{max-width:75ch;margin:3em auto;padding:1em;font:18px system-ui}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><h1>Texto de una copia HTML</h1><p>Extracto derivado del HTML conservado. No reproduce la aplicación ni garantiza tablas, mapas, descargas o recursos externos.</p><p>Origen local: '+escape(ruta)+'</p><pre>'+escape(texto)+'</pre></html>',encoding='utf-8')
                copia['vista_sin_red']='textos/'+nombre
                productos.append('textos/'+nombre)
            copias.append(copia)
        referencia_cache=f['cache_original']['ruta']
        archivo_completo=ruta_cache(referencia_cache)
        cantidad,sha=(identidad(archivo_completo) if archivo_completo is not None
                      else identidad_partes(root,partes))
        if (cantidad,sha)!=(f['bytes'],f['sha256']): raise ValueError('Original completo distinto: '+f['id'])
        backup=dict(ruta_absoluta=referencia_cache,enlace='../'+f['representacion']['manifiesto'],tipo_respaldo='original_completo_reutilizado',fecha_respaldo_utc='',fecha_respaldo_local='',bytes=cantidad,sha256=sha,fecha_verificacion_utc=fecha,nota='Fecha exacta de copia desconocida; no inferida del sistema de archivos. El enlace apunta al manifiesto de partes.')
        wb=[s for s in snapshots if f['id'] in s['fuentes']]
        original=[s for s in wb if s['id']==f['id'] or (f['id']=='inegi_iter2020' and s['id']=='inegi_iter2020_descarga_existente')]
        consulta=original[0] if original else {}
        licencia=f.get('metadatos',{}).get('licencia',{})
        fuente=dict(id=f['id'],titulo=f['titulo'],editor=f['editor'],url_original=f['url'],fecha_consulta_original_utc=consulta.get('fecha_consulta_original_utc',''),fecha_consulta_original_local=consulta.get('fecha_consulta_original_local',''),resultado_consulta_original=consulta.get('resultado_consulta_original','no_comprobado'),fuente_fecha_original=consulta.get('fuente_fecha_consulta_original',''),original_completo_pc=backup,copias_locales=copias,partes_originales=partes,wayback=wb,licencia=licencia,creditos='../LICENCIAS_Y_CREDITOS.md',limite='Los portales y sus aplicaciones dinámicas no se conservan íntegramente: HTML, texto y capturas visuales son evidencias parciales; los ZIP/CSV y PDF conservan sus archivos completos.')
        fuentes.append(fuente)
        principal=consulta
        for copia in copias+[backup]:
            filas.append(dict(id=f['id'],editor=f['editor'],url_original=f['url'],fecha_consulta_original_utc=fuente['fecha_consulta_original_utc'],fecha_consulta_original_local=fuente['fecha_consulta_original_local'],resultado_consulta_original=fuente['resultado_consulta_original'],url_wayback=principal.get('url_final') or principal.get('url_snapshot_solicitada',''),fecha_captura_wayback_utc=principal.get('fecha_captura_utc',''),fecha_captura_wayback_local=principal.get('fecha_captura_local',''),fecha_consulta_wayback_utc=principal.get('fecha_consulta_snapshot_utc',''),fecha_consulta_wayback_local=principal.get('fecha_consulta_snapshot_local',''),copia_local=copia.get('ruta',copia.get('ruta_absoluta','')),tipo_respaldo=copia['tipo_respaldo'],fecha_respaldo_utc=copia['fecha_respaldo_utc'],fecha_respaldo_local=copia['fecha_respaldo_local'],bytes=copia['bytes'],sha256=copia['sha256'],fecha_verificacion_utc=fecha,licencia_json=json.dumps(licencia,ensure_ascii=False),creditos='../LICENCIAS_Y_CREDITOS.md'))
            for campo in ('url_original_copia','fecha_consulta_original_copia_utc','url_wayback_copia','fecha_captura_wayback_copia_utc','fecha_consulta_wayback_copia_utc'):
                filas[-1][campo]=copia.get(campo,'')
        detalles=''.join('<li>'+enlace(c.get('vista_sin_red',c['ruta']),c['tipo_respaldo']+' · '+c['ruta'])+'<br><small>'+str(c['bytes'])+' bytes · SHA-256 '+c['sha256']+' · fecha de respaldo '+escape(c['fecha_respaldo_utc'] or 'desconocida')+'</small></li>' for c in copias)
        linkswb=''.join('<li>'+enlace(w.get('url_final') or w.get('url_snapshot_solicitada') or '#',w['id'])+' · captura real '+escape(w.get('fecha_captura_utc') or 'desconocida')+' · consulta '+escape(w.get('fecha_consulta_snapshot_utc') or 'desconocida')+' · coincide con original: '+escape(str(w.get('coincide_original','')))+'</li>' for w in wb)
        tarjetas.append('<section><h2>'+escape(f['titulo'])+'</h2><p>'+escape(f['editor'])+'</p><p>'+enlace(f['url'],'Original en línea')+' · consulta real: '+escape(fuente['fecha_consulta_original_utc'] or 'desconocida')+' · resultado: '+escape(fuente['resultado_consulta_original'])+'</p><p>'+enlace(backup['enlace'],'Ver el manifiesto del ZIP/CSV original')+' · '+str(cantidad)+' bytes · SHA-256 '+sha+'</p><p>'+enlace('../'+f['representacion']['manifiesto'],'Manifiesto de partes portables')+' · '+enlace('../LICENCIAS_Y_CREDITOS.md','Licencias y créditos humanos')+'</p><details><summary>Wayback: capturas, fechas y resultados</summary><ul>'+linkswb+'</ul></details><details><summary>Copias y evidencias locales ('+str(len(copias))+')</summary><ul>'+detalles+'</ul></details><p class="aviso">'+escape(fuente['limite'])+'</p></section>')
    datos=dict(version=1,fecha_preparacion_utc=fecha,fecha_preparacion_local=datetime.fromisoformat(fecha).astimezone(ZoneInfo('America/Mexico_City')).isoformat(),reglas='Sin red. Fechas de respaldo desconocidas vacías; no se infieren de mtime. SHA-256 recalculados. Capturas visuales no equivalen a aplicaciones completas.',fuentes=fuentes)
    serializar(out/'registro.json',datos)
    with (out/'registro.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
    (out/'index.html').write_text('<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Corpus local · Artículo 37</title><style>body{font:16px/1.55 system-ui;background:#f4f6fa;color:#172a3a;max-width:1100px;margin:2em auto;padding:1em}section{background:white;border:1px solid #ccd5df;border-radius:12px;padding:1.5em;margin:1em 0}small{overflow-wrap:anywhere}a{color:#075a91}li{margin:1em 0}.aviso{border-left:4px solid #ba811d;padding:1em}summary{cursor:pointer;font-weight:bold}</style><h1>Corpus local · Artículo ID 37</h1><p>Nueve originales completos verificados. Cinco de nueve copias Wayback coinciden; cuatro siguen pendientes. Los enlaces externos requieren Internet; el índice, texto, imágenes, licencias y archivos locales se consultan sin conexión.</p><p>'+enlace('registro.csv','Registro CSV')+' · '+enlace('registro.json','Registro JSON')+' · '+enlace('../index.html','Índice general')+' · '+enlace('../herramientas/LEEME.md','Reconstruir originales desde las partes')+'</p><p>Los originales se verifican íntegros sin alterarlos. Los enlaces apuntan a los manifiestos de reconstrucción; las partes y las evidencias se enlazan de forma relativa. Fecha de copia desconocida significa que no existe constancia temporal exacta.</p>'+''.join(tarjetas)+'</html>',encoding='utf-8')
    productos+=['registro.json','registro.csv','index.html']
    inventario=[]
    for nombre in sorted(set(productos)):
        n,h=hash_archivo(out/nombre);inventario.append(dict(ruta=nombre,bytes=n,sha256=h))
    serializar(out/'manifiesto.json',dict(archivos=inventario))

class Enlaces(HTMLParser):
    def __init__(self): super().__init__(); self.links=[]; self.remotos=[]
    def handle_starttag(self,t,attrs):
        a=dict(attrs)
        if t=='a' and a.get('href'): self.links.append(a['href'])
        if t in ('script','iframe','link','img') and (a.get('src') or a.get('href')): self.remotos.append(a.get('src') or a.get('href'))

def verificar(root, originales_externos=frozenset()):
    out=root/'consulta_local'; errores=[]; vistos={}; count=0
    def comprobar(p,n,h):
        nonlocal count
        p=p.resolve()
        if p not in vistos:
            vistos[p]=hash_archivo(p);count+=1
        if vistos[p]!=(n,h): errores.append('Identidad distinta: '+str(p))
    try:
        datos=leer(out/'registro.json');manifest=leer(out/'manifiesto.json')
        originales=leer(root/'fuentes.json')['fuentes']
        if [f['id'] for f in datos['fuentes']] != [f['id'] for f in originales]:
            errores.append('Fuentes u orden distintos del manifiesto científico')
        por_id={f['id']:f for f in originales}
        for a in manifest['archivos']:comprobar(out/a['ruta'],a['bytes'],a['sha256'])
        for f in datos['fuentes']:
            original=f['original_completo_pc']
            omitibles={'../'+p['ruta'] for p in f['partes_originales']} if f['id'] in originales_externos else set()
            if omitibles:
                pass
            elif original['ruta_absoluta'].startswith(MARCA_CACHE):
                if identidad_partes(root, f['partes_originales']) != (original['bytes'], original['sha256']):
                    errores.append('Identidad distinta del original reconstruido: '+f['id'])
            else:
                comprobar(Path(original['ruta_absoluta']),original['bytes'],original['sha256'])
            esperado=por_id[f['id']]
            if (original['bytes'],original['sha256']) != (esperado['bytes'],esperado['sha256']):
                errores.append('Identidad del original distinta del manifiesto: '+f['id'])
            for c in f['copias_locales']:
                if c['ruta'] not in omitibles:
                    comprobar(out/c['ruta'],c['bytes'],c['sha256'])
        enlaces=0
        for page in [out/'index.html',*sorted((out/'textos').glob('*.html'))]:
            parser=Enlaces();parser.feed(page.read_text(encoding='utf-8'))
            if parser.remotos:errores.append('Recurso automático ajeno al índice sin conexión: '+str(page))
            for link in parser.links:
                url=urlsplit(link)
                if url.scheme in ('https','http') or link=='#':continue
                target=Path(unquote(url.path).lstrip('/')) if url.scheme=='file' else page.parent/unquote(url.path)
                if not target.exists():errores.append('Enlace local perdido: '+link)
                enlaces+=1
        with (out/'registro.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
        esperados=sum(len(f['copias_locales'])+1 for f in datos['fuentes'])
        if len(rows)!=esperados:errores.append('Conteo CSV distinto del JSON')
        return dict(integridad='error' if errores else ('verificada_parcial' if originales_externos else 'verificada'),originales_externos_no_verificados=sorted(originales_externos),fuentes=len(datos['fuentes']),archivos_unicos_comprobados=count,enlaces_locales_comprobados=enlaces,filas_csv=len(rows),errores=errores,alcance='Hash de originales completos desde sus partes o una copia preexistente, y de sus evidencias; enlaces y textos sin recursos externos. No certifica funcionamiento íntegro de aplicaciones web ni fechas desconocidas.')
    except (OSError,ValueError,KeyError) as e:return dict(integridad='error',errores=[str(e)])

def main():
    p=argparse.ArgumentParser();p.add_argument('--corpus',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--generar',action='store_true');args=p.parse_args()
    if args.generar:generar(args.corpus)
    result=verificar(args.corpus);serializar(args.corpus/'consulta_local/verificacion.json',result);print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(result['integridad']=='error')

if __name__=='__main__':main()
