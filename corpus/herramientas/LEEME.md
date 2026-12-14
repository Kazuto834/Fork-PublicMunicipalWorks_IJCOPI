# Herramientas del corpus

El constructor y el verificador requieren Python 3.7 o posterior y solamente su
biblioteca estándar. Los generadores de índices/metadatos y las utilidades de
descarga requieren Python 3.10 o posterior. Funcionan
desde cualquier directorio; las rutas predeterminadas se calculan a partir del
propio programa. El constructor y el verificador no realizan solicitudes de red.
Las utilidades opcionales `descargar_oficiales.py` y `descargar_por_rangos.py`
usan curl con TLS normal para recuperar originales en una caché externa; requieren
Python 3.10 o posterior. Sólo aceptan los tamaños y SHA-256 del manifiesto.

## Construir

```text
python corpus/herramientas/construir_corpus.py --entradas RUTA_CACHE
```

`--entradas` puede repetirse. La búsqueda recursiva selecciona exclusivamente
archivos con el nombre, los bytes y el SHA-256 fijados en
`lakehouse/fuentes.json`. Una coincidencia de nombre o tamaño no basta. La
caché de entrada se conserva sin modificar y debe permanecer fuera de `corpus`.

El programa copia los bytes exactos del manifiesto a `corpus/fuentes.json` y
genera `catalogo.json`, `catalogo.sha256`, `catalogo.csv` y `partes.csv`. Cada
fuente tiene un `oficiales/ID/manifiesto.json`. Los originales de hasta
20,000,000 bytes se copian íntegros; los mayores se representan mediante
`.part0001`, `.part0002`, etc. Ningún fragmento supera ese límite decimal.

La concatenación de las partes por `secuencia`, sin introducir separadores,
recupera el archivo original y su SHA-256. Conservar la representación
fragmentada no modifica ni sustituye la caché original. El campo
`cache_original` es informativo: el corpus puede verificarse sin esa caché.

Una segunda ejecución comprueba y reutiliza representaciones válidas. Nunca
sustituye una parte existente con bytes incompatibles. Si falta un original o
ningún candidato coincide, lo registra como `pendiente`; devuelve 2, salvo que
se indique `--permitir-pendientes`.

La instalación de partes utiliza renombrados atómicos en el mismo volumen,
sin recurrir a una copia si Windows bloquea temporalmente el archivo. Los
bloqueos transitorios al renombrar, reemplazar o limpiar temporales se
reintentan hasta 15 veces, con una espera total máxima de 11,5 segundos por
operación. Una ejecución interrumpida puede reanudarse: las partes existentes
sin manifiesto solo se reutilizan si sus bytes y SHA-256 coinciden. Los
temporales de una ejecución anterior fallida se conservan para revisión y no
se confunden con originales ni se eliminan automáticamente.

## Metadatos y evidencias

`corpus/metadatos.json` es opcional para construir. Es un objeto indexado por
los IDs del manifiesto; también se admite `{"fuentes": {"ID": {...}}}`. Cada
entrada puede contener:

```json
{
  "fecha_consulta": "2026-11-13",
  "pagina_oficial": "https://sitio-oficial.example/pagina",
  "licencia": {"estado": "documentada", "nota": "Condiciones observadas"},
  "wayback": {"estado": "pendiente", "nota": "Captura aún no confirmada"},
  "evidencias": [
    {"tipo": "pagina_oficial", "ruta": "evidencias/ID/pagina.html"},
    {"tipo": "captura", "ruta": "evidencias/ID/pantalla.png"}
  ]
}
```

Las rutas de evidencia son relativas al corpus, usan `/` y no admiten salir de
él. Los demás campos se conservan. El constructor calcula bytes y SHA-256 para
cada evidencia disponible. Si ya se proporcionaron valores y no coinciden,
detiene la construcción. Una captura pendiente debe declararse con
`"estado": "pendiente"`, sin inventar un archivo ni un hash.

## Verificar y reconstruir

```text
python corpus/herramientas/verificar_corpus.py --corpus corpus
python corpus/herramientas/verificar_corpus.py --corpus corpus --fuentes lakehouse/fuentes.json --informe corpus/verificacion.json
python corpus/herramientas/verificar_corpus.py --corpus corpus --reconstruir RUTA_SALIDA
```

El verificador comprueba el catálogo y su SHA-256, el manifiesto, los campos
canónicos de todas las fuentes, ambos CSV, los manifiestos de partes, la
secuencia, los bytes y SHA-256 de cada parte, y el SHA-256 del original mediante
lectura secuencial. No necesita crear un archivo reconstruido. También
comprueba la evidencia registrada y busca archivos mayores de 20,000,000 bytes
en todo el corpus. `--fuentes` exige, además, identidad exacta con un manifiesto
externo autorizado. El informe es reproducible: no incorpora la fecha actual.

