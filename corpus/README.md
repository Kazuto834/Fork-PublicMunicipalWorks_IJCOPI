# Corpus del artículo de obras públicas

## Estado del repositorio

El corpus de main conserva los **nueve originales del estudio** (CONEVAL,
INEGI y SHCP), además de código, datos sintéticos, cartografía y evidencias.
Los originales grandes se preservan en fragmentos exactos y ordenados.
Consulta [fuentes oficiales](oficiales/README.md) para ver créditos, URL,
manifiestos y SHA-256.

Desde la raíz del repositorio, verifica localmente los originales y sus
evidencias:

    python corpus/herramientas/verificar_corpus.py --corpus corpus

El [informe](verificacion.json) comprueba la integridad de los nueve
originales y distingue las capturas históricas pendientes de Wayback. Un
checkout deliberadamente parcial puede usar --publico si excluye por
completo los originales SHCP que el verificador indica como externos.

## Historial

Respaldo local preparado el **13 de noviembre de 2026**, a partir de las fuentes
realmente declaradas en `lakehouse/fuentes.json`, sin ejecutar el ETL ni modificar
manuscritos, bases, sitios históricos o el manifiesto del estudio. No se hizo
commit ni push. La revisión del **14 de noviembre de 2026**, para el **artículo
ID 37**, conserva ese respaldo y sus antecedentes. Sus registros nuevos expresan
los tiempos en **UTC y America/Mexico_City**; una fecha desconocida permanece vacía.

Abrir [el índice consultable](index.html) o [el índice en Markdown](INDICE.md).
Para consultar las copias sin conexión, abrir el nuevo
[índice de conservación local](consulta_local/index.html), con fichas por fuente,
[registro JSON](consulta_local/registro.json), [CSV](consulta_local/registro.csv)
y [verificación de archivos y enlaces](consulta_local/verificacion.json).
Reutiliza los originales completos de esta PC y sus partes portables; no duplica
ni reemplaza los datos. Fechas exactas de copia desconocidas permanecen vacías.

Última revisión desde el calendario: cinco calendarios consultados en Edge
(SHCP2022–2025 y ficha CONEVAL), y una captura anterior abierta. La ficha de
CONEVAL de2025-05-16 conserva metadatos útiles, pero el visor interno permanece
vacío. Sus [copias parciales](evidencias/revision_20261114/recuperados_calendario/)
se añadieron al índice local con SHA-256, tipo y fechas acreditadas. No se
presentan como página completa ni aplicación funcional. Los cuatro ZIP pendientes
de SHCP siguen sin copia archivada coincidente; se reutilizaron los hashes
previos de versiones distintas sin repetir esas descargas.

**Actualización de CONEVAL:** se recuperó el CSV mediante el enlace antiguo de
la ficha archivada, sin usar el visor. La fecha solicitada fue16mayo2025 y la
captura realmente servida fue **15mayo2025,11:58:23UTC**. La
[copia local adicional](evidencias/revision_20261114/descargas/coneval_irs2020_20250515.csv)
tiene428,572bytes,2,469filas y20columnas, con el SHA-256 exacto del original.
Los [recibos](evidencias/revision_20261114/recuperados_calendario/coneval_csv_20250515_recibo_local.json)
conservan fechas y procedencia. El visor histórico sigue sin funcionar; los
datos completos sí están respaldados. Los cuatro ZIPpendientes deSHCP no cambian.
Los catálogos son [JSON](catalogo.json), [CSV](catalogo.csv) y
[CSV de las partes](partes.csv). El [manifiesto original](fuentes.json) se conserva
byte por byte, con sus nueve tamaños y SHA-256 fijados.

La revisión de snapshots tiene registros [JSON](revision_snapshots_20261114.json)
y [CSV](revision_snapshots_20261114.csv), [observaciones de la sesión](evidencias/revision_20261114/observaciones.jsonl)
y [continuidad](CONTINUIDAD.md). El registro histórico [wayback.json](wayback.json)
se conserva intacto: sus confirmaciones no sustituyen los resultados de esta revisión.

## Resultado vigente: descarga HTTP directa del 15 de noviembre de 2026

