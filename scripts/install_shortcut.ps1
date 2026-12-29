# Crea il collegamento "Gold" sul desktop e nel menu Start. Si puo' rilanciare; per togliere l'app
# basta cancellare i due collegamenti.
param([string[]]$Places = @('Desktop', 'Programs'))
$root = Split-Path $PSScriptRoot -Parent
$shell = New-Object -ComObject WScript.Shell
foreach ($place in $Places) {
    $path = Join-Path $shell.SpecialFolders.Item($place) 'Gold.lnk'
    $link = $shell.CreateShortcut($path)
    $link.TargetPath = Join-Path $root '.venv\Scripts\pythonw.exe'
    $link.Arguments = '"' + (Join-Path $root 'gold_app.pyw') + '"'
    $link.WorkingDirectory = $root
    $link.IconLocation = (Join-Path $root 'app\gold.ico')
    $link.Description = 'Gold, your local Python assistant'
    $link.Save()
    Write-Output $path
    # il collegamento di quando si chiamava Cutie: punta a un file che non esiste piu'
    $old = Join-Path $shell.SpecialFolders.Item($place) 'Cutie.lnk'
    if ((Test-Path $old) -and $shell.CreateShortcut($old).Arguments -like '*cutie_app.pyw*') { Remove-Item $old }
}
