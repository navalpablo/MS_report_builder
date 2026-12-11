# Informes estructurados de neurorradiología

Creado por Pablo Naval Baudín. Web: https://navalpablo.github.io/MS_report_builder/

## Qué hay

| Archivo | Qué es |
|---|---|
| `index.html` | La aplicación completa: inicio, informes guiados, plantillas y estadificación de cabeza y cuello, con idioma y datos del paciente compartidos. **Se genera con `build.py`; no se edita a mano.** |
| `ms_builder.html` | Fuente del constructor de informes (EM, columna, cerebro) y de la pestaña de plantillas generales. Funciona también suelto. |
| `hn_staging.html` | Fuente de la estadificación TNM de cabeza y cuello (AJCC v9 / 8ª, UICC 9ª). Funciona también suelto. |
| `instrucciones.txt` | Biblioteca de plantillas en texto plano. |
| `build.py` | Genera `index.html` a partir de las dos herramientas. |

## Cómo actualizar

1. Edita `ms_builder.html` o `hn_staging.html` (y pruébalo suelto en el navegador).
2. Ejecuta `python3 build.py`.
3. Sube los cambios, incluido el nuevo `index.html`.

## Cómo funciona el empaquetado

Cada herramienta se monta en su propio *shadow root*: sus estilos e identificadores no chocan con los de la otra, y su código se ejecuta en su propio ámbito con un `document` que apunta a ese contenedor. La cabecera común controla las herramientas solo a través de sus propios botones y campos (idioma, pestañas, datos del paciente), así que el código de cada herramienta no necesita saber que está integrado.

Todo se procesa en el navegador; nada se envía a ningún servidor. Cada herramienta guarda su formulario en el almacenamiento local del navegador, el mismo en la versión suelta y en la integrada.