**5 de 9 originales de Wayback coinciden en tamaño y SHA-256.** El método HTTP
sin visor permitió verificar SHCP2020, SHCP2021 e ITER2020, además de CNGMD2023
y CONEVALIRS2020, verificados previamente en Edge. SHCP2021 se recibió completo:
1,556,454,258 bytes y SHA-256
`6170b51d3df49f60e2b1a3ce28b2decd10370c028f267080343df6ceb0afd9c4`.
Su antiguo indicador del65% ya no impide comprobar los bytes efectivamente servidos.

Resultados completos: [JSON HTTP](revision_http_20261115.json),
[CSV HTTP](revision_http_20261115.csv), [registro consolidado](revision_snapshots_20261114.csv)
y [verificación final](verificacion.json). Se conservaron las respuestas anteriores.

| Pendiente | Resultado real del método directo |
| --- | --- |
| SHCP2022 | Redirige a2023-06-05 15:36:09UTC:91,131,578 bytes, SHA distinto; el original exige103,837,470 bytes |
| SHCP2024 | Redirige a2025-01-14 21:58:32UTC:44,097,311 bytes, SHA distinto; el original exige58,391,226 bytes |
| SHCP2023 | La captura exacta solicitada devuelve HTTP404 |
| SHCP2025 | La captura exacta solicitada devuelve HTTP404 |

Las versiones antiguas distintas no se cuentan como el original del artículo.
Los HTTP404 describen estas consultas exactas; no prueban que no exista otra
captura en Wayback. No se guardaron nuevas capturas ni se consultaron originales
actuales como sustituto. No se hizo commit ni push. Los binarios HTTP completos
permanecen en caché externa. Las tres descargas idénticas se representan de forma
portable mediante las partes oficiales existentes, comprobadas de nuevo; así se
conservan los mismos bytes sin duplicarlos. El hash de la descarga remota se
calculó independientemente antes de esa deduplicación. Las dos descargas distintas
se conservan en caché externa y su tamaño/hash medido está en los recibos HTTP;
no se incorporan como originales oficiales. La página CNGMD sigue pendiente del
guardado fallido503; la presencia en My Web Archives es una comprobación separada.

## Contenido y separación

**Búsqueda posterior de otras capturas:** se consultó CDX para las cuatro URL
pendientes. La otra captura de SHCP2022 (7 de julio de2022) se descargó y tiene
31,902,233bytes y SHA-256 distinto; tampoco coincide. No se encontraron otras
versiones indexadas candidatas para los cuatro originales pendientes. Continúan
**5 de9 coincidentes y4 pendientes**. Esta búsqueda no prueba ausencia absoluta
en Wayback. Consultar [JSON de búsqueda](busqueda_capturas_20261115.json) y
[CSV de búsqueda](busqueda_capturas_20261115.csv); no hubo nuevas capturas.

| Categoría | Contenido preservado | Comprobación |
| --- | --- | --- |
| [Oficiales](oficiales/) | SHCP 2020–2025, INEGI ITER nacional 2020 y CNGMD 2023, CONEVAL IRS municipal 2020: **9 originales, 2,136,267,871 bytes** | **111 archivos** que recuperan exactamente los nueve SHA-256 del estudio |
| [Auxiliares cartográficos](auxiliares_cartograficos/README.md) | Mapa compacto utilizado, generador, tres originales Natural Earth 5.1.2 y sus términos/créditos | Hashes por archivo y por original reconstruido; separados del corpus estadístico |
| [Sintéticos](sinteticos/README.md) | Generadores, configuración/semillas, esquemas y resultados de evaluación preexistentes | Inventario propio; no son registros oficiales ni exportaciones completas de las filas sintéticas |
| [Procedencia](procedencia_web.json) | Capturas reales y HTML observados mediante la sesión de Edge del usuario | Archivos de evidencia registrados con tamaños y SHA-256 en el catálogo |
| [Licencias y créditos](LICENCIAS_Y_CREDITOS.md) | Condiciones de SHCP, INEGI y CC BY 4.0; dominio público de Natural Earth; MIT sólo para código | Textos/HTML/PDF conservados y autoría humana original mantenida |

