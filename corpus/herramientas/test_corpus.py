"""Pruebas de límites, integridad, preservación y reconstrucción sin red.

Ejecutar: python -m unittest discover -s corpus/herramientas -p test_corpus.py
Todas las entradas/salidas de prueba usan directorios temporales del sistema.
"""

from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import errno
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from construir_corpus import construir
from corpus_lib import (
    ErrorCorpus, LIMITE_BYTES, bytes_sha256, directorio_preparacion,
    escribir_bytes_atomico, leer_json, limpiar_archivo_temporal, reintentar_bloqueo,
)
from verificar_corpus import verificar


class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory(prefix="prueba-corpus-")
        self.addCleanup(self.temporal.cleanup)
        self.base = Path(self.temporal.name)
        self.entradas = self.base / "cache"
        self.entradas.mkdir()
        self.corpus = self.base / "corpus"
        self.corpus.mkdir()
        self.fuentes = self.base / "fuentes-autorizadas.json"
        self.documento = {"descripcion": "fixture", "fuentes": []}
        for identificador, contenido in (("corto", b"csv\na\n"),
                                         ("exacto", bytes(range(32))),
                                         ("dividido", bytes(range(65)))):
            nombre = f"{identificador}.zip"
            (self.entradas / nombre).write_bytes(contenido)
            self.documento["fuentes"].append({
                "id": identificador, "titulo": f"Fuente {identificador}",
                "editor": "Editor de prueba", "url": f"https://example.invalid/{nombre}",
                "formato": "ZIP", "ruta_bronce": f"carpeta/{nombre}",
                "bytes": len(contenido), "sha256": hashlib.sha256(contenido).hexdigest(),
            })
        self.fuentes.write_bytes((json.dumps(self.documento, ensure_ascii=False, indent=3) + "\n").encode())
        (self.corpus / "evidencias").mkdir()
        (self.corpus / "evidencias/pagina.html").write_text("<html>oficial</html>", encoding="utf-8")
        metadata = {f["id"]: {
            "fecha_consulta": "2026-11-13", "pagina_oficial": f["url"],
            "licencia": {"estado": "documentada", "nota": "Fixture"},
            "wayback": {"estado": "pendiente"},
            "evidencias": [{"tipo": "pagina_oficial", "ruta": "evidencias/pagina.html"}],
        } for f in self.documento["fuentes"]}
        (self.corpus / "metadatos.json").write_text(json.dumps(metadata), encoding="utf-8")

    def construir(self, entradas=None, limite=32):
        argumentos = argparse.Namespace(destino=self.corpus, fuentes=self.fuentes,
            metadatos=None, limite_bytes=limite, entradas=entradas or [self.entradas])
        with redirect_stdout(io.StringIO()):
            return construir(argumentos)

    def test_roundtrip_limites_preservacion_y_wayback_pendiente(self):
        antes = {p.name: bytes_sha256(p) for p in self.entradas.iterdir()}
        resultado = self.construir()
        catalogo = resultado["catalogo"]
        self.assertFalse(resultado["faltantes"])
        self.assertEqual([len(f["representacion"]["partes"]) for f in catalogo["fuentes"]], [1, 1, 3])
        self.assertEqual(self.fuentes.read_bytes(), (self.corpus / "fuentes.json").read_bytes())
        self.assertEqual(antes, {p.name: bytes_sha256(p) for p in self.entradas.iterdir()})
        for fuente in catalogo["fuentes"]:
            for parte in fuente["representacion"]["partes"]:
                self.assertLessEqual((self.corpus / parte["ruta"]).stat().st_size, 32)
        reporte = verificar(self.corpus, self.fuentes, self.base / "reconstruidos")
        self.assertEqual(reporte["integridad"], "verificada")
        self.assertFalse(reporte["completo"])
        self.assertEqual(reporte["cantidad_pendientes_procedencia"], 3)
        for fuente in catalogo["fuentes"]:
            reconstruido = self.base / "reconstruidos" / fuente["id"] / fuente["original"]["nombre"]
            self.assertEqual(bytes_sha256(reconstruido), (fuente["bytes"], fuente["sha256"]))
        self.construir()  # La segunda ejecución reutiliza y comprueba las partes.

    def test_mismo_nombre_y_tamano_no_bastan_para_aceptar(self):
        impostor = self.base / "000-impostor"
        impostor.mkdir()
        (impostor / "corto.zip").write_bytes(b"XXXXXX")
        resultado = self.construir([impostor, self.entradas])
        registro = resultado["catalogo"]["fuentes"][0]
        self.assertTrue(any("SHA-256 distinto" in x for x in registro["incidencias_entrada"]))
        self.assertEqual(registro["estado_integridad"], "verificado")

    def test_corrupcion_detectada_y_reconstruccion_fallida_eliminada(self):
        self.construir()
        parte = self.corpus / "oficiales/dividido/dividido.zip.part0002"
        parte.write_bytes(b"X" * parte.stat().st_size)
        reporte = verificar(self.corpus, reconstruir=self.base / "salida")
        self.assertEqual(reporte["integridad"], "error")
        self.assertFalse((self.base / "salida/dividido/dividido.zip").exists())
        self.assertTrue(any("SHA-256" in e for r in reporte["fuentes"] for e in r["errores"]))

    def test_csv_y_evidencia_alterados_se_detectan(self):
        self.construir()
        with (self.corpus / "partes.csv").open("a", encoding="utf-8") as salida:
            salida.write("extra,1,x,1,0\n")
        (self.corpus / "evidencias/pagina.html").write_text("alterado", encoding="utf-8")
        reporte = verificar(self.corpus)
        self.assertEqual(reporte["integridad"], "error")
        self.assertTrue(any("partes.csv" in e for e in reporte["errores"]))
        self.assertTrue(any("Evidencia" in e for r in reporte["fuentes"] for e in r["errores"]))

    def test_original_ausente_se_marca_pendiente(self):
        (self.entradas / "dividido.zip").unlink()
        resultado = self.construir()
        self.assertEqual(resultado["faltantes"], ["dividido"])
        reporte = verificar(self.corpus)
        self.assertEqual(reporte["integridad"], "pendiente")
        self.assertEqual(reporte["cantidad_fuentes_verificadas"], 2)

    def test_evidencia_perdida_es_error_y_captura_no_obtenida_es_pendiente(self):
        metadatos = leer_json(self.corpus / "metadatos.json")
        metadatos["corto"]["evidencias"].append({
            "tipo": "wayback", "ruta": "evidencias/todavia-no-existe.json", "estado": "pendiente"})
        (self.corpus / "metadatos.json").write_text(json.dumps(metadatos), encoding="utf-8")
        self.construir()
        self.assertEqual(verificar(self.corpus)["integridad"], "verificada")
        (self.corpus / "evidencias/pagina.html").unlink()
        reporte = verificar(self.corpus)
        self.assertEqual(reporte["integridad"], "error")
        self.assertTrue(any("falta el archivo registrado" in e
                            for f in reporte["fuentes"] for e in f["errores"]))

    def test_no_sobrescribe_reconstrucciones_y_rechaza_destino_interno(self):
        self.construir()
        salida = self.base / "salida"
        verificar(self.corpus, reconstruir=salida)
        antes = (salida / "dividido/dividido.zip").read_bytes()
        reporte = verificar(self.corpus, reconstruir=salida)
        self.assertEqual(reporte["integridad"], "error")
        self.assertEqual(antes, (salida / "dividido/dividido.zip").read_bytes())
        with self.assertRaises(ErrorCorpus):
            verificar(self.corpus, reconstruir=self.corpus / "salida")

    def test_manifiesto_externo_y_archivo_mayor_de_limite(self):
        self.construir()
        self.fuentes.write_bytes(self.fuentes.read_bytes() + b"\n")
        with (self.corpus / "archivo-externo-enorme.bin").open("wb") as salida:
            salida.truncate(LIMITE_BYTES + 1)
        reporte = verificar(self.corpus, self.fuentes)
        self.assertEqual(reporte["integridad"], "error")
        self.assertTrue(any("externo autorizado" in e for e in reporte["errores"]))
        self.assertTrue(any("excede" in e for e in reporte["errores"]))

    def test_ruta_evidencia_no_puede_escapar(self):
        metadatos = leer_json(self.corpus / "metadatos.json")
        metadatos["corto"]["evidencias"][0]["ruta"] = "../fuentes-autorizadas.json"
        (self.corpus / "metadatos.json").write_text(json.dumps(metadatos), encoding="utf-8")
        with self.assertRaises(ErrorCorpus):
            self.construir()

    def test_limite_real_veinte_millones(self):
        grande = self.entradas / "grande.zip"
        with grande.open("wb") as salida:
            for _ in range(20):
                salida.write(b"a" * 1_000_000)
            salida.write(b"fin")
        tam, suma = bytes_sha256(grande)
        fuente = {"id": "grande", "ruta_bronce": "grande.zip", "bytes": tam, "sha256": suma}
        self.fuentes.write_text(json.dumps({"fuentes": [fuente]}), encoding="utf-8")
        (self.corpus / "metadatos.json").write_text("{}", encoding="utf-8")
        resultado = self.construir(limite=LIMITE_BYTES)
        partes = resultado["catalogo"]["fuentes"][0]["representacion"]["partes"]
        self.assertEqual([p["bytes"] for p in partes], [20_000_000, 3])
        self.assertEqual(verificar(self.corpus)["integridad"], "verificada")

    @staticmethod
    def bloqueo_windows():
        error = PermissionError(errno.EACCES, "Archivo usado por otro proceso")
        error.winerror = 32
        return error

    def test_rename_bloqueado_transitoriamente_se_reintenta_sin_copiar(self):
        rename_real = os.rename
        llamadas = []

        def rename_con_bloqueo(origen, destino):
            llamadas.append((origen, destino))
            if len(llamadas) == 1:
                raise self.bloqueo_windows()
            return rename_real(origen, destino)

        with patch("construir_corpus.os.rename", side_effect=rename_con_bloqueo), \
                patch("corpus_lib.time.sleep") as pausa:
            self.construir()
        self.assertEqual(len(llamadas), 6)  # 5 archivos más el intento bloqueado.
        pausa.assert_called_once_with(0.1)
        self.assertEqual(verificar(self.corpus)["integridad"], "verificada")

    def test_replace_y_limpieza_de_temporal_reintentan_winerror32(self):
        replace_real = os.replace
        llamadas = []

        def replace_con_bloqueo(origen, destino):
            llamadas.append((origen, destino))
            if len(llamadas) == 1:
                raise self.bloqueo_windows()
            return replace_real(origen, destino)

        destino = self.base / "atomico.json"
        with patch("corpus_lib.os.replace", side_effect=replace_con_bloqueo), \
                patch("corpus_lib.time.sleep"):
            escribir_bytes_atomico(destino, b"exacto")
        self.assertEqual(destino.read_bytes(), b"exacto")
        self.assertEqual(len(llamadas), 2)
        unlink_real = Path.unlink
        intentos = []

        def unlink_con_bloqueo(ruta):
            intentos.append(ruta)
            if len(intentos) == 1:
                raise self.bloqueo_windows()
            return unlink_real(ruta)

        with patch.object(Path, "unlink", unlink_con_bloqueo), patch("corpus_lib.time.sleep"):
            limpiar_archivo_temporal(destino)
        self.assertEqual(len(intentos), 2)
        self.assertFalse(destino.exists())

    def test_limpieza_de_directorio_bloqueado_se_reintenta(self):
        import shutil
        rmtree_real = shutil.rmtree
        llamadas = []

        def rmtree_con_bloqueo(ruta):
            llamadas.append(ruta)
            if len(llamadas) == 1:
                raise self.bloqueo_windows()
            return rmtree_real(ruta)

        with patch("corpus_lib.shutil.rmtree", side_effect=rmtree_con_bloqueo), \
                patch("corpus_lib.time.sleep"):
            with directorio_preparacion(self.corpus, ".prueba-bloqueada-") as preparacion:
                (preparacion / "parte").write_bytes(b"datos")
        self.assertEqual(len(llamadas), 2)
        self.assertFalse(preparacion.exists())

    def test_reintentos_acotados_y_errores_no_transitorios_no_se_reintentan(self):
        with patch("corpus_lib.time.sleep") as pausa:
            with patch("corpus_lib.os.rename", side_effect=self.bloqueo_windows()) as mover:
                with self.assertRaises(PermissionError):
                    reintentar_bloqueo(lambda: os.rename("x", "y"), intentos=3)
                self.assertEqual(mover.call_count, 3)
                self.assertEqual(pausa.call_count, 2)
            with patch("corpus_lib.os.rename", side_effect=OSError(errno.ENOSPC, "Sin espacio")) as mover:
                with self.assertRaises(OSError):
                    reintentar_bloqueo(lambda: os.rename("x", "y"), intentos=3)
                self.assertEqual(mover.call_count, 1)

    def test_reanudacion_de_partes_identicas_sin_manifiesto(self):
        self.construir()
        carpeta = self.corpus / "oficiales/dividido"
        (carpeta / "manifiesto.json").unlink()
        (carpeta / "dividido.zip.part0002").unlink()
        conservada = carpeta / "dividido.zip.part0001"
        antes = (bytes_sha256(conservada), conservada.stat().st_mtime_ns)
        self.construir()
        self.assertEqual(antes, (bytes_sha256(conservada), conservada.stat().st_mtime_ns))
        self.assertEqual(verificar(self.corpus)["integridad"], "verificada")
        self.assertFalse(list(self.corpus.glob(".dividido-*")))

    def test_reanudacion_no_reemplaza_partes_incompatibles(self):
        self.construir()
        carpeta = self.corpus / "oficiales/dividido"
        (carpeta / "manifiesto.json").unlink()
        incompatible = carpeta / "dividido.zip.part0001"
        incompatible.write_bytes(b"X" * 32)
        with self.assertRaises(ErrorCorpus):
            self.construir()
        self.assertEqual(incompatible.read_bytes(), b"X" * 32)

    def test_main_incluye_inventarios_auxiliares_y_propaga_corrupcion(self):
        self.construir()
        inicial = verificar(self.corpus)
        self.assertEqual(inicial["categorias_adicionales"]["integridad"], "no_incluidas")
        for numero, categoria in enumerate(("auxiliares_cartograficos", "sinteticos"), 1):
            carpeta = self.corpus / categoria
            (carpeta / "datos").mkdir(parents=True)
            contenido = categoria.encode("utf-8")
            (carpeta / "datos/entrada.bin").write_bytes(contenido)
            inventario = {"version": 1, "categoria": categoria, "archivos": [{
                "ruta": "datos/entrada.bin", "bytes": len(contenido),
                "sha256": hashlib.sha256(contenido).hexdigest()}],
                "total_archivos_inventariados": 1, "total_bytes_inventariados": len(contenido)}
            (carpeta / "inventario.json").write_text(json.dumps(inventario), encoding="utf-8")
            reporte = verificar(self.corpus)
            if numero == 1:
                self.assertEqual(reporte["integridad"], "error")
                self.assertTrue(any("sinteticos" in e for e in reporte["errores"]))
        self.assertEqual(reporte["integridad"], "verificada")
        self.assertEqual(reporte["categorias_adicionales"]["cantidad_archivos"], 2)
        self.assertEqual(len(reporte["categorias_adicionales"]["categorias"]), 2)
        (self.corpus / "sinteticos/datos/entrada.bin").write_bytes(b"alteracion")
        reporte = verificar(self.corpus)
        self.assertEqual(reporte["integridad"], "error")
        self.assertEqual(reporte["categorias_adicionales"]["cantidad_archivos"], 1)
        self.assertTrue(any("sinteticos" in e and "SHA-256" in e for e in reporte["errores"]))


if __name__ == "__main__":
    unittest.main()
