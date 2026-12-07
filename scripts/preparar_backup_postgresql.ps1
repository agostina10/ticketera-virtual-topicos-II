param(
    [string]$Destino = "C:\Users\Win10 1909\Documents\TicketeraBackups"
)

$ErrorActionPreference = "Stop"
$envFile = Join-Path $PSScriptRoot "..\backend\.env"
if (-not (Test-Path -LiteralPath $envFile)) {
    throw "No existe backend\.env"
}

$pgDumpCommand = Get-Command pg_dump.exe -ErrorAction SilentlyContinue
if ($pgDumpCommand) {
    $pgDump = $pgDumpCommand.Source
} else {
    $candidates = @()
    foreach ($root in @(
        (Join-Path $env:ProgramFiles "PostgreSQL"),
        (Join-Path ${env:ProgramFiles(x86)} "PostgreSQL")
    )) {
        if (Test-Path -LiteralPath $root) {
            $candidates += Get-ChildItem -Path $root -Filter pg_dump.exe -File -Recurse -ErrorAction SilentlyContinue
        }
    }

    $selected = $candidates |
        Sort-Object { try { [version]$_.Directory.Parent.Name } catch { [version]"0.0" } } -Descending |
        Select-Object -First 1

    if (-not $selected) {
        throw "No se encontró pg_dump.exe en PATH ni en instalaciones PostgreSQL conocidas."
    }

    $pgDump = $selected.FullName
}

$pgRestore = Join-Path (Split-Path $pgDump -Parent) "pg_restore.exe"

if (-not (Test-Path -LiteralPath $pgRestore)) {
    throw "No se encontró pg_restore.exe junto a pg_dump.exe."
}

$variables = @{}

Get-Content -LiteralPath $envFile | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        $variables[$matches[1]] = $matches[2].Trim().Trim('"').Trim("'")
    }
}

$backups = @(
    @{ Name = "ticketera_gateway"; Key = "GATEWAY_DATABASE_URL" },
    @{ Name = "ticketera_catalogo"; Key = "CATALOGO_DATABASE_URL" },
    @{ Name = "ticketera_ventas"; Key = "VENTAS_DATABASE_URL" }
)

New-Item -ItemType Directory -Path $Destino -Force | Out-Null
$fecha = Get-Date -Format "yyyyMMdd-HHmmss"

try {
    foreach ($backup in $backups) {
        $rawUrl = $variables[$backup.Key]

        if ([string]::IsNullOrWhiteSpace($rawUrl)) {
            throw "Falta configurar $($backup.Key)."
        }

        $uri = [Uri]$rawUrl
        $database = [Uri]::UnescapeDataString($uri.AbsolutePath.TrimStart("/"))

        if ($database -ne $backup.Name) {
            throw "La URL de $($backup.Key) no apunta a la base esperada."
        }

        $userInfo = $uri.UserInfo -split ":", 2

        $env:PGHOST = $uri.Host
        $env:PGPORT = if ($uri.IsDefaultPort) {
            "5432"
        } else {
            [string]$uri.Port
        }

        $env:PGUSER = [Uri]::UnescapeDataString($userInfo[0])

        $env:PGPASSWORD = if ($userInfo.Count -gt 1) {
            [Uri]::UnescapeDataString($userInfo[1])
        } else {
            ""
        }

        $env:PGDATABASE = $database

        if ($uri.Query -match "(?:\?|&)sslmode=([^&]+)") {
            $env:PGSSLMODE = [Uri]::UnescapeDataString($matches[1])
        } else {
            Remove-Item Env:PGSSLMODE -ErrorAction SilentlyContinue
        }

        $archivo = Join-Path $Destino "$($backup.Name)-$fecha.dump"

        & $pgDump --format=custom --no-owner --no-privileges --no-password --file $archivo

        if ($LASTEXITCODE -ne 0) {
            throw "Falló el respaldo de $($backup.Name)."
        }

        $item = Get-Item -LiteralPath $archivo

        if ($item.Length -le 0) {
            throw "El respaldo de $($backup.Name) quedó vacío."
        }

        $catalogo = & $pgRestore --list $archivo 2>&1

        if ($LASTEXITCODE -ne 0 -or -not ($catalogo | Where-Object { $_ -match '^\s*\d+;\s' })) {
            throw "No se pudo validar la legibilidad del respaldo de $($backup.Name)."
        }

        Write-Output "Respaldo verificado: $archivo ($($item.Length) bytes)"
    }
} finally {
    foreach ($name in @("PGPASSWORD", "PGHOST", "PGPORT", "PGUSER", "PGDATABASE", "PGSSLMODE")) {
        Remove-Item -Path ("Env:" + $name) -ErrorAction SilentlyContinue
    }
}