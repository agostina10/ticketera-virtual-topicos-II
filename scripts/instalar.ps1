param(
    [switch]$PrepararBases
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "backend"
$venv = Join-Path $backend ".venv"
$python = Join-Path $venv "Scripts\python.exe"

if (-not (Test-Path $python)) {
    Write-Output "Creando entorno virtual..."
    python -m venv $venv
    if ($LASTEXITCODE -ne 0) {
        throw "No se pudo crear el entorno virtual."
    }
}

Write-Output "Instalando dependencias..."
& $python -m pip install -r (Join-Path $backend "requirements.txt")

if ($LASTEXITCODE -ne 0) {
    throw "Error al instalar las dependencias."
}

Write-Output "Dependencias instaladas correctamente."

if (-not (Test-Path (Join-Path $backend ".env"))) {
    Copy-Item (Join-Path $backend ".env.example") (Join-Path $backend ".env")
    Write-Output "Configure las credenciales y JWT en backend\.env."
    return
}

if ($PrepararBases) {
    Write-Output "Preparando bases de datos..."
    & $python (Join-Path $PSScriptRoot "preparar_bases.py")

    if ($LASTEXITCODE -ne 0) {
        throw "Error al preparar las bases."
    }

    Write-Output "Aplicando migraciones..."
    & $python (Join-Path $PSScriptRoot "migraciones.py")

    if ($LASTEXITCODE -ne 0) {
        throw "Error al aplicar las migraciones."
    }
}

Write-Output "Instalacion completada."