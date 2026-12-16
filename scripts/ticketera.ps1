param(
    [ValidateSet("Start", "Status", "Stop")]
    [string]$Action = "Start"
)

$ErrorActionPreference = "Stop"

$projectRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot ".."))
$backendRoot = Join-Path $projectRoot "backend"
$mockupsRoot = Join-Path $projectRoot "mockups"
$envFile = Join-Path $backendRoot ".env"
$python = Join-Path $backendRoot ".venv\Scripts\python.exe"

$sha = [System.Security.Cryptography.SHA256]::Create()
try {
    $rootBytes = [System.Text.Encoding]::UTF8.GetBytes($projectRoot)
    $rootHash = [BitConverter]::ToString($sha.ComputeHash($rootBytes)).Replace("-", "").Substring(0, 16)
} finally {
    $sha.Dispose()
}

$stateDirectory = Join-Path $env:TEMP "TicketeraLocal"
$stateFile = Join-Path $stateDirectory "processes-$rootHash.json"
$logDirectory = Join-Path $stateDirectory "logs-$rootHash"
$ports = @(8000, 8002, 8003, 5500)

function Read-ManagedProcesses {
    if (-not (Test-Path -LiteralPath $stateFile)) {
        return @()
    }

    $json = Get-Content -LiteralPath $stateFile -Raw
    try {
        return @($json | ConvertFrom-Json)
    } catch {
        throw "El registro de procesos de Ticketera no es valido; no se iniciara ni detendra ningun proceso."
    }
}

function Save-ManagedProcesses($Processes) {
    New-Item -ItemType Directory -Path $stateDirectory -Force | Out-Null
    ConvertTo-Json -InputObject @($Processes) -Depth 4 |
        Set-Content -LiteralPath $stateFile -Encoding UTF8
}

function Get-OwnedProcess($Entry) {
    $process = Get-Process -Id ([int]$Entry.ProcessId) -ErrorAction SilentlyContinue
    if (-not $process) {
        return $null
    }

    try {
        $started = $process.StartTime.ToUniversalTime().ToString("o")
    } catch {
        return $null
    }
    if ($started -ne [string]$Entry.StartTimeUtc) {
        return $null
    }

    $nativeProcess = Get-CimInstance -ClassName Win32_Process `
        -Filter "ProcessId = $([int]$Entry.ProcessId)" `
        -ErrorAction SilentlyContinue
    if (-not $nativeProcess -or
        -not [string]::Equals(
            [string]$nativeProcess.ExecutablePath,
            [string]$Entry.Executable,
            [System.StringComparison]::OrdinalIgnoreCase
        ) -or
        [string]::IsNullOrWhiteSpace([string]$nativeProcess.CommandLine) -or
        $nativeProcess.CommandLine.IndexOf(
            [string]$Entry.Identity,
            [System.StringComparison]::OrdinalIgnoreCase
        ) -lt 0) {
        return $null
    }

    return $process
}

function Stop-ManagedProcesses($Processes) {
    foreach ($entry in $Processes) {
        $process = Get-OwnedProcess $entry
        if ($process) {
            Stop-Process -Id ([int]$entry.ProcessId) -Force -ErrorAction Stop
            Write-Output "Detenido: $($entry.Service)."
        } else {
            Write-Output "Omitido: $($entry.Service); el proceso ya no coincide con el registro."
        }
    }
}

function Test-PortOccupied([int]$Port) {
    $listener = [System.Net.Sockets.TcpListener]::new(
        [System.Net.IPAddress]::Loopback,
        $Port
    )
    try {
        $listener.Start()
        return $false
    } catch {
        return $true
    } finally {
        $listener.Stop()
    }
}

function Test-Endpoint($Entry) {
    try {
        $response = Invoke-WebRequest -Uri $Entry.Url -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -ne 200) {
            return $false
        }
        if ($Entry.Service -eq "Frontend") {
            return $response.Content -match "<html"
        }

        $payload = $response.Content | ConvertFrom-Json
        return $payload.estado -eq "activo" -and
            $payload.servicio -eq $Entry.HealthService
    } catch {
        return $false
    }
}

