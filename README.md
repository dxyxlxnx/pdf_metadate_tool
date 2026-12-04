# Editor de Metadatos PDF (`editar_metadatos_pdf.py`)

Herramienta de línea de comandos en Python para inspeccionar y modificar de forma completa los metadatos de archivos PDF en una sola pasada usando `pikepdf`:

- Diccionario clásico **`/Info`** (`/Title`, `/Author`, `/Subject`, `/Keywords`, `/Creator`, `/Producer`, `/CreationDate`, `/ModDate`, `/TemplateAuthor` y claves personalizadas).
- Metadatos modernos **`XMP`** (`dc:title`, `dc:creator`, `dc:description`, `dc:contributor`, `pdf:Keywords`, `pdf:Producer`, `pdf:PDFVersion`, `xmp:CreatorTool`, `xmp:CreateDate`, `xmp:ModifyDate`, `xmp:MetadataDate` y claves personalizadas).
- **Versión del PDF** (`1.4`, `1.5`, `1.7`, `2.0`, etc.).
- **Limpieza de huella de herramienta**: elimina automáticamente `x:xmptk="pikepdf"` del XML XMP (o permite definir uno personalizado con `--xmp-toolkit`).

---

## 1. Instalación

### En Linux (PC)

```bash
git clone git@github.com:dxyxlxnx/pdf_metadate_tool.git
cd pdf_metadate_tool

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### En Android (Termux)

```bash
pkg update && pkg upgrade
termux-setup-storage
pkg install git python python-pip clang make pkg-config qpdf libxml2 libxslt libjpeg-turbo

git clone https://github.com/dxyxlxnx/pdf_metadate_tool.git
cd pdf_metadate_tool

