"""Descarga secuencial de snapshots exactos, sin guardar capturas ni consultar originales."""
import csv
import hashlib
import json
import os
import shutil
import re
import subprocess
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / 'corpus'
CACHE = (Path(os.environ.get('PUBLIC_WORKS_CORPUS_CACHE') or Path.home() / '.codex' / 'corpus_cache' / 'PublicMunicipalWorks_IJCOPI')
         / 'wayback_http_20261115')
CURL = shutil.which('curl.exe') or 'curl'
OUT = CORPUS / 'revision_http_20261115.json'
IDS = ['shcp_ef2021', 'shcp_ef2020', 'shcp_ef2022', 'shcp_ef2023', 'shcp_ef2024', 'shcp_ef2025', 'inegi_iter2020_descarga_existente']

def now():
    return datetime.now(timezone.utc).isoformat()

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(4*1024*1024), b''):
            h.update(block)
    return path.stat().st_size, h.hexdigest()

def save(rows):
    OUT.write_text(json.dumps({'metodo':'HTTP directo curl, TLS normal, sin cookies de perfil; solicitudes secuenciales sin reintentos automáticos', 'registros':rows}, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    if rows:
        with OUT.with_suffix('.csv').open('w',encoding='utf-8-sig',newline='') as f:
            fields=[k for k in rows[0] if k != 'respuestas']
            w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); w.writeheader(); w.writerows(rows)

def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    sources=json.loads((CORPUS/'fuentes.json').read_text(encoding='utf-8'))['fuentes']
    registry=json.loads((CORPUS/'wayback.json').read_text(encoding='utf-8'))['registros']
    rows=json.loads(OUT.read_text(encoding='utf-8'))['registros'] if OUT.exists() else []
    for identifier in IDS:
        if any(r['id']==identifier for r in rows):
            continue
        if rows: time.sleep(15)
        record=next(r for r in registry if r['id']==identifier)
        source=next(s for s in sources if s['id'] in record['fuentes'])
        requested=re.sub(r'(/web/\d{14})/',r'\1id_/',record['url_permanente']).replace('http://web.archive.org','https://web.archive.org')
        row=dict(id=identifier, fuente_id=source['id'], editor=source['editor'], url_original=source['url'], url_solicitada=requested, url_final='', consulta_inicio_utc=now(),consulta_fin_utc='',consulta_fin_local='',fecha_captura_utc='',fecha_captura_local='',http_status=0,bytes_esperados=source['bytes'],sha256_esperado=source['sha256'],bytes_recibidos=0,sha256_recibido='',coincide_original=False,archivo_externo='',resultado='',respuestas=[])
        url=requested
        payload=CACHE/(source['id']+'.download')
        for hop in range(5):
            if urlsplit(url).hostname != 'web.archive.org' or urlsplit(url).scheme!='https':
                row['resultado']='Redirección fuera de Wayback rechazada'; break
            headers=CACHE/(source['id']+'.headers')
            print('INICIO', identifier, url, flush=True)
            process=subprocess.run([CURL,'--silent','--show-error','--fail','--connect-timeout','30','--max-time','1800','--speed-time','60','--speed-limit','1024','--proto','=https','--dump-header',str(headers),'--output',str(payload),url],capture_output=True,text=True)
            text=headers.read_text(encoding='iso-8859-1') if headers.exists() else ''
            blocks=re.split(r'\r?\n\r?\n',text.strip()); last=next((b for b in reversed(blocks) if b.startswith('HTTP/')),'')
            lines=last.splitlines(); status=int(lines[0].split()[1]) if lines else 0
            fields=dict((a.strip().lower(),b.strip()) for line in lines[1:] if ':' in line for a,b in [line.split(':',1)])
            # Sólo metadatos de respuesta del archivo; nunca cookies ni perfil.
            safe={k:v for k,v in fields.items() if k in ('location','content-length','content-type','memento-datetime','x-archive-orig-content-length','x-archive-src')}
            row['respuestas'].append(dict(url=url,status=status,headers=safe,curl_exit=process.returncode,error=process.stderr.strip()))
            row['url_final']=url; row['http_status']=status
            if status in (301,302,303,307,308) and fields.get('location'):
                url=urljoin(url,fields['location']); continue
            if fields.get('memento-datetime'):
                moment=parsedate_to_datetime(fields['memento-datetime']).astimezone(timezone.utc)
                row['fecha_captura_utc']=moment.isoformat(); row['fecha_captura_local']=moment.astimezone(ZoneInfo('America/Mexico_City')).isoformat()
            if payload.exists():
                row['bytes_recibidos'],row['sha256_recibido']=digest(payload)
                row['archivo_externo']=str(payload)
            row['coincide_original']=status==200 and process.returncode==0 and (row['bytes_recibidos'],row['sha256_recibido'])==(source['bytes'],source['sha256'])
            row['resultado']='verificado' if row['coincide_original'] else 'no_verificado'
            break
        row['consulta_fin_utc']=now()
        row['consulta_fin_local']=datetime.fromisoformat(row['consulta_fin_utc']).astimezone(ZoneInfo('America/Mexico_City')).isoformat()
        rows.append(row); save(rows)
        print('RESULTADO',identifier,row['resultado'],row['bytes_recibidos'],row['sha256_recibido'],flush=True)

if __name__=='__main__': main()