Si existe `auxiliares_cartograficos` o `sinteticos`, la misma comprobación
incluye ambos inventarios mediante `verificar_auxiliares.py`. Sus errores
afectan la integridad global; sus cantidades y bytes aparecen en
`categorias_adicionales`. Un corpus mínimo que omite las dos categorías puede
verificarse por separado.

`--reconstruir` requiere un directorio explícito fuera del corpus. Crea una
subcarpeta por fuente y abre cada salida en modo exclusivo; no sobrescribe
archivos. Elimina la salida de una fuente que no supera la comprobación.

Los códigos de salida distinguen:

| Código | Significado |
| --- | --- |
| 0 | Integridad correcta; puede quedar procedencia pendiente. |
| 1 | Corrupción, evidencia registrada perdida, incoherencia o entrada inválida. |
| 2 | Falta un original oficial; con `--exigir-completo`, también procedencia pendiente. |

Una solicitud de Wayback pendiente no prueba una captura y no causa un error
de integridad. Aparece en `pendientes_procedencia` y hace que `completo` sea
`false`. Una evidencia previamente registrada con hash que desaparece sí es
un error de integridad. `--json` imprime el informe estructurado.

## Pruebas sin red

```text
python -m unittest discover -s corpus/herramientas -p test_corpus.py -v
```

Usan únicamente directorios temporales. Cubren el límite real de 20,000,000
bytes, conservación de entradas, identidad exacta del manifiesto, coincidencias
de nombre engañosas, corrupción de partes/CSV/evidencias, pendientes y
reconstrucción sin sobrescritura.

## Revisión de snapshots del artículo ID 37

Los antecedentes `wayback.json`, `procedencia_web.json` y el catálogo original
se conservan. La revisión nueva se deriva de observaciones reales de Edge:

```text
python corpus/herramientas/registrar_revision_snapshots.py --corpus corpus
```

Produce `revision_snapshots_20261114.json` y `.csv` a partir de
`evidencias/revision_20261114/observaciones.jsonl`. La herramienta **no navega ni
guarda páginas**, no ejecuta ETL y no consulta bases. Una segunda ejecución debe
producir los mismos bytes. Mantiene los 17 registros, el historial previo y las
observaciones nuevas; el CSV conserva los campos temporales desconocidos vacíos.

Para fechas locales exactas se recomienda Python 3.12 con `tzdata` o el Python
incluido en el entorno de trabajo. Se usa `America/Mexico_City`. Si falta IANA,
el conversor sólo admite el periodo desde 2023, con UTC−06:00, y declara ese
método; no adivina el horario histórico de fechas anteriores.

Se distinguen consulta de disponibilidad, respuesta de guardado, apertura del
snapshot y presencia en My Web Archives. La confirmación histórica del servicio
se muestra aparte de la respuesta de esta revisión. La fecha de captura proviene
de la URL final realmente observada con contenido accesible; la fecha solicitada
de un visor vacío no se atribuye al ZIP/CSV. Un resultado de disponibilidad API
no acredita apertura. Los datos del perfil y las entradas ajenas no se exportan.

La integridad remota sólo se admite cuando existe una descarga real observada
en Edge y se vuelve a calcular su tamaño/SHA-256. El hash del original local o
un mensaje `Done!` no sustituyen esa prueba. En la continuación se comprobaron **dos hashes remotos**, CNGMD y CONEVAL.
Las descargas ZIP/CSV exactas se inventarían bajo `evidencias/revision_20261114/descargas/`;
el verificador usa esas copias portables y compara sus bytes/SHA, sin abrir la caché externa. La consulta de My Web Archives conserva su fecha separada y
no cambia la fecha de apertura del snapshot.

La revisión tiene un inventario propio de tamaños y SHA-256:
`revision_snapshots_20261114.manifiesto.json`. Para comprobarlo **sin regenerar
los hashes esperados**:

```text
python corpus/herramientas/verificar_revision_snapshots.py --corpus corpus --json
python corpus/herramientas/verificar_corpus.py --corpus corpus --fuentes lakehouse/fuentes.json --informe corpus/verificacion.json
```

El verificador principal incluye automáticamente ese inventario si existe.
Comprueba JSON/CSV, observaciones, evidencias, fechas y afirmaciones de integridad;
separa los pendientes del guardado, los nueve archivos remotos y la comprobación
de My Web Archives. Las ausencias ya observadas en esa lista se cuentan aparte
de las comprobaciones aún no hechas. Los pendientes remotos no corrompen los
originales locales, pero impiden presentar la revisión como completa.

