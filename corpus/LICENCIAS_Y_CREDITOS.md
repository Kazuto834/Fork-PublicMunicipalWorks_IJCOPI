# Licencias y créditos del corpus

Cada archivo conserva las condiciones de su editor. Los bytes originales y sus fragmentos mantienen la misma procedencia; dividir un archivo para conservarlo no crea una licencia nueva. Las páginas y documentos guardados en `licencias/` son evidencia de las condiciones consultadas, con su contexto en el catálogo y los registros de procedencia.

## Datos oficiales

| Archivos | Editor que debe citarse | Condiciones documentadas | Evidencia local |
| --- | --- | --- | --- |
| Gasto federalizado: destino del gasto, 2020–2025 (`shcp_ef2020` a `shcp_ef2025`) | Secretaría de Hacienda y Crédito Público (SHCP), Transparencia Presupuestaria | [Términos y condiciones](https://www.transparenciapresupuestaria.gob.mx/es/PTP/Terminos_y_Condiciones). La consulta, reutilización y redistribución conservan las condiciones de atribución, integridad y uso establecidas por el portal. | [Página preservada](licencias/shcp_terminos.html) · [Captura](licencias/shcp_terminos.jpg) |
| Censo de Población y Vivienda 2020, ITER nacional (`inegi_iter2020`); CNGMD 2023, contrataciones públicas (`inegi_cngmd2023`) | Instituto Nacional de Estadística y Geografía (INEGI) | [Términos de Libre Uso](https://www.inegi.org.mx/inegi/terminos.html). Se mantienen los créditos al INEGI y las condiciones publicadas para reproducir, extraer y aprovechar su información. | [Página preservada](licencias/inegi_terminos.html) · [Captura](licencias/inegi_terminos.jpg) · [PDF oficial conservado](licencias/INEGI_terminos_libre_uso.pdf) |
| Índice de rezago social por municipio, 2020 (`coneval_irs2020`) | Consejo Nacional de Evaluación de la Política de Desarrollo Social (CONEVAL), distribuido por datos.gob.mx | [Creative Commons Atribución 4.0 Internacional](https://creativecommons.org/licenses/by/4.0/), indicada en la ficha oficial del recurso. Se conserva la atribución, el enlace a la licencia y la indicación de cambios que corresponda. | [Ficha del recurso preservada](evidencias/coneval_irs2020/recurso.html) · [Captura](evidencias/coneval_irs2020/recurso.jpg) · [Ficha del conjunto](evidencias/coneval_irs2020/dataset.html) · [Resumen CC BY](licencias/CC_BY_4_0_resumen.html) · [Captura de la licencia](licencias/CC_BY_4_0_resumen.jpg) · [Texto jurídico](licencias/CC_BY_4_0_legalcode.html) |

Los nombres de los conjuntos, editores, URL fijadas, fechas de consulta y SHA-256 están en [catalogo.json](catalogo.json). La licencia de CONEVAL está asociada al recurso `862d0ad7-3c26-46dd-8e0d-7f2c49c88d1c`. La URL alternativa observada en su ficha oficial y las respuestas de acceso quedan documentadas en la procedencia; no sustituyen la URL fijada ni su suma.

## Cartografía y componentes del visor

El activo utilizado `auxiliares_cartograficos/datos/mexico.json` declara **Natural Earth 5.1.2, dominio público**, conforme a las [condiciones oficiales de Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/). Se conserva la [página de condiciones](licencias/natural_earth_terminos.html) y su [captura](licencias/natural_earth_terminos.jpg). La página identifica como autores principales a **Tom Patterson** y **Nathaniel Vaughn Kelso**; se mantiene su crédito junto al de Natural Earth.

El activo compacto es un derivado preexistente. Se conserva con el código que selecciona y simplifica contorno, límites y nombres estatales. La [procedencia cartográfica](auxiliares_cartograficos/procedencia.json) y el [inventario](auxiliares_cartograficos/inventario.json) distinguen ese derivado de los tres GeoJSON mundiales de entrada, identificados por URL, tamaño y SHA-256, y registran los originales o fragmentos preservados. También se conservan los [créditos originales](auxiliares_cartograficos/creditos/README_original.md).

La licencia [BSD de Leaflet](auxiliares_cartograficos/creditos/leaflet-LICENSE.txt) se conserva como contexto del visor. El módulo consumidor preservado mantiene las atribuciones de sus proveedores; el corpus no incluye una descarga de sus teselas. Estos componentes permanecen separados de los nueve insumos oficiales.

## Código y materiales sintéticos

La licencia **MIT** del repositorio corresponde al código y a su documentación asociada. Su [texto original completo](licencias/LICENSE_codigo_original.md) se copia sin modificaciones desde `LICENSE.md`, con estos créditos:

- Copyright (c) 2026 **Uriel González Casiano, Marco Tulio Maldonado Mejía**.
- Copyright (c) 2026 **Gabriel Hurtado Avilés (lakehouse/)**.

El README original atribuye `backend/`, `db/`, `docker/` y `scripts/` a [PublicMunicipalWorks_DWH](https://github.com/gabrielhuav/PublicMunicipalWorks_DWH), cuyo origen es [Urigc/Obras_publicas](https://github.com/Urigc/Obras_publicas), de Uriel González Casiano y Marco Tulio Maldonado Mejía. Identifica como extensión `lakehouse/`, `scripts/evaluacion/eval_criterio_costo.py` y `scripts/cifras_capitulo.py`.

Los [materiales sintéticos](sinteticos/README.md) conservan sus generadores, esquemas, resultados resumidos preexistentes y créditos originales. No hay una exportación preservada de sus filas sintéticas. Las localidades, índices y distribuciones incluidos en los simuladores conservan su carácter de insumos de simulación.

## Capturas y archivo web

Las capturas de páginas y las copias HTML/PDF documentan la procedencia y las condiciones observadas. No amplían los permisos concedidos por el editor. [wayback.json](wayback.json) distingue capturas nuevas confirmadas, capturas existentes y URL pendientes. Un enlace de Internet Archive no constituye una verificación de sus bytes remotos contra el SHA-256 del original conservado localmente.
