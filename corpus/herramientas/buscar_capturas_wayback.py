"""Inventaría CDX de cuatro URL exactas y verifica la única versión adicional."""
import csv
import hashlib
import json
import os
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[2]
CORPUS=ROOT/'corpus'
OUTPUT=CORPUS/'busqueda_capturas_20261115.json'
CACHE=(Path(os.environ.get('PUBLIC_WORKS_CORPUS_CACHE') or Path.home() / '.codex' / 'corpus_cache' / 'PublicMunicipalWorks_IJCOPI')
         / 'otras_capturas_20261115')
CURL = shutil.which('curl.exe') or 'curl'

def now(): return datetime.now(timezone.utc).isoformat()

def main():
    fuentes=json.loads((CORPUS/'fuentes.json').read_text(encoding='utf-8'))['fuentes']
    resultado={'alcance':'URL exactas SHCP2022–2025; CDX es disponibilidad, no apertura ni hash SHA-256. El campo length de CDX es tamaño del registro archivado, no tamaño original. Sin nuevas capturas.', 'consultas':[], 'descarga_adicional':{}}
    for year in (2022,2023,2024,2025):
        if resultado['consultas']: time.sleep(15)
        fuente=next(f for f in fuentes if f['id']=='shcp_ef'+str(year))
        inicio=now()
        args=[CURL,'--silent','--show-error','--fail','--connect-timeout','20','--max-time','60','--get','https://web.archive.org/cdx/search/cdx','--data-urlencode','url='+fuente['url'],'--data-urlencode','output=json','--data-urlencode','fl=timestamp,original,statuscode,mimetype,digest,length']
        p=subprocess.run(args,capture_output=True,text=True)
        tabla=json.loads(p.stdout) if p.returncode==0 and p.stdout.strip() else []
        registros=[dict(zip(tabla[0],x)) for x in tabla[1:]] if tabla else []
        resultado['consultas'].append(dict(id=fuente['id'],url_original=fuente['url'],consulta_inicio_utc=inicio,consulta_fin_utc=now(),consulta_fin_local=datetime.now(ZoneInfo('America/Mexico_City')).isoformat(),curl_exit=p.returncode,error=p.stderr,registros_cdx=registros,bytes_original=fuente['bytes'],sha256_original=fuente['sha256']))
        OUTPUT.write_text(json.dumps(resultado,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(fuente['id'],len(registros),'registros CDX',flush=True)
    # Candidata descubierta en CDX; las otras versiones ya fueron descargadas
    # y hasheadas en revision_http_20261115. No se repiten esas descargas.
    consulta=resultado['consultas'][0]
    candidata=next((x for x in consulta['registros_cdx'] if x['timestamp']=='20220707162448' and x['statuscode']=='200'),None)
    if candidata:
        time.sleep(15)
        CACHE.mkdir(parents=True,exist_ok=True)
        url='https://web.archive.org/web/'+candidata['timestamp']+'id_/'+candidata['original']
        path=CACHE/'shcp_ef2022_20220707162448.zip'
        inicio=now()
        p=subprocess.run([CURL,'--silent','--show-error','--fail','--connect-timeout','30','--max-time','600','--proto','=https','--output',str(path),'--write-out','%{http_code}',url],capture_output=True,text=True)
        sha=hashlib.sha256()
        if path.exists():
            with path.open('rb') as f:
                for block in iter(lambda:f.read(1024*1024),b''): sha.update(block)
        size=path.stat().st_size if path.exists() else 0
        resultado['descarga_adicional']=dict(id='shcp_ef2022',url_solicitada=url,url_final=url,http_status=p.stdout.strip(),curl_exit=p.returncode,error=p.stderr,consulta_inicio_utc=inicio,consulta_fin_utc=now(),consulta_fin_local=datetime.now(ZoneInfo('America/Mexico_City')).isoformat(),bytes_recibidos=size,sha256_recibido=sha.hexdigest() if size else '',bytes_original=consulta['bytes_original'],sha256_original=consulta['sha256_original'],coincide_original=p.returncode==0 and p.stdout.strip()=='200' and size==consulta['bytes_original'] and sha.hexdigest()==consulta['sha256_original'],archivo_externo=str(path))
        print('CANDIDATA',resultado['descarga_adicional'],flush=True)
    resultado['limite']='No encontrar una captura en CDX no prueba ausencia absoluta; la indexación puede estar incompleta. No se probaron URL ajenas ni se sustituyeron archivos por versiones actuales del editor.'
    OUTPUT.write_text(json.dumps(resultado,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with OUTPUT.with_suffix('.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f); w.writerow(['id','url_original','consulta_utc','consulta_local','capturas_indexadas','contenidos_200_distintos','bytes_original','sha256_original'])
        for r in resultado['consultas']:
            w.writerow([r['id'],r['url_original'],r['consulta_fin_utc'],r['consulta_fin_local'],len(r['registros_cdx']),len({x['digest'] for x in r['registros_cdx'] if x['statuscode']=='200'}),r['bytes_original'],r['sha256_original']])

if __name__=='__main__': main()
