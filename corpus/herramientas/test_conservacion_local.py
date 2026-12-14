import csv
import json
from pathlib import Path
import tempfile
import unittest
from conservacion_local import Texto, hash_archivo, serializar, verificar

class ConservacionTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.root=Path(t.name)/'corpus';self.out=self.root/'consulta_local'
        self.out.mkdir(parents=True);(self.out/'textos').mkdir()
        self.original=Path(t.name)/'original.zip';self.original.write_bytes(b'abc')
        n,h=hash_archivo(self.original)
        serializar(self.root/'fuentes.json',{'fuentes':[dict(id='x',bytes=n,sha256=h)]})
        serializar(self.out/'registro.json',{'fuentes':[dict(id='x',original_completo_pc=dict(ruta_absoluta=str(self.original),bytes=n,sha256=h),copias_locales=[])]})
        (self.out/'registro.csv').write_text('id\nx\n',encoding='utf-8')
        (self.out/'index.html').write_text('<a href="registro.json">Datos</a>',encoding='utf-8')
        self.sellar()
    def sellar(self):
        lista=[]
        for name in ('registro.json','registro.csv','index.html'):
            n,h=hash_archivo(self.out/name);lista.append(dict(ruta=name,bytes=n,sha256=h))
        serializar(self.out/'manifiesto.json',{'archivos':lista})
    def test_verificacion_local_y_original_sin_fecha_inventada(self):
        self.assertEqual(verificar(self.root)['integridad'],'verificada')
    def test_corrupcion_original_detectada(self):
        self.original.write_bytes(b'xyz')
        self.assertEqual(verificar(self.root)['integridad'],'error')
    def test_enlace_local_roto_detectado(self):
        (self.out/'index.html').write_text('<a href="no_existe.pdf">PDF</a>',encoding='utf-8');self.sellar()
        self.assertTrue(any('Enlace local' in e for e in verificar(self.root)['errores']))
    def test_recurso_automatico_remoto_rechazado(self):
        (self.out/'index.html').write_text('<script src="https://example.invalid/a.js"></script>',encoding='utf-8');self.sellar()
        self.assertEqual(verificar(self.root)['integridad'],'error')
    def test_extracto_no_incluye_scripts_estilos(self):
        p=Texto();p.feed('<p>Texto real</p><script>privado()</script><style>.foo{}</style>')
        self.assertEqual(p.textos,['Texto real'])

if __name__=='__main__':unittest.main()
