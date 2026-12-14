#!/usr/bin/env python3
"""Verifica el corpus de forma portátil, por streaming y sin dependencias.

No reconstruye ni modifica archivos salvo que se solicite explícitamente:
  python corpus/herramientas/verificar_corpus.py --corpus corpus
  python corpus/herramientas/verificar_corpus.py --corpus corpus --json
  python corpus/herramientas/verificar_corpus.py --corpus corpus --reconstruir D:/salida

Códigos: 0 integridad correcta; 1 corrupción/incoherencia; 2 originales ausentes
o, con --exigir-completo, procedencia pendiente. Wayback pendiente se informa
por separado y por sí solo no cambia la integridad.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

from corpus_lib import (
    ErrorCorpus, LIMITE_BYTES, VERSION, bytes_sha256, escribir_json, esta_dentro, leer_fuentes,
    leer_json, manifiesto_representacion, original_esperado, ruta_segura,
    sha256_bytes, validar_partes,
)

FUENTES_SHCP_EXTERNAS = frozenset(f"shcp_ef{año}" for año in range(2020, 2026))

ESTADOS_PENDIENTES = {
    "pendiente", "no_disponible", "bloqueado", "sin_captura", "en_proceso",
    "no_solicitado", "manual_pendiente", "no_documentado", "no_localizada",
}


def estado_pendiente(objeto) -> bool:
    if isinstance(objeto, str):
        return objeto.strip().lower().replace(" ", "_") in ESTADOS_PENDIENTES
    if isinstance(objeto, dict):
        return estado_pendiente(objeto.get("estado", ""))
    return False


def verificar_evidencias(raiz: Path, registro: dict) -> tuple[list[str], list[str], list[dict]]:
    errores, pendientes, resultados = [], [], []
    evidencias = registro.get("evidencias")
    if not isinstance(evidencias, list):
        return ["evidencias debe ser una lista"], [], []
    if not evidencias:
        pendientes.append("No hay archivos de evidencia de procedencia registrados")
    for numero, evidencia in enumerate(evidencias, 1):
        if not isinstance(evidencia, dict):
            errores.append(f"Evidencia {numero}: registro inválido")
            continue
        resultado = {"tipo": evidencia.get("tipo", "sin_tipo"),
                     "ruta": evidencia.get("ruta"), "estado": "pendiente"}
        etiqueta = f"Evidencia {numero} ({resultado['tipo']})"
        relativa = evidencia.get("ruta")
        if not relativa:
            pendientes.append(f"{etiqueta}: sin archivo local")
            resultados.append(resultado)
            continue
        try:
            ruta = ruta_segura(raiz, relativa)
            if not ruta.is_file():
                if "bytes" in evidencia or "sha256" in evidencia or not estado_pendiente(evidencia):
                    errores.append(f"{etiqueta}: falta el archivo registrado {relativa}")
                    resultado["estado"] = "error"
                else:
                    pendientes.append(f"{etiqueta}: captura pendiente ({relativa})")
            elif type(evidencia.get("bytes")) is not int or not evidencia.get("sha256"):
                errores.append(f"{etiqueta}: faltan bytes/SHA-256 registrados")
                resultado["estado"] = "error"
            else:
                tam, suma = bytes_sha256(ruta)
                if (tam, suma) != (evidencia["bytes"], evidencia["sha256"]):
                    errores.append(f"{etiqueta}: bytes o SHA-256 no coinciden ({relativa})")
                    resultado["estado"] = "error"
                else:
                    resultado["estado"] = "verificado"
                    if estado_pendiente(evidencia):
                        pendientes.append(f"{etiqueta}: estado de captura pendiente")
        except (OSError, ErrorCorpus) as exc:
            errores.append(f"{etiqueta}: {exc}")
            resultado["estado"] = "error"
        resultados.append(resultado)
    metadatos = registro.get("metadatos")
    if not isinstance(metadatos, dict):
        errores.append("metadatos debe ser un objeto")
        metadatos = {}
    for campo in ("fecha_consulta", "pagina_oficial"):
        if not metadatos.get(campo):
            pendientes.append(f"Metadato de procedencia pendiente: {campo}")
    licencia = metadatos.get("licencia", registro.get("licencia"))
    if not licencia or estado_pendiente(licencia):
        pendientes.append("Licencia o condiciones de reutilización pendientes de documentar")
    wayback = metadatos.get("wayback")
    if not wayback or estado_pendiente(wayback):
        pendientes.append("Wayback: captura pendiente o no documentada")
    return errores, pendientes, resultados


def verificar_csv(raiz: Path, registros: list[dict]) -> list[str]:
    errores = []
    for nombre, tipo in (("catalogo.csv", "fuentes"), ("partes.csv", "partes")):
        try:
            with (raiz / nombre).open("r", encoding="utf-8-sig", newline="") as entrada:
                lector = csv.DictReader(entrada)
                filas = list(lector)
            if tipo == "fuentes":
                if len(filas) != len(registros):
                    errores.append(f"{nombre}: número de fuentes distinto del catálogo JSON")
                    continue
                for fila, registro in zip(filas, registros):
                    esperado = {
                        "id": registro["id"], "categoria": "oficial",
                        "titulo": registro.get("titulo", ""), "editor": registro.get("editor", ""),
                        "url": registro.get("url", ""), "formato": registro.get("formato", ""),
                        "bytes_original": str(registro["bytes"]),
                        "sha256_original": registro["sha256"],
                        "estado_integridad": registro["estado_integridad"],
                        "representacion": registro["representacion"]["tipo"],
                        "cantidad_partes": str(len(registro["representacion"]["partes"])),
                        "manifiesto": registro["representacion"]["manifiesto"] or "",
                        "fecha_consulta": str(registro.get("metadatos", {}).get("fecha_consulta", "")),
                        "pagina_oficial": str(registro.get("metadatos", {}).get("pagina_oficial", "")),
                        "licencia": str(registro.get("metadatos", {}).get("licencia", registro.get("licencia", ""))),
                        "evidencias": str(len(registro.get("evidencias", []))),
                    }
                    if fila != esperado:
                        errores.append(f"{nombre}: fila de {registro['id']} no coincide con JSON")
            else:
                esperadas = [{"id": r["id"], "secuencia": str(p["secuencia"]),
                              "ruta": p["ruta"], "bytes": str(p["bytes"]), "sha256": p["sha256"]}
                             for r in registros for p in r["representacion"]["partes"]]
                if filas != esperadas:
                    errores.append(f"{nombre}: las partes no coinciden con el catálogo JSON")
        except (OSError, csv.Error, KeyError, TypeError, AttributeError) as exc:
            errores.append(f"{nombre}: {exc}")
    return errores


def verificar_categorias_adicionales(raiz: Path) -> dict:
    """Comprueba ambos inventarios si el corpus incluye alguna categoría extra.

    Los corpus mínimos usados para verificar solo fuentes oficiales pueden
    omitir las dos categorías. Una entrega que incluye una debe incluir ambas.
    """
    if not any((raiz / categoria).exists() for categoria in
               ("auxiliares_cartograficos", "sinteticos")):
        return {"integridad": "no_incluidas", "errores": [], "categorias": [],
                "cantidad_archivos": 0, "bytes_verificados": 0}
    try:
        from verificar_auxiliares import verificar_auxiliares
        return verificar_auxiliares(raiz)
    except (ImportError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        return {"integridad": "error", "errores": [f"Categorías adicionales: {exc}"],
                "categorias": [], "cantidad_archivos": 0, "bytes_verificados": 0}


def verificar(raiz: Path, fuentes_externas: Path | None = None,
              reconstruir: Path | None = None, publico: bool = False) -> dict:
    raiz = raiz.resolve()
    errores, pendientes, resultados = [], [], []
    originales_externos = set()
    if reconstruir is not None:
        reconstruir = reconstruir.resolve()
        if reconstruir == raiz or esta_dentro(reconstruir, raiz):
            raise ErrorCorpus("La reconstrucción debe salir a un directorio explícito fuera del corpus")
    catalogo = leer_json(raiz / "catalogo.json")
    if not isinstance(catalogo, dict):
        raise ErrorCorpus("El catálogo debe ser un objeto JSON")
    if catalogo.get("version_esquema") != VERSION:
        errores.append("Versión de esquema del catálogo no admitida")
    try:
        cadena = (raiz / "catalogo.sha256").read_text(encoding="ascii").strip()
        if cadena != f"{bytes_sha256(raiz / 'catalogo.json')[1]}  catalogo.json":
            errores.append("catalogo.sha256: SHA-256 del catálogo no coincide")
    except OSError as exc:
        errores.append(f"catalogo.sha256: {exc}")
    limite = catalogo.get("limite_fragmento_bytes")
    if type(limite) is not int or not 0 < limite <= LIMITE_BYTES:
        raise ErrorCorpus("Límite del catálogo inválido; máximo 20,000,000 bytes")
    manifiesto = catalogo.get("manifiesto_fuentes", {})
    if not isinstance(manifiesto, dict):
        raise ErrorCorpus("manifiesto_fuentes debe ser un objeto")
    datos, _, fuentes = leer_fuentes(ruta_segura(raiz, manifiesto.get("ruta")))
    if (len(datos), sha256_bytes(datos)) != (manifiesto.get("bytes"), manifiesto.get("sha256")):
        errores.append("El manifiesto de fuentes no conserva los bytes/SHA-256 registrados")
    if fuentes_externas is not None and fuentes_externas.read_bytes() != datos:
        errores.append("El manifiesto incluido difiere del manifiesto externo autorizado")
    registros = catalogo.get("fuentes")
    if not isinstance(registros, list):
        raise ErrorCorpus("fuentes del catálogo debe ser una lista")
    ids = [r.get("id") if isinstance(r, dict) else None for r in registros]
    if ids != [f["id"] for f in fuentes]:
        errores.append("Los IDs/orden del catálogo no coinciden exactamente con el manifiesto")
    por_id = {r["id"]: r for r in registros if isinstance(r, dict) and isinstance(r.get("id"), str)}
    for fuente in fuentes:
        identificador = fuente["id"]
        registro = por_id.get(identificador)
        resultado = {"id": identificador, "integridad": "error", "errores": [],
                     "pendientes_procedencia": [], "evidencias": []}
        resultados.append(resultado)
        if registro is None:
            resultado["errores"].append("Fuente ausente del catálogo")
            continue
        problemas = resultado["errores"]
        for campo, valor in fuente.items():
            if registro.get(campo) != valor:
                problemas.append(f"Campo canónico {campo} distinto del manifiesto")
        if registro.get("categoria") != "oficial":
            problemas.append("La fuente canónica debe pertenecer a la categoría oficial")
        if registro.get("original") != original_esperado(fuente):
            problemas.append("Identidad del original distinta del manifiesto autorizado")
        representacion = registro.get("representacion")
        if not isinstance(representacion, dict):
            problemas.append("Representación inválida")
            continue
        if registro.get("estado_integridad") == "pendiente" and representacion.get("tipo") == "pendiente":
            resultado["integridad"] = "pendiente"
            pendientes.append(f"{identificador}: original oficial ausente o distinto")
        else:
            if registro.get("estado_integridad") != "verificado":
                problemas.append("Estado de integridad no admitido")
            esperada = manifiesto_representacion(fuente, limite, representacion.get("partes"))
            if representacion.get("tipo") != esperada["tipo"]:
                problemas.append("Tipo de representación incorrecto")
            ruta_manifiesto = f"oficiales/{identificador}/manifiesto.json"
            if representacion.get("manifiesto") != ruta_manifiesto:
                problemas.append("Ruta del manifiesto de partes incorrecta")
            try:
                if leer_json(ruta_segura(raiz, ruta_manifiesto)) != esperada:
                    problemas.append("El manifiesto de partes difiere del catálogo")
            except (OSError, ValueError) as exc:
                problemas.append(f"Manifiesto de partes: {exc}")
            salida = reconstruir / identificador / original_esperado(fuente)["nombre"] if reconstruir else None
            partes = representacion.get("partes")
            try:
                es_externo = (publico and identificador in FUENTES_SHCP_EXTERNAS and partes
                              and not any(ruta_segura(raiz, p["ruta"]).exists() for p in partes))
                if es_externo and salida is None:
                    originales_externos.add(identificador)
                    if not problemas:
                        resultado["integridad"] = "original_externo"
                else:
                    problemas.extend(validar_partes(raiz, fuente, partes, limite, salida))
                    if not problemas:
                        resultado["integridad"] = "verificado"
                        if salida is not None:
                            resultado["reconstruido"] = str(salida)
            except OSError as exc:
                problemas.append(f"Reconstrucción rechazada: {exc}")
        problemas_evidencia, pendientes_evidencia, evidencias = verificar_evidencias(raiz, registro)
        problemas.extend(problemas_evidencia)
        resultado["pendientes_procedencia"] = pendientes_evidencia
        resultado["evidencias"] = evidencias
        if problemas:
            resultado["integridad"] = "error"
    errores.extend(verificar_csv(raiz, registros))
    categorias_adicionales = verificar_categorias_adicionales(raiz)
    errores.extend(categorias_adicionales["errores"])
    if categorias_adicionales["integridad"] == "error" and not categorias_adicionales["errores"]:
        errores.append("Las categorías adicionales no superaron su verificación")
    revision_snapshots = {"integridad": "no_incluida", "errores": [],
                         "pendientes_auditoria": {}, "completo": True}
    if (raiz / "revision_snapshots_20261114.manifiesto.json").exists():
        try:
            from verificar_revision_snapshots import verificar_revision
            revision_snapshots = verificar_revision(raiz, originales_externos=originales_externos)
            errores.extend(revision_snapshots["errores"])
        except (ImportError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            errores.append("Revisión de snapshots: " + str(exc))
            revision_snapshots.update(integridad="error", completo=False)
    for ruta in sorted(raiz.rglob("*")):
        if ruta.is_file():
            if ruta.is_symlink() and not esta_dentro(ruta.resolve(), raiz):
                errores.append(f"Enlace fuera del corpus: {ruta.relative_to(raiz).as_posix()}")
            if ruta.stat().st_size > LIMITE_BYTES:
                errores.append(f"Archivo excede 20,000,000 bytes: {ruta.relative_to(raiz).as_posix()}")
    consulta_local = {"integridad": "no_incluida", "errores": []}
    if (raiz / 'consulta_local/manifiesto.json').exists():
        from conservacion_local import verificar as verificar_consulta_local
        consulta_local = verificar_consulta_local(raiz, originales_externos=originales_externos)
        errores.extend(consulta_local['errores'])
    hay_errores = bool(errores) or any(r["errores"] for r in resultados)
    pendientes_procedencia = sum(len(r["pendientes_procedencia"]) for r in resultados)
    return {
        "version_esquema": VERSION,
        "integridad": ("error" if hay_errores else "pendiente" if pendientes else
                       "verificada_parcial" if originales_externos else "verificada"),
        "completo": not hay_errores and not pendientes and not originales_externos and pendientes_procedencia == 0
                    and revision_snapshots["completo"],
        "cantidad_fuentes_esperadas": len(fuentes),
        "cantidad_fuentes_verificadas": sum(r["integridad"] == "verificado" for r in resultados),
        "cantidad_pendientes_procedencia": pendientes_procedencia,
        "categorias_adicionales": categorias_adicionales,
        "revision_snapshots": revision_snapshots,
        "consulta_local": consulta_local,
        "errores": errores, "originales_pendientes": pendientes, "fuentes": resultados,
        "originales_externos_no_verificados": sorted(originales_externos),
    }


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--fuentes", type=Path,
                        help="Manifiesto externo autorizado; exige identidad exacta de bytes")
    parser.add_argument("--reconstruir", type=Path,
                        help="Directorio explícito FUERA del corpus; nunca sobrescribe archivos")
    parser.add_argument("--informe", type=Path, help="Guarda informe JSON en una ruta explícita")
    parser.add_argument("--json", action="store_true", help="Informe JSON a la salida estándar")
    parser.add_argument("--publico", action="store_true",
                        help="Admite seis insumos SHCP externos cuando no se incluyó ninguna de sus partes")
    parser.add_argument("--exigir-completo", action="store_true",
                        help="Devuelve 2 si también queda evidencia/Wayback pendiente")
    return parser.parse_args()


def main() -> int:
    args = argumentos()
    try:
        informe = verificar(args.corpus, args.fuentes, args.reconstruir, publico=args.publico)
        if args.informe:
            escribir_json(args.informe, informe)
    except (OSError, ErrorCorpus, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(informe, ensure_ascii=False, indent=2))
    else:
        print(f"Integridad: {informe['integridad']}; "
              f"fuentes verificadas: {informe['cantidad_fuentes_verificadas']}/"
              f"{informe['cantidad_fuentes_esperadas']}; "
              f"pendientes de procedencia: {informe['cantidad_pendientes_procedencia']}; "
              f"completo: {'sí' if informe['completo'] else 'no'}")
        for categoria in informe["categorias_adicionales"]["categorias"]:
            print(f"  {categoria['categoria']}: {categoria['integridad']}; "
                  f"archivos: {categoria['cantidad_archivos']}; "
                  f"bytes: {categoria['bytes_verificados']}")
        if informe["revision_snapshots"]["integridad"] != "no_incluida":
            print("  Revisión de snapshots: {}; pendientes de auditoría: {}".format(
                informe["revision_snapshots"]["integridad"],
                informe["revision_snapshots"]["pendientes_auditoria"]))
        for id_externo in informe["originales_externos_no_verificados"]:
            print(f"  Original externo no verificado: {id_externo}")
        for error in informe["errores"] + informe["originales_pendientes"]:
            print(f"  {error}")
        for fuente in informe["fuentes"]:
            for error in fuente["errores"]:
                print(f"  {fuente['id']}: {error}")
            for pendiente in fuente["pendientes_procedencia"]:
                print(f"  PENDIENTE {fuente['id']}: {pendiente}")
    if informe["integridad"] == "error":
        return 1
    if informe["originales_pendientes"] or (args.exigir_completo and not informe["completo"]):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
