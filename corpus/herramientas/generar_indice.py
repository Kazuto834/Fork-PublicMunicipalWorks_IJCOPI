#!/usr/bin/env python3
"""Genera INDICE.md e index.html desde el catalogo local, sin dependencias ni red.

Uso: python corpus/herramientas/generar_indice.py --corpus corpus
El HTML incluye sus estilos y buscador; puede abrirse directamente como archivo.
No verifica los datos: presenta los estados declarados y enlaza su verificacion.
"""

import argparse
import html
import json
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urlsplit


ESTADOS = {
    "nuevo_confirmado": "Captura nueva confirmada",
    "nueva_confirmada": "Captura nueva confirmada",
    "existente": "Captura existente",
    "existente_confirmado": "Captura existente",
    "pendiente": "Pendiente",
    "verificado": "Verificado",
    "disponible": "Disponible",
}

REVISION_ARCHIVO = "revision_snapshots_20261114.json"
REVISION_CSV = "revision_snapshots_20261114.csv"
REVISION_MANIFIESTO = "revision_snapshots_20261114.manifiesto.json"
ESTADOS_REVISION = {
    "confirmado": "Confirmado",
    "existente": "Existente",
    "fallido": "Fallido",
    "no_comprobado": "No comprobado",
    "si": "Sí",
    "no": "No",
    "presente": "Presente",
    "ausente": "Ausente",
    "accesible": "Accesible",
}


def leer_json(ruta, opcional=False):
    if opcional and not ruta.exists():
        return {}
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def texto(valor):
    return " ".join(str(valor if valor is not None else "").split())


def md(valor):
    return texto(valor).replace("|", "\\|").replace("[", "\\[").replace("]", "\\]")


def h(valor):
    return html.escape(texto(valor), quote=True)


def destino(valor):
    """Solo enlaces web o rutas relativas portables; nunca esquemas ejecutables."""
    valor = str(valor or "")
    partes = urlsplit(valor)
    if partes.scheme:
        return valor if partes.scheme.lower() in ("http", "https") else ""
    ruta = PurePosixPath(valor)
    if not valor or "\\" in valor or ruta.is_absolute() or ".." in ruta.parts:
        return ""
    return quote(valor, safe="/#?=&%:+@")


def enlace_md(etiqueta, ruta):
    url = destino(ruta)
    return "[{}](<{}>)".format(md(etiqueta), url) if url else md(etiqueta)


def enlace_html(etiqueta, ruta):
    url = destino(ruta)
    return '<a href="{}">{}</a>'.format(h(url), h(etiqueta)) if url else h(etiqueta)


def tamano(valor):
    try:
        return "{:,}".format(int(valor)).replace(",", " ")
    except (ValueError, TypeError):
        return "Sin dato"


def estado(valor):
    valor = texto(valor) or "pendiente"
    return ESTADOS.get(valor, valor.replace("_", " ").capitalize())


def metadatos(fuente):
    valor = fuente.get("metadatos") or {}
    return valor if isinstance(valor, dict) else {}


def original(fuente):
    valor = fuente.get("original") or {}
    return {
        "nombre": valor.get("nombre") or PurePosixPath(fuente.get("ruta_bronce", "")).name,
        "bytes": valor.get("bytes", fuente.get("bytes")),
        "sha256": valor.get("sha256", fuente.get("sha256", "Sin dato")),
    }


def partes(fuente):
    return sorted(fuente.get("representacion", {}).get("partes", []),
                  key=lambda item: item.get("secuencia", 0))


def evidencia(fuente):
    salida = []
    vistos = set()
    for item in fuente.get("evidencias", []) or metadatos(fuente).get("evidencias", []):
        ruta = item.get("ruta") if isinstance(item, dict) else item
        if ruta and ruta not in vistos:
            vistos.add(ruta)
            nombre = PurePosixPath(ruta).name
            etiqueta = "{} ({})".format(texto(item["tipo"]).replace("_", " "), nombre) if isinstance(item, dict) and item.get("tipo") else nombre
            salida.append((etiqueta, ruta))
    return salida


def licencia(fuente):
    valor = metadatos(fuente).get("licencia", {})
    if isinstance(valor, str):
        return valor, ""
    return valor.get("nombre", fuente.get("licencia", "Términos del editor")), valor.get("url", "")


def notas_fuente(fuente):
    meta = metadatos(fuente)
    return [texto(meta[k]) for k in ("nota", "nota_recuperacion", "nota_temporal", "recuperacion") if isinstance(meta.get(k), str) and meta[k]]


def registros_wayback(datos):
    registros = datos.get("registros", []) if isinstance(datos, dict) else []
    return registros if isinstance(registros, list) else []


def estado_revision(valor):
    return ESTADOS_REVISION.get(texto(valor), texto(valor).replace("_", " ").capitalize())


