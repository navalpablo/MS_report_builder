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
| `case_session.js` | Gestiona el cambio de caso y el almacenamiento compartido. El generador lo incorpora a los tres HTML para que funcionen también como archivos individuales. |

## Cambiar de paciente

- **Nuevo caso** pide confirmación y descarta el caso entero. Vacía la identificación, las fechas, la modalidad, los formularios guiados, los textos editados, los borradores de todas las plantillas y la estadificación de todos los sitios anatómicos. Conserva el idioma y las preferencias de navegación y visualización.
- Para **corregir un dato del mismo caso**, edita el campo directamente. En la aplicación unificada, **Borrar solo nombre y NHC** permite reintroducir ambos y conservar las fechas, la modalidad y los hallazgos. Si has escrito identificadores dentro de un texto libre, revísalos al corregir la identificación.
- **Vaciar formulario** y **Vaciar este cuestionario** actúan sobre el formulario seleccionado del paciente actual.

Las tres páginas comparten el cambio de caso cuando se sirven desde el mismo origen y se abren en el mismo perfil del navegador. La sincronización entre archivos abiertos directamente desde disco depende del almacenamiento que el navegador asigne a cada archivo.

## Cómo actualizar

1. Edita las plantillas o el controlador común en `case_session.js`.
2. Ejecuta `python3 build.py` para actualizar las copias del controlador en los HTML independientes y generar `index.html`.
3. Prueba los tres HTML y conserva los archivos generados junto con las fuentes.

### Pruebas de regresión

En un entorno de Python con Playwright, desde la raíz del proyecto:

```sh
python -m pip install playwright
python -m playwright install chromium
python -m unittest discover -s tests -v
```

Puedes indicar un Chromium existente con la variable `CHROMIUM_PATH`. Las pruebas crean perfiles de navegador temporales y usan datos ficticios.

## Cómo funciona el empaquetado

Cada herramienta se monta en su propio *shadow root* y su código se ejecuta con un `document` que apunta a ese contenedor. La cabecera común controla el idioma, las pestañas y los datos del paciente a través de sus botones y campos. Cada herramienta registra en el controlador común cómo reiniciar su formulario.

Todo se procesa en el navegador; nada se envía a ningún servidor. Cada herramienta guarda su formulario en el almacenamiento local del navegador, el mismo en la versión suelta y en la integrada.
