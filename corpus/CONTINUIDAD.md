# Continuidad: corpus del artículo ID 37

Última revisión: 2026-11-14. Repositorio `PublicMunicipalWorks_IJCOPI`,
rama `main`. En esa revisión sólo se autorizó conservación y verificación del corpus. No había
autorización para commit, push, publicación o correos en esa fecha. Un permiso del
artículo de agua no se transfiere aquí. Si se autoriza Git después, ejecutar
antes el verificador y usar la identidad humana, sin firmas ni coautorías o
créditos automáticos de IA.

## Edición de main y respaldo local

Las rutas @cache/ y @descargas/ identifican respaldos históricos fuera del
repositorio. La edición portable conserva fechas, URL, resultados y SHA-256
de los originales. Las huellas de los registros de evidencia corresponden
a los archivos publicados, sin rutas privadas.

Los nueve originales del estudio, incluidos los seis ZIP de SHCP, están
disponibles en main con sus manifiestos en oficiales/. Para verificar los
originales y sus evidencias, ejecuta desde la raíz del repositorio:

    python corpus/herramientas/verificar_corpus.py --corpus corpus

La comprobación local de los nueve originales no convierte en confirmadas
las capturas Wayback que siguen pendientes. Para checkouts que excluyan
deliberadamente todos los fragmentos de algún ejercicio SHCP, --publico
reporta los originales externos sin contarlos como verificados. La variable
PUBLIC_WORKS_CORPUS_CACHE se puede configurar para regenerar el índice
desde copias cacheadas.

## Conservado

- Nueve originales oficiales: **2,136,267,871 bytes**, en **111 archivos/partes**
  de hasta 20,000,000 bytes. Todos los tamaños, partes y SHA-256 de los originales
  reconstruidos por lectura secuencial coinciden con el manifiesto científico.
- `lakehouse/fuentes.json` y su copia `corpus/fuentes.json` permanecen idénticos:
  SHA-256 `ecb5dad09884fa21862a83b9a41c56f7a2d69b8597ec8a585a86893423fae1d8`.
- Cartografía y sintéticos conservan sus inventarios independientes, licencias y
  créditos humanos. No se generaron filas sintéticas ni se alteraron datos.
- No se ejecutó ETL ni se modificaron manuscritos, bases, manifiesto científico
  o sitios históricos. El estado Git inicial sólo mostraba `corpus/` sin seguimiento.

## Revisión Wayback

Se preservó `wayback.json` sin reescribir sus antecedentes: 17 filas, 15 enlaces
permanentes únicos, 12 confirmaciones históricas nuevas únicas, tres snapshots
anteriores, una fila duplicada de CONEVAL y un guardado pendiente.

Se intentó **sólo** el guardado pendiente de
`https://www.inegi.org.mx/programas/cngmd/2023/` a las
**2026-11-14 18:34:35.552 UTC / 12:34:35.552 America/Mexico_City**.
Volvió a fallar con HTTP 503; no se reintentó. `Save also in my web archive`
activado, `Save outlinks`, `Save error pages` y correos desactivados. Al existir
una sola solicitud no hubo otra que espaciar 20 segundos. No hay nueva URL permanente.

Los 15 snapshots se abrieron uno por uno con pausas mínimas de 15 segundos antes
de abrir el siguiente enlace permanente. Las lecturas adicionales de páginas ya
cargadas no hicieron nuevas solicitudes de apertura ni guardados.
Seis HTML fueron legibles. Entidades Federativas redirigió del enlace pedido
de noviembre a
<https://web.archive.org/web/20260915003827/https://www.transparenciapresupuestaria.gob.mx/Entidades-Federativas>.
La fecha realmente servida es **2026-09-15 00:38:27 UTC**. CNGMD e ITER antiguos
cargaron presentación y secciones tras su estado transitorio inicial. La ficha
CONEVAL es legible, pero su visor tabular no funciona.

Los nueve ZIP/CSV quedaron sin prueba de integridad remota: sólo se observaron
visores envolventes vacíos. SHCP 2020 tuvo un intento adicional sobre el iframe
real observado: `ERR_ABORTED`, sin descarga obtenida. No se declararon ausentes
ni se atribuyeron hashes locales a archivos remotos. El acceso al administrador
interno de descargas de Edge fue rechazado por la política del navegador; no se
eludió esa restricción. No se obtuvieron bytes remotos para calcular SHA-256.
El antecedente **SHCP 2021: Done! con 65%** sigue sin prueba de archivo completo.

