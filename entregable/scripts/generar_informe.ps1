# Genera informe/informe.docx a partir de informe/informe.md con la plantilla UTA
# (informe/formato_informe.docx). Requiere Microsoft Word y uv. Uso, desde proyecto/:
#   powershell -ExecutionPolicy Bypass -File scripts/generar_informe.ps1
$Raiz = Split-Path -Parent $PSScriptRoot
$Inf = Join-Path $Raiz "informe"
$Tmp = Join-Path $env:TEMP "informe_cuerpo.docx"
& uv run --no-project --with pypandoc_binary python (Join-Path $PSScriptRoot "informe_cuerpo.py") `
    (Join-Path $Inf "informe.md") (Join-Path $Inf "formato_informe.docx") $Tmp (Join-Path $Inf "figuras")
$Ens = Join-Path $env:TEMP "informe_ensamblar.ps1"
Get-Content (Join-Path $PSScriptRoot "informe_ensamblar.ps1") -Encoding UTF8 | Set-Content $Ens -Encoding UTF8
& $Ens -Plantilla (Join-Path $Inf "formato_informe.docx") -Cuerpo $Tmp -Salida (Join-Path $Inf "informe.docx") -Pdf (Join-Path $Inf "informe.pdf")