Los ZIP/CSV oficiales no se descomprimieron, limpiaron, normalizaron o volvieron a
serializar. Un archivo de hasta **20,000,000 bytes** se conserva entero. Los mayores
se dividen por bytes en partes ordenadas de ese límite decimal (20 MB, no 20 MiB).
Cada manifiesto por fuente contiene el orden, tamaño y SHA-256 de las partes y del
original. La concatenación no añade separadores y recupera el original exacto.

Los originales completos de entrada siguen intactos en una caché local externa
al repositorio. **No se necesita esa caché para verificar o reconstruir el respaldo portable.**
`.gitattributes` evita que Git convierta los finales de línea de los archivos.

ITER se reutilizó de una copia preexistente sólo después de comprobar identidad
exacta con el manifiesto. El enlace antiguo de CONEVAL devolvió 403 a curl; la ficha
oficial vigente apuntó a `repodatos.atdt.gob.mx`. Su descarga en Edge produjo los
**428,572 bytes y el mismo SHA-256 del original del artículo**, sin sustituir la
URL histórica del manifiesto. Los intentos y el resultado están documentados en
[descargas_originales.json](evidencias/descargas_originales.json).

Los insumos sintéticos completos o exportaciones de las tablas de demostración no
estaban en las rutas inspeccionadas. No se generaron nuevos datos para presentarlos
como originales recuperados. Se conservan los materiales realmente disponibles y
sus límites en la procedencia de esa categoría; tampoco se modificó ninguna base.

## Verificar sin red ni servicios

Desde la raíz del repositorio, con Python 3.7 o posterior:

```text
python corpus/herramientas/verificar_corpus.py --corpus corpus --fuentes lakehouse/fuentes.json --informe corpus/verificacion.json
```

El verificador lee todas las partes, comprueba cada tamaño/SHA-256 y calcula el hash
del original por concatenación, sin escribir otra copia. También revisa manifiestos,
catálogos JSON/CSV, evidencias, inventarios cartográficos/sintéticos y el límite de
20 MB. Los tres originales Natural Earth se verifican de la misma manera.
No conecta con PostgreSQL, SeaweedFS, sitios web ni Internet Archive.

El [informe de la preparación original](verificacion_preparacion_20261113.json) registra integridad correcta
en **9/9 fuentes oficiales** y en las dos categorías adicionales. Se probó además
la reconstrucción física completa de los nueve originales en una carpeta externa;
los hashes reconstruidos coinciden. Las **28 pruebas** de corrupción, límites,
reconstrucción, rutas, reintentos y categorías pasaron sin fallos.

Para reconstruir físicamente los oficiales, indicar una carpeta **fuera del corpus**:

```text
python corpus/herramientas/verificar_corpus.py --corpus corpus --reconstruir RUTA_SALIDA
```

La salida se abre en modo exclusivo: no sobrescribe archivos existentes. Las partes
y los originales de entrada permanecen intactos. Las instrucciones de la cartografía
explican su representación separada. Consultar [herramientas/LEEME.md](herramientas/LEEME.md)
para reconstrucción del catálogo, códigos de salida y pruebas.

## Wayback: revisión del 14 de noviembre

**Primera continuación: 2 de 9 archivos remotos verificados.** Se empezó por
SHCP 2021 y se intentaron los nueve archivos uno por uno en Edge, sin guardados
nuevos. CNGMD produjo 3,746,888 bytes y SHA-256
`75ebca7c91196ef440749e072dd7a4a6b4b00cbbc1265d3d268870c845d333e7`;
CONEVAL produjo 428,572 bytes y SHA-256
`0103c1856ec61d9148e1f995b9f4cfebf27c7963749999a9a437e4b4d80491b1`.
Ambos coinciden exactamente con los originales. Las descargas reales quedan en
`evidencias/revision_20261114/descargas/`, dentro del inventario portable. Los
seis ZIP SHCP e ITER siguen pendientes: no hubo descarga obtenida en los intentos.
El historial siguiente describe la primera ronda; los registros incluyen ambas.

