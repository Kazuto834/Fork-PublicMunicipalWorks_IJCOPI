# Manuscrito de obras públicas para IJCOPI

## Estado actual

La v12 del artículo 37 se envió a IJCOPI el **27 de noviembre de 2026**, en la sección
**ICOKG 2026**. La revista acusó recibo. El [registro del envío](envios/2026-11-27_v12/README.md)
identifica la versión de Word y PDF entregada para revisión a ciegas. La recepción no equivale a aceptación.

## Historial de elaboración


- [Paper37_IJCOPI_v1_extendida.docx](Paper37_IJCOPI_v1_extendida.docx): borrador histórico para revisión de autores.
- [Paper37_IJCOPI_v0_fiel.docx](Paper37_IJCOPI_v0_fiel.docx): base congelada para comparar la extensión; no modificar.

Ambos Word se copiaron sin cambios desde `PublicMunicipalWorks_DWH/paper/ijcopi/`,
rama `ijcopi-obras`. La v1 incluye los enlaces y la cita de PublicMunicipalWorks_IJCOPI
preparados en la revisión del 4 de noviembre de 2026. Su presencia aquí no constituye
aprobación final ni envío a la revista.

Revisión editorial publicada en 191585d el 5 de noviembre de 2026: v1 regenerada desde el script original,
15 páginas y 9,655 palabras (41.07 % sobre las 6,844 de la base). Se precisaron el
alcance de la evidencia sintética y oficial, el uso de exportaciones estáticas en el mapa,
la aproximación geográfica y el trabajo futuro. Se conservaron los autores, la plantilla,
las siete ecuaciones nativas y el marcado amarillo. Gabriel autorizó el commit y push
de esta revisión el 5 de noviembre de 2026; sigue pendiente la aprobación final de autores.

Revisión visual posterior del 5 de noviembre: 15 páginas y 9,659 palabras
(41.13 % de ampliación). Se reubicó el bloque 6.1 para aprovechar el espacio de la página 6
y se actualizaron y ampliaron las capturas de las figuras 4 y 5 desde la web de IJCOPI.
La figura 3 histórica se conserva. En esa revisión, la referencia del software identificaba el commit
191585d, correspondiente a la interfaz capturada. Gabriel autorizó el commit y push de esta revisión;
la aprobación académica final y el envío a la revista siguen pendientes.

Revisión de errores del 9 de noviembre: 15 páginas y 9,769 palabras
(42.74 % sobre la base). Corrige el orden de autores de la referencia de CIDR 2021 (Armbrust
et al.), la regla de decisión frente a la puntuación de anomalía (Sección 3.5), el desglose de
los eventos de auditoría y de voto medido en la base, el sistema operativo de las mediciones
(Windows 11), la excepción de la consulta de un folio en la Sección 9.1 y el alcance de la
respuesta a RQ1. Añade la comparación pareada por semilla del criterio por tipo y su
repetición en semillas nuevas (52–61). Amarillo completo: 0 palabras nuevas sin resaltar.

El cierre precisa que C2 se activa al superar 120 días de retraso y que los intervalos
de la comparación pareada son IC del 95 % normales aproximados. Aclara la asistencia
en la implementación dentro de la declaración académica de IA y armoniza el año de
los encabezados con la portada. Se conservan los autores y contactos aprobados,
las siete ecuaciones nativas, las figuras y los valores de la Tabla 2. Se inspeccionaron
las 15 páginas renderizadas; resumen de 142 palabras y seis palabras clave.