function Wait-ForEndpoint($Entry) {
    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        if (Test-Endpoint $Entry) {
            return $true
        }
        if (-not (Get-OwnedProcess $Entry)) {
            return $false
        }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

function Read-LocalEnvironment {
    if (-not (Test-Path -LiteralPath $envFile)) {
        throw "No existe backend\.env."
    }
    if (-not (Test-Path -LiteralPath $python)) {
        throw "No se encontro el interprete Python del entorno virtual del backend."
    }

    $variables = @{}
    Get-Content -LiteralPath $envFile | ForEach-Object {
        if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
            $variables[$matches[1]] = $matches[2].Trim().Trim('"').Trim("'")
        }
    }

    foreach ($name in @(
        "GATEWAY_DATABASE_URL",
        "CATALOGO_DATABASE_URL",
        "VENTAS_DATABASE_URL",
        "JWT_SECRET_KEY"
    )) {
        if ([string]::IsNullOrWhiteSpace([string]$variables[$name])) {
            throw "Falta configurar $name en backend\.env."
        }
    }

    $expectedDatabases = @{
        GATEWAY_DATABASE_URL = "ticketera_gateway"
        CATALOGO_DATABASE_URL = "ticketera_catalogo"
        VENTAS_DATABASE_URL = "ticketera_ventas"
    }
    foreach ($name in $expectedDatabases.Keys) {
        $value = [string]$variables[$name]
        if ($value -notmatch '^postgresql(?:\+[^:]+)?://') {
            throw "$name debe usar PostgreSQL y apuntar a la base local esperada."
        }
        try {
            $uri = [Uri]$value
            $database = [Uri]::UnescapeDataString($uri.AbsolutePath.TrimStart("/"))
        } catch {
            throw "$name no contiene una URL valida para la base local."
        }
        if ($database -ne $expectedDatabases[$name]) {
            throw "$name no apunta a la base local esperada."
        }
    }

    return $variables
}

