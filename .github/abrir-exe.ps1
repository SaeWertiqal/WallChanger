# Abre el .exe con ajustes temporales y comprueba que sigue vivo y que solo admite una copia.
param([Parameter(Mandatory)] [string] $Exe)
$ErrorActionPreference = "Stop"

$Exe = (Resolve-Path $Exe).Path
$casa = Join-Path ([IO.Path]::GetTempPath()) "wallchanger-prueba-$PID"
$fondos = (New-Item -ItemType Directory "$casa/fondos").FullName
New-Item -ItemType Directory "$casa/.wallchanger" | Out-Null
Copy-Item "$PSScriptRoot/../assets/icon.png" $fondos
@{ folder = $fondos; hotkey = "Ctrl+Alt+Shift+F9" } | ConvertTo-Json |
    Set-Content "$casa/.wallchanger/config.json" -Encoding ascii
$env:USERPROFILE = $casa

$primera = Start-Process $Exe "--inicio" -PassThru
try {
    if ($primera.WaitForExit(8000)) { throw "El .exe se cerró solo (código $($primera.ExitCode))." }
    # La segunda copia termina bien solo si la primera arrancó del todo.
    $segunda = Start-Process $Exe "--inicio" -PassThru
    $null = $segunda.Handle  # sin esto PowerShell pierde el código de salida
    if (-not $segunda.WaitForExit(20000)) {
        taskkill /PID $segunda.Id /T /F | Out-Null
        throw "La segunda copia no se cerró: la primera no terminó de arrancar."
    }
    if ($segunda.ExitCode -ne 0) { throw "La segunda copia falló (código $($segunda.ExitCode))." }
    "El .exe abre, sigue activo y no se duplica."
}
finally {
    if (-not $primera.HasExited) { taskkill /PID $primera.Id /T /F | Out-Null }
}
