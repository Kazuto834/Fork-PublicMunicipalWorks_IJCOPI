"""Descarga las nueve fuentes exactas; conserva originales en una caché externa.

No ejecuta ETL ni modifica bases, sitios, manuscritos o el manifiesto del estudio.
curl usa la validación TLS normal; nunca se acepta otro tamaño o SHA-256.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fuentes', type=Path, required=True)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--registro', type=Path, required=True)
    parser.add_argument('--paralelas', type=int, default=3)
    parser.add_argument('--solo', nargs='*')
    args = parser.parse_args()
    curl = shutil.which('curl.exe') or shutil.which('curl')
    if not curl:
        parser.error('Se requiere curl con TLS verificable')
    sources = json.loads(args.fuentes.read_text(encoding='utf-8'))['fuentes']
    if args.solo:
        sources = [s for s in sources if s['id'] in args.solo]
    args.cache.mkdir(parents=True, exist_ok=True)
    args.registro.parent.mkdir(parents=True, exist_ok=True)
    results = []

    def download(source):
        target = args.cache / source['ruta_bronce']
        target.parent.mkdir(parents=True, exist_ok=True)
        record = {'id': source['id'], 'url': source['url'],
                  'fecha_utc': datetime.now(timezone.utc).isoformat(),
                  'original_cache': str(target), 'bytes_esperados': source['bytes'],
                  'sha256_esperado': source['sha256']}
        if target.exists():
            if target.stat().st_size == source['bytes'] and digest(target) == source['sha256']:
                record.update(estado='verificado_existente', bytes=target.stat().st_size, sha256=source['sha256'])
                print(source['id'], 'VERIFICADO existente', flush=True)
                return record
            record.update(estado='pendiente', error='Original existente no coincide; se conserva intacto')
            return record
        partial = target.with_name(target.name + '.parcial')
        headers = target.with_name(target.name + '.cabeceras.txt')
        print(source['id'], 'descargando', source['bytes'], 'bytes', flush=True)
        command = [curl, '--fail', '--location', '--silent', '--show-error',
                   '--retry', '2', '--retry-delay', '3', '--connect-timeout', '30',
                   '--max-time', '3600', '--speed-time', '120', '--speed-limit', '1024',
                   '--continue-at', '-', '--user-agent', 'Mozilla/5.0',
                   '--dump-header', str(headers), '--output', str(partial), source['url']]
        run = subprocess.run(command, capture_output=True, text=True)
        record['curl_exit_code'] = run.returncode
        if partial.exists():
            record['bytes_recibidos'] = partial.stat().st_size
        if run.returncode:
            record.update(estado='pendiente', error=run.stderr.strip()[-1800:])
            print(source['id'], 'PENDIENTE', record['error'], flush=True)
            return record
        actual_size, actual_hash = partial.stat().st_size, digest(partial)
        record.update(bytes=actual_size, sha256=actual_hash)
        if actual_size != source['bytes'] or actual_hash != source['sha256']:
            record.update(estado='pendiente', error='La descarga actual no es el original fijado; parcial preservado, no aceptado')
        else:
            partial.replace(target)
            record['estado'] = 'verificado_descargado'
        print(source['id'], record['estado'], actual_size, actual_hash, flush=True)
        return record

    def save():
        args.registro.write_text(json.dumps({'fuentes': sorted(results, key=lambda r: r['id'])},
                                           ensure_ascii=False, indent=2) + '\n',
                                 encoding='utf-8', newline='\n')

    with ThreadPoolExecutor(max_workers=max(1, args.paralelas)) as pool:
        futures = {pool.submit(download, source): source for source in sources}
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as error:
                source = futures[future]
                results.append({'id': source['id'], 'url': source['url'],
                                'estado': 'pendiente', 'error': str(error)})
            save()
    return 0 if all(r['estado'].startswith('verificado') for r in results) else 2


if __name__ == '__main__':
    raise SystemExit(main())