La vista completa de My Web Archives se consultó a las
**2026-11-14 18:43:37.409 UTC / 12:43:37.409 America/Mexico_City**.
No mostraba las capturas del corpus. No se exportó el perfil ni entradas ajenas,
ni se volvieron a guardar capturas existentes. Un diagnóstico visual con el
encabezado de cuenta se dejó fuera del corpus portable; se conserva evidencia
textual del fallo sin datos de perfil.

## Registros y reproducción

- `revision_snapshots_20261114.json` y `.csv`: editor, URL original y consulta
  acreditada, snapshot solicitado/final, fechas reales UTC/locales, contenido,
  confirmación histórica y actual del servicio, My Web Archives e integridad.
  Fechas desconocidas vacías. Una respuesta de disponibilidad no prueba apertura.
- `evidencias/revision_20261114/observaciones.jsonl`: observaciones reales,
  correcciones de lecturas transitorias y único intento de guardado. Los fallos
  anteriores permanecen en los antecedentes del registro histórico.
- `verificacion_preparacion_20261113.json`: informe previo conservado sin cambios.
- `verificacion_inicio_revision_20261114.json`: inventario recalculado al comenzar.
- `verificacion.json`: verificación local final, con pendientes remotos separados.
- `herramientas/LEEME.md`: comandos y límites del verificador.

## Pendientes concretos

1. Nuevo guardado de la página CNGMD: HTTP503. Conservar el snapshot anterior
   legible de **2026-10-12 15:54:40 UTC**; no llamarlo captura nueva.
2. Obtener **secuencialmente** los nueve archivos realmente archivados y comprobar
   tamaño y SHA-256, con especial atención a SHCP2021. No afirmar integridad por
   `Done!`, por un porcentaje de progreso ni por la fecha de una URL envolvente.
3. Las capturas del corpus no aparecían en My Web Archives al consultar. No
   recapturarlas sólo para añadirlas. Mantener separada esta observación.

No automatizar nuevos guardados en ciclos. Limitar futuras solicitudes a las
fuentes reales del corpus, una a la vez, esperar su resultado final y al menos
20 segundos antes de otra; revisar snapshots con pausas de 15 segundos. No
archivar bibliografía completa, contratos individuales ni páginas ajenas.

## Continuación: descargas archivadas

Se verificaron secuencialmente los nueve enlaces, empezando por SHCP2021.
CNGMD2023 (3,746,888 bytes) y CONEVALIRS2020 (428,572 bytes) sí se descargaron
en Edge desde el iframe de Wayback y coinciden en tamaño y SHA-256 con los
originales. Copias exactas portables en evidencias/revision_20261114/descargas/.
Quedan siete hashes remotos pendientes: SHCP2020–2025 e ITER2020.
El registro automático inicial de esos dos éxitos contenía una nota genérica
de ausencia: eventos posteriores la rectifican, conservando los antecedentes.
No se atribuye una fecha de captura real del archivo por la URL del envolvente.
No hubo nuevas capturas ni commit/push. El inventario revisado incluye31archivos
y4,437,446bytes; informe final sin errores, con7pendientes binarios remotos.

## Tercera ronda de intentos

Se volvieron a intentar los siete pendientes en Edge, empezando por SHCP2021,
sin guardados nuevos y de forma secuencial. SHCP2021 se comprobó con una espera
de45segundos; su iframe mostraba una página de error de Edge. Los otros seis
intentos tuvieron30segundos de espera de descarga, con pausas antes de abrir
el siguiente snapshot. Ninguno entregó un archivo descargado verificable.
Los detalles y horas reales quedan en las evidencias `*_tercera_revision.json`
y en el historial de observaciones. Siguen verificados2de9 y pendientes7de9.
Las esperas agotadas no prueban ausencia ni corrupción del archivo archivado.

## Resultado vigente: HTTP directo2026-11-15

Se descargaron los siete pendientes secuencialmente por HTTP, TLS normal,
sin visor, sin cookies del perfil, sin nuevas capturas ni solicitudes a originales.
Tres adicionales coinciden: SHCP2020, SHCP2021(completo1,556,454,258bytes) e ITER2020.
Total actual5de9 idénticos; faltan4 originales de Wayback. SHCP2022 y2024
redirigen a versiones antiguas de tamaño/hash diferentes; SHCP2023 y2025
devuelven404 en los snapshots exactos. Recibos JSON/CSV en revision_http_20261115.
Los registros consolidados incorporan metodo=http_directo, Memento-Datetime
y consultas UTC/CDMX. Las descargas coincidentes se preservan por referencias
a las partes oficiales byte-idénticas, después de hashear la descarga real
independiente. El verificador recalcula las partes y la concatenación; no usa
los hashes locales como sustituto de la descarga. Los archivos completos HTTP
y las dos versiones distintas quedan en caché externa wayback_http_20261115.
No guardar capturas ni hacer commit/push sin nueva autorización. La página
CNGMD503 y My Web Archives siguen como comprobaciones separadas de los ZIP/CSV.