def fechas_revision(registro, prefijo, zona):
    """Presenta sólo los instantes registrados; no infiere zonas ni fechas."""
    return [(etiqueta, registro.get(prefijo + sufijo)) for etiqueta, sufijo in
            (("UTC", "_utc"), (zona, "_local")) if registro.get(prefijo + sufijo)]


def consulta_original(registro, zona):
    campos = fechas_revision(registro, "fecha_consulta_original", zona)
    if not campos and registro.get("fecha_consulta_original"):
        campos.append(("Fecha", registro["fecha_consulta_original"]))
    for etiqueta, clave in (("Precisión", "precision_consulta_original"),
                           ("Resultado", "resultado_consulta_original")):
        if registro.get(clave):
            valor = estado_revision(registro[clave]) if clave.startswith("resultado") else registro[clave]
            campos.append((etiqueta, valor))
    return campos


def integridad_remota(registro):
    campos = [("Verificación", "Comprobada" if registro.get("verificacion_bytes_remotos") is True else "No comprobada")]
    if registro.get("bytes_remotos") not in (None, ""):
        campos.append(("Bytes remotos", tamano(registro["bytes_remotos"])))
    if registro.get("sha256_remoto"):
        campos.append(("SHA-256 remoto", registro["sha256_remoto"]))
    return campos


def confirmacion_revision(registro):
    campos = [("Revisión", estado_revision(registro.get("confirmacion_servicio"))),
              ("Antecedente", estado_revision(registro.get("confirmacion_servicio_antecedente")))]
    errores = sorted({item.get("error_servicio") for item in registro.get("historial_revision", [])
                      if item.get("metodo") == "save_page_now" and item.get("error_servicio")})
    if errores:
        campos.append(("Error de guardado", ", ".join(errores)))
    return campos


def campos_md(campos):
    return "<br>".join("{}: {}".format(md(etiqueta), md(valor)) for etiqueta, valor in campos)


def campos_html(campos):
    return "".join("<small>{}: {}</small>".format(h(etiqueta), h(valor)) for etiqueta, valor in campos)


def resumen_revision(registros):
    accesibles = sum(registro.get("contenido_accesible") == "si" for registro in registros)
    verificados = sum(registro.get("verificacion_bytes_remotos") is True for registro in registros)
    return "{} filas auditadas: {} con contenido accesible, {} sin acceso comprobado y {} con bytes remotos verificados.".format(
        len(registros), accesibles, len(registros) - accesibles, verificados)


