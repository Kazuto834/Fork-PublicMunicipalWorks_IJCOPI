#!/usr/bin/env python3
"""Empaqueta fuentes fijadas por SHA-256 sin modificar los archivos de entrada.

Python >=3.7, sin dependencias. Ejemplo desde la raíz del repositorio:
  python corpus/herramientas/construir_corpus.py --entradas D:/cache/oficiales
"""

from __future__ import annotations

import argparse
import copy
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import sys

from corpus_lib import (
    BLOQUE_BYTES, ErrorCorpus, LIMITE_BYTES, VERSION, bytes_sha256,
    directorio_preparacion, escribir_bytes_atomico, escribir_csv, escribir_json,
    esta_dentro, leer_fuentes, leer_json,
    manifiesto_representacion, nombre_original, nombres_partes, original_esperado,
    reintentar_bloqueo, ruta_segura, sha256_bytes, validar_partes,
)


def indexar_entradas(entradas: list[Path], nombres: set[str]) -> dict[str, list[Path]]:
    indice = {nombre: [] for nombre in nombres}
    vistos = set()
    for raiz in entradas:
        if not raiz.exists():
            raise ErrorCorpus(f"Directorio de entradas inexistente: {raiz}")
        if not raiz.is_dir():
            raise ErrorCorpus(f"--entradas debe ser un directorio: {raiz}")
        for directorio, _, archivos in os.walk(raiz, followlinks=False):
            for nombre in nombres.intersection(archivos):
                candidato = (Path(directorio) / nombre).resolve()
                if candidato not in vistos:
                    indice[nombre].append(candidato)
                    vistos.add(candidato)
    for candidatos in indice.values():
        candidatos.sort(key=lambda p: str(p).casefold())
    return indice


def encontrar_original(fuente: dict, candidatos: list[Path]) -> tuple[Path | None, list[str]]:
    incidencias = []
    for candidato in candidatos:
        try:
            if candidato.stat().st_size != fuente["bytes"]:
                incidencias.append(f"{candidato}: tamaño distinto del manifiesto")
                continue
            tam, suma = bytes_sha256(candidato)
            if (tam, suma) == (fuente["bytes"], fuente["sha256"]):
                return candidato, incidencias
            incidencias.append(f"{candidato}: SHA-256 distinto del manifiesto")
        except OSError as exc:
            incidencias.append(f"{candidato}: {exc}")
    return None, incidencias


def empaquetar(raiz: Path, fuente: dict, entrada: Path, limite: int) -> dict:
    carpeta_relativa = f"oficiales/{fuente['id']}"
    carpeta = ruta_segura(raiz, carpeta_relativa)
    ruta_manifiesto = f"{carpeta_relativa}/manifiesto.json"
    manifiesto_existente = ruta_segura(raiz, ruta_manifiesto)
    if manifiesto_existente.exists():
        anterior = leer_json(manifiesto_existente)
        partes = anterior.get("partes")
        esperado = manifiesto_representacion(fuente, limite, partes)
        if anterior != esperado:
            raise ErrorCorpus(f"{fuente['id']}: manifiesto existente incompatible; no se reemplaza")
        errores = validar_partes(raiz, fuente, partes, limite)
        if errores:
            raise ErrorCorpus(f"{fuente['id']}: representación existente inválida: {'; '.join(errores)}")
        return {"tipo": anterior["tipo"], "manifiesto": ruta_manifiesto, "partes": partes}
    if esta_dentro(entrada, raiz) and entrada.stat().st_size > LIMITE_BYTES:
        raise ErrorCorpus(f"El original {entrada} está dentro del corpus y excede 20 MB. "
                          "Conserve la caché fuera del destino; el original no se ha modificado.")
    carpeta.mkdir(parents=True, exist_ok=True)
    with directorio_preparacion(raiz, f".{fuente['id']}-") as preparacion:
        total, suma = 0, hashlib.sha256()
        partes = []
        with entrada.open("rb") as original:
            for secuencia, nombre in enumerate(nombres_partes(fuente, limite), 1):
                contador, hash_parte = 0, hashlib.sha256()
                with (preparacion / nombre).open("xb") as salida:
                    while contador < limite:
                        bloque = original.read(min(BLOQUE_BYTES, limite - contador))
                        if not bloque:
                            break
                        salida.write(bloque)
                        contador += len(bloque)
                        total += len(bloque)
                        suma.update(bloque)
                        hash_parte.update(bloque)
                partes.append({"secuencia": secuencia,
                               "ruta": f"{carpeta_relativa}/{nombre}",
                               "bytes": contador, "sha256": hash_parte.hexdigest()})
            if original.read(1):
                raise ErrorCorpus(f"{fuente['id']}: el original creció durante su lectura")
        if (total, suma.hexdigest()) != (fuente["bytes"], fuente["sha256"]):
            raise ErrorCorpus(f"{fuente['id']}: original modificado durante su lectura")
        for parte in partes:
            destino = ruta_segura(raiz, parte["ruta"])
            if destino.exists() and bytes_sha256(destino) != (parte["bytes"], parte["sha256"]):
                raise ErrorCorpus(f"No se reemplaza el archivo incompatible {destino}")
        for parte in partes:
            destino = ruta_segura(raiz, parte["ruta"])
            if not destino.exists():
                # Preparación y destino están en el mismo volumen. rename es
                # atómico y no recurre a copiar/borrar al encontrar un bloqueo.
                reintentar_bloqueo(lambda: os.rename(preparacion / destino.name, destino))
        documento = manifiesto_representacion(fuente, limite, partes)
        escribir_json(manifiesto_existente, documento)
    return {"tipo": documento["tipo"], "manifiesto": ruta_manifiesto, "partes": partes}


