# Recalculates a workbook with the installed Excel, saves it and prints it to PDF. Called by estimate.py.
param([string]$in, [string]$out, [string]$pdf)
$ErrorActionPreference = 'Stop'
$x = New-Object -ComObject Excel.Application
try {
    $x.Visible = $false
    $x.DisplayAlerts = $false
    $b = $x.Workbooks.Open($in, 0, $false)
    # Russian separators in the PDF; the user's own setting is put back below
    $own = @($x.UseSystemSeparators, $x.DecimalSeparator, $x.ThousandsSeparator)
    $x.DecimalSeparator = ','
    $x.ThousandsSeparator = [string][char]0x00A0
    $x.UseSystemSeparators = $false
    $x.CalculateFull()
    $b.Worksheets.Item(1).Activate()
    $b.SaveAs($out, 51)
    $b.ExportAsFixedFormat(0, $pdf)
    $b.Close($false)
}
finally {
    if ($own) { $x.DecimalSeparator = $own[1]; $x.ThousandsSeparator = $own[2]; $x.UseSystemSeparators = $own[0] }
    $x.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($x)
}
