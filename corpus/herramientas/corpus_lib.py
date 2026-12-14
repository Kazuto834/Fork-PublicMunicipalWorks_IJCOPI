"""Utilidades sin dependencias para el corpus de fuentes oficiales.

Las rutas de los catálogos son relativas al corpus, usan '/' y no pueden salir
de su directorio. Los archivos de entrada se abren exclusivamente para lectura.
"""

from __future__ import annotations

import csv
from contextlib import contextmanager
import errno
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
import uuid
import warnings
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

LIMITE_BYTES = 20_000_000
BLOQUE_BYTES = 1024 * 1024
VERSION = 1
ID_VALIDO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
SHA_VALIDO = re.compile(r"^[0-9a-f]{64}$")


class ErrorCorpus(ValueError):
    """Entrada inválida o incoherente; no se acepta una sustitución silenciosa."""


def reintentar_bloqueo(operacion, intentos: int = 15):
    """Reintenta solamente bloqueos transitorios, con espera total <=11,5 s.

    Windows puede bloquear brevemente un archivo recién cerrado mientras un
    antivirus lo inspecciona. No se reintentan errores de datos, espacio, rutas
    ni permisos permanentes de Unix; el último error original se propaga.
    """
    if intentos < 1:
        raise ValueError("intentos debe ser positivo")
    for intento in range(intentos):
        try:
            return operacion()
        except OSError as exc:
            bloqueo = (getattr(exc, "winerror", None) in (5, 32, 33)
                       or exc.errno in (errno.EBUSY, errno.ETXTBSY))
            if not bloqueo or intento + 1 == intentos:
                raise
            time.sleep(min(0.1 * (2 ** intento), 1.0))


def limpiar_archivo_temporal(ruta: Path) -> None:
    """Elimina un temporal propio sin ocultar el error principal del proceso."""
    hay_error_previo = sys.exc_info()[0] is not None
    try:
        if ruta.exists():
            reintentar_bloqueo(ruta.unlink)
    except OSError as exc:
        if not hay_error_previo:
            raise
        warnings.warn(f"No se pudo limpiar el temporal {ruta}: {exc}", RuntimeWarning)


@contextmanager
def directorio_preparacion(raiz: Path, prefijo: str):
    """Crea y limpia únicamente el directorio nuevo de esta ejecución."""
    ruta = Path(tempfile.mkdtemp(prefix=prefijo, dir=str(raiz)))
    try:
        yield ruta
    finally:
        hay_error_previo = sys.exc_info()[0] is not None
        # La eliminación recursiva queda limitada al temporal recién creado.
        if ruta.resolve().parent != raiz.resolve() or not ruta.name.startswith(prefijo):
            raise ErrorCorpus(f"Se rechaza limpiar un temporal fuera de su raíz: {ruta}")
        try:
            if ruta.exists():
                reintentar_bloqueo(lambda: shutil.rmtree(str(ruta)))
        except OSError as exc:
            if not hay_error_previo:
                raise
            warnings.warn(f"No se pudo limpiar la preparación {ruta}: {exc}", RuntimeWarning)


def leer_json(ruta: Path) -> Any:
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def bytes_sha256(ruta: Path) -> tuple[int, str]:
    suma = hashlib.sha256()
    tam = 0
    with ruta.open("rb") as entrada:
        for bloque in iter(lambda: entrada.read(BLOQUE_BYTES), b""):
            suma.update(bloque)
            tam += len(bloque)
    return tam, suma.hexdigest()