## Búsqueda de otras capturas: 2026-11-15

CDX se consultó para las cuatro URL exactas pendientes, sin crear capturas.
Se enumeran dos capturas HTTP200 para SHCP2022 y una para SHCP2024; no aparecen
registros para SHCP2023 ni SHCP2025 en estas consultas. Las versiones2023 de
SHCP2022 y2025 de SHCP2024 ya se habían descargado y resultaron distintas.
La otra candidata, SHCP2022 del2022-07-07 16:24:48UTC, se descargó completa:
31,902,233bytes y SHA-256
`a66b30e42994cbcd1e765c0858b24374a16c9d132bd4febfa2dc620f39ce78b3`.
No coincide con103,837,470bytes ni con el hash original fijado. No se repitieron
las otras descargas ya comprobadas. Siguen5de9 originales coincidentes y4
pendientes. Los recibos de disponibilidad no cuentan como aperturas; la nueva
descarga diferente sí tiene su consulta y URL final. No se afirma ausencia
absoluta: CDX puede estar incompleto. Registros busqueda_capturas_20261115.json/CSV.
Sin guardados de capturas, commit ni push.

## Consulta local sin conexión, preparada el 15 de noviembre

Carpeta `corpus/consulta_local/`: índiceHTML, registroJSON/CSV, manifiesto de
productos derivados y verificación. Reutiliza originales y evidencias previas,
sin modificarlos. Nueve originales completos de la caché se hashearon contra el
manifiesto científico y se enlazan directamente para esta PC. El respaldo
portable sigue siendo las111partes exactas, enlazadas de forma relativa; se
reconstruyen fuera del corpus con el verificador existente.
Las fechas reales de consulta del original y snapshots se toman de los registros
auditados. Las fechas exactas de copia desconocidas permanecen vacías: no se
infieren de mtime. Las páginas se clasifican comoHTMLparcial/captura visual;
las vistas de texto derivadas no ejecutan scripts ni cargan recursos de red.
LosPDFlocales se distinguen como documentos completos; no se presenta ningún
portal o aplicación dinámica como conservación íntegra. Créditos/licencias
humanos permanecen intactos y accesibles.
No se hicieron nuevas consultas de snapshots ni guardados Wayback en esta fase.
No se encontró AGENTS.md en el repositorio ni sus carpetas superiores.
El verificador general incluye opcionalmente la nueva consulta local. No hubo
cambios al paper, bases, manifiesto científico, sitios ni publicación; sin
commit/push. El estado remoto sigue5de9 coincidentes y4pendientes, además del
guardado fallido503de la páginaCNGMD y las ausencias observadas enMyWebArchives.

## Nueva reconsulta de los cuatro pendientes

Se revisaron secuencialmente las cabeceras HTTP de SHCP2022–2025, sin
crear capturas ni descargar otra vez versiones ya comprobadas distintas.
SHCP2022 sigue redirigiendo a2023-06-05 y SHCP2024 a2025-01-14, ambas
con Content-Length distinto al original. SHCP2023 y2025 siguen devolviendo404.
Las cabeceras no se presentan como archivos descargados ni hashes comprobados.
Los cuatro eventos se clasifican como disponibilidad, separados de apertura
de snapshots. Fechas UTC y America/Mexico_City reales en evidencias/revision_20261114/reconsulta_pendientes_20261116T041303Z.json.
Resultado vigente sin cambios:5de9 copias Wayback idénticas y4pendientes.
No hay nuevas capturas, commit ni push.

## Paquete local para revisión de Zenodo

Preparado el15de noviembre2026 (America/Mexico_City), sin subir ni publicar.
Carpeta fuera del repositorio:
`zenodo_shcp_2022_2025_revision_local/ (respaldo local fuera del repositorio)`.
Incluye cuatroZIP originales SHCP2022–2025 completos,325,071,745bytes,
copiados sin cambios tras comprobar sus hashes. Los originales de entrada y
las111partes del corpus no se alteraron. El límite de20MBdel corpus no se
cambia: los ZIP completos de revisión se conservan en esta carpeta externa.