Una tercera ronda volvió a intentar los siete pendientes, uno por uno en Edge,
con esperas mayores (45 segundos para SHCP2021 y30para los demás). No se recibió
ningún archivo adicional para calcular tamaño/SHA-256: siguen2verificados y7
pendientes. Los intentos no demuestran que el archivo esté ausente o corrupto.


El registro histórico contiene **17 filas y 15 enlaces permanentes únicos**:
12 confirmaciones nuevas de la preparación anterior, tres capturas anteriores,
una fila duplicada del CSV de CONEVAL y un guardado pendiente sin snapshot.
Se conserva el antecedente `Done!`; no equivale a integridad de los archivos.

Esta revisión usó Edge y trató únicamente procedencia y descargas de SHCP
2020–2025, ITER 2020, CNGMD 2023 y CONEVAL IRS 2020. No se recorrieron bibliografía,
contratos individuales ni otras fuentes. Cartografía y sintéticos siguen separados.

- **Un único guardado pendiente intentado:** la página del programa CNGMD 2023
  volvió a fallar con **HTTP 503**. Se activó `Save also in my web archive` y se
  desactivaron `Save outlinks`, `Save error pages` y correos de resultados. No hubo
  reintentos ni otro guardado; no hay captura nueva que confirmar. El fallo previo
  y el de esta revisión se conservan por separado.
- **15 snapshots únicos abiertos uno por uno**, con al menos 15 segundos antes
  de abrir el siguiente enlace permanente. Se documentan URL solicitada, URL final,
  fecha de consulta y resultado. Las lecturas adicionales de contenido ya cargado
  no se cuentan como nuevas aperturas ni nuevos guardados.
  La regla de 20 segundos entre solicitudes de guardado no requirió una segunda
  solicitud: sólo hubo una.
- **Seis páginas HTML accesibles.** La URL de Entidades Federativas solicitada con
  fecha `20261114034413` redirigió a la captura realmente servida del
  **15 de septiembre de 2026, 00:38:27 UTC**. Las páginas antiguas de CNGMD e ITER
  cargaron presentación y secciones tras la espera inicial de contenido dinámico.
  En la ficha CONEVAL se lee la procedencia y licencia, aunque su visor de datos
  no funciona. No se afirma que todos sus recursos enlazados funcionen.
- **Nueve ZIP/CSV remotos sin integridad comprobada.** Los enlaces abrieron un
  visor envolvente vacío; no se obtuvo una descarga completa verificable. En SHCP
  2020 se intentó además abrir la URL real del iframe: la navegación se abortó y
  no hubo evento de descarga en 20 segundos. No se presentan como ausentes ni
  íntegros. Las fechas reales de captura del archivo servido quedan vacías;
  la fecha de la barra del visor solicitado no prueba qué bytes sirvió el archivo.
  **SHCP 2021 sigue pendiente de comprobar**, dado el `Done!` histórico al 65%.
- **My Web Archives consultado:** no aparecieron las capturas del corpus en la
  lista completa cargada. Es una comprobación independiente de accesibilidad y
  confirmación del servicio. No se volvieron a guardar capturas existentes para
  añadirlas a esa lista. Se exportaron sólo resultados del corpus, sin perfil ni
  entradas ajenas.

No se descargaron originales oficiales de nuevo ni se ejecutó ETL. Los hashes
locales correctos **no se usan como hashes de Wayback**. Las fechas de consulta
del original se toman sólo de evidencia de esa URL exacta; se distinguen los
intentos fallidos de accesos exitosos. La fecha histórica del manifiesto no se
convierte en una hora inventada. Consultar disponibilidad por API tampoco cuenta
como abrir un snapshot.

El [informe al iniciar esta revisión](verificacion_inicio_revision_20261114.json)
y el [informe final](verificacion.json) separan integridad local y pendientes de
procedencia. La comprobación reproducible de los registros y sus evidencias se
explica en [herramientas/LEEME.md](herramientas/LEEME.md). La integridad local puede
ser correcta mientras la revisión remota siga incompleta. `--exigir-completo`
devuelve 2 mientras queden pendientes; no se ocultan.

La preparación local descrita no implicó un envío editorial ni un depósito externo.
Se conservan los créditos humanos y las licencias de origen.
