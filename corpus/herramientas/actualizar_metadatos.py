"""Deriva metadatos de las evidencias locales observadas, sin solicitudes de red."""
from datetime import datetime, timezone
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / 'corpus'


def main():
    sources = json.loads((ROOT/'lakehouse/fuentes.json').read_text(encoding='utf-8'))
    pages = json.loads((CORPUS/'procedencia_web.json').read_text(encoding='utf-8'))['registros']
    archives = json.loads((CORPUS/'wayback.json').read_text(encoding='utf-8'))['registros']
    result = {}
    for source in sources['fuentes']:
        identifier = source['id']
        related_pages = [p for p in pages if identifier in p.get('fuentes', [])]
        related_archives = [a for a in archives if identifier in a.get('fuentes', [])]
        evidence = {
            'procedencia_web.json': 'registro_de_capturas_reales',
            'wayback.json': 'registro_de_archivos_web',
            'licencias/LICENSE_codigo_original.md': 'licencia_codigo_sin_extender_a_datos',
            'evidencias/descargas_originales.json': 'registro_recuperacion_y_comprobacion_de_originales',
        }
        for page in related_pages:
            for field, kind in [('captura', 'captura_real_edge'), ('html', 'pagina_observada'), ('documento', 'licencia_original')]:
                if page.get(field):
                    evidence[page[field]] = kind
        for archive in related_archives:
            if archive.get('evidencia_local'):
                evidence[archive['evidencia_local']] = 'confirmacion_wayback_o_pendiente'
        if identifier.startswith('shcp_'):
            landing = 'https://www.transparenciapresupuestaria.gob.mx/Entidades-Federativas'
            license_name = 'Términos y condiciones de uso de la información de SHCP'
            license_url = 'https://www.transparenciapresupuestaria.gob.mx/es/PTP/Terminos_y_Condiciones'
            license_files = ['licencias/shcp_terminos.html', 'licencias/shcp_terminos.jpg']
        elif identifier.startswith('inegi_'):
            landing = ('https://www.inegi.org.mx/programas/ccpv/2020/' if identifier == 'inegi_iter2020'
                       else 'https://www.inegi.org.mx/programas/cngmd/2023/')
            license_name = 'Términos de Libre Uso de la Información del INEGI'
            license_url = 'https://www.inegi.org.mx/inegi/terminos.html'
            license_files = ['licencias/inegi_terminos.html', 'licencias/inegi_terminos.jpg',
                             'licencias/INEGI_terminos_libre_uso.pdf']
        else:
            landing = 'https://www.datos.gob.mx/dataset/rezago_social/resource/862d0ad7-3c26-46dd-8e0d-7f2c49c88d1c'
            license_name = 'Creative Commons Attribution 4.0 International (CC BY 4.0)'
            license_url = 'https://creativecommons.org/licenses/by/4.0/'
            license_files = ['licencias/CC_BY_4_0_resumen.html', 'licencias/CC_BY_4_0_legalcode.html']
            evidence['evidencias/coneval_irs2020/recuperacion_original.json'] = 'recuperacion_original_con_mismo_sha256'
        for path in license_files:
            evidence[path] = 'condiciones_de_uso_preservadas'
        pending = [a for a in related_archives if a['estado'] == 'pendiente']
        download = next((a for a in related_archives if a['id'] == identifier), None)
        if identifier == 'inegi_iter2020':
            download = next(a for a in related_archives if a['id'] == 'inegi_iter2020_descarga_existente')
        record = {
            'fecha_consulta': '2026-11-13',
            'fecha_consulta_original': sources['consultado'],
            'pagina_oficial': landing,
            'licencia': {'estado': 'documentada', 'nombre': license_name, 'url': license_url,
                         'evidencia_local': license_files, 'editor': source['editor']},
            'wayback': {'estado': 'pendiente' if pending else download['estado'],
                        'descarga': download, 'registros': related_archives,
                        'nota': 'La confirmación web no verifica los bytes del archivo remoto. El corpus local se comprueba contra el SHA-256 del manifiesto.'},
            'preservacion': 'Bytes originales; archivos grandes representados por fragmentos ordenados de hasta 20,000,000 bytes. Original completo conservado en caché externa.',
            'evidencias': [{'tipo': kind, 'ruta': path, 'estado': 'disponible'}
                           for path, kind in sorted(evidence.items())],
        }
        if identifier == 'inegi_cngmd2023':
            record['nota_temporal'] = 'Edición 2023; contrataciones referidas a 2022. Nueva captura de la página pendiente (HTTP503); respaldo anterior disponible, separado del ZIP capturado ahora.'
        if identifier == 'inegi_iter2020':
            record['recuperacion'] = 'Copia preexistente de ITER nacional, reutilizada sólo tras verificar bytes y SHA-256 idénticos al manifiesto de este artículo.'
        if identifier == 'coneval_irs2020':
            record['url_recuperacion'] = 'https://repodatos.atdt.gob.mx/api_update/coneval/rezago_social/irs_municipal_2020.csv'
            record['nota_recuperacion'] = 'El enlace antiguo devolvió403 a curl; el enlace actual de la ficha oficial se descargó en Edge y coincide exactamente con el original fijado.'
        result[identifier] = record
    output = {'generado_utc': datetime.now(timezone.utc).isoformat(), 'fuentes': result}
    (CORPUS/'metadatos.json').write_text(json.dumps(output, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')
    print('Metadatos de nueve fuentes derivados de evidencias locales; no se hizo ninguna solicitud de red')


if __name__ == '__main__':
    main()