Contiene índice sin red, PROCEDENCIAJSON/CSV con fechas UTC/locales acreditadas,
SHA256SUMS, manifiesto, términos SHCP conservados, captura y extracto de texto,
créditos institucionales y humanos, licencia MIT original del código como
contexto separado de los datos, verificador sin red e informe local correcto.
Las fechas desconocidas siguen vacías. No contiene rutas privadas del perfil,
cookies, manuscrito, configuración de publicación ni archivos de los sitios.

Los metadatos de Zenodo son un borrador no enviado: DOI y fecha de publicación
vacíos; responsables/roles del depósito pendientes de confirmar y campo de
licencia pendiente de revisión para reflejar las condicionesSHCP, sin aplicar
una licencia predeterminada distinta. No se afirma aval institucional.
La preparación local no resuelve los cuatro pendientes deWayback y no constituye
un depósito remoto. No hay autorización para subir/publicar, commit o push.

Revisión local: abrir index.html; verificar desde la carpeta con
`python -B verificar_paquete.py`. No se deben regenerar los hashes esperados
para ocultar modificaciones. El preparador `corpus/herramientas/preparar_paquete_zenodo.py`
no sobrescribe carpetas existentes y no tiene acciones de red ni Git.

## Revisión desde calendarios de Wayback

Se revisaron realmente cinco calendarios en Edge, uno por uno, con pausas de
al menos15segundos: SHCP2022,2023,2024,2025 y la ficha del recurso CONEVAL.
Se conservaron consultas filtradas del calendario, sin datos del perfil, en
`evidencias/revision_20261114/calendario_*_revision_actual.json`.
SHCP2022 muestra dos capturas (2022-07-07 y2023-06-05); SHCP2024 una(2025-01-14).
Sus tres ZIP ya estaban descargados y comprobados como distintos: no se
volvieron a descargar ni se confundió disponibilidad con apertura. Los
calendarios de SHCP2023 y2025 indican que las URL exactas no están archivadas.
No se usó Save Page Now ni se hicieron guardados nuevos.

Se abrió una única captura anterior no revisada: ficha CONEVAL2025-05-16
01:09:54UTC, elegida desde el enlace del calendario. La URL solicitada y final
coinciden. Se comprobaron descripción IRS municipal2020, actualización de datos
12marzo2025, metadatos8abril2025, formatoCSV y licenciaCCBY4.0. El iframe
Data viewer sigue vacío, con0tablas: la aplicación no se conserva funcional.
La copia útil es una ficha parcial, no una aplicación completa ni otra edición
del CSV. Se guardaron fragmentoDOM, texto, captura visual y observación en
`evidencias/revision_20261114/recuperados_calendario/`, con fecha real de evidencia
2026-11-16T04:31:19.167Z(2026-11-15T22:31:19.167-06:00).

El registro de snapshots mantiene los antecedentes y ahora incluye estas
consultas. El índice local añade copias auditadas y separa URL del archivo
original de la URL de la página copiada y la del snapshot, con hashes y fechas
específicas por copia. Los ZIP originales y el paquete local de Zenodo no
se modificaron. Siguen5de9 ZIP/CSV Wayback coincidentes y4pendientes; el visor
de CONEVAL sigue incompleto. No se repitieron las verificaciones remotas de
fuentes completas ni se consultó bibliografía o contratos individuales.

## Intento de recuperar un visor CONEVAL funcional

Se revisó en Edge el calendario del componente `view/8f69861c-8422-4e68-8543-fb932062eab4`
de la ficha CONEVAL. Ofrece una única captura:2026-11-14 03:51:34UTC.
Se abrió desde ese calendario, con pausa previa de15segundos. La URL solicitada
y final coinciden. ElHTMLcontiene el móduloDatatables, nombres de columnas y
dos filas de encabezados, pero **cero filas de datos** en tbody y ningún control
utilizable en la vista. No se recuperó una captura funcional del visor.

El propioHTMLidentifica el endpoint de datos `/datatables/ajax/8f69861c-8422-4e68-8543-fb932062eab4`.
Se revisó su calendario exacto: indica URLnoarchivada. Se usó la pestañaURLs para
buscar variantes con parámetros del mismo endpoint; la vista siguió mostrando
el aviso de carga y no fue concluyente. La consulta del índiceCDX del mismo
prefijo devolvió **Temporarily Offline**. No se interpreta esa indisponibilidad
como ausencia absoluta de capturas. No se repitieron solicitudes tras ese fallo.

