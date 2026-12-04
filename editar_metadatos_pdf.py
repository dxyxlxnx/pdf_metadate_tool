import argparse
import html
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import pikepdf


def normalizar_fecha_pdf(fecha: str) -> str:
    """
    Convierte una fecha en formato PDF (D:...) o ISO 8601 al formato estándar
    de diccionario /Info de PDF: D:YYYYMMDDHHmmSSOHH'mm' o D:YYYYMMDDHHmmSSZ.
    """
    s = fecha.strip()
    if s.startswith("D:"):
        return s

    try:
        dt = datetime.fromisoformat(s)
        base = dt.strftime("D:%Y%m%d%H%M%S")
        if dt.tzinfo is not None:
            offset = dt.utcoffset()
            if offset is not None:
                total_min = int(offset.total_seconds() // 60)
                if total_min == 0:
                    return f"{base}Z"
                sign = "+" if total_min >= 0 else "-"
                hh, mm = divmod(abs(total_min), 60)
                return f"{base}{sign}{hh:02d}'{mm:02d}'"
        return f"{base}Z"
    except ValueError:
        pass

    digits = re.sub(r"\D", "", s)
    if len(digits) >= 8:
        digits = digits.ljust(14, "0")[:14]
        return f"D:{digits}Z"
    raise ValueError(f"Formato de fecha no reconocido: {fecha}")


def normalizar_fecha_iso(fecha: str) -> str:
    """Convierte una fecha PDF (D:...) o ISO a formato ISO 8601 para XMP."""
    s = fecha.strip()
    if s.startswith("D:"):
        m = re.match(
            r"^D:(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2})?(.*)$", s
        )
        if m:
            y = m.group(1)
            mo = m.group(2) or "01"
            d = m.group(3) or "01"
            h = m.group(4) or "00"
            mi = m.group(5) or "00"
            sec = m.group(6) or "00"
            tz = (m.group(7) or "").replace("'", "")
            if tz == "" or tz == "Z":
                tz_fmt = "Z"
            else:
                tz_clean = re.sub(r"[^0-9+-]", "", tz)
                if len(tz_clean) == 5:
                    tz_fmt = f"{tz_clean[:3]}:{tz_clean[3:]}"
                else:
                    tz_fmt = tz_clean or "Z"
            return f"{y}-{mo}-{d}T{h}:{mi}:{sec}{tz_fmt}"

    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            return f"{dt.isoformat()}Z"
        return dt.isoformat()
    except ValueError:
        return s


def leer_metadatos_pdf(entrada: str | Path) -> Dict[str, Any]:
    """Lee y devuelve la versión, /Info (docinfo) y metadatos XMP de un PDF."""
    with pikepdf.open(Path(entrada)) as pdf:
        docinfo = {str(k): str(v) for k, v in pdf.docinfo.items()}
        with pdf.open_metadata() as xmp:
            xmp_data = {str(k): v for k, v in xmp.items()}
        return {
            "pdf_version": pdf.pdf_version,
            "docinfo": docinfo,
            "xmp": xmp_data,
        }


def editar_metadatos_pdf(
    entrada: str | Path,
    salida: str | Path,
    *,
    title: Optional[str] = None,
    author: Optional[str] = None,
    subject: Optional[str] = None,
    keywords: Optional[str] = None,
    creation_date: Optional[str] = None,
    mod_date: Optional[str] = None,
    metadata_date: Optional[str] = None,
    creator: Optional[str] = None,
    producer: Optional[str] = None,
    template_author: Optional[str] = None,
    pdf_version: Optional[str] = None,
    xmp_toolkit: Optional[str] = None,
    extra_info: Optional[Dict[str, str]] = None,
    extra_xmp: Optional[Dict[str, Any]] = None,
    limpiar_anteriores: bool = False,
) -> Path:
    """
    Edita metadatos clásicos (/Info), metadatos XMP y versión de un PDF
    en una sola pasada usando pikepdf sin reconstruir páginas.
    """
    ruta_in = Path(entrada)
    ruta_out = Path(salida)
    ruta_out.parent.mkdir(parents=True, exist_ok=True)

    sobrescribir = ruta_in.resolve() == ruta_out.resolve()

    with pikepdf.open(ruta_in, allow_overwriting_input=sobrescribir) as pdf:
        # 1. Metadatos clásicos (/Info / docinfo)
        if limpiar_anteriores:
            for k in list(pdf.docinfo.keys()):
                del pdf.docinfo[k]

        mapeo_info = {
            "/Title": title,
            "/Author": author,
            "/Subject": subject,
            "/Keywords": keywords,
            "/Creator": creator,
            "/Producer": producer,
            "/TemplateAuthor": template_author,
        }
        for clave_pdf, valor in mapeo_info.items():
            if valor is not None:
                pdf.docinfo[clave_pdf] = valor

        if creation_date is not None:
            pdf.docinfo["/CreationDate"] = normalizar_fecha_pdf(creation_date)
        if mod_date is not None:
            pdf.docinfo["/ModDate"] = normalizar_fecha_pdf(mod_date)

        if extra_info:
            for k, v in extra_info.items():
                clave = k if k.startswith("/") else f"/{k}"
                pdf.docinfo[clave] = str(v)

        # 2. Metadatos XMP (bloque XML moderno)
        # set_pikepdf_as_editor=False evita que pikepdf sobrescriba /Producer o CreatorTool
        # update_docinfo=False mantiene el control manual exacto sobre /Info
        with pdf.open_metadata(
            set_pikepdf_as_editor=False,
            update_docinfo=False,
        ) as xmp:
            if limpiar_anteriores:
                for key in list(xmp.keys()):
                    del xmp[key]

            if title is not None:
                xmp["dc:title"] = title
            if author is not None:
                xmp["dc:creator"] = [author]
            if subject is not None:
                xmp["dc:description"] = subject
            if keywords is not None:
                xmp["pdf:Keywords"] = keywords
            if creator is not None:
                xmp["xmp:CreatorTool"] = creator
            if producer is not None:
                xmp["pdf:Producer"] = producer
            if creation_date is not None:
                xmp["xmp:CreateDate"] = normalizar_fecha_iso(creation_date)
            if mod_date is not None:
                xmp["xmp:ModifyDate"] = normalizar_fecha_iso(mod_date)
            if metadata_date is not None:
                xmp["xmp:MetadataDate"] = normalizar_fecha_iso(metadata_date)
            elif mod_date is not None:
                xmp["xmp:MetadataDate"] = normalizar_fecha_iso(mod_date)
            if template_author is not None:
                xmp["dc:contributor"] = [template_author]
            if pdf_version is not None:
                xmp["pdf:PDFVersion"] = str(pdf_version).strip()

            if extra_xmp:
                for k, v in extra_xmp.items():
                    xmp[k] = v

        # Eliminar o personalizar el atributo x:xmptk="pikepdf" en <x:xmpmeta>
        if "/Metadata" in pdf.Root:
            raw_xmp = pdf.Root.Metadata.read_bytes().decode("utf-8")
            if xmp_toolkit:
                tk_escaped = html.escape(xmp_toolkit, quote=True)
                raw_xmp = re.sub(
                    r'\s+x:xmptk="[^"]*"',
                    f' x:xmptk="{tk_escaped}"',
                    raw_xmp,
                    count=1,
                )
            else:
                raw_xmp = re.sub(r'\s+x:xmptk="[^"]*"', "", raw_xmp, count=1)
            pdf.Root.Metadata.write(raw_xmp.encode("utf-8"))

        # 3. Guardar con la versión de PDF solicitada (si se indicó)
        save_kwargs: Dict[str, Any] = {}
        if pdf_version is not None:
            save_kwargs["force_version"] = str(pdf_version).strip()
            save_kwargs["fix_metadata_version"] = False

        pdf.save(ruta_out, **save_kwargs)

    return ruta_out


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Inspecciona y edita metadatos completos (/Info, XMP) y versión de un PDF."
    )
    parser.add_argument("entrada", help="Ruta del PDF original")
    parser.add_argument(
        "salida",
        nargs="?",
        help="Ruta del PDF resultante (opcional si usas --show; si se omite sin --show, no guarda)",
    )
    parser.add_argument(
        "--show",
        action="store_true",
        help="Muestra los metadatos actuales del PDF en formato JSON y sale",
    )
    parser.add_argument(
        "--config",
        help="Ruta a un archivo JSON con los metadatos a aplicar (los flags CLI tienen prioridad)",
    )
    parser.add_argument("--title", help="Título del documento")
    parser.add_argument("--author", help="Autor del documento")
    parser.add_argument("--subject", help="Asunto / descripción")
    parser.add_argument("--keywords", help="Palabras clave")
    parser.add_argument("--creation-date", help="Fecha de creación (ISO o D:...)")
    parser.add_argument("--mod-date", help="Fecha de modificación (ISO o D:...)")
    parser.add_argument("--metadata-date", help="MetadataDate XMP (ISO o D:...)")
    parser.add_argument("--creator", help="Programa creador (/Creator y xmp:CreatorTool)")
    parser.add_argument("--producer", help="Motor productor (/Producer y pdf:Producer)")
    parser.add_argument("--template-author", help="Autor de la plantilla")
    parser.add_argument("--pdf-version", help="Versión del PDF (ej. 1.4, 1.7, 2.0)")
    parser.add_argument(
        "--xmp-toolkit",
        help="Valor para x:xmptk (si se omite, se elimina 'pikepdf' del XML XMP)",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Elimina metadatos previos antes de aplicar los nuevos",
    )

    args = parser.parse_args()

    if args.show:
        datos = leer_metadatos_pdf(args.entrada)
        print(json.dumps(datos, indent=2, ensure_ascii=False))
        return

    if not args.salida:
        parser.error("Debes indicar la ruta de 'salida' (o usar --show para solo leer).")

    config: Dict[str, Any] = {}
    if args.config:
        with open(args.config, "r", encoding="utf-8") as f:
            config = json.load(f)

    def val(cli_val: Any, key: str, default: Any = None) -> Any:
        return cli_val if cli_val is not None else config.get(key, default)

    resultado = editar_metadatos_pdf(
        entrada=args.entrada,
        salida=args.salida,
        title=val(args.title, "title"),
        author=val(args.author, "author"),
        subject=val(args.subject, "subject"),
        keywords=val(args.keywords, "keywords"),
        creation_date=val(args.creation_date, "creation_date"),
        mod_date=val(args.mod_date, "mod_date"),
        metadata_date=val(args.metadata_date, "metadata_date"),
        creator=val(args.creator, "creator"),
        producer=val(args.producer, "producer"),
        template_author=val(args.template_author, "template_author"),
        pdf_version=val(args.pdf_version, "pdf_version"),
        xmp_toolkit=val(args.xmp_toolkit, "xmp_toolkit"),
        extra_info=config.get("extra_info"),
        extra_xmp=config.get("extra_xmp"),
        limpiar_anteriores=args.clean or bool(config.get("limpiar_anteriores", False)),
    )
    print(f"PDF guardado en: {resultado}")


if __name__ == "__main__":
    main()
