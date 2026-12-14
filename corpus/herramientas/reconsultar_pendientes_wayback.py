"""Reconsulta disponibilidad sin crear capturas ni repetir descargas distintas."""
import json
import re
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]

def now(): return datetime.now(timezone.utc).isoformat()

def main():
    sources=json.loads((ROOT/'fuentes.json').read_text(encoding='utf-8'))['fuentes']
    registry=json.loads((ROOT/'wayback.json').read_text(encoding='utf-8'))['registros']
    records=[]
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    evidence='evidencias/revision_20261114/reconsulta_pendientes_'+stamp+'.json'
    for year in (2022,2023,2024,2025):
        if records: time.sleep(15)
        id='shcp_ef'+str(year)
        src=next(x for x in sources if x['id']==id)
        reg=next(x for x in registry if x['id']==id)
        url=re.sub(r'(/web/\d{14})/',r'\1id_/',reg['url_permanente'])
        r=dict(id=id,url_original=src['url'],url_solicitada=url,inicio_utc=now(),bytes_original=src['bytes'],sha256_original=src['sha256'],respuestas=[],resultado='',verificacion_bytes_remotos=False)
        for _ in range(5):
            if urlsplit(url).hostname!='web.archive.org' or urlsplit(url).scheme!='https':
                r['resultado']='Redirección externa no seguida';break
            p=subprocess.run([shutil.which('curl.exe') or 'curl','--silent','--show-error','--head','--connect-timeout','20','--max-time','60','--proto','=https',url],capture_output=True,text=True)
            blocks=re.split(r'\r?\n\r?\n',p.stdout.strip())
            block=next((b for b in reversed(blocks) if b.startswith('HTTP/')),'')
            lines=block.splitlines()
            status=int(lines[0].split()[1]) if lines else 0
            headers=dict((a.strip().lower(),b.strip()) for line in lines[1:] if ':' in line for a,b in [line.split(':',1)])
            safe={k:v for k,v in headers.items() if k in ('location','content-length','content-type','memento-datetime')}
            r['respuestas'].append(dict(url=url,http_status=status,curl_exit=p.returncode,error=p.stderr,headers=safe))
            r['url_final']=url
            if status in (301,302,303,307,308) and headers.get('location'):
                url=urljoin(url,headers['location']);continue
            if status==200:
                size=headers.get('content-length','')
                r['resultado']='Versión de tamaño distinto: no se repite descarga' if size and int(size)!=src['bytes'] else 'Candidata que requiere descarga y SHA-256'
            elif status==404:r['resultado']='HTTP404 de la captura solicitada'
            else:r['resultado']='Respuesta no concluyente; no se prueba ausencia'
            break
        r['consulta_fin_utc']=now();r['consulta_fin_local']=datetime.now(ZoneInfo('America/Mexico_City')).isoformat()
        records.append(r)
        (ROOT/evidence).write_text(json.dumps(dict(metodo='HTTP HEAD secuencial; no descarga de payload ni guardado de capturas; una cabecera no prueba integridad',registros=records),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(id,r['resultado'],r.get('url_final'),flush=True)
    raw=ROOT/'evidencias/revision_20261114/observaciones.jsonl'
    with raw.open('a',encoding='utf-8',newline='\n') as f:
        for r in records:
            event=dict(id=r['id'],metodo='availability_api',consultado_utc=r['consulta_fin_utc'],resultado='Reconsulta HTTP HEAD: '+r['resultado']+'; no demuestra apertura de payload ni SHA-256.',evidencia_local=[evidence],url_consulta=r['url_solicitada'])
            f.write(json.dumps(event,ensure_ascii=False)+'\n')
    print('EVIDENCIA',evidence,flush=True)

if __name__=='__main__':main()
