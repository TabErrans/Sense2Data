# Licencias de Sense2Data (S2D)

## Distribución pública

La licencia pública general del código propio de Sense2Data es la **GNU General
Public License, versión 3** (`GPL-3.0-only`). Se aplica a toda persona física
o jurídica que no disponga de una autorización contractual alternativa.
El texto íntegro está en [LICENSE](LICENSE) y en
[LICENSES/GPL-3.0-only.txt](LICENSES/GPL-3.0-only.txt).
La GPL permite el uso comercial conforme a sus condiciones.

## Concesión contractual a Alignerr

Mediante el acuerdo contractual firmado se concede una licencia alternativa
[Mozilla Public License 2.0](LICENSES/MPL-2.0.txt) **no exclusiva e irrevocable**
exclusivamente a **Alignerr, The Client y las filiales de The Client**, sin
perjuicio de los derechos reconocidos a sus usuarios en el contrato firmado.
El contrato determina las versiones, los componentes y los derechos cubiertos
por esta concesión. La identidad del cliente se mantiene confidencial.

Esta concesión contractual no constituye una oferta pública de Sense2Data bajo
MPL-2.0. Incluir su texto en el repositorio tampoco otorga por sí solo esa
licencia. La delimitación de los destinatarios de la concesión contractual
no restringe los derechos de quienes reciban código conforme a la MPL-2.0.

## Otros acuerdos y compromisos previos

Los titulares podrán negociar licencias alternativas con otros terceros
mediante acuerdos específicos e independientes de la concesión anterior.
**Bajo ningún concepto se concederán derechos exclusivos sobre el proyecto.**
Se respetarán los derechos y compromisos adquiridos mediante acuerdos
contractuales anteriores y las licencias ya otorgadas sobre versiones previas.

## Procedencia y alcance

| Componente | Procedencia y licencia pública | Situación para una entrega alternativa |
|---|---|---|
| Procesamiento y almacenamiento (`procesar.sh`, `vision/lote.py`, SQL y validación) | Implementación de S2D en Python, shell y DuckDB, GPL-3.0-only | Solo el código cuyos derechos estén acreditados y cubiertos por el acuerdo |
| Visualización y análisis (`estudio.sh`, visor, dibujo, `R/`, `abrir_s2d.R`) | Código de S2D, GPL-3.0-only | Mismo criterio de titularidad y alcance |
| Asociación temporal (`vision/echo.py`), integración y pruebas (`vision/multi.py`, `vision/test_multi.py`, `experiments/continuity.py` (prueba de continuidad basada en Hecho Pattern 1.1)) | Adaptación en Python de la función de comparación de Hecho Pattern e integración en S2D, GPL-3.0-only en esta distribución | Pendiente de delimitar y autorizar el material de Hecho Pattern. No presentar el seguimiento completo como autorizado bajo MPL-2.0 |
| dfMaker | Línea independiente. No se ha identificado una incorporación de su código en esta versión | Ningún componente de dfMaker habilitado aquí por defecto |
| Bibliotecas, imágenes de contenedor y modelos | Terceros, con sus respectivas licencias | No quedan relicenciados por S2D |

### Hecho Pattern / Echo Pattern TE

El [README](README.md#hecho-pattern-y-sense2data) recoge la autoría y el origen
del ejemplo en Python. El proyecto original conserva su GPL-3.0. La autorización
alternativa para una versión concreta está pendiente. Cualquier acuerdo deberá
identificar la versión, los archivos y los derechos que concedan sus titulares,
sin extenderse automáticamente a desarrollos futuros.

### dfMaker

La política propuesta contempla mantener dfMaker como línea independiente
bajo GPL-3.0. La copia local revisada contiene la **GNU Affero GPL v3** en
`LICENSE.md` y un aviso `AGPL-3.0-or-later` en `dfMaker.R`. Se deja constancia
de esta diferencia para verificar la versión de origen antes de reutilizarla.
Este documento no cambia la licencia de dfMaker.

El código sobre el que el titular disponga de todos los derechos necesarios
podrá incorporarse a S2D bajo GPL-3.0-only y ofrecerse también bajo MPL-2.0
por la vía contractual. Se registrarán los archivos y la autorización concreta.
Las aportaciones de terceros requieren verificar su cobertura por separado.

### Dependencias, modelos y datos

El [Containerfile](vision/Containerfile) identifica la imagen de Python y las
versiones instaladas, entre ellas PyTorch, Torchvision, OpenMMLab, OpenCV,
NumPy, PyAV, DuckDB y ONNX Runtime. El seguimiento emplea SciPy. El cliente
opcional de R utiliza DBI y duckdb. Cada dependencia conserva su licencia.

[procesar.sh](procesar.sh) identifica los pesos de RTMPose-X WholeBody
(OpenMMLab) y Faster R-CNN MobileNet V3 Large 320 FPN (Torchvision).
Sus condiciones de uso y redistribución se revisarán por separado antes de
entregar pesos o imágenes de contenedor. Esta política no concede derechos
sobre vídeos, fotografías, datos personales ni conjuntos de datos de terceros.

## Registro previo a una entrega alternativa

1. Identificar versión o commit, archivos incluidos y excluidos, origen y titulares.
2. Verificar los derechos sobre cada aportación, las autorizaciones pendientes
   y los acuerdos previos. Una contribución pública bajo GPL no acredita por
   sí sola autorización para ofrecerla bajo otra licencia.
3. Registrar destinatario, acuerdo aplicable, fecha, alcance no exclusivo y
   referencia a la evidencia de autorización fuera del repositorio público.
4. Adjuntar los avisos y textos aplicables a esa entrega y conservar los de
   terceros. Si falta autorización, excluir el componente y revisar también
   los archivos que lo integran antes de distribuir.

Textos de referencia de los editores originales:
[GNU GPL v3](https://www.gnu.org/licenses/gpl-3.0.txt) y
[Mozilla MPL 2.0](https://www.mozilla.org/en-US/MPL/2.0/).

## Captura de una grabación real

La fotografía incluida en [la captura de Studio](docs/studio-headstand.png)
se muestra como ejemplo documental y queda fuera de las licencias del software.
El acceso a las grabaciones originales se evalúa previa solicitud específica.