python -m venv venv
source venv/bin/activate
pip install --upgrade pip wheel
pip install -r requirements.txt
```

> Si `lxml` o `Pillow` fallan al compilar en Termux, instálalos primero con:
> ```bash
> LDFLAGS="-L/system/lib64" pip install Pillow
> CFLAGS="-Wno-error=incompatible-function-pointer-types -O0" pip install lxml
> pip install -r requirements.txt
> ```

---

## 2. Estructura para formular peticiones

Siempre recuerda activar el entorno virtual antes de ejecutar el script:

```bash
source venv/bin/activate
```

### Sintaxis general

```bash
python editar_metadatos_pdf.py <entrada.pdf> [salida.pdf] [opciones]
```

### Reglas clave al escribir comandos

1. **Inspección vs. Edición:**
   - Para **solo leer** metadatos usa `--show` (no necesitas `salida.pdf`).
   - Para **editar**, `entrada.pdf` y `salida.pdf` son obligatorios. Si pones la **misma ruta** en ambos, sobrescribe el archivo original de forma segura.
2. **Comillas en valores con espacios o símbolos:**
   - Envuelve en comillas dobles `"..."` cualquier texto con espacios, fechas o rutas con espacios (ej. `"Adobe PDF Library 17.0"`, `"2026-11-07T12:00:05-05:00"`).
3. **Comandos en varias líneas (Bash):**
   - Si divides el comando con `\`, deja **siempre un espacio antes de `\`** (ejemplo correcto: `--creator "Word" \`).
4. **Prioridad de valores:**
   - Si usas `--config plantilla.json` junto con flags en consola (por ejemplo `--creation-date`), **los flags de consola tienen prioridad** sobre lo que esté en el JSON.
5. **Conservación vs. Reemplazo total:**
   - Sin `--clean`, solo se actualizan los campos que indiques y el resto se conserva.
   - Con `--clean` (o `"limpiar_anteriores": true` en el JSON), se borran todos los metadatos previos de `/Info` y `XMP` antes de escribir los nuevos.

---

## 3. Referencia de comandos y opciones

| Opción | Descripción | Dónde escribe (`/Info` / `XMP`) |
|---|---|---|
| `--show` | Muestra versión, `/Info` y `XMP` actuales en JSON y termina | Solo lectura |
| `--config <ruta.json>` | Carga valores base desde una plantilla JSON | Ambos |
| `--clean` | Elimina todos los metadatos previos antes de aplicar los nuevos | Ambos |
| `--title <texto>` | Título del documento | `/Title` y `dc:title` |
| `--author <texto>` | Autor del documento | `/Author` y `dc:creator` |
| `--subject <texto>` | Asunto o descripción | `/Subject` y `dc:description` |
| `--keywords <texto>` | Palabras clave | `/Keywords` y `pdf:Keywords` |
| `--creation-date <fecha>` | Fecha de creación | `/CreationDate` y `xmp:CreateDate` |
| `--mod-date <fecha>` | Fecha de modificación (si no pasas `--metadata-date`, también actualiza `xmp:MetadataDate`) | `/ModDate` y `xmp:ModifyDate` |
| `--metadata-date <fecha>` | Fecha específica de metadatos | `xmp:MetadataDate` |
| `--creator <texto>` | Programa creador del documento | `/Creator` y `xmp:CreatorTool` |
| `--producer <texto>` | Motor o librería productora del PDF | `/Producer` y `pdf:Producer` |
| `--template-author <texto>` | Autor de la plantilla | `/TemplateAuthor` y `dc:contributor` |
| `--pdf-version <versión>` | Versión del PDF (`1.4`, `1.5`, `1.7`, `2.0`, etc.) | Cabecera PDF y `pdf:PDFVersion` |
| `--xmp-toolkit <texto>` | Valor para `x:xmptk` en el XML XMP. Si se omite, elimina `x:xmptk="pikepdf"` | Atributo `x:xmptk` |

### Formatos de fecha aceptados

Puedes escribir las fechas en cualquiera de estos formatos (el script las convierte automáticamente al formato `/Info` y al formato ISO 8601 de `XMP`):

- ISO 8601 con zona horaria: `"2026-11-07T12:00:05-05:00"` o `"2026-11-07T17:00:05Z"`
- ISO simple (asume `Z` / UTC): `"2026-11-07 12:00:05"`
- Formato nativo PDF: `"D:20261107120005-05'00'"`

---

## 4. Uso de plantillas JSON (`--config`)

Guarda tus perfiles reutilizables dentro de la carpeta `plantillas/`. Por ejemplo, `plantillas/bnc_pichincha.json`:

```json
{
  "creator": "JasperReports Library version 7.0.7-072738a8",
  "producer": "OpenPDF 1.3.43.jaspersoft.1",
  "pdf_version": "1.5",
  "limpiar_anteriores": true
}
```

### Estructura completa soportada en un JSON

Todos los campos son opcionales; incluye solo los que necesites fijar en la plantilla:

```json
{
  "title": "Título",
  "author": "Autor",
  "subject": "Asunto",
  "keywords": "clave1, clave2",
  "creation_date": "2026-11-07T12:00:05-05:00",
  "mod_date": "2026-11-07T12:00:05-05:00",
  "metadata_date": "2026-11-07T12:00:05-05:00",
  "creator": "Programa Creador",
  "producer": "Motor PDF",
  "template_author": "Autor de la Plantilla",
  "pdf_version": "1.7",
  "xmp_toolkit": "",
  "limpiar_anteriores": true,
  "extra_info": {
    "/CampoPersonalizado": "Valor"
  },
  "extra_xmp": {
    "dc:language": ["es"]
  }
}
```

---

## 5. Ejemplos prácticos

### Ver metadatos actuales de un PDF
```bash
python editar_metadatos_pdf.py /ruta/al/documento.pdf --show
```

### Aplicar una plantilla y definir las fechas al vuelo
```bash
python editar_metadatos_pdf.py \
  /ruta/entrada.pdf \
  /ruta/salida.pdf \
  --config plantillas/bnc_pichincha.json \
  --creation-date "2026-11-07T12:00:05-05:00" \
  --mod-date "2026-11-07T12:00:05-05:00" \
  --metadata-date "2026-11-07T12:00:05-05:00"
```

### Edición manual completa sin plantilla
```bash
python editar_metadatos_pdf.py entrada.pdf salida.pdf \
  --clean \
  --creator "LibreOffice Writer 24.8" \
  --producer "PDF Engine Custom" \
  --template-author "Nombre del Autor" \
  --creation-date "2026-11-29T09:30:00-04:00" \
  --mod-date "2026-11-29T10:00:00-04:00" \
  --metadata-date "2026-11-29T10:05:00-04:00" \
  --pdf-version "1.7"
```

### En Termux usando archivos de Descargas
```bash
python editar_metadatos_pdf.py \
  ~/storage/shared/Download/original.pdf \
  ~/storage/shared/Download/editado.pdf \
  --config plantillas/bnc_pichincha.json \
  --creation-date "2026-11-07T12:00:05-05:00" \
  --metadata-date "2026-11-07T12:00:05-05:00"
```

---

## 6. Sincronizar cambios con GitHub (PC ↔ Teléfono)

- **Bajar cambios nuevos (en PC o Termux):**
  ```bash
  git pull
  ```
- **Subir una plantilla o cambio nuevo:**
  ```bash
  git add plantillas/
  git commit -m "Agrega nueva plantilla"
  git push
  ```