function Get-ServerDefinitions {
    return @(
        [pscustomobject]@{
            Service = "Gateway"
            Port = 8000
            Arguments = "-m uvicorn gateway.main:app --host 127.0.0.1 --port 8000"
            Identity = "gateway.main:app"
            Url = "http://127.0.0.1:8000/health"
            HealthService = "api-gateway"
        },
        [pscustomobject]@{
            Service = "Catalogo"
            Port = 8002
            Arguments = "-m uvicorn catalogo.main:app --host 127.0.0.1 --port 8002"
            Identity = "catalogo.main:app"
            Url = "http://127.0.0.1:8002/health"
            HealthService = "catalogo"
        },
        [pscustomobject]@{
            Service = "Ventas"
            Port = 8003
            Arguments = "-m uvicorn ventas.main:app --host 127.0.0.1 --port 8003"
            Identity = "ventas.main:app"
            Url = "http://127.0.0.1:8003/health"
            HealthService = "ventas"
        },
        [pscustomobject]@{
            Service = "Frontend"
            Port = 5500
            Arguments = "-m http.server 5500 --bind 127.0.0.1 --directory `"$mockupsRoot`""
            Identity = "http.server 5500"
            Url = "http://127.0.0.1:5500/"
            HealthService = $null
        }
    )
}

if ($Action -eq "Status") {
    $managed = Read-ManagedProcesses
    if (-not $managed.Count) {
        Write-Output "No hay servidores de Ticketera registrados para este proyecto."
        return
    }
    foreach ($entry in $managed) {
        $process = Get-OwnedProcess $entry
        if (-not $process) {
            Write-Output "$($entry.Service) (puerto $($entry.Port)): detenido."
        } elseif (Test-Endpoint $entry) {
            Write-Output "$($entry.Service) (puerto $($entry.Port)): activo y saludable."
        } else {
            Write-Output "$($entry.Service) (puerto $($entry.Port)): iniciado, health check fallido."
        }
    }
    return
}

if ($Action -eq "Stop") {
    $managed = Read-ManagedProcesses
    if (-not $managed.Count) {
        Write-Output "No hay servidores de Ticketera registrados para este proyecto."
        return
    }
    Stop-ManagedProcesses $managed
    Remove-Item -LiteralPath $stateFile -Force
    return
}

$managed = Read-ManagedProcesses
if ($managed.Count) {
    $active = @($managed | Where-Object { Get-OwnedProcess $_ })
    if ($active.Count) {
        throw "Ya hay procesos de Ticketera iniciados por este script; use -Action Status o -Action Stop."
    }
    Remove-Item -LiteralPath $stateFile -Force
}

$occupiedPorts = @($ports | Where-Object { Test-PortOccupied $_ })
if ($occupiedPorts.Count) {
    throw "Inicio cancelado antes de lanzar procesos: puertos ocupados $($occupiedPorts -join ', ')."
}

$postgres = Get-Service -Name "postgresql-x64-18" -ErrorAction SilentlyContinue

if (-not $postgres) {
    throw "No se encontro el servicio PostgreSQL."
}

if ($postgres.Status -ne "Running") {
    Start-Service -Name $postgres.Name
    $postgres.WaitForStatus("Running", [TimeSpan]::FromSeconds(30))
}

Write-Output "PostgreSQL activo."

try {
    $null = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3
} catch {
    $ollama = Get-Command ollama -ErrorAction SilentlyContinue

    if (-not $ollama) {
        throw "Ollama no esta instalado o no se encuentra en PATH."
    }

    Start-Process -FilePath $ollama.Source -ArgumentList "serve" -WindowStyle Hidden

    $ready = $false

    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        try {
            $null = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 2
            $ready = $true
            break
        } catch {}
    }

    if (-not $ready) {
        throw "Ollama no responde."
    }
}

Write-Output "Ollama activo."

$testVariables = Read-LocalEnvironment
$childEnvironmentNames = @(
    "GATEWAY_DATABASE_URL",
    "CATALOGO_DATABASE_URL",
    "VENTAS_DATABASE_URL",
    "JWT_SECRET_KEY",
    "CATALOGO_URL",
    "VENTAS_URL",
    "DATABASE_URL",
    "TICKETERA_SOURCE_DATABASE_URL"
)
$previousEnvironment = @{}
foreach ($name in $childEnvironmentNames) {
    $previousEnvironment[$name] = [Environment]::GetEnvironmentVariable(
        $name,
        [EnvironmentVariableTarget]::Process
    )
}

$managed = @()
$currentService = "configuracion"
try {
    foreach ($name in @(
        "GATEWAY_DATABASE_URL",
        "CATALOGO_DATABASE_URL",
        "VENTAS_DATABASE_URL",
        "JWT_SECRET_KEY"
    )) {
        $null = Set-Item -Path ("Env:" + $name) -Value $testVariables[$name]
    }
    $null = Set-Item Env:CATALOGO_URL -Value "http://127.0.0.1:8002"
    $null = Set-Item Env:VENTAS_URL -Value "http://127.0.0.1:8003"
    Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
    Remove-Item Env:TICKETERA_SOURCE_DATABASE_URL -ErrorAction SilentlyContinue

    New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
    foreach ($definition in (Get-ServerDefinitions)) {
        $currentService = [string]$definition.Service
        $stdout = Join-Path $logDirectory "$($definition.Port).out.log"
        $stderr = Join-Path $logDirectory "$($definition.Port).err.log"
        $process = Start-Process `
            -FilePath $python `
            -ArgumentList $definition.Arguments `
            -WorkingDirectory $backendRoot `
            -RedirectStandardOutput $stdout `
            -RedirectStandardError $stderr `
            -WindowStyle Hidden `
            -PassThru
        $managed += [pscustomobject]@{
            Service = $definition.Service
            Port = $definition.Port
            ProcessId = $process.Id
            StartTimeUtc = $process.StartTime.ToUniversalTime().ToString("o")
            Executable = $python
            Identity = $definition.Identity
            Url = $definition.Url
            HealthService = $definition.HealthService
        }
        Save-ManagedProcesses $managed
    }

    foreach ($entry in $managed) {
        $currentService = [string]$entry.Service
        if (-not (Wait-ForEndpoint $entry)) {
            throw "Fallo el health check de $currentService. Revise los logs en $logDirectory."
        }
        Write-Output "Iniciado y saludable: $($entry.Service) (puerto $($entry.Port))."
    }
} catch {
    Stop-ManagedProcesses $managed
    if (Test-Path -LiteralPath $stateFile) {
        Remove-Item -LiteralPath $stateFile -Force
    }
    throw "No se pudo iniciar el entorno de Ticketera ($currentService). $($_.Exception.Message)"
} finally {
    foreach ($name in $childEnvironmentNames) {
        if ($null -eq $previousEnvironment[$name]) {
            Remove-Item -Path ("Env:" + $name) -ErrorAction SilentlyContinue
        } else {
            $null = Set-Item -Path ("Env:" + $name) -Value $previousEnvironment[$name]
        }
    }
}
Start-Process "http://127.0.0.1:5500/"
