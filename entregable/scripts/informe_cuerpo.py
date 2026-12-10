"""Convierte informe.md en el cuerpo .docx con los estilos de la plantilla UTA (lo usa generar_informe.ps1)."""
import re
import sys
from pathlib import Path

import pypandoc

md_path = Path(sys.argv[1])
plantilla = Path(sys.argv[2])
salida = Path(sys.argv[3])
dir_figuras = Path(sys.argv[4])

texto = md_path.read_text(encoding="utf-8")

# Pies de tabla: "**Tabla N.** texto" -> estilo heading 6 (encima de la tabla)
texto = re.sub(
    r"^\*\*(Tabla \d+\.)\*\* (.+)$",
    lambda m: f'::: {{custom-style="heading 6"}}\n{m.group(1)} {m.group(2)}\n:::',
    texto,
    flags=re.M,
)


# Figuras: imagen centrada y pie en estilo heading 5 (debajo de la imagen)
def figura(m):
    pie, ruta = m.group(1), m.group(2)
    nombre = Path(ruta).name
    ancho = "4.8in" if nombre.startswith(("fig01", "fig02", "fig08")) else "6.25in"
    ruta = (dir_figuras / nombre).as_posix()
    return (
        f'::: {{custom-style="Figura centrada"}}\n![]({ruta}){{width={ancho}}}\n:::\n\n'
        f'::: {{custom-style="heading 5"}}\n{pie}\n:::'
    )


texto = re.sub(r"^!\[(Figura [^\]]+)\]\(([^)]+)\)$", figura, texto, flags=re.M)

pypandoc.convert_text(
    texto,
    "docx",
    format="markdown",
    outputfile=str(salida),
    extra_args=[f"--reference-doc={plantilla}"],
)
print("ok", salida)
