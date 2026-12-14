"""Prepara exclusivamente un paquete local; no contiene acciones de red o Git."""
import argparse
import csv
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import shutil
from zoneinfo import ZoneInfo
from conservacion_local import Texto, hash_archivo, serializar

ROOT=Path(__file__).resolve().parents[2]
CORPUS=ROOT/'corpus'
IDS=['shcp_ef2022','shcp_ef2023','shcp_ef2024','shcp_ef2025']

VERIFICADOR=r'''"""Verifica el paquete local sin red ni dependencias externas."""
import hashlib
import json
from pathlib import Path
import sys

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()

def verificar(root):
    root=root.resolve();m=json.loads((root/'MANIFIESTO.json').read_text(encoding='utf-8'))
    errores=[]
    for a in m['archivos']:
        p=root/a['ruta']
        if p.is_symlink() or not p.resolve().is_relative_to(root) or not p.is_file():
            errores.append('Ruta ausente o no permitida: '+a['ruta']);continue
        if (p.stat().st_size,sha(p))!=(a['bytes'],a['sha256']):errores.append('Tamaño/SHA-256 distinto: '+a['ruta'])
    for f in m['originales']:
        p=root/f['archivo']
        if not p.is_file() or (p.stat().st_size,sha(p))!=(f['bytes'],f['sha256']):errores.append('Original distinto: '+f['id'])
    lineas=['{}  {}'.format(a['sha256'],a['ruta']) for a in m['archivos']]
    lineas.append(sha(root/'MANIFIESTO.json')+'  MANIFIESTO.json')
    if (root/'SHA256SUMS.txt').read_text(encoding='ascii').splitlines()!=lineas:errores.append('Lista SHA256SUMS incoherente')
    conocidas={a['ruta'] for a in m['archivos']}|{'MANIFIESTO.json','SHA256SUMS.txt','VERIFICACION.json'}
    extras={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts}-conocidas
    if extras:errores.append('Archivos no inventariados: '+str(sorted(extras)))
    return dict(integridad='verificada' if not errores else 'error',cantidad_originales=len(m['originales']),bytes_originales=sum(x['bytes'] for x in m['originales']),archivos_verificados=len(m['archivos'])+1,errores=errores,alcance='Integridad local; no acredita depósito ni publicación remota')

if __name__=='__main__':
    r=verificar(Path(__file__).resolve().parent)
    print(json.dumps(r,ensure_ascii=False,indent=2));sys.exit(r['integridad']!='verificada')
'''

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destino', required=True, type=Path,
                        help='Carpeta nueva para el paquete, fuera del corpus')
    parser.add_argument('--originales', type=Path,
                        help='Carpeta con ZIP originales; cada ZIP puede estar bajo su ID de fuente')
    args = parser.parse_args()
    DEST = args.destino.resolve()
    if DEST.is_relative_to(CORPUS.resolve()):
        parser.error('--destino debe estar fuera del corpus')
    if DEST.exists():raise SystemExit('La carpeta de revisión ya existe; no se sobrescribe: '+str(DEST))
    catalogo=json.loads((CORPUS/'catalogo.json').read_text(encoding='utf-8'))['fuentes']
    audit=json.loads((CORPUS/'revision_snapshots_20261114.json').read_text(encoding='utf-8'))['registros']
    elegidas=[next(f for f in catalogo if f['id']==id) for id in IDS]
    entradas = {}
    for f in elegidas:
        if args.originales:
            nombre = f['original']['nombre']
            candidatos = [args.originales / f['id'] / nombre, args.originales / nombre]
        else:
            ruta_cache = f.get('cache_original', {}).get('ruta')
            candidatos = [Path(ruta_cache)] if ruta_cache else []
        for entrada in candidatos:
            if entrada.is_file() and hash_archivo(entrada) == (f['bytes'], f['sha256']):
                entradas[f['id']] = entrada
                break
        if f['id'] not in entradas:
            raise ValueError('No se encontró el ZIP exacto; revisa --originales: '+f['id'])
    DEST.mkdir(parents=True)
    (DEST/'datos').mkdir();(DEST/'licencias').mkdir()
    prepared=datetime.now(timezone.utc)
    sources=[]
    campos=['id','editor','url_original','fecha_consulta_original_utc','fecha_consulta_original_local','resultado_consulta_original','url_snapshot_solicitada','url_final','fecha_captura_utc','fecha_captura_local','fecha_consulta_snapshot_utc','fecha_consulta_snapshot_local','contenido_accesible','verificacion_bytes_remotos','bytes_remotos','sha256_remoto','coincide_original']
    for f in elegidas:
        target=DEST/'datos'/f['original']['nombre']
        shutil.copyfile(entradas[f['id']],target)
        n,h=hash_archivo(target)
        if (n,h)!=(f['bytes'],f['sha256']):raise ValueError('Copia local distinta: '+f['id'])
        row=next(a for a in audit if a['id']==f['id'])
        sources.append(dict(id=f['id'],titulo=f['titulo'],editor=f['editor'],archivo=target.relative_to(DEST).as_posix(),tipo_respaldo='ZIP original completo; copia binaria sin transformaciones',bytes=n,sha256=h,url_original=f['url'],fecha_consulta_original_utc=row['fecha_consulta_original_utc'],fecha_consulta_original_local=row['fecha_consulta_original_local'],fecha_copia_paquete_utc=datetime.now(timezone.utc).isoformat(),fecha_copia_original_preexistente_utc='',licencia_url='https://www.transparenciapresupuestaria.gob.mx/es/PTP/Terminos_y_Condiciones',licencia_evidencia='licencias/shcp_terminos.html',estado_wayback='No se encontró copia archivada idéntica al original',wayback=[{k:a.get(k,'') for k in campos} for a in audit if f['id'] in a['fuentes']]))
        sources[-1]['fecha_copia_paquete_local']=datetime.fromisoformat(sources[-1]['fecha_copia_paquete_utc']).astimezone(ZoneInfo('America/Mexico_City')).isoformat()
    serializar(DEST/'PROCEDENCIA.json',dict(preparado_utc=prepared.isoformat(),preparado_local=prepared.astimezone(ZoneInfo('America/Mexico_City')).isoformat(),zona='America/Mexico_City',fuentes=sources,nota='Las fechas de consulta proceden de evidencias previas; la fecha nueva corresponde a la copia local de este paquete. Campos desconocidos vacíos. No hay DOI ni publicación.'))
    fields=['id','titulo','editor','archivo','tipo_respaldo','bytes','sha256','url_original','fecha_consulta_original_utc','fecha_consulta_original_local','fecha_copia_paquete_utc','fecha_copia_original_preexistente_utc','licencia_url','estado_wayback']
    fields.insert(fields.index('fecha_copia_paquete_utc')+1,'fecha_copia_paquete_local')
    with (DEST/'PROCEDENCIA.csv').open('w',encoding='utf-8-sig',newline='') as out:
        w=csv.DictWriter(out,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(sources)
    for nombre in ('shcp_terminos.html','shcp_terminos.jpg'):
        shutil.copyfile(CORPUS/'licencias'/nombre,DEST/'licencias'/nombre)
    shutil.copyfile(ROOT/'LICENSE.md',DEST/'licencias/MIT_codigo_proyecto_original.md')
    parser=Texto();parser.feed((CORPUS/'licencias/shcp_terminos.html').read_text(encoding='utf-8',errors='replace'))
    (DEST/'licencias/shcp_terminos_texto.txt').write_text('Extracto de consulta del HTML preservado. El archivo HTML original conserva sus bytes; este extracto no es una licencia nueva.\n\n'+'\n\n'.join(parser.textos),encoding='utf-8')
    (DEST/'LICENCIAS_Y_CREDITOS.md').write_text('''# Licencias y créditos

Editor y fuente de los cuatro conjuntos: **Secretaría de Hacienda y Crédito
Público (SHCP), Portal de Transparencia Presupuestaria, Gobierno de México**.
Son copias de los ZIP publicados por ese editor, conservadas sin modificar.
La preservación no implica aval o autorización institucional del estudio.

Se conservan los términos observados y su captura en `licencias/`. La fecha de
consulta documentada de esa página es2026-11-14T03:52:50.205Z. La versión de las
condiciones consultada no prueba qué texto estuvo vigente en otras fechas.
No se asigna MIT, CC0 ni CC BY a los datos por preparar este paquete. El campo
de licencia de un futuro depósito deberá reflejar las condiciones de SHCP;
no debe aceptarse automáticamente una licencia predeterminada distinta.

Créditos humanos originales del código del sistema, conservados como contexto:
Uriel González Casiano y Marco Tulio Maldonado Mejía; Gabriel Hurtado Avilés
(lakehouse/). La copia de su licencia MIT aplica a ese código original,
no constituye una licencia de los datos SHCP ni una atribución de éstos a los
desarrolladores. El paquete no contiene el paper ni modifica su autoría.

Los responsables y roles del depósito Zenodo se revisarán antes de una futura
publicación. No se inventan ORCID, afiliaciones, autores del depósito ni DOI.
''',encoding='utf-8')
    (DEST/'README.md').write_text('''# Paquete local de revisión para Zenodo

Cuatro archivos originales de SHCP2022–2025 usados en el artículo ID37 de obras
públicas. Total: **325,071,745 bytes**. Los ZIP conservan los bytes originales;
no fueron extraídos, transformados ni recomprimidos. Los originales de entrada
permanecen intactos. Esta carpeta está fuera del repositorio Git.

Abrir `index.html` para revisar los archivos, procedencia y licencias sin red.
`PROCEDENCIA.json` conserva también enlaces y resultados Wayback, distinguiendo
capturas antiguas diferentes y consultas fallidas; no certifica cuatro copias
Wayback idénticas. El paquete local no cambia esos pendientes remotos.

**Estado: revisión local. Nada subido, publicado ni enviado a Zenodo.**
La fecha de preparación no es una fecha de publicación. DOI y fecha de
publicación permanecen vacíos. `METADATOS_ZENODO_BORRADOR.json` es un documento
de revisión, no una solicitud lista para enviar automáticamente a una API.

Comprobar desde esta carpeta, con Python3.9 o posterior, sin instalar nada:

    python -B verificar_paquete.py

El verificador no usa Internet ni escribe sobre los ZIP. `MANIFIESTO.json`
incluye los tamaños y hashes; `SHA256SUMS.txt` también protege el manifiesto.
`VERIFICACION.json` registra la comprobación realizada al preparar el paquete.
No regenerar hashes esperados para ocultar cambios posteriores.

Antes de publicar se deben revisar creadores/roles del depósito y licencia
correspondiente a SHCP. Cualquier subida o publicación requiere autorización
expresa nueva. No se hizo commit ni push ni se modificaron paper, enlaces,
bases, sitios históricos o configuración de publicación.
''',encoding='utf-8')
    serializar(DEST/'METADATOS_ZENODO_BORRADOR.json',dict(estado='borrador local para revisión; sin envío',titulo_propuesto='Archivos originales SHCP 2022–2025 utilizados en el artículo de obras públicas ID 37',tipo_recurso_propuesto='dataset',idioma_datos='spa',editor_datos_originales='Secretaría de Hacienda y Crédito Público (SHCP)',descripcion='Preservación de cuatro ZIP originales, con identidad binaria fijada por SHA-256, procedencia y condiciones de uso originales. No incluye el manuscrito.',creadores_y_roles_deposito_por_confirmar=[],doi='',fecha_publicacion='',licencia=dict(nombre='Términos y condiciones del Portal de Transparencia Presupuestaria',url='https://www.transparenciapresupuestaria.gob.mx/es/PTP/Terminos_y_Condiciones',evidencia='licencias/shcp_terminos.html',nota='Revisar representación como licencia personalizada; no asignar otra licencia a los datos por defecto'),palabras_clave=['SHCP','gasto federalizado','obras públicas','preservación de datos'],documentacion_zenodo=['https://help.zenodo.org/docs/deposit/create-new-upload/','https://help.zenodo.org/docs/deposit/describe-records/licenses/']))
    (DEST/'verificar_paquete.py').write_text(VERIFICADOR,encoding='utf-8')
    filas=''.join('<tr><td>'+escape(f['id'])+'</td><td><a href="'+f['archivo']+'">'+escape(Path(f['archivo']).name)+'</a></td><td>'+str(f['bytes'])+'</td><td>'+f['sha256']+'</td></tr>' for f in sources)
    (DEST/'index.html').write_text('<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Zenodo · Paquete local para revisión</title><style>body{font:16px/1.6 system-ui;max-width:1100px;margin:2em auto;padding:1em;color:#183249}table{border-collapse:collapse;width:100%}td,th{padding:.7em;border:1px solid #ccd}td:last-child{overflow-wrap:anywhere;font:13px monospace}a{color:#075a91}.estado{padding:1em;background:#fff3cc}</style><h1>Paquete local para revisión · Artículo37</h1><p class="estado">Sin subida ni publicación. Cuatro ZIP originales verificados. DOI y fecha de publicación sin asignar.</p><table><tr><th>Fuente</th><th>ZIP original completo</th><th>Bytes</th><th>SHA-256</th></tr>'+filas+'</table><p><a href="README.md">Instrucciones</a> · <a href="PROCEDENCIA.csv">ProcedenciaCSV</a> · <a href="PROCEDENCIA.json">ProcedenciaJSON y Wayback</a> · <a href="LICENCIAS_Y_CREDITOS.md">Licencias y créditos</a> · <a href="licencias/shcp_terminos_texto.txt">TérminosSHCP: texto local</a> · <a href="licencias/shcp_terminos.html">HTML original de términos</a> · <a href="licencias/shcp_terminos.jpg">Captura de términos</a> · <a href="METADATOS_ZENODO_BORRADOR.json">Metadatos para revisar</a> · <a href="MANIFIESTO.json">Manifiesto</a> · <a href="SHA256SUMS.txt">SHA256SUMS</a> · <a href="VERIFICACION.json">Resultado de verificación</a> · <a href="verificar_paquete.py">Verificador sin red</a></p><p>La evidencia HTML de los términos no representa una copia íntegra del portal. El índice y el texto local no necesitan recursos externos. Los créditos y las condiciones del editor se mantienen; el depósito futuro necesita revisión de sus responsables y licencia.</p></html>',encoding='utf-8')
    archivos=[]
    for path in sorted(DEST.rglob('*')):
        if path.is_file():
            n,h=hash_archivo(path);archivos.append(dict(ruta=path.relative_to(DEST).as_posix(),bytes=n,sha256=h))
    serializar(DEST/'MANIFIESTO.json',dict(version=1,preparado_utc=prepared.isoformat(),preparado_local=prepared.astimezone(ZoneInfo('America/Mexico_City')).isoformat(),originales=[{k:f[k] for k in ('id','archivo','bytes','sha256')} for f in sources],archivos=archivos))
    lines=[a['sha256']+'  '+a['ruta'] for a in archivos]+[hash_archivo(DEST/'MANIFIESTO.json')[1]+'  MANIFIESTO.json']
    (DEST/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n',encoding='ascii')
    namespace={'__name__':'verificador_paquete'}
    exec(VERIFICADOR,namespace)
    resultado=namespace['verificar'](DEST)
    resultado['fecha_verificacion_utc']=datetime.now(timezone.utc).isoformat()
    resultado['fecha_verificacion_local']=datetime.now(ZoneInfo('America/Mexico_City')).isoformat()
    serializar(DEST/'VERIFICACION.json',resultado)
    if resultado['errores']:raise ValueError('El paquete no superó su verificación')
    print(str(DEST),flush=True)

if __name__=='__main__':main()
