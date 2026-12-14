"""Combina observaciones auditadas de Wayback sin consultar la red.

Uso: py -3.12 corpus/herramientas/registrar_revision_snapshots.py
  --observaciones corpus/evidencias/revision_20261114/observaciones.jsonl

Una observación JSON/JSONL usa ``ids`` (o ``id``),
``url_snapshot_solicitada``, ``url_final``, ``consultado_utc``, ``metodo``
(navegador, http_directo, availability_api o save_page_now), ``confirmacion_servicio``
(confirmado/fallido/no_comprobado), ``contenido_accesible`` (si/no/no_comprobado
o true/false/null), ``my_web_archives`` (presente/ausente/no_comprobado),
``evidencias_locales`` (rutas), y ``nota``. Los intentos sin captura pueden
añadir ``url_original``, ``fuentes`` y ``editor``. Los campos desconocidos se
conservan en ``entrada_cruda``. Un resultado de navegador o HTTP directo permite atribuir
una URL efectivamente abierta y su fecha; una respuesta API nunca lo permite.
``confirmacion_servicio`` describe únicamente un evento save_page_now de esta
revisión. ``confirmacion_servicio_antecedente`` conserva por separado el estado
histórico (confirmado, existente, fallido o no_comprobado); existente indica
disponibilidad previa y no acredita que esta revisión haya guardado la página.

La verificación de bytes remotos exige ``integridad_remota`` con
``archivo_local_externo``, ``bytes``, ``sha256``, ``coincide_original`` y
``verificado_utc``. Se vuelve a calcular el hash de esa descarga real observada
en el navegador o por HTTP directo. No se usan los hashes del corpus local como sustituto. No modifica wayback.json,
el catálogo ni los archivos observados. Una ejecución posterior conserva las
observaciones e historial de la revisión anterior, incluso si la entrada nueva
contiene sólo el último lote.
"""

from __future__ import annotations

import argparse
import copy
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from corpus_lib import ErrorCorpus, escribir_bytes_atomico

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python 3.7/3.8 con dependencia opcional instalada.
    try:
        from backports.zoneinfo import ZoneInfo
    except ImportError:
        ZoneInfo = None

ZONA = "America/Mexico_City"
NO_COMPROBADO = "no_comprobado"
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CAPTURA = re.compile(r"^/web/(\d{14})(?:[a-z_]+)?/", re.I)
CSV_CAMPOS = [
    "id", "fuentes", "editor", "url_original", "fecha_consulta_original",
    "fecha_consulta_original_utc", "fecha_consulta_original_local",
    "precision_consulta_original", "fuente_fecha_consulta_original", "resultado_consulta_original",
    "url_snapshot_solicitada", "url_final", "fecha_captura_utc",
    "fecha_captura_local", "fecha_consulta_snapshot_utc",
    "fecha_consulta_snapshot_local", "metodo_consulta_snapshot",
    "confirmacion_servicio", "confirmacion_servicio_antecedente", "contenido_accesible", "resultado_reproduccion", "my_web_archives",
    "fecha_consulta_my_web_archives_utc", "fecha_consulta_my_web_archives_local",
    "verificacion_bytes_remotos", "bytes_remotos", "sha256_remoto", "coincide_original",
    "evidencias_locales", "observaciones_ids", "notas",
]


