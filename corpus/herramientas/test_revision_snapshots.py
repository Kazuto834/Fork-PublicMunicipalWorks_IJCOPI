"""Pruebas de procedencia temporal y de separación de comprobaciones, sin red."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from corpus_lib import ErrorCorpus
import registrar_revision_snapshots as revision


class RevisionSnapshotsTests(unittest.TestCase):
    def setUp(self):
        self.temporal = tempfile.TemporaryDirectory(prefix="revision-snapshots-")
        self.addCleanup(self.temporal.cleanup)
        self.corpus = Path(self.temporal.name) / "corpus"
        self.corpus.mkdir()
        self.original = "https://example.invalid/datos.csv"
        self.solicitada = "https://web.archive.org/web/20261114035048/" + self.original
        self.servida = "https://web.archive.org/web/20260915090611/" + self.original
        self.registro = {"id": "datos", "fuentes": ["datos"], "url_solicitada": self.original,
            "url_permanente": self.solicitada, "estado": "nuevo_confirmado",
            "fecha_archivo_utc": "2026-11-14T03:50:48Z", "verificacion_bytes_remotos": False}
        self.escribir("wayback.json", {"registros": [self.registro]})
        self.escribir("fuentes.json", {"consultado": "2026-11-02", "fuentes": [
            {"id": "datos", "url": self.original, "editor": "Editor", "bytes": 3,
                "sha256": hashlib.sha256(b"abc").hexdigest()}]})
        self.escribir("catalogo.json", {"fuentes": [{"id": "datos", "editor": "Editor",
            "url": self.original, "bytes": 3, "sha256": hashlib.sha256(b"abc").hexdigest(),
            "metadatos": {"fecha_consulta": "2026-11-13", "fecha_consulta_original": "2026-11-02"}}]})

    def escribir(self, nombre, contenido):
        ruta = self.corpus / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(contenido, ensure_ascii=False), encoding="utf-8")
        return ruta

    def observacion(self, **campos):
        entrada = {"id": "datos", "url_snapshot_solicitada": self.solicitada,
            "url_final": self.servida, "consultado_utc": "2026-11-14T18:00:00Z",
            "metodo": "navegador", "contenido_accesible": True}
        entrada.update(campos)
        return entrada

    def construir(self, entradas=None, anterior=None):
        return revision.construir_revision(self.corpus, entradas or [], anterior)

    def test_redireccion_usa_captura_servida_y_no_fecha_solicitada(self):
        resultado = self.construir([self.observacion()])
        fila = resultado["registros"][0]
        self.assertEqual(fila["url_snapshot_solicitada"], self.solicitada)
        self.assertEqual(fila["url_final"], self.servida)
        self.assertEqual(fila["fecha_captura_utc"], "2026-09-15T09:06:11Z")
        self.assertEqual(fila["fecha_captura_local"], "2026-09-15T03:06:11-06:00")
        self.assertEqual(fila["fecha_consulta_snapshot_local"], "2026-11-14T12:00:00-06:00")
        self.assertEqual(fila["historial_antecedente"], [self.registro])

    def test_fecha_desconocida_vacia_y_manifest_solo_antecedente(self):
        fila = self.construir()["registros"][0]
        self.assertEqual(fila["fecha_consulta_original"], "")
        self.assertEqual(fila["fecha_consulta_original_utc"], "")
        self.assertEqual(fila["fecha_consulta_original_local"], "")
        self.assertEqual(fila["antecedente_manifiesto"]["fecha_consulta"], "2026-11-02")
        self.assertEqual(fila["url_final"], "")
        self.assertEqual(fila["fecha_captura_utc"], "")

    def test_fecha_solo_dia_conserva_precision_sin_inventar_hora(self):
        self.registro.update(fecha_consulta_original="2026-11-13",
            fuente_fecha_consulta_original="evidencias/consulta_original.json")
        self.escribir("wayback.json", {"registros": [self.registro]})
        fila = self.construir()["registros"][0]
        self.assertEqual(fila["fecha_consulta_original"], "2026-11-13")
        self.assertEqual(fila["precision_consulta_original"], "dia")
        self.assertEqual(fila["fecha_consulta_original_utc"], "")
        self.assertEqual(fila["fecha_consulta_original_local"], "")

    def test_original_exige_url_exacta_y_descarga_real_no_cache(self):
        self.escribir("evidencias/descargas_originales.json", {"fuentes": [{"id": "datos",
            "resultado_final": {"url": self.original, "fecha_utc": "2026-11-14T03:38:43Z",
                "estado": "verificado_existente"}}]})
        self.assertEqual(self.construir()["registros"][0]["fecha_consulta_original"], "")
        self.escribir("procedencia_web.json", {"registros": [{"id": "datos", "url": self.original,
            "fecha_captura_utc": "2026-11-14T03:38:43Z"}]})
        fila = self.construir()["registros"][0]
        self.assertEqual(fila["fecha_consulta_original_utc"], "2026-11-14T03:38:43Z")
        self.assertEqual(fila["fecha_consulta_original_local"], "2026-11-13T21:38:43-06:00")

    def test_consulta_original_fallida_tiene_fecha_sin_acreditar_acceso(self):
        self.escribir("evidencias/descargas_originales.json", {"fuentes": [{"id": "datos",
            "resultado_final": {"url_manifiesto": self.original, "url_recuperacion": "https://example.invalid/otro.csv",
                "fecha_utc": "2026-11-14T03:46:44Z", "estado": "verificado_descargado_sesion_edge"},
            "intentos_previos": [{"url": self.original, "fecha_utc": "2026-11-14T03:38:45.027299Z",
                "curl_exit_code": 22, "error": "HTTP403"}]}]})
        fila = self.construir()["registros"][0]
        self.assertEqual(fila["fecha_consulta_original_utc"], "2026-11-14T03:38:45.027299Z")
        self.assertEqual(fila["resultado_consulta_original"], "fallido")
        self.assertEqual(fila["contenido_accesible"], "no_comprobado")

    def test_api_y_guardado_no_acreditan_reproduccion(self):
        entradas = [self.observacion(metodo="availability_api"),
            self.observacion(metodo="save_page_now", confirmacion_servicio="confirmado")]
        fila = self.construir(entradas)["registros"][0]
        self.assertEqual(fila["contenido_accesible"], "no_comprobado")
        self.assertEqual(fila["confirmacion_servicio"], "confirmado")
        self.assertEqual(fila["url_final"], "")
        self.assertEqual(fila["fecha_captura_utc"], "")
        self.assertEqual(fila["fecha_consulta_snapshot_utc"], "")

    def test_reproduccion_fallida_no_acredita_fecha_de_captura(self):
        fila = self.construir([self.observacion(contenido_accesible=False,
            url_final=self.solicitada)])["registros"][0]
        self.assertEqual(fila["contenido_accesible"], "no")
        self.assertEqual(fila["fecha_captura_utc"], "")
        with self.assertRaises(ErrorCorpus):
            self.construir([self.observacion(fecha_captura_servida_utc="2026-11-14T03:50:48Z")])
        fila = self.construir([self.observacion(), self.observacion(
            consultado_utc="2026-11-14T19:00:00Z", contenido_accesible=None,
            url_final=self.solicitada)])["registros"][0]
        self.assertEqual(fila["contenido_accesible"], "no_comprobado")
        self.assertEqual(fila["fecha_captura_utc"], "")

    def test_verificacion_no_hereda_hash_local_y_recalcula_descarga(self):
        cruda = self.observacion(verificacion_bytes_remotos=True, bytes_remotos=3,
            sha256_remoto=hashlib.sha256(b"abc").hexdigest())
        fila = self.construir([cruda])["registros"][0]
        self.assertFalse(fila["verificacion_bytes_remotos"])
        self.assertEqual(fila["bytes_remotos"], "")
        self.assertEqual(fila["sha256_remoto"], "")
        descarga = Path(self.temporal.name) / "descarga.csv"
        descarga.write_bytes(b"abc")
        cruda["integridad_remota"] = {"archivo_local_externo": str(descarga), "bytes": 3,
            "sha256": hashlib.sha256(b"abc").hexdigest(), "coincide_original": True,
            "verificado_utc": "2026-11-14T18:00:01Z"}
        fila = self.construir([cruda])["registros"][0]
        self.assertTrue(fila["verificacion_bytes_remotos"])
        self.assertEqual(fila["bytes_remotos"], 3)
        descarga.write_bytes(b"otro")
        with self.assertRaises(ErrorCorpus):
            self.construir([cruda])

    def test_duplicados_comparten_observacion_conservando_cada_id(self):
        segundo = dict(self.registro, id="datos_enlace_actual")
        self.escribir("wayback.json", {"registros": [self.registro, segundo]})
        entradas = [self.observacion(), self.observacion(id="datos_enlace_actual")]
        resultado = self.construir(entradas)
        self.assertEqual(len(resultado["observaciones"]), 1)
        self.assertEqual(len(resultado["registros"]), 2)
        self.assertEqual(resultado["registros"][0]["observaciones_ids"], resultado["registros"][1]["observaciones_ids"])
        self.assertEqual(set(resultado["observaciones"][0]["ids"]), {"datos", "datos_enlace_actual"})

    def test_comprobaciones_independientes_no_se_borran_entre_si(self):
        entradas = [self.observacion(metodo="save_page_now", consultado_utc="2026-11-14T17:00:00Z",
            confirmacion_servicio="confirmado"), self.observacion(),
            {"ids": ["datos"], "url_snapshot_solicitada": self.solicitada, "consultado_utc": "2026-11-14T19:00:00Z",
                "metodo": "navegador", "my_web_archives": "presente"}]
        fila = self.construir(entradas)["registros"][0]
        self.assertEqual(fila["confirmacion_servicio"], "confirmado")
        self.assertEqual(fila["contenido_accesible"], "si")
        self.assertEqual(fila["my_web_archives"], "presente")
        self.assertEqual(fila["url_final"], self.servida)
        self.assertEqual(fila["fecha_consulta_snapshot_utc"], "2026-11-14T18:00:00Z")
        self.assertEqual(fila["fecha_consulta_my_web_archives_utc"], "2026-11-14T19:00:00Z")
        self.assertEqual(fila["fecha_consulta_my_web_archives_local"], "2026-11-14T13:00:00-06:00")

    def test_relectura_incremental_preserva_historial_csv_y_fuentes(self):
        entrada = self.escribir("evidencias/observaciones.json", [self.observacion()])
        historicos = {x: (self.corpus / x).read_bytes() for x in ("wayback.json", "catalogo.json", "fuentes.json")}
        primero = revision.registrar(self.corpus, [entrada])
        salida = self.corpus / "revision_snapshots_20261114.json"
        antes = salida.read_bytes()
        revision.registrar(self.corpus, [entrada])
        self.assertEqual(antes, salida.read_bytes())
        self.assertNotIn("ids", primero["observaciones"][0]["entrada_cruda"])
        self.escribir("evidencias/observaciones.json", [{"ids": ["datos"],
            "consultado_utc": "2026-11-14T19:00:00Z", "my_web_archives": "ausente"}])
        segundo = revision.registrar(self.corpus, [entrada])
        self.assertEqual(len(segundo["observaciones"]), 2)
        self.assertEqual(segundo["registros"][0]["url_final"], primero["registros"][0]["url_final"])
        self.assertEqual(segundo["registros"][0]["historial_antecedente"], [self.registro])
        for nombre, contenido in historicos.items():
            self.assertEqual((self.corpus / nombre).read_bytes(), contenido)
        with salida.with_suffix(".csv").open(encoding="utf-8-sig", newline="") as archivo:
            fila = next(csv.DictReader(archivo))
        self.assertEqual(fila["url_final"], self.servida)
        self.assertEqual(fila["bytes_remotos"], "")

    def test_correccion_gana_a_misma_hora_y_repara_revision_previa(self):
        inicial = self.observacion(resultado="Lectura parcial transitoria")
        corregida = self.observacion(resultado="Contenido completo tras la espera")
        # Simula una revisión anterior cuyo desempate por hash invirtió el log.
        previa = self.construir([corregida, inicial])
        self.assertEqual(previa["registros"][0]["resultado_reproduccion"], inicial["resultado"])
        reparada = self.construir([inicial, corregida], previa)
        self.assertEqual(reparada["registros"][0]["resultado_reproduccion"], corregida["resultado"])
        self.assertEqual(len(reparada["observaciones"]), 2)
        self.assertEqual(self.construir([inicial, corregida], reparada), reparada)
        # Un lote incremental también conserva el desempate ya reparado.
        self.assertEqual(self.construir([], reparada), reparada)

    def test_nuevo_intento_sin_snapshot_no_inventa_url_ni_fecha(self):
        nueva = {"id": "nuevo_intento", "url_original": self.original, "fuentes": ["datos"],
            "metodo": "save_page_now", "consultado_utc": "2026-11-14T19:00:00Z",
            "confirmacion_servicio": "fallido", "error_servicio": "HTTP503"}
        resultado = self.construir([nueva])
        self.assertEqual(len(resultado["registros"]), 2)
        fila = resultado["registros"][1]
        self.assertEqual(fila["url_snapshot_solicitada"], "")
        self.assertEqual(fila["url_final"], "")
        self.assertEqual(fila["confirmacion_servicio"], "fallido")
        self.assertEqual(resultado["observaciones"][0]["error_servicio"], "HTTP503")

    def test_dos_503_preservados_y_confirmacion_historica_separada(self):
        self.registro.update(estado="pendiente", url_permanente=None,
            solicitado_utc="2026-11-14T03:51:23.234Z", nota="HTTP status=503")
        self.escribir("wayback.json", {"registros": [self.registro]})
        nueva = {"id": "datos", "metodo": "save_page_now",
            "consultado_utc": "2026-11-14T19:00:00Z", "confirmacion_servicio": "fallido",
            "error_servicio": "HTTP503", "resultado": "Segundo intento fallido"}
        fila = self.construir([nueva])["registros"][0]
        self.assertEqual(fila["confirmacion_servicio_antecedente"], "fallido")
        self.assertEqual(fila["confirmacion_servicio"], "fallido")
        self.assertEqual(fila["historial_antecedente"][0]["solicitado_utc"], "2026-11-14T03:51:23.234Z")
        self.assertEqual(fila["historial_revision"][0]["consultado_utc"], "2026-11-14T19:00:00Z")
        self.assertEqual(fila["historial_revision"][0]["error_servicio"], "HTTP503")

    def test_zona_fallback_moderno_sin_horario_de_verano(self):
        with patch.object(revision, "ZoneInfo", None):
            utc, local, metodo = revision.fecha_local("2026-07-15T05:00:00Z")
            self.assertEqual(utc, "2026-07-15T05:00:00Z")
            self.assertEqual(local, "2026-07-14T23:00:00-06:00")
            self.assertIn("fijo_desde_2023", metodo)
            with self.assertRaises(ErrorCorpus):
                revision.fecha_local("2020-07-15T05:00:00Z")
        with self.assertRaises(ErrorCorpus):
            revision.instante("2026-11-14T18:00:00")
        with self.assertRaises(ErrorCorpus):
            revision.instante("2026-11-14")


if __name__ == "__main__":
    unittest.main()