def sha256_bytes(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def escribir_bytes_atomico(ruta: Path, datos: bytes) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = ruta.with_name(ruta.name + f".temporal-{uuid.uuid4().hex}")
    try:
        with temporal.open("xb") as salida:
            salida.write(datos)
        reintentar_bloqueo(lambda: os.replace(temporal, ruta))
    finally:
        limpiar_archivo_temporal(temporal)


def escribir_json(ruta: Path, datos: Any) -> None:
    escribir_bytes_atomico(
        ruta, (json.dumps(datos, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )


def escribir_csv(ruta: Path, campos: list[str], filas: list[dict]) -> None:
    temporal = ruta.with_name(ruta.name + f".temporal-{uuid.uuid4().hex}")
    try:
        with temporal.open("x", encoding="utf-8", newline="") as salida:
            escritor = csv.DictWriter(salida, fieldnames=campos, lineterminator="\n")
            escritor.writeheader()
            escritor.writerows(filas)
        reintentar_bloqueo(lambda: os.replace(temporal, ruta))
    finally:
        limpiar_archivo_temporal(temporal)


def esta_dentro(ruta: Path, raiz: Path) -> bool:
    """Equivalente portable a Path.is_relative_to, también en Python 3.8."""
    try:
        ruta.relative_to(raiz)
        return True
    except ValueError:
        return False


def ruta_segura(raiz: Path, relativa: str) -> Path:
    if not isinstance(relativa, str) or not relativa or "\\" in relativa:
        raise ErrorCorpus(f"Ruta relativa no portable: {relativa!r}")
    pura = PurePosixPath(relativa)
    if (pura.is_absolute() or PureWindowsPath(relativa).drive
            or any(p in ("..", ".") or ":" in p for p in pura.parts)):
        raise ErrorCorpus(f"Ruta fuera del corpus: {relativa!r}")
    destino = (raiz / Path(*pura.parts)).resolve()
    if not esta_dentro(destino, raiz.resolve()):
        raise ErrorCorpus(f"Ruta fuera del corpus: {relativa!r}")
    return destino


def nombre_original(fuente: dict) -> str:
    ruta = fuente.get("ruta_bronce", "")
    if not isinstance(ruta, str) or "\\" in ruta:
        raise ErrorCorpus("ruta_bronce debe ser una ruta portable")
    nombre = PurePosixPath(ruta).name
    if not nombre or nombre in (".", "..") or ":" in nombre:
        raise ErrorCorpus(f"Nombre de archivo inválido: {ruta!r}")
    return nombre


def leer_fuentes(ruta: Path) -> tuple[bytes, dict, list[dict]]:
    datos = ruta.read_bytes()
    doc = json.loads(datos.decode("utf-8-sig"))
    if not isinstance(doc, dict):
        raise ErrorCorpus("El manifiesto de fuentes debe ser un objeto JSON")
    fuentes = doc.get("fuentes")
    if not isinstance(fuentes, list) or not fuentes:
        raise ErrorCorpus("El manifiesto debe contener una lista no vacía 'fuentes'")
    ids = set()
    for fuente in fuentes:
        if not isinstance(fuente, dict):
            raise ErrorCorpus("Cada fuente debe ser un objeto")
        identificador = fuente.get("id", "")
        if not isinstance(identificador, str) or not ID_VALIDO.fullmatch(identificador):
            raise ErrorCorpus(f"ID inválido: {identificador!r}")
        if identificador in ids:
            raise ErrorCorpus(f"ID duplicado: {identificador}")
        ids.add(identificador)
        tam = fuente.get("bytes")
        if type(tam) is not int or tam <= 0:
            raise ErrorCorpus(f"{identificador}: bytes debe ser un entero positivo")
        if not isinstance(fuente.get("sha256"), str) or not SHA_VALIDO.fullmatch(fuente["sha256"]):
            raise ErrorCorpus(f"{identificador}: SHA-256 inválido")
        nombre_original(fuente)
    return datos, doc, fuentes


def original_esperado(fuente: dict) -> dict:
    return {"nombre": nombre_original(fuente), "bytes": fuente["bytes"],
            "sha256": fuente["sha256"]}


def manifiesto_representacion(fuente: dict, limite: int, partes: list[dict]) -> dict:
    return {
        "version_esquema": VERSION,
        "id": fuente["id"],
        "original": original_esperado(fuente),
        "limite_fragmento_bytes": limite,
        "tipo": "fragmentos" if fuente["bytes"] > limite else "archivo",
        "reconstruccion": "Concatenar partes por secuencia ascendente, sin separadores.",
        "partes": partes,
    }


def nombres_partes(fuente: dict, limite: int) -> list[str]:
    cantidad = (fuente["bytes"] + limite - 1) // limite
    nombre = nombre_original(fuente)
    if cantidad == 1:
        return [nombre]
    ancho = max(4, len(str(cantidad)))
    return [f"{nombre}.part{i:0{ancho}d}" for i in range(1, cantidad + 1)]


def validar_partes(raiz: Path, fuente: dict, partes: Any, limite: int,
                   reconstruir: Path | None = None) -> list[str]:
    """Valida cada parte y el SHA de concatenación en una sola pasada.

    Si se solicita salida, abre con 'xb': nunca reemplaza un archivo existente.
    Una reconstrucción que no supera la validación se elimina.
    """
    errores: list[str] = []
    if type(limite) is not int or not 0 < limite <= LIMITE_BYTES:
        return ["Límite de fragmentos inválido"]
    if not isinstance(partes, list):
        return ["La lista de partes es inválida"]
    nombres = nombres_partes(fuente, limite)
    if len(partes) != len(nombres):
        errores.append(f"Se esperaban {len(nombres)} partes; hay {len(partes)}")
    suma = hashlib.sha256()
    total = 0
    salida = None
    terminado = False
    try:
        if reconstruir is not None:
            reconstruir.parent.mkdir(parents=True, exist_ok=True)
            salida = reconstruir.open("xb")
        for indice, parte in enumerate(partes, 1):
            if not isinstance(parte, dict):
                errores.append(f"Parte {indice}: registro inválido")
                continue
            if parte.get("secuencia") != indice:
                errores.append(f"Parte {indice}: secuencia inválida")
            nombre = nombres[indice - 1] if indice <= len(nombres) else "<sobrante>"
            ruta_esperada = f"oficiales/{fuente['id']}/{nombre}"
            if parte.get("ruta") != ruta_esperada:
                errores.append(f"Parte {indice}: ruta distinta de {ruta_esperada}")
            esperado = min(limite, max(0, fuente["bytes"] - (indice - 1) * limite))
            if type(parte.get("bytes")) is not int or parte.get("bytes") != esperado:
                errores.append(f"Parte {indice}: bytes registrados incorrectos")
            if not isinstance(parte.get("sha256"), str) or not SHA_VALIDO.fullmatch(parte["sha256"]):
                errores.append(f"Parte {indice}: SHA-256 registrado inválido")
            try:
                ruta = ruta_segura(raiz, parte.get("ruta"))
                contador, hash_parte = 0, hashlib.sha256()
                with ruta.open("rb") as entrada:
                    for bloque in iter(lambda: entrada.read(BLOQUE_BYTES), b""):
                        contador += len(bloque)
                        total += len(bloque)
                        hash_parte.update(bloque)
                        suma.update(bloque)
                        if salida is not None:
                            salida.write(bloque)
                if contador > limite or contador > LIMITE_BYTES:
                    errores.append(f"Parte {indice}: excede el límite de bytes")
                if contador != parte.get("bytes"):
                    errores.append(f"Parte {indice}: tamaño real no coincide")
                if hash_parte.hexdigest() != parte.get("sha256"):
                    errores.append(f"Parte {indice}: SHA-256 no coincide")
            except (OSError, ErrorCorpus) as exc:
                errores.append(f"Parte {indice}: {exc}")
        if total != fuente["bytes"]:
            errores.append(f"Original: {total} bytes reconstruidos; esperados {fuente['bytes']}")
        if suma.hexdigest() != fuente["sha256"]:
            errores.append("Original: SHA-256 de la concatenación no coincide")
        terminado = True
    finally:
        if salida is not None:
            salida.close()
            if errores or not terminado:
                reintentar_bloqueo(reconstruir.unlink)
    return errores
