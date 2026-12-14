"""Recupera un original fijado por rangos HTTP verificados, sin desactivar TLS.

Los tramos y el original reconstruido se conservan en la caché externa; sólo se
acepta el SHA-256 completo del manifiesto. No toca bases ni fuentes históricas.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess


def hash_file(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--fuentes', type=Path, required=True)
    ap.add_argument('--id', required=True)
    ap.add_argument('--cache', type=Path, required=True)
    ap.add_argument('--paralelas', type=int, default=6)
    args = ap.parse_args()
    source = next(f for f in json.loads(args.fuentes.read_text(encoding='utf-8'))['fuentes'] if f['id'] == args.id)
    target = args.cache / source['ruta_bronce']
    if target.exists():
        if target.stat().st_size == source['bytes'] and hash_file(target) == source['sha256']:
            print('ORIGINAL EXISTENTE VERIFICADO', target, flush=True)
            return
        raise RuntimeError('El destino existente difiere; no se sobrescribe')
    folder = target.parent / (target.name + '.rangos')
    folder.mkdir(parents=True, exist_ok=True)
    curl = shutil.which('curl.exe') or shutil.which('curl')
    block_size = 20_000_000
    count = math.ceil(source['bytes'] / block_size)

    def piece(index):
        start, end = index * block_size, min((index + 1) * block_size, source['bytes']) - 1
        path = folder / f'{index + 1:04d}.bin'
        header = folder / f'{index + 1:04d}.headers'
        expected = end - start + 1
        valid_header = lambda: header.exists() and re.search(
            rf'content-range:\s*bytes\s+{start}-{end}/{source["bytes"]}',
            header.read_text(encoding='latin-1'), re.I) is not None
        if not (path.exists() and path.stat().st_size == expected and valid_header()):
            run = subprocess.run([curl, '--http1.1', '--fail', '--location', '--silent', '--show-error',
                                  '--retry', '2', '--connect-timeout', '30', '--max-time', '240',
                                  '--range', f'{start}-{end}', '--user-agent', 'Mozilla/5.0',
                                  '--dump-header', str(header), '--output', str(path), source['url']],
                                 capture_output=True, text=True)
            if run.returncode:
                raise RuntimeError(f'Rango {index+1}: {run.stderr.strip()}')
        if path.stat().st_size != expected or not valid_header():
            raise RuntimeError(f'Respuesta HTTP no corresponde al rango {start}-{end}')
        return {'secuencia': index+1, 'inicio': start, 'fin': end,
                'bytes': expected, 'sha256': hash_file(path), 'archivo': path.name}

    records = []
    with ThreadPoolExecutor(max_workers=args.paralelas) as pool:
        for f in as_completed([pool.submit(piece, i) for i in range(count)]):
            record = f.result()
            records.append(record)
            print('rango', record['secuencia'], '/', count, 'verificado', flush=True)
    whole = hashlib.sha256()
    for record in sorted(records, key=lambda r: r['secuencia']):
        with (folder / record['archivo']).open('rb') as stream:
            for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
                whole.update(block)
    if whole.hexdigest() != source['sha256']:
        raise RuntimeError('La concatenación no coincide con el original; no se acepta')
    if target.exists():
        if target.stat().st_size != source['bytes'] or hash_file(target) != source['sha256']:
            raise RuntimeError('El destino existe y difiere; se conserva sin sobrescribir')
    else:
        temporary = target.with_name(target.name + '.reconstruccion')
        with temporary.open('xb') as out:
            for record in sorted(records, key=lambda r: r['secuencia']):
                with (folder / record['archivo']).open('rb') as stream:
                    shutil.copyfileobj(stream, out, length=4 * 1024 * 1024)
        if temporary.stat().st_size != source['bytes'] or hash_file(temporary) != source['sha256']:
            raise RuntimeError('La copia reconstruida no coincide; se conserva para diagnóstico')
        temporary.replace(target)
    report = {'id': source['id'], 'url': source['url'], 'estado': 'verificado_descargado_por_rangos',
              'fecha_utc': datetime.now(timezone.utc).isoformat(), 'original_cache': str(target),
              'bytes': source['bytes'], 'sha256': source['sha256'],
              'rangos': sorted(records, key=lambda r:r['secuencia'])}
    (folder/'registro.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8', newline='\n')
    print('ORIGINAL VERIFICADO', target, source['sha256'], flush=True)


if __name__ == '__main__':
    main()
