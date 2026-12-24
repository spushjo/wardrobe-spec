# Exports a .docx to PDF with the installed Word. Called by make.py.
param([string]$in, [string]$out)
$ErrorActionPreference = 'Stop'
$w = New-Object -ComObject Word.Application
try {
    $w.Visible = $false
    $w.DisplayAlerts = 0
    $d = $w.Documents.Open($in, $false, $true, $false)
    $d.ExportAsFixedFormat($out, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false)
    $d.Close([ref]0)
}
finally {
    $w.Quit([ref]0)
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($w)
}
