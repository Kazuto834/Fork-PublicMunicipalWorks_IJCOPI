"""Pruebas de integridad de las categorias auxiliares, sin red ni datos reales.

python -m unittest discover -s corpus/herramientas -p test_auxiliares.py
"""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from verificar_auxiliares import CATEGORIAS, verificar_auxiliares


class AuxiliaresTests(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory(prefix="prueba-auxiliares-")
        self.addCleanup(self.temporal.cleanup)
        self.base = Path(self.temporal.name)
        self.corpus = self.base / "respaldo-portable"
        for categoria in CATEGORIAS:
            carpeta = self.corpus / categoria
            (carpeta / "datos").mkdir(parents=True)
            contenido = ("Respaldo " + categoria + "\n").encode("utf-8")
            (carpeta / "datos/entrada.bin").write_bytes(contenido)
            documento = {
                "version": 1, "categoria": categoria,
                "archivos": [{"ruta": "datos/entrada.bin", "bytes": len(contenido),
                              "sha256": hashlib.sha256(contenido).hexdigest(),
                              "fuente_repositorio": "no/existe/original.bin"}],
                "total_archivos_inventariados": 1,
                "total_bytes_inventariados": len(contenido),
            }
            self.guardar_inventario(documento, categoria)

    def leer_inventario(self, categoria=CATEGORIAS[0]):
        return json.loads((self.corpus / categoria / "inventario.json").read_text(encoding="utf-8"))

    def guardar_inventario(self, documento, categoria=CATEGORIAS[0]):
        (self.corpus / categoria / "inventario.json").write_text(
            json.dumps(documento, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def exigir_error(self, texto):
        informe = verificar_auxiliares(self.corpus)
        self.assertEqual(informe["integridad"], "error")
        self.assertTrue(any(texto in e for e in informe["errores"]), informe)
        return informe

    def test_portable_verifica_sin_originales_y_sin_modificar_archivos(self):
        antes = {p.relative_to(self.corpus).as_posix(): p.read_bytes()
                 for p in self.corpus.rglob("*") if p.is_file()}
        informe = verificar_auxiliares(self.corpus)
        self.assertEqual(informe["integridad"], "verificada")
        self.assertEqual(informe["errores"], [])
        self.assertEqual(informe["cantidad_archivos"], 2)
        self.assertEqual(informe["bytes_verificados"], sum(
            len(v) for k, v in antes.items() if not k.endswith("inventario.json")))
        despues = {p.relative_to(self.corpus).as_posix(): p.read_bytes()
                   for p in self.corpus.rglob("*") if p.is_file()}
        self.assertEqual(antes, despues)

    def test_modificacion_de_un_byte_conservando_tamano_es_detectada(self):
        ruta = self.corpus / CATEGORIAS[0] / "datos/entrada.bin"
        anterior = ruta.read_bytes()
        ruta.write_bytes(bytes([anterior[0] ^ 1]) + anterior[1:])
        self.assertEqual(ruta.stat().st_size, len(anterior))
        informe = self.exigir_error("SHA-256 no coincide")
        self.assertEqual(informe["cantidad_archivos"], 1)

    def test_original_fragmentado_detecta_cambio_aunque_se_actualice_hash_de_parte(self):
        carpeta = self.corpus / CATEGORIAS[0]
        primera = (carpeta / "datos/entrada.bin").read_bytes()
        segunda = b"Segundo fragmento del original\n"
        segunda_ruta = carpeta / "datos/fragmento002.bin"
        segunda_ruta.write_bytes(segunda)
        documento = self.leer_inventario()
        documento["archivos"].append({
            "ruta": "datos/fragmento002.bin", "bytes": len(segunda),
            "sha256": hashlib.sha256(segunda).hexdigest()})
        documento["total_archivos_inventariados"] = 2
        documento["total_bytes_inventariados"] += len(segunda)
        documento["originales_cartograficos"] = [{
            "nombre": "original.geojson", "bytes": len(primera) + len(segunda),
            "sha256": hashlib.sha256(primera + segunda).hexdigest(),
            "partes": ["datos/entrada.bin", "datos/fragmento002.bin"]}]
        self.guardar_inventario(documento)
        correcto = verificar_auxiliares(self.corpus)
        self.assertEqual(correcto["integridad"], "verificada")
        self.assertEqual(correcto["cantidad_originales_cartograficos"], 1)
        self.assertEqual(correcto["bytes_originales_cartograficos_verificados"],
                         len(primera) + len(segunda))
        alterada = bytes([segunda[0] ^ 1]) + segunda[1:]
        segunda_ruta.write_bytes(alterada)
        documento["archivos"][-1]["sha256"] = hashlib.sha256(alterada).hexdigest()
        self.guardar_inventario(documento)
        informe = self.exigir_error("SHA-256 original concatenado no coincide")
        self.assertEqual(informe["cantidad_archivos"], 3)
        self.assertEqual(informe["cantidad_originales_cartograficos"], 0)

    def test_falta_archivo_y_tamano_alterado(self):
        ruta = self.corpus / CATEGORIAS[0] / "datos/entrada.bin"
        ruta.write_bytes(ruta.read_bytes() + b"extra")
        self.exigir_error("bytes no coinciden")
        ruta.unlink()
        self.exigir_error("Falta archivo inventariado")

    def test_archivo_oculto_y_otro_inventario_anidado_no_se_omiten(self):
        carpeta = self.corpus / CATEGORIAS[0] / "datos"
        (carpeta / ".extra").write_bytes(b"oculto")
        (carpeta / "inventario.json").write_text("{}", encoding="utf-8")
        informe = self.exigir_error("Archivo local no inventariado: datos/.extra")
        self.assertTrue(any("datos/inventario.json" in e for e in informe["errores"]))

    def test_rutas_no_portables_y_traversal_son_rechazados(self):
        for relativa in ("../fuera.bin", "/fuera.bin", "C:/fuera.bin",
                         "C:fuera.bin", "datos\\entrada.bin", "datos/./entrada.bin",
                         "datos//entrada.bin", "datos/entrada.bin:secreto"):
            with self.subTest(ruta=relativa):
                documento = self.leer_inventario()
                documento["archivos"][0]["ruta"] = relativa
                self.guardar_inventario(documento)
                self.exigir_error("ruta no relativa/portable")

    def test_enlace_a_archivo_fuera_del_corpus_es_rechazado(self):
        fuera = self.base / "fuera.bin"
        fuera.write_bytes(b"archivo externo")
        enlace = self.corpus / CATEGORIAS[0] / "datos/enlace.bin"
        try:
            enlace.symlink_to(fuera)
        except (OSError, NotImplementedError) as exc:
            self.skipTest("El sistema no permite crear enlaces simbolicos: " + str(exc))
        self.exigir_error("fuera de la categoria")

    def test_totales_incoherentes_y_ruta_duplicada_son_detectados(self):
        documento = self.leer_inventario()
        documento["archivos"].append(dict(documento["archivos"][0]))
        self.guardar_inventario(documento)
        informe = self.exigir_error("Ruta duplicada")
        self.assertTrue(any("total_archivos_inventariados" in e for e in informe["errores"]))
        self.assertTrue(any("total_bytes_inventariados" in e for e in informe["errores"]))

    def test_categoria_ausente_e_inventario_json_invalido(self):
        shutil.rmtree(str(self.corpus / CATEGORIAS[1]))
        self.exigir_error("Falta directorio de categoria")
        (self.corpus / CATEGORIAS[0] / "inventario.json").write_text("{", encoding="utf-8")
        self.exigir_error("No se puede leer inventario.json")

    def test_tipos_erroneos_no_se_aceptan_como_tamanos_o_versiones(self):
        documento = self.leer_inventario()
        documento["version"] = True
        documento["archivos"][0]["bytes"] = True
        documento["archivos"][0]["sha256"] = "a" * 63
        self.guardar_inventario(documento)
        informe = self.exigir_error("bytes debe ser entero")
        self.assertTrue(any("Version de inventario" in e for e in informe["errores"]))
        self.assertTrue(any("64 caracteres" in e for e in informe["errores"]))

    def test_cli_devuelve_uno_ante_corrupcion(self):
        verificador = Path(__file__).resolve().with_name("verificar_auxiliares.py")
        comando = [sys.executable, str(verificador), "--corpus", str(self.corpus), "--json"]
        correcto = subprocess.run(comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(correcto.returncode, 0, correcto.stderr)
        self.assertEqual(json.loads(correcto.stdout)["integridad"], "verificada")
        (self.corpus / CATEGORIAS[0] / "datos/entrada.bin").write_bytes(b"alterado")
        corrupto = subprocess.run(comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(corrupto.returncode, 1, corrupto.stderr)
        self.assertEqual(json.loads(corrupto.stdout)["integridad"], "error")


if __name__ == "__main__":
    unittest.main()
