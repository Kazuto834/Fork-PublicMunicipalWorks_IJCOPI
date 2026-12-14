"""Integra recibos HTTP reales y deduplica bytes idénticos a partes oficiales."""
import json
from pathlib import Path

CORPUS = Path(__file__).resolve().parents[1]

def main():
    report = json.loads((CORPUS/'revision_http_20261115.json').read_text(encoding='utf-8'))
    raw = CORPUS/'evidencias/revision_20261114/observaciones.jsonl'
    anteriores = [json.loads(line) for line in raw.read_text(encoding='utf-8').splitlines() if line.strip()]
    for row in report['registros']:
        if any(x.get('metodo')=='http_directo' and x.get('id')==row['id'] and x.get('consultado_utc')==row['consulta_fin_utc'] for x in anteriores):
            continue
        evidence='evidencias/revision_20261114/'+row['id']+'_http_20261115.json'
        (CORPUS/evidence).write_text(json.dumps(row,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        accesible = row['http_status']==200 and row['bytes_recibidos']>0 and row['respuestas'][-1]['curl_exit']==0
        event=dict(id=row['id'],metodo='http_directo',url_snapshot_solicitada=row['url_solicitada'],url_final=row['url_final'],consultado_utc=row['consulta_fin_utc'],contenido_accesible=True if accesible else None,evidencia_local=[evidence],resultado='HTTP directo: '+row['resultado']+'; bytes recibidos='+str(row['bytes_recibidos'])+'; SHA-256 recibido='+row['sha256_recibido']+'; coincidencia con original='+str(row['coincide_original'])+'; sin crear capturas.',respuesta_http=row)
        if row['coincide_original']:
            manifest=json.loads((CORPUS/'oficiales'/row['fuente_id']/'manifiesto.json').read_text(encoding='utf-8'))
            if (manifest['original']['bytes'],manifest['original']['sha256'])!=(row['bytes_recibidos'],row['sha256_recibido']):
                raise ValueError('La descarga HTTP no coincide con los bytes preservados')
            event['partes_portables']=manifest['partes']
            event['integridad_remota']=dict(archivo_local_externo=row['archivo_externo'],bytes=row['bytes_recibidos'],sha256=row['sha256_recibido'],coincide_original=True,verificado_utc=row['consulta_fin_utc'])
            event['fecha_captura_servida_utc']=row['fecha_captura_utc']
        with raw.open('a',encoding='utf-8',newline='\n') as f:
            f.write(json.dumps(event,ensure_ascii=False)+'\n')
        print(row['id'],row['resultado'])

if __name__=='__main__': main()
