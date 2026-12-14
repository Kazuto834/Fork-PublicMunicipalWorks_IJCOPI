#!/usr/bin/env python3
"""Verifica respaldos cartograficos y sinteticos sin los archivos originales.

Uso: python corpus/herramientas/verificar_auxiliares.py --corpus corpus --json
Lee exclusivamente las dos categorias respaldadas; no genera ni modifica datos.
Los inventarios no se incluyen en sus propias sumas. Salida: 0 correcto, 1 error.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import sys


CATEGORIAS = ("auxiliares_cartograficos", "sinteticos")
LIMITE_BYTES = 20_000_000
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def _dentro(ruta, raiz):
    try:
        ruta.relative_to(raiz)
        return True
    except ValueError:
        return False


def _ruta_segura(base, relativa):
    """Acepta rutas POSIX relativas, portables y contenidas en la categoria."""
    if not isinstance(relativa, str) or not relativa or "\x00" in relativa:
        raise ValueError("ruta debe ser texto relativo no vacio")
    partes = relativa.split("/")
    if ("\\" in relativa or ":" in relativa
            or PureWindowsPath(relativa).drive
            or PurePosixPath(relativa).is_absolute()
            or any(p in ("", ".", "..") for p in partes)):
        raise ValueError("ruta no relativa/portable o con traversal: " + repr(relativa))
    ruta = base.joinpath(*partes)
    if not _dentro(ruta.resolve(), base.resolve()):
        raise ValueError("ruta fuera de la categoria: " + relativa)
    return ruta


def _objeto_sin_claves_duplicadas(pares):
    objeto = {}
    for clave, valor in pares:
        if clave in objeto:
            raise ValueError("clave JSON duplicada: " + clave)
        objeto[clave] = valor
    return objeto


def _bytes_sha256(ruta):
    suma = hashlib.sha256()
    tamano = 0
    with ruta.open("rb") as entrada:
        for bloque in iter(lambda: entrada.read(1024 * 1024), b""):
            tamano += len(bloque)
            suma.update(bloque)
    return tamano, suma.hexdigest()


def _archivos_locales(base, errores):
    """Enumera tambien archivos ocultos, sin seguir enlaces de directorio."""
    encontrados = set()
    real = base.resolve()
    directorios = [base]
    visitados = {real}
    while directorios:
        carpeta = directorios.pop()
        try:
            with os.scandir(str(carpeta)) as entrada:
                elementos = sorted(entrada, key=lambda e: e.name)
        except OSError as exc:
            errores.append("No se puede enumerar {}: {}".format(carpeta, exc))
            continue
        for elemento in elementos:
            ruta = Path(elemento.path)
            relativa = ruta.relative_to(base).as_posix()
            try:
                resuelta = ruta.resolve()
                if not _dentro(resuelta, real):
                    errores.append("Ruta fuera de la categoria: " + relativa)
                    continue
                if elemento.is_symlink() and elemento.is_dir():
                    errores.append("Enlace de directorio no admitido: " + relativa)
                elif elemento.is_dir(follow_symlinks=False):
                    if resuelta in visitados:
                        errores.append("Directorio repetido o ciclico: " + relativa)
                    else:
                        visitados.add(resuelta)
                        directorios.append(ruta)
                elif elemento.is_file():
                    encontrados.add(relativa)
                    if ruta.stat().st_size > LIMITE_BYTES:
                        errores.append("Archivo excede 20,000,000 bytes: " + relativa)
                else:
                    errores.append("No es archivo regular ni directorio: " + relativa)
            except (OSError, RuntimeError) as exc:
                errores.append("No se puede inspeccionar {}: {}".format(relativa, exc))
    return encontrados


def _verificar_originales_cartograficos(base, documento, rutas, verificadas, errores):
    """Valida cada original por concatenacion ordenada, sin reconstruir archivos.

    originales_cartograficos fija nombre/bytes/SHA-256 del original y una lista
    ordenada de rutas a sus partes, que tambien deben pasar el inventario normal.
    Una sola parte representa un original conservado entero.
    """
    originales = documento.get("originales_cartograficos", [])
    if not isinstance(originales, list):
        errores.append("originales_cartograficos debe ser una lista")
        return 0, 0
    cantidad, total = 0, 0
    nombres = set()
    for numero, original in enumerate(originales, 1):
        etiqueta = "Original cartografico {}".format(numero)
        if not isinstance(original, dict):
            errores.append(etiqueta + ": debe ser un objeto")
            continue
        nombre = original.get("nombre")
        if not isinstance(nombre, str) or not nombre or nombre in nombres:
            errores.append(etiqueta + ": nombre ausente o duplicado")
            continue
        nombres.add(nombre)
        etiqueta = nombre
        tamano = original.get("bytes")
        suma = original.get("sha256")
        partes = original.get("partes")
        if type(tamano) is not int or tamano < 0:
            errores.append(etiqueta + ": bytes del original debe ser entero no negativo")
            continue
        if not isinstance(suma, str) or SHA256.fullmatch(suma) is None:
            errores.append(etiqueta + ": SHA-256 del original invalido")
            continue
        if not isinstance(partes, list) or not partes:
            errores.append(etiqueta + ": partes debe ser una lista ordenada no vacia")
            continue
        digest = hashlib.sha256()
        bytes_reales = 0
        partes_vistas = set()
        completo = True
        for relativa in partes:
            try:
                ruta = _ruta_segura(base, relativa)
                if relativa in partes_vistas:
                    raise ValueError("Fragmento repetido en el original: " + relativa)
                partes_vistas.add(relativa)
                if relativa not in rutas:
                    raise ValueError("Fragmento no inventariado: " + relativa)
                if relativa not in verificadas:
                    raise ValueError("Fragmento no verificado: " + relativa)
                with ruta.open("rb") as entrada:
                    for bloque in iter(lambda: entrada.read(1024 * 1024), b""):
                        bytes_reales += len(bloque)
                        digest.update(bloque)
            except (OSError, ValueError, RuntimeError) as exc:
                errores.append(etiqueta + ": " + str(exc))
                completo = False
        if not completo:
            continue
        if bytes_reales != tamano:
            errores.append(etiqueta + ": bytes del original concatenado no coinciden")
        if digest.hexdigest() != suma:
            errores.append(etiqueta + ": SHA-256 original concatenado no coincide")
        if (bytes_reales, digest.hexdigest()) == (tamano, suma):
            cantidad += 1
            total += bytes_reales
    return cantidad, total


def _verificar_categoria(raiz, categoria):
    errores = []
    resultado = {"categoria": categoria, "integridad": "error", "errores": errores,
                 "cantidad_archivos": 0, "bytes_verificados": 0,
                 "cantidad_originales_cartograficos": 0,
                 "bytes_originales_cartograficos_verificados": 0}
    base = raiz / categoria
    try:
        if not _dentro(base.resolve(), raiz):
            errores.append("Directorio de categoria fuera del corpus")
            return resultado
        if not base.is_dir():
            errores.append("Falta directorio de categoria")
            resultado["integridad"] = "ausente"
            return resultado
        archivos_locales = _archivos_locales(base, errores)
        inventario = _ruta_segura(base, "inventario.json")
        if inventario.stat().st_size > LIMITE_BYTES:
            errores.append("inventario.json excede 20,000,000 bytes")
            return resultado
        with inventario.open("r", encoding="utf-8") as entrada:
            documento = json.load(entrada, object_pairs_hook=_objeto_sin_claves_duplicadas)
    except (OSError, ValueError, RuntimeError) as exc:
        errores.append("No se puede leer inventario.json: " + str(exc))
        return resultado

    if not isinstance(documento, dict):
        errores.append("inventario.json debe contener un objeto")
        return resultado
    if type(documento.get("version")) is not int or documento["version"] != 1:
        errores.append("Version de inventario no admitida; se requiere 1")
    if documento.get("categoria") != categoria:
        errores.append("Categoria del inventario no coincide con su directorio")
    registros = documento.get("archivos")
    if not isinstance(registros, list) or not registros:
        errores.append("archivos debe ser una lista no vacia")
        return resultado

    rutas = set()
    verificadas = set()
    identidades = set()
    suma_declarada = 0
    tamanos_validos = True
    for numero, registro in enumerate(registros, 1):
        etiqueta = "Registro {}".format(numero)
        if not isinstance(registro, dict):
            errores.append(etiqueta + ": debe ser un objeto")
            tamanos_validos = False
            continue
        relativa = registro.get("ruta")
        try:
            ruta = _ruta_segura(base, relativa)
        except (OSError, ValueError, RuntimeError) as exc:
            errores.append(etiqueta + ": " + str(exc))
            ruta = None
        if ruta is not None:
            etiqueta = relativa
            identidad = os.path.normcase(str(ruta.resolve()))
            if relativa == "inventario.json":
                errores.append("inventario.json no puede inventariarse a si mismo")
                ruta = None
            elif relativa in rutas or identidad in identidades:
                errores.append("Ruta duplicada: " + relativa)
                ruta = None
            rutas.add(relativa)
            identidades.add(identidad)

        tamano = registro.get("bytes")
        suma = registro.get("sha256")
        tamano_valido = type(tamano) is int and 0 <= tamano <= LIMITE_BYTES
        suma_valida = isinstance(suma, str) and SHA256.fullmatch(suma) is not None
        if not tamano_valido:
            errores.append(etiqueta + ": bytes debe ser entero entre 0 y 20,000,000")
            tamanos_validos = False
        else:
            suma_declarada += tamano
        if not suma_valida:
            errores.append(etiqueta + ": SHA-256 debe contener 64 caracteres hexadecimales minusculos")
        if ruta is None or not tamano_valido or not suma_valida:
            continue
        try:
            if not ruta.is_file():
                errores.append("Falta archivo inventariado: " + relativa)
                continue
            tamano_real, suma_real = _bytes_sha256(ruta)
            if tamano_real != tamano:
                errores.append(relativa + ": bytes no coinciden")
            if suma_real != suma:
                errores.append(relativa + ": SHA-256 no coincide")
            if (tamano_real, suma_real) == (tamano, suma):
                resultado["cantidad_archivos"] += 1
                resultado["bytes_verificados"] += tamano_real
                verificadas.add(relativa)
        except OSError as exc:
            errores.append("No se puede leer {}: {}".format(relativa, exc))

    cuenta = documento.get("total_archivos_inventariados")
    if type(cuenta) is not int or cuenta != len(registros):
        errores.append("total_archivos_inventariados no coincide con archivos")
    total = documento.get("total_bytes_inventariados")
    if type(total) is not int or total < 0 or (tamanos_validos and total != suma_declarada):
        errores.append("total_bytes_inventariados no coincide con la suma declarada")
    for extra in sorted(archivos_locales - rutas - {"inventario.json"}):
        errores.append("Archivo local no inventariado: " + extra)
    if categoria == "auxiliares_cartograficos":
        cantidad, bytes_originales = _verificar_originales_cartograficos(
            base, documento, rutas, verificadas, errores)
        resultado["cantidad_originales_cartograficos"] = cantidad
        resultado["bytes_originales_cartograficos_verificados"] = bytes_originales
    elif "originales_cartograficos" in documento:
        errores.append("originales_cartograficos solo se admite en auxiliares_cartograficos")
    if not errores:
        resultado["integridad"] = "verificada"
    return resultado


def verificar_auxiliares(corpus_root):
    """Devuelve errores y conteos de ambas categorias; nunca lee sus originales.

    cantidad_archivos y bytes_verificados cuentan solo entradas que pasan ambas
    comprobaciones. Las rutas fuente_repositorio son contexto de procedencia y no
    se abren, por lo que el respaldo puede verificarse en otra computadora.
    """
    raiz = Path(corpus_root).resolve()
    categorias = [_verificar_categoria(raiz, nombre) for nombre in CATEGORIAS]
    errores = ["{}: {}".format(c["categoria"], error)
               for c in categorias for error in c["errores"]]
    return {"integridad": "error" if errores else "verificada", "errores": errores,
            "categorias": categorias,
            "cantidad_archivos": sum(c["cantidad_archivos"] for c in categorias),
            "bytes_verificados": sum(c["bytes_verificados"] for c in categorias),
            "cantidad_originales_cartograficos": sum(
                c["cantidad_originales_cartograficos"] for c in categorias),
            "bytes_originales_cartograficos_verificados": sum(
                c["bytes_originales_cartograficos_verificados"] for c in categorias)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--json", action="store_true", help="Imprime informe JSON")
    args = parser.parse_args()
    try:
        informe = verificar_auxiliares(args.corpus)
    except (OSError, ValueError, RuntimeError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(informe, ensure_ascii=False, indent=2))
    else:
        print("Integridad auxiliar: {}; archivos verificados: {}; bytes: {}".format(
            informe["integridad"], informe["cantidad_archivos"], informe["bytes_verificados"]))
        for error in informe["errores"]:
            print("  " + error)
    return 1 if informe["errores"] else 0


if __name__ == "__main__":
    sys.exit(main())
