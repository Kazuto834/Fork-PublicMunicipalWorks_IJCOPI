"""Pruebas de integridad y límites de afirmaciones de la revisión, sin red."""

import csv
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from corpus_lib import ErrorCorpus
import registrar_revision_snapshots as registrar
import verificar_revision_snapshots as verificar


class VerificacionRevisionTests(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory(prefix="verificar-revision-")
        self.addCleanup(self.temporal.cleanup)
        self.corpus = Path(self.temporal.name) / "corpus"
        self.corpus.mkdir()
        self.original = "https://example.invalid/datos.csv"
        self.solicitada = "https://web.archive.org/web/20261114035048/" + self.original
        self.final = "https://web.archive.org/web/20260915090611/" + self.original
        self.crudos = "evidencias/revision_20261114/observaciones.jsonl"
        self.prueba = "evidencias/revision_20261114/replay.json"
        self.fuentes = {"fuentes": [{"id": "datos", "editor": "Editor", "url": self.original,
            "bytes": 3, "sha256": hashlib.sha256(b"abc").hexdigest()}]}
        self.escribir("fuentes.json", self.fuentes)
        self.escribir("wayback.json", {"registros": [
            {"id": "datos", "fuentes": ["datos"], "url_solicitada": self.original,
                "url_permanente": self.solicitada, "estado": "nuevo_confirmado"},
            {"id": "pagina_pendiente", "fuentes": ["datos"], "url_solicitada": "https://example.invalid/",
                "url_permanente": None, "estado": "pendiente"}]})
        self.escribir(self.prueba, {"url": self.final, "texto": "Vista observada"})
        self.entradas = [{"id": "datos", "url_snapshot_solicitada": self.solicitada,
            "url_final": self.final, "consultado_utc": "2026-11-14T18:00:00Z",
            "metodo": "navegador", "contenido_accesible": None, "evidencia_local": [self.prueba]},
            {"ids": ["datos", "pagina_pendiente"], "consultado_utc": "2026-11-14T19:00:00Z",
                "metodo": "navegador", "my_web_archives": "ausente", "evidencia_local": [self.prueba]}]

    def escribir(self, nombre, valor):
        ruta = self.corpus / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(valor, ensure_ascii=False), encoding="utf-8")
        return ruta

    def generar(self):
        ruta = self.corpus / self.crudos
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text("\n".join(json.dumps(x) for x in self.entradas) + "\n", encoding="utf-8")
        registrar.registrar(self.corpus, [ruta])
        return verificar.generar_manifiesto(self.corpus)

    def cambiar_informe(self, operacion, csv_tambien=True):
        nombre, tabla, _, _ = verificar.rutas_revision()
        documento = json.loads((self.corpus / nombre).read_text(encoding="utf-8"))
        operacion(documento)
        self.escribir(nombre, documento)
        if csv_tambien:
            salida = io.StringIO(newline="")
            escritor = csv.DictWriter(salida, fieldnames=registrar.CSV_CAMPOS, lineterminator="\n")
            escritor.writeheader()
            for fila in documento["registros"]:
                escritor.writerow({k: " | ".join(fila[k]) if isinstance(fila[k], list) else fila[k] for k in registrar.CSV_CAMPOS})
            (self.corpus / tabla).write_bytes(salida.getvalue().encode("utf-8-sig"))

    def test_minimo_sin_manifiesto_no_impone_revision(self):
        self.assertEqual(verificar.verificar_revision(self.corpus)["integridad"], "no_incluida")

    def test_http_directo_deduplica_solo_bytes_identicos_y_detecta_corrupcion(self):
        descarga = Path(self.temporal.name) / 'descarga.zip'
        descarga.write_bytes(b'abc')
        parte = self.corpus / 'oficiales/datos/datos.part0001'
        parte.parent.mkdir(parents=True)
        parte.write_bytes(b'abc')
        sha = hashlib.sha256(b'abc').hexdigest()
        self.entradas[0].update(metodo='http_directo', contenido_accesible=True,
            partes_portables=[dict(ruta='oficiales/datos/datos.part0001', bytes=3, sha256=sha)],
            integridad_remota=dict(archivo_local_externo=str(descarga.resolve()), bytes=3,
                sha256=sha, coincide_original=True, verificado_utc='2026-11-15T08:00:00Z'))
        self.generar()
        descarga.unlink()
        self.assertEqual(verificar.verificar_revision(self.corpus)['integridad'], 'verificada')
        parte.write_bytes(b'xyz')
        self.assertEqual(verificar.verificar_revision(self.corpus)['integridad'], 'error')

    def test_roundtrip_reproducible_pendientes_separados_de_corrupcion(self):
        manifiesto = self.generar()
        antes = (self.corpus / verificar.rutas_revision()[2]).read_bytes()
        self.assertEqual(manifiesto, verificar.generar_manifiesto(self.corpus))
        self.assertEqual(antes, (self.corpus / verificar.rutas_revision()[2]).read_bytes())
        resultado = verificar.verificar_revision(self.corpus)
        self.assertEqual(resultado["integridad"], "verificada")
        self.assertEqual(resultado["cantidad_archivos"], 4)
        self.assertFalse(resultado["completo"])
        self.assertEqual(resultado["pendientes_auditoria"], {"guardados_nuevos": 1,
            "integridad_binaria_remota": 1, "comprobacion_my_web_archives": 0, "ausencias_my_web_archives": 2})

    def test_corrupcion_mismo_tamano_y_archivo_perdido_se_detectan(self):
        self.generar()
        ruta = self.corpus / self.prueba
        original = ruta.read_bytes()
        ruta.write_bytes(original.replace(b"Vista", b"Falsa"))
        resultado = verificar.verificar_revision(self.corpus)
        self.assertEqual(resultado["integridad"], "error")
        self.assertTrue(any("SHA-256" in x for x in resultado["errores"]))
        ruta.unlink()
        self.assertEqual(verificar.verificar_revision(self.corpus)["integridad"], "error")

    def test_json_csv_incoherentes_no_se_sellan(self):
        self.generar()
        self.cambiar_informe(lambda d: d["registros"][0].update(editor="Otro"), csv_tambien=False)
        with self.assertRaisesRegex(ErrorCorpus, "CSV"):
            verificar.generar_manifiesto(self.corpus)

    def test_wrapper_incierto_no_acredita_fecha_captura(self):
        self.generar()
        self.cambiar_informe(lambda d: d["registros"][0].update(fecha_captura_utc="2026-11-14T03:50:48Z",
            fecha_captura_local="2026-11-13T21:50:48-06:00"))
        with self.assertRaisesRegex(ErrorCorpus, "reproducción"):
            verificar.generar_manifiesto(self.corpus)

    def test_fecha_real_usa_url_final_accesible_y_no_solicitada(self):
        self.entradas[0]["contenido_accesible"] = True
        self.generar()
        documento = json.loads((self.corpus / verificar.rutas_revision()[0]).read_text())
        self.assertEqual(documento["registros"][0]["fecha_captura_utc"], "2026-09-15T09:06:11Z")
        self.cambiar_informe(lambda d: d["observaciones"][0].update(fecha_captura_utc="2026-11-14T03:50:48Z",
            fecha_captura_local="2026-11-13T21:50:48-06:00"))
        with self.assertRaisesRegex(ErrorCorpus, "URL final"):
            verificar.generar_manifiesto(self.corpus)

    def test_disponibilidad_api_no_acredita_apertura(self):
        self.entradas[0].update(metodo="availability_api", contenido_accesible=True)
        self.generar()
        def falso(documento):
            documento["observaciones"][0].update(url_final=self.final, contenido_accesible="si")
        self.cambiar_informe(falso)
        with self.assertRaisesRegex(ErrorCorpus, "no demuestra reproducción"):
            verificar.generar_manifiesto(self.corpus)

    def test_fecha_desconocida_no_se_convierte_en_medianoche(self):
        self.generar()
        self.cambiar_informe(lambda d: d["registros"][0].update(precision_consulta_original="dia"))
        with self.assertRaisesRegex(ErrorCorpus, "fecha desconocida"):
            verificar.generar_manifiesto(self.corpus)

    def test_hash_original_local_no_prueba_hash_remoto(self):
        self.generar()
        self.cambiar_informe(lambda d: d["registros"][0].update(verificacion_bytes_remotos=True,
            bytes_remotos=3, sha256_remoto=self.fuentes["fuentes"][0]["sha256"], coincide_original=True))
        with self.assertRaisesRegex(ErrorCorpus, "hash remoto"):
            verificar.generar_manifiesto(self.corpus)

    def test_descarga_externa_no_se_reabre_como_evidencia_portable(self):
        self.generar()
        def falsa_descarga(documento):
            obs = documento["observaciones"][0]
            obs.update(verificacion_bytes_remotos=True, bytes_remotos=3,
                sha256_remoto=self.fuentes["fuentes"][0]["sha256"], coincide_original=True)
            obs["entrada_cruda"]["integridad_remota"] = {"archivo_local_externo": str(Path(self.temporal.name) / "perfil.json")}
        self.cambiar_informe(falsa_descarga)
        with self.assertRaisesRegex(ErrorCorpus, "inventario"):
            verificar.generar_manifiesto(self.corpus)

    def test_jpg_y_archivos_historicos_no_entran_en_inventario(self):
        ruta = self.corpus / "evidencias/revision_20261114/privado.jpg"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(b"imagen privada")
        manifiesto = self.generar()
        self.assertNotIn(ruta.relative_to(self.corpus).as_posix(), [a["ruta"] for a in manifiesto["archivos"]])
        nombre = verificar.rutas_revision()[2]
        manifiesto["archivos"][0]["ruta"] = "fuentes.json"
        self.escribir(nombre, manifiesto)
        self.assertEqual(verificar.verificar_revision(self.corpus)["integridad"], "error")

    def test_evidencia_nueva_sin_inventario_y_json_roto_se_detectan(self):
        self.generar()
        self.escribir("evidencias/revision_20261114/nueva.json", {"resultado": "nuevo"})
        self.assertTrue(any("sin inventariar" in x for x in verificar.verificar_revision(self.corpus)["errores"]))
        (self.corpus / "evidencias/revision_20261114/nueva.json").write_text("{roto", encoding="utf-8")
        with self.assertRaises(ValueError):
            verificar.generar_manifiesto(self.corpus)

    def test_main_incluye_pendientes_auditoria_y_propaga_corrupcion(self):
        import test_corpus
        from verificar_corpus import verificar as verificar_corpus
        fixture = test_corpus.CorpusTests("test_roundtrip_limites_preservacion_y_wayback_pendiente")
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.construir()
        self.generar()
        for nombre in verificar.rutas_revision()[:3]:
            shutil.copyfile(self.corpus / nombre, fixture.corpus / nombre)
        shutil.copytree(self.corpus / "evidencias/revision_20261114", fixture.corpus / "evidencias/revision_20261114")
        resultado = verificar_corpus(fixture.corpus)
        self.assertEqual(resultado["integridad"], "verificada")
        self.assertEqual(resultado["revision_snapshots"]["pendientes_auditoria"]["integridad_binaria_remota"], 1)
        self.assertFalse(resultado["completo"])
        import verificar_corpus as principal
        with patch.object(principal, "verificar", return_value=resultado), \
                patch("sys.argv", ["verificar_corpus.py", "--exigir-completo"]), redirect_stdout(io.StringIO()):
            self.assertEqual(principal.main(), 2)
        (fixture.corpus / self.prueba).write_text("{}", encoding="utf-8")
        resultado = verificar_corpus(fixture.corpus)
        self.assertEqual(resultado["integridad"], "error")
        self.assertTrue(any("SHA-256 de auditoría" in x for x in resultado["errores"]))


if __name__ == "__main__":
    unittest.main()