`--generar-manifiesto` de `verificar_revision_snapshots.py` sirve exclusivamente
para registrar una revisión nueva ya examinada, después de generar sus JSON/CSV.
**No usarlo durante una comprobación ordinaria:** reemplazar los hashes esperados
podría ocultar un cambio posterior. No modifica el manifiesto científico.

Las pruebas completas de las herramientas del corpus son locales:

```text
python -m unittest discover -s corpus/herramientas -p "test_*.py" -v
```

Incluyen redirecciones a capturas anteriores, fechas desconocidas, disponibilidad
que no cuenta como apertura, carga dinámica y correcciones con la misma fecha,
conservación del historial, regeneración estable, JSON/CSV y corrupción de las
evidencias. No generan solicitudes Wayback ni descargan archivos.

## Método HTTP directo (continuación del 15 de noviembre)

Estas herramientas usan `curl`. `PUBLIC_WORKS_CORPUS_CACHE` permite apuntar a una caché
externa al repositorio. El valor por defecto se deriva del directorio personal y los
recibos generados pueden incluir rutas locales, que deben revisarse antes de publicar.

`verificar_wayback_http.py` descarga únicamente los siete snapshots binarios
pendientes, empezando por SHCP2021. Solicita el contenido sin visor (`id_`),
mantiene TLS normal y no usa cookies del perfil. Las redirecciones se siguen
manualmente sólo dentro de `https://web.archive.org`; no descarga una versión
actual desde el editor original. Procesa un archivo a la vez y espera15segundos
antes del siguiente. No guarda páginas ni tiene reintentos automáticos.

Produce `revision_http_20261115.json` y CSV con URL solicitada/final, respuestas,
fecha real `Memento-Datetime`, consulta UTC/CDMX y tamaño/SHA-256 de los bytes
realmente recibidos. Una consulta HEAD no acredita integridad. Los encabezados
conservados excluyen cookies y datos del perfil. Los archivos completos quedan
en caché externa; un error o truncamiento nunca se marca como verificado.

`integrar_wayback_http.py` incorpora esos recibos al historial auditado usando
el método explícito `http_directo`; no los presenta como observaciones de Edge.
El registro recalcula el hash de la descarga completa. Sólo si éste coincide
con el original preservado se reutilizan sus partes portables exactas, mediante
referencias `partes_portables`, evitando duplicar gigabytes de bytes idénticos.
El verificador comprueba cada parte y el hash de su concatenación. Esas partes
no sustituyen el cálculo independiente del hash de la descarga HTTP.

Después de integrar recibos nuevos, regenerar los registros y el inventario de
la revisión según los comandos anteriores. La comprobación posterior es sin red.

## Índice de copias locales

`conservacion_local.py --generar` crea `consulta_local/index.html`, JSON/CSV y
vistas de texto deHTMLya conservados. No navega, no descarga y no sobrescribe
originales. Recalcula tamaños/SHA-256 y enlaza los originales completos ya
existentes en esta PC; sus enlaces absolutos se distinguen de las partes
portables relativas. No deduce fechas de copia de los atributos del sistema.

```text
python corpus/herramientas/conservacion_local.py --corpus corpus
python corpus/herramientas/verificar_corpus.py --corpus corpus --fuentes lakehouse/fuentes.json --informe corpus/verificacion.json
```

El primer comando verifica hashes, enlaces y ausencia de recursos automáticos
externos en las vistas derivadas, y actualiza su informe. El verificador general
lo incluye si existe `consulta_local/manifiesto.json`. Si se mueve el corpus a
otra PC, los enlaces a la caché de ésta dejarán de funcionar; los originales
se recuperan desde las partes portables con `--reconstruir` fuera del corpus.
LosHTMLoriginales de portales son parciales y pueden referir recursos de red;
la vista de texto y las capturas visuales permiten su consulta offline y no
certifican funcionamiento completo de esos portales.


## Preparar una copia local para un posible depósito

```text
python corpus/herramientas/preparar_paquete_zenodo.py --destino RUTA_SALIDA --originales CARPETA_ORIGINALES
```

`RUTA_SALIDA` debe ser nueva y estar fuera del corpus. Los ZIP deben conservar sus
nombres y bytes originales. La opción `--originales` acepta archivos directamente
en la carpeta indicada o en subcarpetas por ID de fuente. La preparación comprueba
sus hashes y no deposita ni publica archivos.