def revision_markdown(revision):
    registros = registros_wayback(revision)
    if not registros:
        return []
    zona = revision.get("zona_horaria", "America/Mexico_City")
    lineas = [
        "## Revisión auditada de snapshots — {}".format(md(revision.get("revision", ""))), "",
        "La confirmación del servicio, la apertura del contenido y la presencia en My Web Archives se comprueban por separado. Una respuesta de disponibilidad no acredita contenido abierto. Las URL finales y fechas de captura son las observadas al abrir la reproducción; los campos sin comprobar quedan vacíos. El SHA-256 local no sustituye la verificación de bytes remotos.", "",
        resumen_revision(registros), "",
        "[Registro completo y antecedentes]({}) · [Tabla CSV]({}) · [Manifiesto de verificación]({}) · [Continuidad](CONTINUIDAD.md). Las fechas locales conservan la zona {} y su desfase; una consulta original fallida es un intento, no una confirmación de acceso.".format(REVISION_ARCHIVO, REVISION_CSV, REVISION_MANIFIESTO, md(zona)), "",
        "| Fuente y URL revisada | Confirmación del servicio | Contenido accesible | URL final y captura observadas | Consulta de reproducción | Consulta original | Integridad remota | My Web Archives | Evidencias |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for registro in registros:
        fuente = "**{}**".format(md(registro.get("id", "")))
        for etiqueta, clave in (("Original", "url_original"), ("Solicitada", "url_snapshot_solicitada")):
            if registro.get(clave):
                fuente += "<br>{}: {}".format(etiqueta, enlace_md(registro[clave], registro[clave]))
        servicio = campos_md(confirmacion_revision(registro))
        contenido = md(estado_revision(registro.get("contenido_accesible")))
        if registro.get("resultado_reproduccion"):
            contenido += "<br>" + md(registro["resultado_reproduccion"])
        final = enlace_md(registro["url_final"], registro["url_final"]) if registro.get("url_final") else ""
        captura = campos_md(fechas_revision(registro, "fecha_captura", zona))
        final += ("<br>" if final and captura else "") + captura
        mwa = md(estado_revision(registro.get("my_web_archives")))
        fechas_mwa = campos_md(fechas_revision(registro, "fecha_consulta_my_web_archives", zona))
        mwa += ("<br>" if mwa and fechas_mwa else "") + fechas_mwa
        evidencias = "<br>".join(enlace_md(PurePosixPath(ruta).name, ruta) for ruta in registro.get("evidencias_locales", []))
        lineas.append("| " + " | ".join((fuente, servicio, contenido, final,
            campos_md(fechas_revision(registro, "fecha_consulta_snapshot", zona)),
            campos_md(consulta_original(registro, zona)), campos_md(integridad_remota(registro)), mwa, evidencias)) + " |")
    return lineas + [""]


def revision_html(revision):
    registros = registros_wayback(revision)
    if not registros:
        return ""
    zona = revision.get("zona_horaria", "America/Mexico_City")
    filas = []
    for registro in registros:
        fuente = "<strong>{}</strong>".format(h(registro.get("id", "")))
        for etiqueta, clave in (("Original", "url_original"), ("Solicitada", "url_snapshot_solicitada")):
            if registro.get(clave):
                fuente += '<p class="url">{}: {}</p>'.format(etiqueta, enlace_html(registro[clave], registro[clave]))
        servicio = campos_html(confirmacion_revision(registro))
        contenido = "<strong>{}</strong><p>{}</p>".format(h(estado_revision(registro.get("contenido_accesible"))), h(registro.get("resultado_reproduccion")))
        final = enlace_html(registro["url_final"], registro["url_final"]) if registro.get("url_final") else ""
        final += campos_html(fechas_revision(registro, "fecha_captura", zona))
        mwa = "<strong>{}</strong>".format(h(estado_revision(registro.get("my_web_archives"))))
        mwa += campos_html(fechas_revision(registro, "fecha_consulta_my_web_archives", zona))
        evidencias = "".join("<p>{}</p>".format(enlace_html(PurePosixPath(ruta).name, ruta)) for ruta in registro.get("evidencias_locales", []))
        celdas = (fuente, servicio, contenido, final,
                  campos_html(fechas_revision(registro, "fecha_consulta_snapshot", zona)),
                  campos_html(consulta_original(registro, zona)), campos_html(integridad_remota(registro)), mwa, evidencias)
        contenido_fila = "".join("<td>{}</td>".format(celda) for celda in celdas)
        busqueda = " ".join(texto(registro.get(clave)) for clave in (
            "id", "editor", "url_original", "url_snapshot_solicitada", "url_final",
            "confirmacion_servicio", "confirmacion_servicio_antecedente", "contenido_accesible",
            "resultado_reproduccion", "my_web_archives"))
        filas.append(fila_html(contenido_fila, "revision_snapshots", busqueda))
    return '<section data-section><h2>Revisión auditada de snapshots — {}</h2><p class="notice">La confirmación del servicio, la apertura del contenido y la presencia en My Web Archives son comprobaciones independientes. Una respuesta de disponibilidad no acredita contenido abierto. Las URL finales y fechas de captura proceden de la reproducción observada; los datos sin comprobar quedan vacíos. El SHA-256 local no verifica los bytes remotos.</p><p>{}</p><p>{} · {} · {} · {}. Las fechas locales conservan la zona {} y su desfase. Una consulta original fallida registra un intento.</p><div class="table-wrap snapshot-table"><table><thead><tr><th>Fuente y URL revisada</th><th>Confirmación del servicio</th><th>Contenido accesible</th><th>URL final y captura observadas</th><th>Consulta de reproducción</th><th>Consulta original</th><th>Integridad remota</th><th>My Web Archives</th><th>Evidencias</th></tr></thead><tbody>{}</tbody></table></div></section>'.format(
        h(revision.get("revision", "")), h(resumen_revision(registros)), enlace_html("Registro completo y antecedentes", REVISION_ARCHIVO),
        enlace_html("Tabla CSV", REVISION_CSV), enlace_html("Manifiesto de verificación", REVISION_MANIFIESTO),
        enlace_html("Continuidad", "CONTINUIDAD.md"), h(zona), "".join(filas))


def categoria_resumen(raiz, carpeta):
    inventario = leer_json(raiz / carpeta / "inventario.json", opcional=True)
    archivos = inventario.get("archivos", [])
    return len(archivos), sum(item.get("bytes", 0) for item in archivos)


def markdown(catalogo, wayback, raiz, revision=None):
    fuentes = catalogo.get("fuentes", [])
    registros = registros_wayback(wayback)
    total = sum(original(f)["bytes"] or 0 for f in fuentes)
    lineas = [
        "# Índice del corpus", "",
        "{} archivos oficiales; {} bytes originales. Los fragmentos recuperan los originales al concatenarlos en el orden del manifiesto.".format(len(fuentes), tamano(total)), "",
        "[Instrucciones y verificación](README.md) · [Índice HTML sin conexión](index.html) · [Licencias y créditos](LICENCIAS_Y_CREDITOS.md) · [Continuidad](CONTINUIDAD.md)", "",
        "Generado desde [catalogo.json](catalogo.json), [wayback.json](wayback.json) y, cuando existe, [{}]({}). Fecha del catálogo: {}.".format(REVISION_ARCHIVO, REVISION_ARCHIVO, md(catalogo.get("generado_utc", "sin registrar"))), "",
        "## Archivos oficiales", "",
        "| ID y fuente | Editor | Bytes originales | Conservación | SHA-256 original |",
        "| --- | --- | ---: | --- | --- |",
    ]
    for fuente in fuentes:
        ident = fuente["id"]
        ori = original(fuente)
        rep = fuente.get("representacion", {})
        lista = partes(fuente)
        conservacion = "{} partes".format(len(lista)) if rep.get("tipo") == "fragmentos" else "Archivo íntegro"
        if rep.get("manifiesto"):
            conservacion = enlace_md(conservacion, rep["manifiesto"])
        lineas.append("| **{}** — {} | {} | {} | {}; {} | `{}` |".format(
            md(ident), md(fuente.get("titulo", "")), md(fuente.get("editor", "")),
            tamano(ori["bytes"]), conservacion, md(estado(fuente.get("estado_integridad"))), ori["sha256"]))
    lineas += ["", "Los SHA-256 anteriores corresponden a los originales completos. Cada manifiesto registra además el tamaño, el orden y el SHA-256 de sus partes.", ""]
    for fuente in fuentes:
        ori = original(fuente)
        meta = metadatos(fuente)
        nombre_licencia, url_licencia = licencia(fuente)
        lineas += ["### {}".format(md(fuente["id"])), "", "**{}** · `{}`".format(md(fuente.get("titulo", "")), ori["nombre"]), ""]
        links = [enlace_md("Descarga oficial fijada", fuente.get("url"))]
        if meta.get("pagina_oficial"):
            links.append(enlace_md("Página oficial", meta["pagina_oficial"]))
        if meta.get("url_recuperacion"):
            links.append(enlace_md("Descarga observada en la ficha oficial", meta["url_recuperacion"]))
        links.append(enlace_md(nombre_licencia, url_licencia))
        lineas += [" · ".join(links), ""]
        if meta.get("fecha_consulta"):
            lineas += ["Consulta de procedencia: {}. Consulta del manifiesto original: {}.".format(md(meta["fecha_consulta"]), md(meta.get("fecha_consulta_original", "sin registrar"))), ""]
        for nota in notas_fuente(fuente):
            lineas += [md(nota), ""]
        ev = evidencia(fuente)
        if ev:
            lineas += ["Evidencia local: " + " · ".join(enlace_md(et, ruta) for et, ruta in ev), ""]
        for parte in partes(fuente):
            etiqueta = "Parte {:03d}".format(parte.get("secuencia", 0)) if fuente.get("representacion", {}).get("tipo") == "fragmentos" else ori["nombre"]
            lineas.append("- {} — {} bytes".format(enlace_md(etiqueta, parte["ruta"]), tamano(parte.get("bytes"))))
        lineas.append("")
    lineas += [
        "## Auxiliares cartográficos", "",
        "Se conserva el activo compacto utilizado de Natural Earth 5.1.2, su generador y sus créditos. El inventario y la procedencia distinguen este derivado de los tres GeoJSON originales fijados por URL y SHA-256 y registran su estado de conservación.", "",
        "[Descripción](auxiliares_cartograficos/README.md) · [Inventario y sumas](auxiliares_cartograficos/inventario.json) · [Procedencia](auxiliares_cartograficos/procedencia.json) · [Activo utilizado](auxiliares_cartograficos/datos/mexico.json)", "",
        "## Materiales sintéticos", "",
        "Se conservan generadores, esquemas y resultados resumidos preexistentes. No se encontró una exportación de las filas sintéticas; no se generaron nuevas filas para este respaldo.", "",
        "[Descripción y límites](sinteticos/README.md) · [Inventario y sumas](sinteticos/inventario.json) · [Procedencia](sinteticos/procedencia.json)", "",
    ]
    lineas += revision_markdown(revision or {})
    lineas += [
        "## Internet Archive / Wayback — registro histórico", "",
        "Este registro conserva las confirmaciones y pendientes de las gestiones anteriores. No expresa por sí solo el acceso observado en la revisión auditada. El estado de cada URL distingue capturas nuevas confirmadas, capturas existentes y pendientes. La confirmación de una captura no verifica los bytes remotos contra el SHA-256 del original local. Una captura reutilizada en dos filas no representa dos capturas nuevas.", "",
    ]
    if not registros:
        lineas += ["Pendiente: aún no hay registros en wayback.json.", ""]
    else:
        lineas += ["| Fuente / ID | URL solicitada | Estado | Fecha del archivo (UTC) | Enlace permanente | Nota |", "| --- | --- | --- | --- | --- | --- |"]
        for reg in registros:
            fuentes_reg = reg.get("fuentes", [])
            nombres = ", ".join(fuentes_reg) if isinstance(fuentes_reg, list) else texto(fuentes_reg)
            permanente = reg.get("url_permanente", "")
            nota = md(reg.get("nota", ""))
            if reg.get("evidencia_local"):
                nota += " · " + enlace_md("Evidencia local", reg["evidencia_local"])
            lineas.append("| {} | {} | {} | {} | {} | {} |".format(
                md(nombres or reg.get("id", "")), enlace_md(reg.get("url_solicitada", "URL sin registrar"), reg.get("url_solicitada")),
                md(estado(reg.get("estado"))), md(reg.get("fecha_archivo_utc") or "Sin fecha confirmada"),
                enlace_md("Abrir captura", permanente) if permanente else "Pendiente", nota))
        lineas.append("")
    lineas += ["Los metadatos y las evidencias de procedencia se consultan en [catalogo.json](catalogo.json), [procedencia_web.json](procedencia_web.json) y [wayback.json](wayback.json).", "", "Regeneración: `python corpus/herramientas/generar_indice.py --corpus corpus` desde la raíz del repositorio.", ""]
    return "\n".join(lineas)


def fila_html(contenido, grupo, buscar, estado_archivo=""):
    return '<tr data-filter-row data-group="{}" data-state="{}" data-search="{}">{}</tr>'.format(h(grupo), h(estado_archivo), h(buscar), contenido)


def pagina_html(catalogo, wayback, raiz, revision=None):
    fuentes = catalogo.get("fuentes", [])
    registros = registros_wayback(wayback)
    oficiales = []
    for fuente in fuentes:
        ori = original(fuente)
        meta = metadatos(fuente)
        rep = fuente.get("representacion", {})
        lista = partes(fuente)
        nombre_licencia, url_licencia = licencia(fuente)
        links = [enlace_html("Descarga oficial", fuente.get("url"))]
        if meta.get("pagina_oficial"):
            links.append(enlace_html("Página oficial", meta["pagina_oficial"]))
        if meta.get("url_recuperacion"):
            links.append(enlace_html("Descarga de la ficha oficial", meta["url_recuperacion"]))
        links.append(enlace_html(nombre_licencia, url_licencia))
        ev = evidencia(fuente)
        if ev:
            links += [enlace_html(et, ruta) for et, ruta in ev]
        conservacion = "{} partes".format(len(lista)) if rep.get("tipo") == "fragmentos" else "Archivo íntegro"
        archivos = '<details><summary>{}</summary><ol class="parts">'.format(h(conservacion))
        for parte in lista:
            etiqueta = "Parte {:03d}".format(parte.get("secuencia", 0)) if rep.get("tipo") == "fragmentos" else ori["nombre"]
            archivos += '<li>{}<small>{} bytes</small></li>'.format(enlace_html(etiqueta, parte["ruta"]), tamano(parte.get("bytes")))
        archivos += "</ol></details>"
        if rep.get("manifiesto"):
            archivos += '<p class="small">{}</p>'.format(enlace_html("Manifiesto de partes y sumas", rep["manifiesto"]))
        notas = notas_fuente(fuente)
        nota = '<details class="small"><summary>Nota de procedencia</summary>{}</details>'.format("".join('<p>{}</p>'.format(h(n)) for n in notas)) if notas else ""
        consulta = '<small>Consulta de procedencia: {}</small>'.format(h(meta["fecha_consulta"])) if meta.get("fecha_consulta") else ""
        contenido = '<td><strong>{}</strong><p>{}</p><span class="badge">{}</span>{}</td><td>{}<p class="small">{}</p>{}</td><td><span class="number">{}</span><small>bytes originales</small><code>{}</code></td><td>{}</td><td class="links">{}</td>'.format(
            h(fuente["id"]), h(fuente.get("titulo", "")), h(estado(fuente.get("estado_integridad"))),
            nota, h(fuente.get("editor", "")), h(ori["nombre"]), consulta, tamano(ori["bytes"]), h(ori["sha256"]), archivos, "".join('<p>{}</p>'.format(link) for link in links))
        busqueda = " ".join(texto(v) for v in [fuente["id"], fuente.get("titulo"), fuente.get("editor"), fuente.get("url"), ori["nombre"], ori["sha256"], meta.get("pagina_oficial"), meta.get("url_recuperacion"), nombre_licencia] + notas)
        oficiales.append(fila_html(contenido, "oficiales", busqueda))
    adicionales = []
    for carpeta, titulo, descripcion in [
        ("auxiliares_cartograficos", "Auxiliares cartográficos", "Activo compacto utilizado de Natural Earth 5.1.2, código y créditos. El inventario distingue el derivado de los tres GeoJSON originales fijados y registra sus archivos o partes conservados."),
        ("sinteticos", "Materiales sintéticos", "Generadores, esquemas y resultados resumidos preexistentes. No hay una exportación preservada de filas sintéticas ni se generaron nuevas filas."),
    ]:
        cantidad, total = categoria_resumen(raiz, carpeta)
        links = " · ".join(enlace_html(et, carpeta + "/" + ruta) for et, ruta in [("Descripción", "README.md"), ("Inventario y sumas", "inventario.json"), ("Procedencia", "procedencia.json")])
        contenido = '<td><strong>{}</strong><p>{}</p></td><td>{} archivos<small>{} bytes conservados</small></td><td>{}</td>'.format(h(titulo), h(descripcion), cantidad, tamano(total), links)
        adicionales.append(fila_html(contenido, carpeta, titulo + " " + descripcion))
    archivo = []
    for reg in registros:
        fuentes_reg = reg.get("fuentes", [])
        nombres = ", ".join(fuentes_reg) if isinstance(fuentes_reg, list) else texto(fuentes_reg)
        url = reg.get("url_solicitada", "")
        permanente = reg.get("url_permanente", "")
        nota = h(reg.get("nota", ""))
        if reg.get("evidencia_local"):
            nota += '<p>{}</p>'.format(enlace_html("Evidencia local", reg["evidencia_local"]))
        contenido = '<td><strong>{}</strong><small>{}</small></td><td class="url">{}</td><td><span class="badge {}">{}</span></td><td>{}<p>{}</p></td><td>{}</td>'.format(
            h(nombres or reg.get("id", "")), h(reg.get("id", "")), enlace_html(url or "URL sin registrar", url),
            "pending" if reg.get("estado") == "pendiente" else "", h(estado(reg.get("estado"))),
            h(reg.get("fecha_archivo_utc") or "Sin fecha confirmada"), enlace_html("Abrir captura", permanente) if permanente else "Pendiente", nota)
        busqueda = " ".join(texto(v) for v in [nombres, reg.get("id"), url, permanente, reg.get("estado"), reg.get("nota")])
        archivo.append(fila_html(contenido, "wayback", busqueda, reg.get("estado", "pendiente")))
    nuevas = {r.get("url_permanente") for r in registros if r.get("estado") in ("nuevo_confirmado", "nueva_confirmada") and r.get("url_permanente")}
    pendientes = sum(r.get("estado") == "pendiente" for r in registros)
    total = sum(original(f)["bytes"] or 0 for f in fuentes)
    plantilla = '''<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark"><title>Corpus · obras públicas federalizadas</title>
<style>
:root{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:#243545;background:#f4f6f7;line-height:1.5;--paper:#fff;--line:#d5dde4;--muted:#526779;--accent:#7e233d;--blue:#1c577b}*{box-sizing:border-box}body{margin:0}main{max-width:1400px;margin:auto;padding:36px 28px 60px}header{border-top:5px solid var(--accent);padding-top:18px}h1{font-size:clamp(1.8rem,4vw,2.6rem);line-height:1.15;margin:8px 0 14px}h2{font-size:1.35rem;margin:32px 0 12px}p{margin:5px 0 12px}a{color:var(--blue);text-underline-offset:3px;overflow-wrap:anywhere}nav{display:flex;flex-wrap:wrap;gap:10px 22px;margin:20px 0}.eyebrow{color:var(--accent);font-size:.82rem;letter-spacing:.08em;text-transform:uppercase;font-weight:700}.intro{max-width:920px}.stats{display:flex;flex-wrap:wrap;gap:10px;margin:24px 0}.stats span{border:1px solid var(--line);border-radius:8px;background:var(--paper);padding:9px 14px}.tools{display:flex;flex-wrap:wrap;align-items:end;gap:12px;margin:24px 0 12px}.tools label{display:grid;gap:5px;font-weight:600;font-size:.88rem}.tools .search{flex:1;min-width:230px}input,select{font:inherit;color:inherit;background:var(--paper);border:1px solid #94a4b0;border-radius:6px;padding:10px}input:focus,select:focus{outline:3px solid #7bb4d9;outline-offset:2px}.count,.small,small{font-size:.82rem;color:var(--muted)}small{display:block;margin-top:4px}.table-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:9px;background:var(--paper)}table{border-collapse:collapse;width:100%;min-width:760px;font-size:.9rem}th{text-align:left;background:#eaf0f4;font-size:.79rem;letter-spacing:.025em}th,td{padding:14px 12px;vertical-align:top;border-bottom:1px solid var(--line)}tbody tr:last-child td{border-bottom:0}td p{margin:7px 0}td:first-child{min-width:220px;max-width:350px}code{display:block;font:11.5px/1.5 ui-monospace,Consolas,monospace;overflow-wrap:anywhere;margin-top:12px;max-width:230px}td .number{white-space:nowrap;font-variant-numeric:tabular-nums;font-weight:600}.badge{display:inline-block;background:#e4f0ec;color:#205848;padding:3px 7px;border-radius:4px;font-size:.75rem}.badge.pending{background:#fff0cb;color:#71520a}.links p{margin-top:0;margin-bottom:10px}.links{min-width:160px}.url{max-width:370px;font-size:.8rem;overflow-wrap:anywhere}details{min-width:145px}summary{cursor:pointer;color:var(--blue);font-weight:600}.parts{list-style:none;padding:0;min-width:220px;max-height:330px;overflow:auto}.parts li{padding:7px 0;border-top:1px solid var(--line);white-space:nowrap}.parts small{margin:0}.notice{border-left:4px solid var(--blue);padding:12px 16px;background:#eaf1f6;font-size:.9rem;max-width:1000px}.archive-tools{margin:10px 0 14px}.archive-tools select{padding:7px 9px}footer{margin-top:32px;padding-top:18px;border-top:1px solid var(--line);font-size:.85rem;color:var(--muted)}[hidden]{display:none!important}@media(max-width:640px){main{padding:22px 14px}.stats{display:grid;grid-template-columns:1fr 1fr}.stats span{font-size:.8rem}.tools label{width:100%}}@media(prefers-color-scheme:dark){:root{color:#e1e8ee;background:#14212b;--paper:#1c2d3a;--line:#3d5263;--muted:#b6c5d1;--accent:#efb0bd;--blue:#99cbed}th{background:#273e50}.notice{background:#223b4e}.badge{background:#284d43;color:#c6efdf}.badge.pending{background:#5a4a23;color:#ffe3a2}}@media print{.tools,.archive-tools{display:none}.table-wrap{overflow:visible}main{max-width:none;padding:0}table{min-width:0}details:not([open])>.parts{display:block}.parts{max-height:none}a{color:inherit}.badge{background:none!important;color:inherit!important}}
.snapshot-table table{min-width:1500px}.snapshot-table td{min-width:150px;overflow-wrap:anywhere}.snapshot-table td:first-child,.snapshot-table td:nth-child(4){min-width:260px}
</style></head><body><main>
<header><p class="eyebrow">Respaldo local · procedencia y conservación</p><h1>Obras públicas federalizadas</h1>
<p class="intro">Nueve archivos oficiales de SHCP, INEGI y CONEVAL, con sus bytes originales recuperables y sus sumas de integridad. La cartografía y los materiales sintéticos tienen inventarios separados.</p>
<nav aria-label="Documentación"><a href="README.md">Instrucciones y verificación</a><a href="INDICE.md">Índice Markdown</a><a href="LICENCIAS_Y_CREDITOS.md">Licencias y créditos</a><a href="CONTINUIDAD.md">Continuidad</a><a href="catalogo.json">Catálogo JSON</a><a href="wayback.json">Registro Wayback</a></nav></header>
<div class="stats"><span><b>@@COUNT@@</b> archivos oficiales</span><span><b>@@BYTES@@</b> bytes originales</span><span><b>@@NEW@@</b> capturas nuevas históricas únicas</span><span><b>@@PENDING@@</b> URL pendientes en el registro histórico</span></div>
<p class="small">Fecha del catálogo: @@DATE@@. Este índice presenta los estados del catálogo; los comandos del README comprueban los bytes locales.</p>
<div class="tools"><label class="search" for="buscar">Buscar por fuente, año, nombre o URL<input type="search" id="buscar" placeholder="Ej. INEGI, 2024, licencia…" autocomplete="off"></label><label for="grupo">Mostrar<select id="grupo"><option value="">Todo el corpus</option><option value="oficiales">Archivos oficiales</option><option value="auxiliares_cartograficos">Auxiliares cartográficos</option><option value="sinteticos">Materiales sintéticos</option><option value="revision_snapshots">Revisión auditada de snapshots</option><option value="wayback">Internet Archive / Wayback histórico</option></select></label></div>
<p id="resultados" class="count" role="status" aria-live="polite"></p><noscript><p>Todos los registros están visibles. El buscador requiere JavaScript; no requiere conexión a Internet.</p></noscript>
<section data-section><h2>Archivos oficiales</h2><p>Abra las partes para descargarlas. El SHA-256 mostrado corresponde al original completo; el manifiesto incluye las sumas de cada parte.</p><div class="table-wrap"><table><thead><tr><th>Fuente e integridad</th><th>Editor y archivo original</th><th>Tamaño y SHA-256 original</th><th>Conservación local</th><th>Procedencia y condiciones</th></tr></thead><tbody>@@OFFICIAL@@</tbody></table></div></section>
<section data-section><h2>Materiales separados</h2><div class="table-wrap"><table><thead><tr><th>Contenido y alcance</th><th>Inventario</th><th>Documentación local</th></tr></thead><tbody>@@ADDITIONAL@@</tbody></table></div></section>
@@REVISION@@
<section data-section><h2>Internet Archive / Wayback — registro histórico</h2><p class="notice">Este registro conserva confirmaciones y pendientes anteriores; no acredita por sí solo el acceso observado en la revisión auditada. Una captura nueva, una captura existente y una URL pendiente son estados distintos. La confirmación del archivo web no compara sus bytes remotos con el SHA-256 del original local. Una misma captura puede servir a más de una URL; las nuevas se cuentan una sola vez.</p>
<div class="archive-tools"><label for="estado">Estado de las URL: </label><select id="estado"><option value="">Todos los estados</option><option value="nuevo_confirmado">Captura nueva confirmada</option><option value="existente">Captura existente</option><option value="pendiente">Pendiente</option></select></div>
@@ARCHIVE@@</section>
<footer>Abre sin conexión y no carga recursos externos. Los enlaces a editores e Internet Archive requieren conexión cuando se abren. Fuentes del índice: catalogo.json, wayback.json, la revisión auditada de snapshots y los inventarios auxiliares. Regeneración: <span>python corpus/herramientas/generar_indice.py --corpus corpus</span>.</footer>
</main><script>
(function(){"use strict";var search=document.getElementById("buscar"),group=document.getElementById("grupo"),status=document.getElementById("estado"),rows=Array.from(document.querySelectorAll("[data-filter-row]"));function norm(s){return s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();}function apply(){var q=norm(search.value.trim()),n=0;rows.forEach(function(row){var state=row.dataset.state;if(state==="nueva_confirmada")state="nuevo_confirmado";if(state==="existente_confirmado")state="existente";row.hidden=!!((group.value&&row.dataset.group!==group.value)||(q&&!norm(row.dataset.search).includes(q))||(row.dataset.group==="wayback"&&status.value&&state!==status.value));if(!row.hidden)n++;});document.querySelectorAll("[data-section]").forEach(function(section){var own=Array.from(section.querySelectorAll("[data-filter-row]"));section.hidden=own.length>0&&own.every(function(row){return row.hidden;});});document.getElementById("resultados").textContent=n+" elementos visibles";}search.addEventListener("input",apply);group.addEventListener("change",apply);status.addEventListener("change",apply);apply();})();
</script></body></html>
'''
    archivo_html = '<p>Pendiente: aún no hay registros en wayback.json.</p>'
    if archivo:
        archivo_html = '<div class="table-wrap"><table><thead><tr><th>Fuente / ID</th><th>URL solicitada</th><th>Estado</th><th>Fecha UTC y captura</th><th>Nota</th></tr></thead><tbody>' + "".join(archivo) + '</tbody></table></div>'
    valores = {"COUNT": str(len(fuentes)), "BYTES": tamano(total), "NEW": str(len(nuevas)), "PENDING": str(pendientes), "DATE": h(catalogo.get("generado_utc", "sin registrar")), "OFFICIAL": "".join(oficiales), "ADDITIONAL": "".join(adicionales), "REVISION": revision_html(revision or {}), "ARCHIVE": archivo_html}
    for clave, valor in valores.items():
        plantilla = plantilla.replace("@@" + clave + "@@", valor)
    return plantilla


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    raiz = args.corpus.resolve()
    catalogo = leer_json(raiz / "catalogo.json")
    wayback = leer_json(raiz / "wayback.json", opcional=True)
    revision = leer_json(raiz / REVISION_ARCHIVO, opcional=True)
    fuentes = catalogo.get("fuentes", [])
    if not isinstance(fuentes, list) or not fuentes:
        parser.error("catalogo.json no contiene una lista de fuentes")
    documentos = {"INDICE.md": markdown(catalogo, wayback, raiz, revision), "index.html": pagina_html(catalogo, wayback, raiz, revision)}
    for nombre, contenido in documentos.items():
        (raiz / nombre).write_bytes(contenido.encode("utf-8"))
    print("Generados INDICE.md e index.html: {} fuentes, {} registros Wayback históricos y {} filas de revisión; sin solicitudes de red.".format(len(fuentes), len(registros_wayback(wayback)), len(registros_wayback(revision))))


if __name__ == "__main__":
    main()