Se conserva sólo evidencia parcial útil: estructuraHTMLde columnas y diagnósticos
JSON en `evidencias/revision_20261114/recuperados_calendario/coneval_visor_*`.
Se registró el componente por separado (`coneval_visor_componente`), asociado al
CSVoriginal `coneval_irs2020`, sin cambiarlo. Su consulta al original vivo sigue
sin fecha conocida. Las fechas de consultas al calendario no equivalen a fechas
de apertura del snapshot. El registro del falloCDX tiene fecha de registro, pero
deja vacía la hora exacta de consulta, que no se anotó en esa lectura.

El visor sigue pendiente. Los cuatroZIP deSHCP pendientes deWayback y el paquete
local deZenodo permanecen intactos. No se usó SavePageNow, no se creó un visor
nuevo presentado como histórico y no hubo cambios al paper, commit ni push.

## Reintento del visor tras la indisponibilidad del índice

Se retomó la consulta del endpointAJAX del visor y sus variantes. El índiceCDX
volvió a responder: devolvió lista vacía para el prefijo exacto del componente,
filtrado a respuestas200. Esa consulta no acredita ausencia absoluta enWayback.
EnEdge se volvió a abrir la captura del componente2026-11-14 03:51:34UTC,
con la misma URLfinal que la solicitada. A las2026-11-16T05:04:17.416Z seguía
con22encabezados técnicos,0filas de datos y texto visible vacío. No se confirmó
un visor funcional.

Tras una pausa de15segundos se consultó directamente la dependencia archivada:
`https://web.archive.org/web/20261114035134id_/https://www.datos.gob.mx/datatables/ajax/8f69861c-8422-4e68-8543-fb932062eab4`.
DevolvióHTTP404. El servicio responde, pero esa dependencia no suministra datos
para la captura solicitada. Se conservan los diagnósticos anteriores y los
nuevos `recuperados_calendario/coneval_visor_reintento_20261116T050417Z.json` y
`coneval_visor_ajax_reintento_20261116T050541Z.json`. La respuesta de error no
equivale a una copia de datos ni a una aplicación recuperada.

ElCSVoriginal y la ficha parcial permanecen intactos. Siguen vigentes los
cuatroZIPpendientes deWayback y el visor CONEVAL no funcional. SinSavePageNow,
capturas nuevas, modificaciones del paper, commit ni push.

## Datos archivados de CONEVAL recuperados por otra ruta

Se probó el enlace de descargaCSV real de la ficha archivada del16mayo2025,
usando HTTP directo sin el visor. La petición a20250516010954id_ devolvió302
a la captura realmente servida **2025-05-15 11:58:23UTC**; ésta devolvió200 y
428,572bytes. Se comprobóSHA-256
`0103c1856ec61d9148e1f995b9f4cfebf27c7963749999a9a437e4b4d80491b1`,
idéntico al original utilizado en el artículo. ElCSVcontiene2,469filas de datos
y20columnas, leído enUTF-8sin transformar sus bytes.

Copia local adicional, sin sustituir respaldos:
`evidencias/revision_20261114/descargas/coneval_irs2020_20250515.csv`.
Recibo de red, redirección, fechas UTC/locales y hash en
`recuperados_calendario/coneval_csv_alternativa_20261116T050931Z.json`;
recibo de copia en`coneval_csv_20250515_recibo_local.json`. El registro de
snapshots conserva también la captura de2026 comprobada anteriormente.
Esta recuperación confirma otra copia archivada de los mismos datos, no una
edición diferente. No recupera el funcionamiento de la aplicación histórica.
El CSVoriginal permanece intacto, con créditosCONEVAL y licenciaCCBY4.0.

Conteo vigente: **cuatro originales ZIP de SHCP pendientes de coincidencia en
Wayback;5de9 originales ya coincidentes**. El visor es otro pendiente funcional,
pero sus datosCSVestán recuperados y verificados. Sin nuevas capturas, cambios
al paper, commit ni push.

## Regla acordada para próximas revisiones

Acumular los intentos fallidos en el registro local, conservando antecedentes;
no hacer commits ni pushes por cada intento. No hay autorización nueva para
commit, push o publicación. No modificar los enlaces ni el contenido del paper.
En futuras sesiones de búsqueda, avisar al usuario cuando se encuentre un
respaldo nuevo realmente utilizable y comprobado, distinguiendo datos completos,
fichas parciales y aplicaciones funcionales. Los fallos repetidos sólo aportan
trazabilidad; no se presentan como recuperación de contenido ni como progreso
en la integridad del respaldo remoto. No se ha programado vigilancia automática
ni se promete una búsqueda en segundo plano fuera de las sesiones de trabajo.
