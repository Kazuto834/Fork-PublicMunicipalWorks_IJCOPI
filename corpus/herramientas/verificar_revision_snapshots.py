"""Verifica sin red la revisión de snapshots y sus evidencias portables.

La lectura normal no escribe archivos. --generar-manifiesto crea explícitamente
un inventario separado del catálogo científico, después de validar JSON/CSV.
Sólo incluye esos dos informes y JSON/JSONL de evidencias/revision_FECHA/.
No lee perfiles, descargas externas, capturas JPG ni otros archivos privados.
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path

from corpus_lib import ErrorCorpus, LIMITE_BYTES, SHA_VALIDO, bytes_sha256, escribir_json, ruta_segura
from registrar_revision_snapshots import CSV_CAMPOS, clave_url, fecha_captura, fecha_local


REVISION = "20261114"


def _sin_duplicadas(pares):
    resultado = {}
    for clave, valor in pares:
        if clave in resultado:
            raise ErrorCorpus("Clave JSON duplicada: " + clave)
        resultado[clave] = valor
    return resultado


def _leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8-sig"), object_pairs_hook=_sin_duplicadas)


def rutas_revision(revision=REVISION):
    if len(revision) != 8 or not revision.isdigit():
        raise ErrorCorpus("La revisión debe tener formato AAAAMMDD")
    datetime.strptime(revision, "%Y%m%d")
    base = "revision_snapshots_" + revision
    return base + ".json", base + ".csv", base + ".manifiesto.json", "evidencias/revision_" + revision + "/"


def _permitida(relativa, revision):
    informe, tabla, _, carpeta = rutas_revision(revision)
    return relativa in (informe, tabla, 'revision_http_20261115.json', 'revision_http_20261115.csv', 'busqueda_capturas_20261115.json', 'busqueda_capturas_20261115.csv') or (
        isinstance(relativa, str) and relativa.startswith(carpeta)
        and (Path(relativa).suffix.lower() in (".json", ".jsonl") or (relativa.startswith(carpeta + "descargas/") and Path(relativa).suffix.lower() in (".zip", ".csv")) or (relativa.startswith(carpeta + "recuperados_calendario/") and Path(relativa).suffix.lower() in (".html", ".txt", ".jpg"))))


def _archivos_revision(raiz, revision):
    informe, tabla, _, carpeta = rutas_revision(revision)
    rutas = {informe, tabla}
    for nombre in ('revision_http_20261115.json', 'revision_http_20261115.csv', 'busqueda_capturas_20261115.json', 'busqueda_capturas_20261115.csv'):
        if (raiz / nombre).exists():
            rutas.add(nombre)
    base = ruta_segura(raiz, carpeta.rstrip("/"))
    if base.exists():
        for archivo in base.rglob("*"):
            if archivo.is_file() and _permitida(archivo.relative_to(raiz).as_posix(), revision):
                relativa = archivo.relative_to(raiz).as_posix()
                _ruta_revision(raiz, relativa, revision)
                rutas.add(relativa)
    return rutas


def _ruta_revision(raiz, relativa, revision):
    if not _permitida(relativa, revision):
        raise ErrorCorpus("Ruta ajena a la revisión: " + str(relativa))
    ruta = ruta_segura(raiz, relativa)
    if ruta.relative_to(raiz.resolve()).as_posix().casefold() != relativa.casefold():
        raise ErrorCorpus("Alias/enlace no admitido en evidencia de revisión: " + relativa)
    return ruta


def _validar_crudos(raiz, rutas, revision):
    _, _, _, carpeta = rutas_revision(revision)
    for relativa in rutas:
        if not relativa.startswith(carpeta):
            continue
        ruta = _ruta_revision(raiz, relativa, revision)
        if ruta.suffix.lower() == ".jsonl":
            for numero, linea in enumerate(ruta.read_text(encoding="utf-8-sig").splitlines(), 1):
                if linea.strip():
                    objeto = json.loads(linea, object_pairs_hook=_sin_duplicadas)
                    if not isinstance(objeto, dict):
                        raise ErrorCorpus("Evento crudo inválido: {}:{}".format(relativa, numero))
        elif ruta.suffix.lower() == ".json":
            _leer(ruta)


def _par_fechas(objeto, utc, local, errores, etiqueta):
    valor = objeto.get(utc, "")
    if not valor:
        if objeto.get(local, ""):
            errores.append(etiqueta + ": fecha local sin instante UTC (" + local + ")")
        return
    try:
        normal, convertida, _ = fecha_local(valor)
        if valor != normal or objeto.get(local, "") != convertida:
            errores.append(etiqueta + ": fechas UTC/local incoherentes (" + utc + ")")
    except (ErrorCorpus, ValueError) as exc:
        errores.append(etiqueta + ": " + str(exc))


def _evidencias(objeto, inventariadas, errores, etiqueta):
    rutas = objeto.get("evidencias_locales", [])
    if not isinstance(rutas, list) or not all(isinstance(x, str) for x in rutas):
        errores.append(etiqueta + ": evidencias_locales inválidas")
    else:
        for relativa in rutas:
            if relativa not in inventariadas:
                errores.append(etiqueta + ": evidencia no inventariada: " + relativa)


def _integridad_remota(raiz, objeto, inventariadas, errores, etiqueta, originales_externos, externas_observadas):
    verificada = objeto.get("verificacion_bytes_remotos")
    if type(verificada) is not bool:
        errores.append(etiqueta + ": verificacion_bytes_remotos debe ser booleano")
    if not verificada:
        if any(objeto.get(x, "") != "" for x in ("bytes_remotos", "sha256_remoto", "coincide_original")):
            errores.append(etiqueta + ": bytes/SHA remotos sin descarga verificada")
        return
    cruda = objeto.get("entrada_cruda", {})
    integridad = cruda.get("integridad_remota", {})
    nombre = integridad.get("archivo_local_externo", "")
    archivo = Path(nombre) if nombre else None
    # Una comprobación portable jamás vuelve a abrir un perfil o caché externa.
    try:
        if archivo is None:
            raise ErrorCorpus("falta evidencia de la descarga remota real")
        try:
            relativa = archivo.resolve().relative_to(raiz.resolve()).as_posix() if archivo.is_absolute() else nombre
        except ValueError:
            relativa = "evidencias/revision_20261114/descargas/" + archivo.name
        partes = cruda.get('partes_portables', [])
        fuente = partes[0].get('ruta', '').split('/')[1:2] if partes else []
        if fuente and fuente[0] in originales_externos:
            manifiesto = _leer(ruta_segura(raiz, "oficiales/" + fuente[0] + "/manifiesto.json"))
            if partes != manifiesto['partes']:
                raise ErrorCorpus("Las partes externas observadas difieren del manifiesto")
            externas_observadas.add(fuente[0])
            real = manifiesto['original']['bytes'], manifiesto['original']['sha256']
        elif partes:
            # La descarga independiente ya fue hasheada. Si es idéntica al
            # original preservado, se deduplican sus bytes: mismas partes exactas.
            total, combinado = 0, hashlib.sha256()
            for parte in partes:
                ruta = parte.get('ruta', '')
                if not ruta.startswith('oficiales/'):
                    raise ErrorCorpus('Parte portable ajena a los originales oficiales')
                archivo_parte = ruta_segura(raiz, ruta)
                if bytes_sha256(archivo_parte) != (parte.get('bytes'), parte.get('sha256')):
                    raise ErrorCorpus('Identidad de parte portable incorrecta')
                with archivo_parte.open('rb') as entrada:
                    for bloque in iter(lambda: entrada.read(1024*1024), b''):
                        combinado.update(bloque); total += len(bloque)
            real = total, combinado.hexdigest()
        else:
            if relativa not in inventariadas:
                raise ErrorCorpus("la descarga real no está preservada en el inventario de revisión")
            archivo = ruta_segura(raiz, relativa)
            real = bytes_sha256(archivo)
        if real != (objeto.get("bytes_remotos"), objeto.get("sha256_remoto")):
            raise ErrorCorpus("bytes/SHA de la descarga remota no coinciden")
        if real != (integridad.get("bytes"), integridad.get("sha256")):
            raise ErrorCorpus("evidencia de integridad remota incoherente")
        fecha_local(integridad.get("verificado_utc"))
        if not integridad.get("verificado_utc"):
            raise ErrorCorpus("falta fecha de comprobación remota")
        if objeto.get("metodo") not in ("navegador", "http_directo") or not objeto.get("url_final"):
            raise ErrorCorpus("integridad remota sin observación de la descarga en navegador")
    except (OSError, ValueError, ErrorCorpus) as exc:
        errores.append(etiqueta + ": " + str(exc))


def verificar_datos(raiz, documento, tabla, inventariadas, revision=REVISION, originales_externos=frozenset()):
    """Valida afirmaciones y consistencia, sin consultar fuentes remotas."""
    errores = []
    if not isinstance(documento, dict) or documento.get("version_esquema") != 1:
        raise ErrorCorpus("Esquema de revisión inválido")
    if documento.get("revision", "").replace("-", "") != revision:
        errores.append("Fecha de revisión distinta del manifiesto")
    if documento.get("zona_horaria") != "America/Mexico_City":
        errores.append("Zona horaria de revisión inválida")
    filas, observaciones = documento.get("registros"), documento.get("observaciones")
    if not isinstance(filas, list) or not isinstance(observaciones, list):
        raise ErrorCorpus("registros/observaciones deben ser listas")
    _, _, _, carpeta = rutas_revision(revision)
    log = carpeta + "observaciones.jsonl"
    if log not in inventariadas:
        errores.append("Falta el registro crudo portable de observaciones")
        eventos = []
    else:
        eventos = [json.loads(linea, object_pairs_hook=_sin_duplicadas) for linea in
            _ruta_revision(raiz, log, revision).read_text(encoding="utf-8-sig").splitlines() if linea.strip()]
    def identidad(entrada):
        ignoradas = ("id", "ids", "fuentes", "editor", "url_original")
        return json.dumps({k: v for k, v in entrada.items() if k not in ignoradas},
            ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    identidades_crudas = {identidad(e) for e in eventos}
    if {identidad(o.get("entrada_cruda", {})) for o in observaciones} != identidades_crudas:
        errores.append("Las observaciones del informe no coinciden con los eventos crudos preservados")
    ids = [x.get("id") for x in filas]
    if any(not isinstance(x, str) or not x for x in ids) or len(set(ids)) != len(ids):
        errores.append("Identificadores de registros vacíos o duplicados")
    por_obs = {}
    externas_observadas = set()
    for obs in observaciones:
        ident = obs.get("observacion_id")
        etiqueta = "Observación " + str(ident)
        if not ident or ident in por_obs:
            errores.append(etiqueta + ": ID vacío o duplicado")
        por_obs[ident] = obs
        _evidencias(obs, inventariadas, errores, etiqueta)
        _integridad_remota(raiz, obs, inventariadas, errores, etiqueta, originales_externos, externas_observadas)
        for utc, local in (("fecha_observacion_utc", "fecha_observacion_local"),
                           ("fecha_captura_utc", "fecha_captura_local"),
                           ("fecha_consulta_snapshot_utc", "fecha_consulta_snapshot_local")):
            _par_fechas(obs, utc, local, errores, etiqueta)
        metodo, accesible = obs.get("metodo"), obs.get("contenido_accesible")
        cruda = obs.get("entrada_cruda", {})
        if ident != hashlib.sha256(identidad(cruda).encode("utf-8")).hexdigest()[:20]:
            errores.append(etiqueta + ": identidad distinta del evento crudo")
        accesible_crudo = cruda.get("contenido_accesible")
        accesible_crudo = "si" if accesible_crudo is True else "no" if accesible_crudo is False else (accesible_crudo or "no_comprobado")
        final_crudo = (cruda.get("url_final", "") or "") if metodo in ("navegador", "http_directo") else ""
        if metodo not in ("navegador", "http_directo"):
            accesible_crudo = "no_comprobado"
        if metodo != cruda.get("metodo", "navegador") or obs.get("url_final", "") != final_crudo or accesible != accesible_crudo:
            errores.append(etiqueta + ": reproducción no respaldada por la observación cruda")
        if obs.get("fecha_observacion_utc", "") != fecha_local(cruda.get("consultado_utc", ""))[0]:
            errores.append(etiqueta + ": fecha de observación distinta del evento crudo")
        if metodo not in ("navegador", "http_directo", "availability_api", "save_page_now"):
            errores.append(etiqueta + ": método inválido")
        if accesible not in ("si", "no", "no_comprobado"):
            errores.append(etiqueta + ": accesibilidad inválida")
        if metodo not in ("navegador", "http_directo") and (obs.get("url_final") or obs.get("fecha_captura_utc") or accesible != "no_comprobado"):
            errores.append(etiqueta + ": disponibilidad/guardado no demuestra reproducción")
        captura = obs.get("fecha_captura_utc", "")
        if captura:
            if metodo not in ("navegador", "http_directo") or accesible != "si" or not obs.get("url_final") or not obs.get("fecha_observacion_utc"):
                errores.append(etiqueta + ": captura atribuida sin contenido accesible observado")
            esperada = fecha_captura(obs.get("url_final", ""))
            explicita = obs.get("entrada_cruda", {}).get("fecha_captura_servida_utc", "")
            if captura != (esperada or explicita):
                errores.append(etiqueta + ": fecha de captura no corresponde a URL final observada")
        elif accesible != "si" and obs.get("fecha_captura_local"):
            errores.append(etiqueta + ": captura local sin reproducción accesible")
    fuentes = {x["id"]: x for x in _leer(raiz / "fuentes.json").get("fuentes", [])}
    for fila in filas:
        etiqueta = "Registro " + str(fila.get("id"))
        _evidencias(fila, inventariadas, errores, etiqueta)
        asociadas = []
        for ident in fila.get("observaciones_ids", []):
            obs = por_obs.get(ident)
            if obs is None or fila["id"] not in obs.get("ids", []):
                errores.append(etiqueta + ": observación ausente/no asociada: " + str(ident))
            else:
                asociadas.append(obs)
        reproducciones = [o for o in asociadas if o.get("metodo") in ("navegador", "http_directo") and o.get("url_snapshot_solicitada")
            and (o.get("url_final") or o.get("contenido_accesible") != "no_comprobado")]
        ultima = reproducciones[-1] if reproducciones else {}
        for campo, defecto in (("url_final", ""), ("fecha_captura_utc", ""), ("fecha_captura_local", ""),
            ("fecha_consulta_snapshot_utc", ""), ("fecha_consulta_snapshot_local", ""), ("contenido_accesible", "no_comprobado")):
            if fila.get(campo) != ultima.get(campo, defecto):
                errores.append(etiqueta + ": " + campo + " no coincide con la reproducción observada")
        if fila.get("metodo_consulta_snapshot", "") != ultima.get("metodo", ""):
            errores.append(etiqueta + ": método de reproducción incoherente")
        for campo, desconocido in (("my_web_archives", "no_comprobado"), ("confirmacion_servicio", "no_comprobado")):
            valores = [o[campo] for o in asociadas if o.get(campo, desconocido) != desconocido]
            if fila.get(campo) != (valores[-1] if valores else desconocido):
                errores.append(etiqueta + ": " + campo + " no corresponde a una comprobación independiente")
        for utc, local in (("fecha_captura_utc", "fecha_captura_local"),
                           ("fecha_consulta_snapshot_utc", "fecha_consulta_snapshot_local"),
                           ("fecha_consulta_original_utc", "fecha_consulta_original_local"),
                           ("fecha_consulta_my_web_archives_utc", "fecha_consulta_my_web_archives_local")):
            _par_fechas(fila, utc, local, errores, etiqueta)
        fecha = fila.get("fecha_consulta_original", "")
        precision = fila.get("precision_consulta_original")
        if not fecha:
            if precision != "desconocida" or fila.get("fecha_consulta_original_utc") or fila.get("fecha_consulta_original_local"):
                errores.append(etiqueta + ": se inventó precisión para una fecha desconocida")
        elif not fila.get("fuente_fecha_consulta_original"):
            errores.append(etiqueta + ": fecha original sin procedencia")
        elif len(fecha) == 10:
            datetime.strptime(fecha, "%Y-%m-%d")
            if precision != "dia" or fila.get("fecha_consulta_original_utc") or fila.get("fecha_consulta_original_local"):
                errores.append(etiqueta + ": fecha de día sin precisión conservada")
        elif precision != "instante" or fecha != fila.get("fecha_consulta_original_utc"):
            errores.append(etiqueta + ": instante original incoherente")
        hashes = [o for o in asociadas if o.get("verificacion_bytes_remotos") is True
            and fila.get("url_final") and clave_url(o.get("url_final")) == clave_url(fila["url_final"])]
        remota = hashes[-1] if hashes else {}
        for campo, defecto in (("verificacion_bytes_remotos", False), ("bytes_remotos", ""), ("sha256_remoto", "")):
            if fila.get(campo) != remota.get(campo, defecto):
                errores.append(etiqueta + ": afirmación de hash remoto sin evidencia de descarga")
        originales = [fuentes[x] for x in fila.get("fuentes", []) if x in fuentes]
        coincide = ""
        if remota and len(originales) == 1:
            coincide = (fila.get("bytes_remotos"), fila.get("sha256_remoto")) == (originales[0]["bytes"], originales[0]["sha256"])
        if fila.get("coincide_original") != coincide:
            errores.append(etiqueta + ": comparación remota con el original incoherente")
    with tabla.open(encoding="utf-8-sig", newline="") as entrada:
        lector = csv.DictReader(entrada)
        csv_filas = list(lector)
        if lector.fieldnames != CSV_CAMPOS:
            errores.append("Cabecera CSV distinta del esquema de revisión")
    esperadas = [{k: (" | ".join(f[k]) if isinstance(f[k], list) else str(f[k])) for k in CSV_CAMPOS} for f in filas]
    if csv_filas != esperadas:
        errores.append("CSV de revisión no coincide con los registros JSON")
    binarias = {}
    for f in filas:
        if f.get("url_snapshot_solicitada", "").lower().endswith((".csv", ".zip")):
            binarias.setdefault(clave_url(f["url_snapshot_solicitada"]), []).append(f)
    pendientes = {
        "guardados_nuevos": sum(not f.get("url_snapshot_solicitada") and f.get("confirmacion_servicio") != "confirmado" for f in filas),
        "integridad_binaria_remota": sum(not any(f.get("verificacion_bytes_remotos") for f in grupo) for grupo in binarias.values()),
        "comprobacion_my_web_archives": sum(f.get("my_web_archives") == "no_comprobado" for f in filas),
        "ausencias_my_web_archives": sum(f.get("my_web_archives") == "ausente" for f in filas),
    }
    return errores, {"cantidad_registros": len(filas), "cantidad_observaciones": len(observaciones),
        "cantidad_snapshots_binarios_unicos": len(binarias), "pendientes_auditoria": pendientes,
        "filas_con_bytes_externos_no_recalculados": sorted(externas_observadas),
        "completo": not errores and not externas_observadas and not any(pendientes[k] for k in ("guardados_nuevos", "integridad_binaria_remota", "comprobacion_my_web_archives"))}


def generar_manifiesto(raiz, revision=REVISION):
    raiz = Path(raiz).resolve()
    informe, tabla, nombre, _ = rutas_revision(revision)
    rutas = _archivos_revision(raiz, revision)
    errores, _ = verificar_datos(raiz, _leer(raiz / informe), raiz / tabla, rutas, revision)
    if errores:
        raise ErrorCorpus("No se sella una revisión incoherente: " + "; ".join(errores))
    _validar_crudos(raiz, rutas, revision)
    archivos = []
    for relativa in sorted(rutas):
        tam, sha = bytes_sha256(_ruta_revision(raiz, relativa, revision))
        if tam > LIMITE_BYTES:
            raise ErrorCorpus("Archivo de revisión excede 20,000,000 bytes: " + relativa)
        archivos.append({"ruta": relativa, "bytes": tam, "sha256": sha})
    manifiesto = {"version_esquema": 1, "revision": revision,
        "alcance": "Registros, evidencias JSON/JSONL y descargas ZIP/CSV verificadas; sin perfil ni capturas JPG",
        "archivos": archivos, "cantidad_archivos": len(archivos),
        "bytes_totales": sum(x["bytes"] for x in archivos)}
    escribir_json(raiz / nombre, manifiesto)
    return manifiesto


def verificar_revision(raiz, revision=REVISION, originales_externos=frozenset()):
    raiz = Path(raiz).resolve()
    informe, tabla, nombre, _ = rutas_revision(revision)
    resultado = {"integridad": "no_incluida", "errores": [], "cantidad_archivos": 0, "bytes_verificados": 0,
        "cantidad_registros": 0, "pendientes_auditoria": {}, "completo": True}
    if not (raiz / nombre).exists():
        return resultado
    errores = resultado["errores"]
    try:
        manifiesto = _leer(raiz / nombre)
        if manifiesto.get("version_esquema") != 1 or manifiesto.get("revision") != revision:
            raise ErrorCorpus("Esquema/revisión del inventario de auditoría inválido")
        rutas = set()
        registros = manifiesto["archivos"]
        for archivo in registros:
            relativa = archivo.get("ruta")
            if not _permitida(relativa, revision) or relativa in rutas:
                raise ErrorCorpus("Ruta de auditoría no permitida/duplicada: " + str(relativa))
            rutas.add(relativa)
            tam, sha = bytes_sha256(_ruta_revision(raiz, relativa, revision))
            if type(archivo.get("bytes")) is not int or not 0 <= archivo["bytes"] <= LIMITE_BYTES or not SHA_VALIDO.fullmatch(archivo.get("sha256", "")):
                errores.append("Identidad de archivo de auditoría inválida: " + relativa)
            if (tam, sha) != (archivo.get("bytes"), archivo.get("sha256")):
                errores.append("Bytes/SHA-256 de auditoría no coinciden: " + relativa)
            else:
                resultado["cantidad_archivos"] += 1
                resultado["bytes_verificados"] += tam
        if rutas != _archivos_revision(raiz, revision):
            errores.append("Archivos de auditoría ausentes o sin inventariar")
        _validar_crudos(raiz, rutas, revision)
        if manifiesto.get("cantidad_archivos") != len(registros) or manifiesto.get("bytes_totales") != sum(x["bytes"] for x in registros):
            errores.append("Totales del inventario de auditoría incoherentes")
        problemas, resumen = verificar_datos(raiz, _leer(raiz / informe), raiz / tabla, rutas, revision, originales_externos)
        errores.extend(problemas)
        resultado.update(resumen)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        errores.append("Revisión de snapshots: " + str(exc))
    resultado["integridad"] = ("error" if errores else "verificada_parcial"
                               if resultado.get("filas_con_bytes_externos_no_recalculados") else "verificada")
    if errores:
        resultado["completo"] = False
    return resultado


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--revision", default=REVISION)
    parser.add_argument("--generar-manifiesto", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.generar_manifiesto:
            generar_manifiesto(args.corpus, args.revision)
        resultado = verificar_revision(args.corpus, args.revision)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        parser.exit(1, "ERROR: " + str(exc) + "\n")
    print(json.dumps(resultado, ensure_ascii=False, indent=2) if args.json else
        "Revisión de snapshots: {}; archivos: {}; pendientes: {}".format(
            resultado["integridad"], resultado["cantidad_archivos"], resultado["pendientes_auditoria"]))
    return int(resultado["integridad"] == "error")


if __name__ == "__main__":
    raise SystemExit(main())