def leer_json(ruta, defecto=None):
    if not ruta.exists():
        return copy.deepcopy(defecto)
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def canonico(valor):
    return json.dumps(valor, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def instante(valor):
    """Acepta sólo instantes explícitos con zona, nunca inventa medianoche."""
    if not valor:
        return None
    if not isinstance(valor, str) or FECHA.fullmatch(valor):
        raise ErrorCorpus("Se esperaba un instante con zona horaria: {!r}".format(valor))
    try:
        resultado = datetime.fromisoformat(valor.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ErrorCorpus("Instante inválido: {!r}".format(valor)) from exc
    if resultado.utcoffset() is None:
        raise ErrorCorpus("El instante carece de zona horaria: " + valor)
    return resultado.astimezone(timezone.utc)


def fecha_local(valor):
    if not valor:
        return "", "", ""
    momento = instante(valor)
    zona = None
    if ZoneInfo is not None:
        try:
            zona = ZoneInfo(ZONA)
        except (KeyError, OSError):
            pass
    metodo = "zoneinfo"
    if zona is None:
        # La Ciudad de México dejó el horario estacional en 2022. Este fallback
        # se limita al periodo posterior y nunca reinterpreta capturas antiguas.
        if momento < datetime(2023, 1, 1, tzinfo=timezone.utc):
            raise ErrorCorpus("Instale tzdata/backports.zoneinfo para fechas anteriores a 2023")
        zona = timezone(timedelta(hours=-6))
        metodo = "UTC-06:00_fijo_desde_2023_sin_tzdata"
    utc = momento.isoformat().replace("+00:00", "Z")
    return utc, momento.astimezone(zona).isoformat(), metodo


def fecha_captura(url):
    """Fecha de la URL final observada; jamás de la URL solicitada."""
    if not url:
        return ""
    partes = urlsplit(url)
    if partes.hostname not in ("web.archive.org", "www.web.archive.org"):
        return ""
    coincidencia = CAPTURA.match(partes.path)
    if not coincidencia:
        return ""
    try:
        momento = datetime.strptime(coincidencia[1], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise ErrorCorpus("Fecha inválida en la URL final: " + url) from exc
    return momento.isoformat().replace("+00:00", "Z")


def clave_url(url):
    """El esquema HTTP/HTTPS del visor no crea una captura distinta."""
    if not url:
        return ""
    partes = urlsplit(url)
    if partes.hostname == "web.archive.org":
        return "web.archive.org" + partes.path + ("?" + partes.query if partes.query else "")
    return url


def lista(valor):
    if valor is None or valor == "":
        return []
    return valor if isinstance(valor, list) else [valor]


def agregar_unico(destino, valor):
    if valor not in destino:
        destino.append(copy.deepcopy(valor))


def cargar_observaciones(rutas):
    entradas = []
    for ruta in rutas:
        if not ruta.exists():
            raise ErrorCorpus("No existe el archivo de observaciones: " + str(ruta))
        contenido = ruta.read_text(encoding="utf-8-sig").strip()
        if not contenido:
            continue
        try:
            documento = json.loads(contenido)
        except json.JSONDecodeError:
            documento = [json.loads(linea) for linea in contenido.splitlines() if linea.strip()]
        if isinstance(documento, dict):
            documento = documento.get("observaciones", [documento])
        if not isinstance(documento, list) or not all(isinstance(x, dict) for x in documento):
            raise ErrorCorpus("Las observaciones deben ser objetos JSON: " + str(ruta))
        entradas.extend(documento)
    return entradas


def estado(valor, permitidos, nombre):
    if valor is None or valor == "":
        return NO_COMPROBADO
    if valor not in permitidos:
        raise ErrorCorpus("Estado {} inválido: {!r}".format(nombre, valor))
    return valor


def normalizar_observacion(entrada, corpus):
    cruda = copy.deepcopy(entrada)
    ids = lista(cruda.get("ids", cruda.get("id")))
    if not all(isinstance(x, str) and x for x in ids):
        raise ErrorCorpus("Cada observación debe usar identificadores no vacíos")
    solicitada = cruda.get("url_snapshot_solicitada", "") or ""
    metodo = cruda.get("metodo", "navegador")
    if metodo not in ("navegador", "http_directo", "availability_api", "save_page_now"):
        raise ErrorCorpus("Método de consulta no reconocido: " + str(metodo))
    consulta_utc, consulta_local, metodo_zona = fecha_local(cruda.get("consultado_utc", ""))
    accesible = cruda.get("contenido_accesible")
    if accesible is True:
        accesible = "si"
    elif accesible is False:
        accesible = "no"
    accesible = estado(accesible, ("si", "no", NO_COMPROBADO), "contenido_accesible")
    # La API puede anunciar disponibilidad, pero no demuestra una reproducción.
    final = (cruda.get("url_final", "") or "") if metodo in ("navegador", "http_directo") else ""
    if metodo not in ("navegador", "http_directo"):
        accesible = NO_COMPROBADO
    if (final or accesible != NO_COMPROBADO) and not consulta_utc:
        raise ErrorCorpus("Una reproducción observada necesita consultado_utc")
    captura = fecha_captura(final) if accesible == "si" else ""
    captura_explicita = cruda.get("fecha_captura_servida_utc", "") or ""
    if captura_explicita:
        if metodo not in ("navegador", "http_directo") or not final or not consulta_utc:
            raise ErrorCorpus("Una fecha de captura servida necesita una reproducción observada")
        explicita_utc = fecha_local(captura_explicita)[0]
        if captura and explicita_utc != captura:
            raise ErrorCorpus("La fecha servida contradice la URL final observada")
        captura = explicita_utc
    captura_utc, captura_local, zona_captura = fecha_local(captura)
    evidencias = lista(cruda.get("evidencias_locales", cruda.get("evidencia_local")))
    if not all(isinstance(x, str) for x in evidencias):
        raise ErrorCorpus("evidencias_locales debe ser una lista de rutas")
    verificado, cantidad, sha, coincide = False, "", "", ""
    integridad = cruda.get("integridad_remota", {})
    if integridad:
        archivo = Path(integridad.get("archivo_local_externo", ""))
        if (metodo not in ("navegador", "http_directo") or not consulta_utc or not final
                or not integridad.get("verificado_utc") or not archivo.is_absolute()
                or not archivo.is_file()):
            raise ErrorCorpus("La integridad remota necesita la descarga real y su fecha de comprobación")
        instante(integridad["verificado_utc"])
        hash_real, bytes_reales = hashlib.sha256(), 0
        with archivo.open("rb") as entrada_archivo:
            for bloque in iter(lambda: entrada_archivo.read(1024 * 1024), b""):
                hash_real.update(bloque)
                bytes_reales += len(bloque)
        cantidad, sha = bytes_reales, hash_real.hexdigest()
        if cantidad != integridad.get("bytes") or sha != integridad.get("sha256", "").lower():
            raise ErrorCorpus("El archivo descargado no coincide con los bytes/SHA declarados")
        verificado = True
        coincide = integridad.get("coincide_original", "")
    identidad = {k: v for k, v in cruda.items() if k not in ("id", "ids", "fuentes", "editor", "url_original")}
    return {
        "observacion_id": hashlib.sha256(canonico(identidad).encode("utf-8")).hexdigest()[:20],
        "ids": ids, "url_snapshot_solicitada": solicitada, "url_final": final,
        "fecha_captura_utc": captura_utc, "fecha_captura_local": captura_local,
        "fecha_observacion_utc": consulta_utc, "fecha_observacion_local": consulta_local,
        "fecha_consulta_snapshot_utc": consulta_utc if metodo in ("navegador", "http_directo") and solicitada else "",
        "fecha_consulta_snapshot_local": consulta_local if metodo in ("navegador", "http_directo") and solicitada else "", "metodo": metodo,
        "metodo_zona_horaria": metodo_zona or zona_captura,
        "confirmacion_servicio": estado(cruda.get("confirmacion_servicio"),
            ("confirmado", "fallido", NO_COMPROBADO), "confirmacion_servicio")
                if metodo == "save_page_now" else NO_COMPROBADO,
        "contenido_accesible": accesible,
        "my_web_archives": estado(cruda.get("my_web_archives"),
            ("presente", "ausente", NO_COMPROBADO), "my_web_archives"),
        "verificacion_bytes_remotos": verificado, "bytes_remotos": cantidad,
        "sha256_remoto": sha, "coincide_original": coincide, "evidencias_locales": evidencias,
        "resultado": cruda.get("resultado", ""), "error_servicio": cruda.get("error_servicio", ""),
        "opciones_guardado": copy.deepcopy(cruda.get("opciones_guardado", {})),
        "nota": cruda.get("nota", ""), "entrada_cruda": cruda,
    }


def consulta_original(registro, fuentes, procedencia, descargas):
    """Usa evidencia de la URL original exacta, con fragmentos ignorados."""
    url = registro.get("url_solicitada", "") or ""
    if registro.get("fecha_consulta_original") and registro.get("fuente_fecha_consulta_original"):
        return (registro["fecha_consulta_original"], registro["fuente_fecha_consulta_original"],
            registro.get("resultado_consulta_original", NO_COMPROBADO))
    sin_fragmento = lambda valor: (valor or "").split("#", 1)[0]
    for pagina in procedencia:
        if sin_fragmento(pagina.get("url")) == sin_fragmento(url) and pagina.get("fecha_captura_utc"):
            return pagina["fecha_captura_utc"], "procedencia_web.json#" + pagina.get("id", ""), "accesible"
    for descarga in descargas:
        resultado = descarga.get("resultado_final", {})
        urls = (resultado.get("url"), resultado.get("url_manifiesto"), resultado.get("url_recuperacion"))
        if (url in urls and url and resultado.get("estado", "").startswith("verificado_descargado")
                and resultado.get("fecha_utc")):
            # La recuperación alternativa no demuestra acceso al enlace antiguo fallido.
            if (resultado.get("url_recuperacion") and url == resultado.get("url_manifiesto")
                    and url != resultado["url_recuperacion"]):
                continue
            return resultado["fecha_utc"], "evidencias/descargas_originales.json#" + descarga.get("id", ""), "accesible"
    for descarga in descargas:
        for indice, intento in enumerate(descarga.get("intentos_previos", [])):
            if intento.get("url") == url and intento.get("fecha_utc"):
                fallo = bool(intento.get("error") or intento.get("curl_exit_code", 0))
                return (intento["fecha_utc"], "evidencias/descargas_originales.json#" +
                    descarga.get("id", "") + ".intentos_previos[{}]".format(indice),
                    "fallido" if fallo else NO_COMPROBADO)
    return "", "", NO_COMPROBADO


def construir_revision(corpus, entradas, anterior=None, revision="2026-11-14"):
    anterior = anterior or {}
    wayback = leer_json(corpus / "wayback.json", {"registros": []})
    catalogo = leer_json(corpus / "catalogo.json", {"fuentes": []})
    manifiesto = leer_json(corpus / "fuentes.json", {"fuentes": []})
    fuentes = {x["id"]: x for x in manifiesto.get("fuentes", [])}
    fuentes.update({x["id"]: x for x in catalogo.get("fuentes", [])})
    procedencia = leer_json(corpus / "procedencia_web.json", {"registros": []}).get("registros", [])
    descargas = leer_json(corpus / "evidencias/descargas_originales.json", {"fuentes": []}).get("fuentes", [])
    registros, historias = {}, {}
    for previo in anterior.get("registros", []):
        historias[previo["id"]] = copy.deepcopy(previo.get("historial_antecedente", []))
        registros[previo["id"]] = (copy.deepcopy(historias[previo["id"]][-1]) if historias[previo["id"]] else
            {"id": previo["id"], "fuentes": previo.get("fuentes", []),
                "url_solicitada": previo.get("url_original", ""),
                "url_permanente": previo.get("url_snapshot_solicitada", ""), "editor": previo.get("editor", "")})
    for registro in wayback.get("registros", []):
        registros[registro["id"]] = copy.deepcopy(registro)
        agregar_unico(historias.setdefault(registro["id"], []), registro)
    crudas = []
    for observacion in anterior.get("observaciones", []):
        cruda = copy.deepcopy(observacion["entrada_cruda"])
        crudas.append((cruda, observacion.get("ids", []), False))
    crudas.extend((entrada, [], True) for entrada in entradas)
    observaciones = {}
    nuevas_vistas = set()
    for cruda, ids_anteriores, es_nueva in crudas:
        observacion = normalizar_observacion(cruda, corpus)
        for ident in ids_anteriores:
            agregar_unico(observacion["ids"], ident)
        identificador = observacion["observacion_id"]
        if identificador in observaciones:
            for ident in observacion["ids"]:
                agregar_unico(observaciones[identificador]["ids"], ident)
            if es_nueva and identificador not in nuevas_vistas:
                # El original de entrada conserva exactamente sus campos. Las
                # asociaciones automáticas de IDs se guardan fuera del crudo.
                observaciones[identificador]["entrada_cruda"] = copy.deepcopy(cruda)
            if es_nueva:
                # El orden del log es la autoridad entre lecturas con la misma
                # hora observada: una corrección posterior conserva esa hora.
                # Mover la entrada también repara revisiones previas ordenadas
                # por hash, sin alterar ni el crudo ni los instantes auditados.
                observaciones[identificador] = observaciones.pop(identificador)
        else:
            observaciones[identificador] = observacion
        if es_nueva:
            nuevas_vistas.add(identificador)
        for ident in observacion["ids"]:
            if ident not in registros:
                registros[ident] = {"id": ident, "fuentes": lista(cruda.get("fuentes")),
                    "url_solicitada": cruda.get("url_original", ""),
                    "url_permanente": cruda.get("url_snapshot_solicitada", ""),
                    "editor": cruda.get("editor", "")}
    ordenadas = sorted(observaciones.values(), key=lambda x:
        instante(x["fecha_observacion_utc"]) or datetime.min.replace(tzinfo=timezone.utc))
    salida = []
    for ident, registro in registros.items():
        solicitada = registro.get("url_permanente", "") or ""
        asociadas = [x for x in ordenadas if ident in x["ids"] or
            (solicitada and clave_url(x["url_snapshot_solicitada"]) == clave_url(solicitada))]
        for observacion in asociadas:
            agregar_unico(observacion["ids"], ident)
        reproducciones = [x for x in asociadas if x["metodo"] in ("navegador", "http_directo") and x["url_snapshot_solicitada"]
            and (x["url_final"] or x["contenido_accesible"] != NO_COMPROBADO)]
        ultima = reproducciones[-1] if reproducciones else {}
        membresias = [x for x in asociadas if x["my_web_archives"] != NO_COMPROBADO]
        ultima_membresia = membresias[-1] if membresias else {}
        def ultimo_campo(campo, desconocido=NO_COMPROBADO):
            valores = [x[campo] for x in asociadas if x.get(campo, desconocido) != desconocido]
            return valores[-1] if valores else desconocido
        hashes = [x for x in asociadas if x["verificacion_bytes_remotos"]
            and ultima.get("url_final") and clave_url(x["url_final"]) == clave_url(ultima["url_final"])]
        hash_final = hashes[-1] if hashes else {}
        fecha, fuente_fecha, resultado_original = consulta_original(registro, fuentes, procedencia, descargas)
        fecha_utc, fecha_cdmx = "", ""
        precision = "desconocida"
        if fecha and FECHA.fullmatch(fecha):
            datetime.strptime(fecha, "%Y-%m-%d")
            precision = "dia"
        elif fecha:
            fecha_utc, fecha_cdmx, _ = fecha_local(fecha)
            fecha, precision = fecha_utc, "instante"
        editores = []
        for fuente in registro.get("fuentes", []):
            editor = fuentes.get(fuente, {}).get("editor")
            if editor:
                agregar_unico(editores, editor)
        originales = [fuentes[x] for x in registro.get("fuentes", []) if x in fuentes
            and fuentes[x].get("sha256") and isinstance(fuentes[x].get("bytes"), int)]
        coincide_original = ""
        if hash_final and len(originales) == 1:
            coincide_original = (hash_final["bytes_remotos"] == originales[0]["bytes"]
                and hash_final["sha256_remoto"] == originales[0]["sha256"].lower())
        estado_previo = registro.get("estado", "")
        confirmacion_previa = NO_COMPROBADO
        if estado_previo == "nuevo_confirmado":
            confirmacion_previa = "confirmado"
        elif estado_previo == "existente":
            confirmacion_previa = "existente"
        elif "HTTP status=503" in registro.get("nota", "") or "HTTP503" in registro.get("nota", ""):
            confirmacion_previa = "fallido"
        fila = {
            "id": ident, "fuentes": registro.get("fuentes", []),
            "editor": registro.get("editor") or "; ".join(editores),
            "url_original": registro.get("url_solicitada", "") or "",
            "fecha_consulta_original": fecha, "fecha_consulta_original_utc": fecha_utc,
            "fecha_consulta_original_local": fecha_cdmx, "precision_consulta_original": precision,
            "fuente_fecha_consulta_original": fuente_fecha,
            "resultado_consulta_original": resultado_original,
            "url_snapshot_solicitada": ultima.get("url_snapshot_solicitada") or solicitada,
            "url_final": ultima.get("url_final", ""),
            "fecha_captura_utc": ultima.get("fecha_captura_utc", ""),
            "fecha_captura_local": ultima.get("fecha_captura_local", ""),
            "fecha_consulta_snapshot_utc": ultima.get("fecha_consulta_snapshot_utc", ""),
            "fecha_consulta_snapshot_local": ultima.get("fecha_consulta_snapshot_local", ""),
            "metodo_consulta_snapshot": ultima.get("metodo", ""),
            "confirmacion_servicio": ultimo_campo("confirmacion_servicio"),
            "confirmacion_servicio_antecedente": confirmacion_previa,
            "contenido_accesible": ultima.get("contenido_accesible", NO_COMPROBADO),
            "my_web_archives": ultimo_campo("my_web_archives"),
            "fecha_consulta_my_web_archives_utc": ultima_membresia.get("fecha_observacion_utc", ""),
            "fecha_consulta_my_web_archives_local": ultima_membresia.get("fecha_observacion_local", ""),
            "resultado_reproduccion": ultima.get("resultado", ""),
            "verificacion_bytes_remotos": hash_final.get("verificacion_bytes_remotos", False),
            "bytes_remotos": hash_final.get("bytes_remotos", ""),
            "sha256_remoto": hash_final.get("sha256_remoto", ""),
            "coincide_original": coincide_original,
            "evidencias_locales": [], "observaciones_ids": [x["observacion_id"] for x in asociadas],
            "notas": [], "historial_antecedente": historias.get(ident, []),
            "historial_revision": [{"observacion_id": x["observacion_id"], "metodo": x["metodo"],
                "consultado_utc": x["fecha_observacion_utc"], "confirmacion_servicio": x["confirmacion_servicio"],
                "resultado": x["resultado"], "error_servicio": x["error_servicio"]} for x in asociadas],
            "antecedente_manifiesto": {"fecha_consulta": manifiesto.get("consultado", ""),
                "fuente": "fuentes.json.consultado", "alcance": "antecedente; no acredita consulta nueva"},
        }
        for observacion in asociadas:
            for evidencia in observacion["evidencias_locales"]:
                agregar_unico(fila["evidencias_locales"], evidencia)
            if observacion["nota"]:
                agregar_unico(fila["notas"], observacion["nota"])
            if observacion["resultado"]:
                agregar_unico(fila["notas"], observacion["resultado"])
        salida.append(fila)
    return {"version_esquema": 1, "revision": revision, "zona_horaria": ZONA,
        "alcance": "Revisión auditada; disponibilidad API, confirmación de guardado, reproducción y hash son comprobaciones independientes",
        "observaciones": ordenadas, "registros": salida}


def registrar(corpus, rutas_observaciones, salida_json=None, salida_csv=None, revision="2026-11-14"):
    corpus = Path(corpus).resolve()
    sufijo = revision.replace("-", "")
    salida_json = Path(salida_json) if salida_json else corpus / ("revision_snapshots_" + sufijo + ".json")
    salida_csv = Path(salida_csv) if salida_csv else salida_json.with_suffix(".csv")
    if salida_json.resolve() == salida_csv.resolve():
        raise ErrorCorpus("Los destinos JSON y CSV deben ser distintos")
    if any(Path(x).resolve() in (salida_json.resolve(), salida_csv.resolve()) for x in rutas_observaciones):
        raise ErrorCorpus("El destino no puede reemplazar las observaciones auditadas")
    for protegida in ("wayback.json", "catalogo.json", "fuentes.json", "procedencia_web.json"):
        if salida_json.resolve() == (corpus / protegida).resolve() or salida_csv.resolve() == (corpus / protegida).resolve():
            raise ErrorCorpus("El destino no puede reemplazar un registro histórico: " + protegida)
    resultado = construir_revision(corpus, cargar_observaciones([Path(x) for x in rutas_observaciones]),
        leer_json(salida_json, {}), revision)
    texto_csv = io.StringIO(newline="")
    escritor = csv.DictWriter(texto_csv, fieldnames=CSV_CAMPOS, lineterminator="\n")
    escritor.writeheader()
    for fila in resultado["registros"]:
        escritor.writerow({k: (" | ".join(fila[k]) if isinstance(fila[k], list) else fila[k]) for k in CSV_CAMPOS})
    salida_json.parent.mkdir(parents=True, exist_ok=True)
    salida_csv.parent.mkdir(parents=True, exist_ok=True)
    escribir_bytes_atomico(salida_json, (json.dumps(resultado, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    escribir_bytes_atomico(salida_csv, texto_csv.getvalue().encode("utf-8-sig"))
    return resultado


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--corpus", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--observaciones", type=Path, action="append", help="JSON o JSONL auditado; puede repetirse")
    parser.add_argument("--salida-json", type=Path)
    parser.add_argument("--salida-csv", type=Path)
    parser.add_argument("--revision", default="2026-11-14")
    args = parser.parse_args()
    rutas = args.observaciones or [args.corpus / "evidencias/revision_20261114/observaciones.jsonl"]
    try:
        resultado = registrar(args.corpus, rutas, args.salida_json, args.salida_csv, args.revision)
    except (ErrorCorpus, ValueError, OSError) as exc:
        parser.exit(1, "Error: {}\n".format(exc))
    print("Revisión: {} registros, {} observaciones únicas".format(len(resultado["registros"]), len(resultado["observaciones"])))


if __name__ == "__main__":
    main()