def normalizar_metadatos(raiz: Path, datos: dict) -> tuple[dict, list[dict]]:
    metadatos = copy.deepcopy(datos)
    evidencias = metadatos.pop("evidencias", [])
    if not isinstance(evidencias, list):
        raise ErrorCorpus("metadatos.evidencias debe ser una lista")
    for evidencia in evidencias:
        if not isinstance(evidencia, dict):
            raise ErrorCorpus("Cada evidencia debe ser un objeto")
        relativa = evidencia.get("ruta")
        if relativa:
            ruta = ruta_segura(raiz, relativa)
            if ruta.is_file():
                tam, suma = bytes_sha256(ruta)
                for campo, valor in (("bytes", tam), ("sha256", suma)):
                    if campo in evidencia and evidencia[campo] != valor:
                        raise ErrorCorpus(f"Evidencia {relativa}: {campo} no coincide; no se sustituye")
                    evidencia[campo] = valor
                evidencia.setdefault("estado", "disponible")
            else:
                evidencia.setdefault("estado", "pendiente")
        else:
            evidencia.setdefault("estado", "pendiente")
    return metadatos, evidencias


def construir(args: argparse.Namespace) -> dict:
    raiz = args.destino.resolve()
    raiz.mkdir(parents=True, exist_ok=True)
    datos, _, fuentes = leer_fuentes(args.fuentes)
    if not 0 < args.limite_bytes <= LIMITE_BYTES:
        raise ErrorCorpus("El límite debe estar entre 1 y 20,000,000 bytes")
    if args.fuentes.resolve() == raiz / "fuentes.json":
        raise ErrorCorpus("El manifiesto de entrada debe conservarse fuera del destino fuentes.json")
    metadatos_path = args.metadatos or raiz / "metadatos.json"
    extras = leer_json(metadatos_path) if metadatos_path.exists() else {}
    if not isinstance(extras, dict):
        raise ErrorCorpus("El archivo de metadatos debe ser un objeto JSON")
    extras = extras.get("fuentes", extras)
    if not isinstance(extras, dict):
        raise ErrorCorpus("metadatos.fuentes debe ser un objeto indexado por ID")
    desconocidos = set(extras) - {f["id"] for f in fuentes}
    if desconocidos:
        raise ErrorCorpus(f"IDs ajenos al manifiesto en metadatos: {', '.join(sorted(desconocidos))}")
    indice = indexar_entradas(args.entradas, {nombre_original(f) for f in fuentes})
    registros, faltantes = [], []
    for fuente in fuentes:
        print(f"Comprobando {fuente['id']}...", flush=True)
        fuente_meta = extras.get(fuente["id"], {})
        if not isinstance(fuente_meta, dict):
            raise ErrorCorpus(f"Metadatos de {fuente['id']} deben ser un objeto")
        metadatos, evidencias = normalizar_metadatos(raiz, fuente_meta)
        original, incidencias = encontrar_original(fuente, indice[nombre_original(fuente)])
        registro = {**fuente, "categoria": "oficial", "original": original_esperado(fuente),
                    "metadatos": metadatos, "evidencias": evidencias}
        if original is None:
            faltantes.append(fuente["id"])
            registro.update({"estado_integridad": "pendiente", "representacion": {
                "tipo": "pendiente", "manifiesto": None, "partes": []}})
        else:
            registro.update({"estado_integridad": "verificado", "representacion":
                             empaquetar(raiz, fuente, original, args.limite_bytes),
                             "cache_original": {"ruta": str(original),
                                "conservado_sin_modificar": True,
                                "requerido_para_verificar": False}})
        if incidencias:
            registro["incidencias_entrada"] = incidencias
        registros.append(registro)
    manifiesto_info = {"ruta": "fuentes.json", "bytes": len(datos), "sha256": sha256_bytes(datos)}
    catalogo = {"version_esquema": VERSION,
                "generado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "limite_fragmento_bytes": args.limite_bytes,
                "manifiesto_fuentes": manifiesto_info,
                "preservacion": "Los originales de entrada permanecen sin modificar. Las partes "
                    "concatenadas en orden recuperan exactamente los bytes y SHA-256 originales.",
                "fuentes": registros}
    escribir_bytes_atomico(raiz / "fuentes.json", datos)
    escribir_json(raiz / "catalogo.json", catalogo)
    _, hash_catalogo = bytes_sha256(raiz / "catalogo.json")
    escribir_bytes_atomico(raiz / "catalogo.sha256", f"{hash_catalogo}  catalogo.json\n".encode("ascii"))
    filas, partes = [], []
    for registro in registros:
        meta = registro["metadatos"]
        filas.append({"id": registro["id"], "categoria": registro["categoria"],
                      "titulo": registro.get("titulo", ""), "editor": registro.get("editor", ""),
                      "url": registro.get("url", ""), "formato": registro.get("formato", ""),
                      "bytes_original": registro["bytes"], "sha256_original": registro["sha256"],
                      "estado_integridad": registro["estado_integridad"],
                      "representacion": registro["representacion"]["tipo"],
                      "cantidad_partes": len(registro["representacion"]["partes"]),
                      "manifiesto": registro["representacion"]["manifiesto"] or "",
                      "fecha_consulta": meta.get("fecha_consulta", ""),
                      "pagina_oficial": meta.get("pagina_oficial", ""),
                      "licencia": str(meta.get("licencia", registro.get("licencia", ""))),
                      "evidencias": len(registro["evidencias"])})
        partes.extend({"id": registro["id"], **p} for p in registro["representacion"]["partes"])
    escribir_csv(raiz / "catalogo.csv", list(filas[0]), filas)
    escribir_csv(raiz / "partes.csv", ["id", "secuencia", "ruta", "bytes", "sha256"], partes)
    print(f"Catálogo: {len(registros)} fuentes; {len(partes)} archivos; pendientes: {len(faltantes)}")
    return {"catalogo": catalogo, "faltantes": faltantes}


def argumentos() -> argparse.Namespace:
    repositorio = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fuentes", type=Path, default=repositorio / "lakehouse/fuentes.json")
    parser.add_argument("--entradas", type=Path, action="append", required=True,
                        help="Directorio de caché; repetible; busca nombres de archivo recursivamente")
    parser.add_argument("--destino", type=Path, default=repositorio / "corpus")
    parser.add_argument("--metadatos", type=Path,
                        help="JSON por ID; por omisión <destino>/metadatos.json")
    parser.add_argument("--limite-bytes", type=int, default=LIMITE_BYTES,
                        help="Máximo 20,000,000; valores menores permiten paquetes más pequeños")
    parser.add_argument("--permitir-pendientes", action="store_true",
                        help="Devuelve 0 aunque falten originales; quedan marcados como pendientes")
    return parser.parse_args()


def main() -> int:
    args = argumentos()
    try:
        resultado = construir(args)
    except (ErrorCorpus, OSError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if resultado["faltantes"] and not args.permitir_pendientes:
        print("Originales ausentes o distintos: " + ", ".join(resultado["faltantes"]), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