Ese cierre citaba la versión estable del código y sus evidencias:
[8da559b](https://github.com/gabrielhuav/PublicMunicipalWorks_IJCOPI/tree/8da559b314d47ab0c7d9d17c3e6ab51ef1ca59f8).
El Word se publicó después en e4b35db. Gabriel autorizó
las correcciones y su commit y push el 9 de noviembre de 2026. La aprobación académica
final de los autores y el envío a la revista siguen pendientes.

Revisión posterior a la evaluación externa del 9 de noviembre: la versión vigente precisa
el monto aprobado y el logaritmo del costo unitario en C1 sobre registros federales, las
imágenes JPEG/PNG frente a referencias PDF, la autenticación de personal frente a sesiones
ciudadanas, el ajuste y evaluación retrospectivos sobre la misma muestra y la puntuación R2.
Los intervalos son normales aproximados; las métricas de la Tabla 2 se conservan.
La Figura 1 aclara la autenticación y la Figura 4 usa una captura nueva del mapa corregido.
Autores, contactos, siete ecuaciones nativas y base v0 se conservan.
Control final con Microsoft Word: 15 páginas y 9,744 palabras, 42.37 % sobre las 6,844
de v0; resumen de 142 palabras y seis palabras clave. Quince páginas renderizadas
inspeccionadas y cero palabras nuevas sin amarillo; figuras modificadas con marco amarillo.

La cita del código y sus evidencias corresponde ahora a
[661e7da](https://github.com/gabrielhuav/PublicMunicipalWorks_IJCOPI/tree/661e7dadee63e6f947a8fde3623a519fb15e9fe1),
que incluye la deduplicación de importes por municipio e identificador de contrato,
la URI de OC4IDS y las mejoras de la web. La nueva evidencia focalizada recalcula la capa 04
desde archivos oficiales; no reemplaza las mediciones históricas de rendimiento.
Gabriel autorizó las correcciones y su commit y push. Esta publicación sigue pendiente
de aprobación académica de los autores y no constituye envío a la revista.

Revisión local posterior del 9 de noviembre, solicitada por Gabriel: Roberto Eswart
Zagal Flores pasa al último lugar del bloque de autores; la Sección 10.3 incorpora
encuestas pareadas antes y después de obras públicas y un agente con LLM para analizar
percepción, contrastado con codificación humana. Las simulaciones con LLM se distinguen
de las respuestas de residentes reales. La nueva Figura 4 presenta la procedencia de
las nueve fuentes oficiales y su integración al lago y a PostgreSQL; es un diagrama
vectorial de elaboración propia, disponible como SVG editable y PNG. El mapa pasa a
Figura 5 y la comparación satelital a Figura 6. Los correos se organizan en cuatro
líneas, cada una con el nombre completo del autor en negrita seguido de sus
direcciones, separadas por punto y coma. Gabriel, Uriel y Marco tienen dos correos
cada uno; Roberto queda al final con su única dirección. Se conserva la indicación
independiente del autor de correspondencia.
La figura de procedencia usa cinco pasos numerados y destaca los conteos verificados:
2,008,738 filas de reportes de proyectos de SHCP, 189,432 localidades del Censo,
4,950 filas municipio–categoría de CNGMD y 2,469 registros municipales de CONEVAL;
11,014,660 filas en las diez tablas de plata y 1,537,019 registros proyecto–año en oro.
Los conteos conservan su unidad y no se suman entre etapas.
La comparación satelital conserva solo los círculos rojos en la ubicación del tanque
indicada por Gabriel. Se retiraron los dos anillos amarillos restituyendo sus pequeños
parches con píxeles de las mismas teselas oficiales de Esri; fechas, créditos, encuadre
y el resto de las fotografías permanecen iguales. La referencia del código utiliza
el enlace principal del repositorio; el identificador de la versión evaluada,
661e7da, queda en Disponibilidad.

Se prepararon cuatro alternativas de la Figura 4 en `alternativas_figura4/`, todas en
inglés, con SVG editable y PNG: A, flujo guiado; B, grupos de arquitectura; C, carriles
de datos; D, resultados destacados. Las cuatro conservan los conteos verificados y
letra mínima equivalente a 8 puntos al imprimir a 6.7 pulgadas. Sus generadores leen
las evidencias del repositorio. `comparacion_A_B_C_D.png` permite cotejarlas juntas;
Gabriel eligió la alternativa C el 9 de noviembre; es ahora la Figura 4 del Word y
el SVG/PNG canónico. Su pie da primero el nombre institucional original en español,
seguido de la sigla y su traducción al inglés, para SHCP, INEGI, CNGMD y CONEVAL.
También define SHA-256, MB e IDs. La primera mención de SHCP en la introducción sigue
el mismo orden. Los generadores y las cuatro alternativas se conservan.

La Figura 5 ahora compara dos capturas reales de la aplicación: México con sus
253,346 proyectos georreferenciados de 2024 y el acercamiento al Estado de México,
con 20,552 puntos visibles de 21,335 registros. El pie explica los 783 omitidos por
la aproximación de cabecera municipal más cercana. Rótulos, leyenda y captions en
inglés. Un recuadro localiza en el panel A el área del panel B, unido mediante una
flecha y el rótulo «Zoom to State of Mexico»; el marco del panel B usa el mismo color.
El título y el pie indican el acercamiento de 8×. El recuadro se calcula en Mercator
a partir de los centros, niveles de zoom y tamaño real de ambas capturas; representa
el área visible de B, que conserva el filtro del Estado de México. Se documenta en
`capturas_figura5/acercamiento.json`. La nueva opción Todo México / All Mexico carga las 32 particiones con
progreso, plazo de espera y reintento, conserva
filtros y dibuja una sola capa canvas interactiva. Pasaron las pruebas reproducibles
de `scripts/pruebas/vista_nacional.cjs`: conteos contra JSON, filtros, cambios de vista,
caché, acercamiento, búsqueda, clic sobre el mapa, carreras y fallos con reintento.
Sin errores JavaScript. A petición de Gabriel, la Figura 5 A vuelve a mostrar puntos
individuales pequeños a escala nacional (radio de 1 px en zoom 5), en orden
determinista independiente del estatus. Los límites y nombres estatales generalizados
de Natural Earth 5.1.2 se dibujan por encima, con halo blanco. Las etiquetas de los
estados alargados se colocan en su interior para facilitar su lectura. Se añadió la
referencia de Natural Earth al Word. Esta capa es orientativa y no interviene en los
filtros. Puede ocultarse y su carga tiene reintento independiente; la base local
suprime sus nombres mientras la referencia superior está activa para evitar duplicados.
Los resúmenes por estatus quedan como opción (`agrupado=1`): agrupan todos los registros
filtrados en celdas Mercator de 32 px hasta zoom 7, con sectores proporcionales al conteo
y área proporcional a `1 + log2(n)`. Desde zoom 8 siempre se ven puntos individuales.
La leyenda da los conteos y porcentajes exactos, pues los puntos coincidentes pueden
superponerse. Las pruebas comprueban los 32 nombres, el orden de capas y la ausencia
de nombres duplicados en las teselas locales, además de conservar los 253,346 registros
y sus cuatro estatus (145,246 terminados, 94,955 en ejecución, 11,793 cancelados y
1,352 de otro estatus).

Control final con Microsoft Word: **15 páginas y 9,613 palabras**, **40.46 %** sobre
las 6,844 palabras de v0; cero palabras nuevas sin amarillo. Se inspeccionaron las
quince páginas renderizadas y se conservaron la plantilla, los contactos, las siete
ecuaciones nativas y todos los valores de las tablas. Se compactó únicamente el
espaciado de la Tabla 3 para alojar las definiciones del pie sin reducir la fuente.
Gabriel autorizó expresamente el commit y push de todos los cambios, incluido el
Word y la vista nacional, el 9 de noviembre de 2026. El workflow publica el sitio
desde `lakehouse/sitio/`; la aprobación académica y el envío siguen pendientes.

La comprobación previa del capítulo de Springer conservó los dos tags publicados
y validó los enlaces salvo la disponibilidad del portal editorial de
`10.24275/AZC2026E1004`: ese host agotó la conexión desde esta red. La API oficial
Handle respondió 200 y `responseCode: 1`, con la URL editorial esperada. El chequeo
HTTP mantiene esa incidencia; no se alteró el enlace congelado ni se presenta como
una comprobación de disponibilidad aprobada. La verificación y sus límites constan
en `lakehouse/verificacion/evidencia_revision_publicacion_20261109.json`. La revisión
posterior de estados y siglas se registra en
`lakehouse/verificacion/evidencia_revision_estados_20261109.json`; conserva la misma
incidencia externa y los dos tags, verificados de nuevo antes de publicar.
La asociación explícita entre nombres y correos se comprueba en
`lakehouse/verificacion/evidencia_revision_contactos_20261109.json`: solo cambia
ese párrafo del Word y las páginas 2 a 15 conservan un render idéntico.
La revisión del acercamiento se registra en
`lakehouse/verificacion/evidencia_revision_zoom_20261109.json`: solo cambia el render
de la página 12. En esta comprobación previa a la publicación respondieron los 21
enlaces del capítulo de Springer y se conservaron los dos tags, sin fallos; el portal
de `10.24275/AZC2026E1004` respondió HTTP 200.

Revisión independiente local del 9 de noviembre (Claude Fable 5.2, sin commit ni push):
se restituyó el encabezado corrido de la plantilla (`Author et al.`, `18(1) 2027`), que
la plantilla reserva al editor; la Figura 4 rotula «Federally funded spending» y «Social
deprivation», como el texto; y la Sección 9.3 dice «works-contract records», porque la
consulta de modalidad cuenta registros por folio y ciclo, no contratos únicos. Se
reprodujeron la Tabla 2 y la Sección 7.5 (semillas 42–51 y 52–61, diferencia máxima
1e-16 frente a la evidencia) y pasaron las pruebas de `scripts/pruebas/vista_nacional.cjs`.
Control con Microsoft Word: **15 páginas y 9,613 palabras** (40.46 %), cero palabras
nuevas sin amarillo; SHA-256 del Word `9264ce34…623dbe`. PostgreSQL, SeaweedFS y los
archivos de bronce no estaban disponibles: las cifras del lago se cotejaron con sus
evidencias históricas, no se volvieron a medir.

El generador histórico `paper/ijcopi/extender_v1.py` permanece en el repositorio
original, pero su copia disponible precede las correcciones editoriales del 9 de
noviembre. Para preservar esas correcciones, esta revisión se reproduce aquí con
`paper/ijcopi/revisar_v1.py`: toma el Word revisado del commit
`5601412c9166881307f19bfe06c926deea54a523` mediante Git y aplica los cambios solicitados.
`paper/ijcopi/generar_figura_fuentes.py` regenera la alternativa C como SVG y PNG
canónicos, mediante dibujo vectorial y rasterización convencionales, leyendo los
conteos de las evidencias.
`paper/ijcopi/generar_figura_satelite_limpia.py` regenera la captura sin amarillo desde
el Word fijado y ocho teselas de las versiones 25521 y 43291 de Esri, verificadas con
SHA-256 y alineamiento contra la captura original. No genera ni infiere contenido
fotográfico. Ejecutar primero ambos generadores de figuras y después `revisar_v1.py`,
con Python y las dependencias python-docx, Pillow, NumPy y PyMuPDF. Los PNG de las
figuras también se incluyen, de modo que basta `revisar_v1.py` para regenerar el Word
sin nuevas descargas de imágenes. `capturar_figura5.mjs`, con Node y Playwright del
runtime y Microsoft Edge, captura ambas vistas de la aplicación local y registra
sus conteos, idioma y atribución en `capturas_figura5/evidencia.json`.
`componer_figuras_revision.py` compone esos paneles con rótulos y leyenda en inglés,
y genera la comparación de las cuatro alternativas. No editar
el Word a mano ni sobrescribirlo con el generador histórico sin incorporar las
correcciones posteriores. La v0 se conserva intacta. Cada commit y push requiere
autorización expresa de Gabriel. Se comprueban los enlaces y tags de Springer;
si un portal externo no responde, se registra la incidencia y se verifica aparte
el identificador DOI, sin modificar los enlaces del capítulo.

Un clon recupera los dos Word históricos descritos arriba. Para regenerarlos se necesitan
también el proyecto original, sus instrucciones y dependencias para la generación
histórica; la revisión incremental indicada arriba se reproduce desde este repositorio.
Git solo recupera archivos
publicados; los cambios locales y los chats de Codex no se trasladan automáticamente.
Esta carpeta no se sirve en Pages: el workflow publica únicamente `lakehouse/sitio/`.
