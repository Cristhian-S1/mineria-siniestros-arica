# Ensambla portada e índices de la plantilla UTA con el cuerpo generado por pandoc (lo usa generar_informe.ps1).
param(
    [string]$Plantilla,
    [string]$Cuerpo,
    [string]$Salida,
    [string]$Pdf
)
$ErrorActionPreference = "Stop"
Copy-Item $Plantilla $Salida -Force

$TNR = "Times New Roman"
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Salida)

    # 1. Borrar el cuerpo de ejemplo y el índice de la plantilla
    $toc = $doc.TablesOfContents.Item(1)
    $inicioToc = $toc.Range.Start
    $doc.Range($inicioToc, $doc.Content.End - 1).Delete() | Out-Null

    # 2. Índices: general (niveles 1-3), de figuras (nivel 5) y de tablas (nivel 6)
    $r = $doc.Range($inicioToc, $inicioToc)
    $doc.Fields.Add($r, -1, 'TOC \o "1-3" \h \z \u', $false) | Out-Null
    $fin = $doc.Content; $fin.Collapse(0)
    $fin.InsertParagraphAfter()

    function Add-Titulo([string]$texto) {
        $p = $doc.Content.Paragraphs.Last.Range
        $p.Text = $texto
        $p.Style = $doc.Styles.Item(-1)
        $p.Font.Bold = $true; $p.Font.Size = 14
        $p.ParagraphFormat.SpaceBefore = 18; $p.ParagraphFormat.SpaceAfter = 12
        $p.ParagraphFormat.Alignment = 0
        $p.ParagraphFormat.KeepWithNext = $true
        $p.InsertParagraphAfter()
    }
    function Add-Toc([string]$codigo) {
        $p = $doc.Content.Paragraphs.Last.Range
        $p.Style = $doc.Styles.Item(-1)
        $doc.Fields.Add($p, -1, $codigo, $false) | Out-Null
        $f = $doc.Content; $f.Collapse(0); $f.InsertParagraphAfter()
    }
    Add-Titulo "ÍNDICE DE FIGURAS"
    Add-Toc 'TOC \o "5-5" \h \z'
    Add-Titulo "ÍNDICE DE TABLAS"
    Add-Toc 'TOC \o "6-6" \h \z'

    # 3. Cuerpo generado con pandoc
    $fin = $doc.Content; $fin.Collapse(0)
    $fin.InsertFile($Cuerpo)

    # 4. Portada
    $f = $doc.Content.Find
    $f.Execute("Fase 1 de preprocesamiento", $false, $false, $false, $false, $false, $true, 0, $false,
        "Factores asociados a la gravedad de los siniestros de tránsito en Arica y Parinacota (2020-2024)", 1) | Out-Null
    $f = $doc.Content.Find
    $f.Execute("Alumno:", $true, $false, $false, $false, $false, $true, 0, $false, "Alumnos:", 1) | Out-Null
    $f = $doc.Content.Find
    if ($f.Execute("Arica y Parinacota (2020-2024)")) {
        $par = $f.Parent.Paragraphs.Item(1)
        $par.Range.InsertParagraphAfter()
        $sub = $par.Next().Range
        $sub.Text = "Informe final: clasificación, clustering y reglas de asociación con datos de CONASET y OpenStreetMap"
        $sub.Font.Bold = $false; $sub.Font.Italic = $false; $sub.Font.Size = 13
        $sub.ParagraphFormat.Alignment = 1
        $sub.ParagraphFormat.SpaceBefore = 6
    }

    # Guardar el espaciado de la portada antes de cambiar Normal
    $fIdx = $doc.Content.Find; $null = $fIdx.Execute("ÍNDICE"); $finPortada0 = $fIdx.Parent.Start
    $espaciado = @()
    foreach ($p in $doc.Range(0, $finPortada0).Paragraphs) {
        $espaciado += ,@($p.SpaceBefore, $p.SpaceAfter, $p.LineSpacingRule, $p.LineSpacing)
    }

    # 5. Estilos: Times New Roman en todo, código en Consolas
    foreach ($st in $doc.Styles) {
        try {
            if ($st.Type -eq 1 -or $st.Type -eq 2) {
                if ($st.NameLocal -match "Source Code|Verbatim|Tok$|HTML") {
                    $st.Font.Name = "Consolas"
                } else {
                    $st.Font.Name = $TNR
                }
            }
        } catch {}
    }
    foreach ($st in $doc.Styles) {
        try {
            if ($st.Type -eq 1 -and $st.NameLocal -match "Source Code") {
                $st.Font.Size = 9
                $st.ParagraphFormat.Alignment = 0
                $st.ParagraphFormat.SpaceAfter = 0
                $st.ParagraphFormat.LineSpacingRule = 0
            }
        } catch {}
    }
    $normal = $doc.Styles.Item(-1); $normal.Font.Size = 12
    $normal.ParagraphFormat.SpaceAfter = 8; $normal.ParagraphFormat.LineSpacingRule = 5; $normal.ParagraphFormat.LineSpacing = 13.8
    $cuerpos = @()
    try { $cuerpos += $doc.Styles.Item(-67) } catch {}          # Body Text
    foreach ($n in @("First Paragraph", "Compact")) { try { $cuerpos += $doc.Styles.Item($n) } catch {} }
    foreach ($st in $cuerpos) {
        $st.Font.Size = 12
        $st.ParagraphFormat.Alignment = 3
        $st.ParagraphFormat.SpaceBefore = 0
        $st.ParagraphFormat.SpaceAfter = 8
        $st.ParagraphFormat.LineSpacingRule = 5; $st.ParagraphFormat.LineSpacing = 13.8
    }
    try { $doc.Styles.Item("Compact").ParagraphFormat.SpaceAfter = 3 } catch {}
    $h1 = $doc.Styles.Item(-2); $h1.ParagraphFormat.PageBreakBefore = $true; $h1.Font.Size = 14
    $doc.Styles.Item(-3).Font.Size = 13
    $doc.Styles.Item(-4).Font.Size = 12
    $h5 = $doc.Styles.Item(-6); $h5.Font.Size = 10; $h5.ParagraphFormat.SpaceBefore = 4; $h5.ParagraphFormat.SpaceAfter = 12
    $h6 = $doc.Styles.Item(-7); $h6.Font.Size = 10; $h6.ParagraphFormat.KeepWithNext = $true; $h6.ParagraphFormat.SpaceBefore = 12; $h6.ParagraphFormat.SpaceAfter = 4
    try {
        $fc = $doc.Styles.Item("Figura centrada")
        $fc.ParagraphFormat.Alignment = 1; $fc.ParagraphFormat.KeepWithNext = $true
        $fc.ParagraphFormat.SpaceBefore = 6; $fc.ParagraphFormat.SpaceAfter = 0
    } catch {}

    # Portada (formato directo Arial de la plantilla) y encabezados/pies
    $inicioIndice = $doc.Content.Find
    $null = $inicioIndice.Execute("ÍNDICE")
    $finPortada = $inicioIndice.Parent.Start
    $portada = $doc.Range(0, $finPortada)
    $portada.Font.Name = $TNR
    $k = 0
    foreach ($p in $portada.Paragraphs) {
        if ($k -lt $espaciado.Count) {
            $e = $espaciado[$k]
            $p.SpaceBefore = $e[0]; $p.SpaceAfter = $e[1]; $p.LineSpacingRule = $e[2]
            if ($e[2] -ge 3) { $p.LineSpacing = $e[3] }
        }
        $k++
    }
    foreach ($sec in $doc.Sections) {
        foreach ($i in 1..3) {
            try { $sec.Headers.Item($i).Range.Font.Name = $TNR } catch {}
            try { $sec.Footers.Item($i).Range.Font.Name = $TNR } catch {}
        }
    }
    # El título "ÍNDICE" no es capítulo: sin salto propio y fuera del índice
    $pIndice = $inicioIndice.Parent.Paragraphs.Item(1)
    $pIndice.Style = $doc.Styles.Item(-1)
    $pIndice.Range.Font.Name = $TNR
    $pIndice.Range.Font.Bold = $true; $pIndice.Range.Font.Size = 14
    $pIndice.SpaceAfter = 12
    $pIndice.PageBreakBefore = $true
    $pIndice.Alignment = 0

    foreach ($p in $doc.Paragraphs) {
        if ($p.Range.ListFormat.ListType -ne 0) { $p.SpaceAfter = 3 }
    }

    # 6. Referencias con sangría francesa y alineación izquierda
    $enRefs = $false
    foreach ($p in $doc.Paragraphs) {
        $txt = $p.Range.Text.Trim()
        if ($p.OutlineLevel -eq 1) { $enRefs = ($txt -eq "REFERENCIAS") ; continue }
        if ($enRefs -and $txt.Length -gt 0) {
            $p.Alignment = 0
            $p.LeftIndent = 35.4; $p.FirstLineIndent = -35.4
            $p.SpaceAfter = 6
        }
    }

    # 7. Tablas del cuerpo (la 1 es la de portada)
    for ($t = 2; $t -le $doc.Tables.Count; $t++) {
        $tb = $doc.Tables.Item($t)
        $tb.Borders.Enable = $true
        $tb.Range.Font.Size = 9.5
        $tb.Range.ParagraphFormat.Alignment = 0
        $tb.Range.ParagraphFormat.SpaceBefore = 1
        $tb.Range.ParagraphFormat.SpaceAfter = 1
        $tb.Range.ParagraphFormat.LineSpacingRule = 0
        $tb.Rows.Item(1).Range.Font.Bold = $true
        $tb.Rows.Item(1).Shading.BackgroundPatternColor = 15132390
        $tb.Rows.Item(1).HeadingFormat = $true
        $tb.AutoFitBehavior(1)
        $tb.AutoFitBehavior(2)
        $tb.Rows.AllowBreakAcrossPages = $false
        if ($tb.Rows.Count -le 5) {
            for ($i = 1; $i -lt $tb.Rows.Count; $i++) { $tb.Rows.Item($i).Range.ParagraphFormat.KeepWithNext = $true }
        }
    }

    # 8. Actualizar índices y campos
    foreach ($tc in $doc.TablesOfContents) { $tc.Update() }
    $doc.Fields.Update() | Out-Null
    foreach ($tc in $doc.TablesOfContents) { $tc.Update() }

    $doc.Save()
    if ($Pdf) { $doc.ExportAsFixedFormat($Pdf, 17) }
    $doc.Close()
    Write-Output "Informe generado: $Salida"
}
finally {
    $word.Quit()
}
