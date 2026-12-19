$ErrorActionPreference = 'Continue'

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $ProjectRoot 'backend'
$FrontendDir = Join-Path $ProjectRoot 'frontend'
$PythonExe = Join-Path $ProjectRoot 'venv\Scripts\python.exe'
$PowerShellExe = Join-Path $PSHOME 'powershell.exe'

function Test-LocalPort {
    param([int]$Port)
    $client = [System.Net.Sockets.TcpClient]::new()
    try {
        $task = $client.ConnectAsync('127.0.0.1', $Port)
        return $task.Wait(350) -and $client.Connected
    } catch {
        return $false
    } finally {
        $client.Dispose()
    }
}

function Wait-LocalPort {
    param([int]$Port, [int]$Seconds = 20)
    for ($i = 0; $i -lt ($Seconds * 2); $i++) {
        if (Test-LocalPort -Port $Port) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return (Test-LocalPort -Port $Port)
}

function Start-NovaTerminal {
    param(
        [string]$Title,
        [string]$WorkingDirectory,
        [string]$Executable,
        [string]$Arguments
    )

    $safeTitle = $Title.Replace("'", "''")
    $safeDirectory = $WorkingDirectory.Replace("'", "''")
    $safeExecutable = $Executable.Replace("'", "''")
    $terminalCode = "`$host.UI.RawUI.WindowTitle = '$safeTitle'`nSet-Location -LiteralPath '$safeDirectory'`n& '$safeExecutable' $Arguments"
    $encodedCode = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($terminalCode))
    Start-Process -FilePath $PowerShellExe -WorkingDirectory $WorkingDirectory -ArgumentList "-NoExit -ExecutionPolicy Bypass -EncodedCommand $encodedCode"
}

Write-Host ''
Write-Host 'Starting AI Content Factory...' -ForegroundColor Cyan
Write-Host "Project: $ProjectRoot"

if (-not (Test-Path -LiteralPath $PythonExe)) {
    $pythonCommand = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($pythonCommand) { $PythonExe = $pythonCommand.Source }
}
if (-not (Test-Path -LiteralPath $PythonExe)) {
    Write-Host 'Python was not found. Expected the project virtual environment at venv\Scripts\python.exe.' -ForegroundColor Red
    Read-Host 'Press Enter to close'
    exit 1
}
if (-not (Test-Path -LiteralPath (Join-Path $FrontendDir 'node_modules'))) {
    Write-Host 'Frontend packages are missing. Run npm install in the frontend folder once, then try again.' -ForegroundColor Red
    Read-Host 'Press Enter to close'
    exit 1
}

# Start MySQL if it is installed as a Windows service and is currently stopped.
if (-not (Test-LocalPort -Port 3306)) {
    $mysqlServices = @(Get-Service -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^(MySQL|MariaDB)' })
    foreach ($service in $mysqlServices) {
        if ($service.Status -ne 'Running') {
            try {
                Start-Service -Name $service.Name -ErrorAction Stop
                Write-Host "Started database service: $($service.Name)" -ForegroundColor Green
            } catch {
                Write-Host "Could not start $($service.Name). If the database is installed as a service, start it with administrator rights." -ForegroundColor Yellow
            }
        }
        break
    }
}
if (Wait-LocalPort -Port 3306 -Seconds 12) {
    Write-Host 'MySQL is available.' -ForegroundColor Green
} else {
    Write-Host 'MySQL is not responding on localhost:3306. The API may stop until your MySQL service is running.' -ForegroundColor Yellow
}

# Redis is configured for localhost:6379. The project setup uses redis-server in WSL.
if (Test-LocalPort -Port 6379) {
    Write-Host 'Redis is already available.' -ForegroundColor Green
} else {
    $wslExe = Join-Path $env:WINDIR 'System32\wsl.exe'
    if (-not (Test-Path -LiteralPath $wslExe)) {
        $wslCommand = Get-Command wsl.exe -ErrorAction SilentlyContinue
        if ($wslCommand) { $wslExe = $wslCommand.Source }
    }
    if (Test-Path -LiteralPath $wslExe) {
        Write-Host 'Starting Redis in WSL...' -ForegroundColor Cyan
        Start-NovaTerminal -Title 'Nova - Redis (WSL)' -WorkingDirectory $ProjectRoot -Executable $wslExe -Arguments '-e bash -lc redis-server'
        if (Wait-LocalPort -Port 6379 -Seconds 20) {
            Write-Host 'Redis is available.' -ForegroundColor Green
        } else {
            Write-Host 'Redis did not start. Check the Redis (WSL) window. If it says no Linux distribution is installed, install/initialize WSL first; if redis-server is missing, install Redis inside WSL. Celery will be skipped.' -ForegroundColor Yellow
        }
    } else {
        Write-Host "Windows could not find wsl.exe at $wslExe. Enable/install WSL, or start Redis on port 6379 another way. Celery will be skipped." -ForegroundColor Yellow
    }
}

# Ollama is installed as a Windows app on this machine. Start its local server only if needed.
if (Test-LocalPort -Port 11434) {
    Write-Host 'Ollama is already available.' -ForegroundColor Green
} else {
    $ollamaCommand = Get-Command ollama.exe -ErrorAction SilentlyContinue
    if ($ollamaCommand) {
        try {
            Start-Process -FilePath $ollamaCommand.Source -ArgumentList 'serve' -WindowStyle Hidden
            if (Wait-LocalPort -Port 11434 -Seconds 25) {
                Write-Host 'Ollama is available.' -ForegroundColor Green
            } else {
                Write-Host 'Ollama did not respond on localhost:11434. Check Ollama and its configured model.' -ForegroundColor Yellow
            }
        } catch {
            Write-Host 'Could not start Ollama. Start the Ollama app and try again.' -ForegroundColor Yellow
        }
    } else {
        Write-Host 'Ollama was not found. Start the Ollama app before generating with local AI.' -ForegroundColor Yellow
    }
}

# Celery must run from backend/, on Windows with the solo worker pool.
if (Test-LocalPort -Port 6379) {
    Start-NovaTerminal -Title 'Nova - Celery Worker' -WorkingDirectory $BackendDir -Executable $PythonExe -Arguments '-m celery -A tasks.pipeline_tasks worker --loglevel=info --pool=solo'
    Write-Host 'Started Celery worker.' -ForegroundColor Green
} else {
    Write-Host 'Celery worker was not started because Redis is unavailable.' -ForegroundColor Yellow
}

Start-NovaTerminal -Title 'Nova - FastAPI' -WorkingDirectory $BackendDir -Executable $PythonExe -Arguments '-m uvicorn main:app --reload --host 127.0.0.1 --port 8000'
Write-Host 'Started FastAPI.' -ForegroundColor Green

$npmCommand = Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $npmCommand) { $npmCommand = Get-Command npm -ErrorAction SilentlyContinue }
if ($npmCommand) {
    Start-NovaTerminal -Title 'Nova - Frontend' -WorkingDirectory $FrontendDir -Executable $npmCommand.Source -Arguments 'run dev -- --host 127.0.0.1'
    Write-Host 'Started the frontend.' -ForegroundColor Green
} else {
    Write-Host 'npm was not found. Install Node.js or add npm to PATH.' -ForegroundColor Red
}

Write-Host ''
Write-Host 'Startup requested. Keep the service windows open while using Nova.' -ForegroundColor Cyan
Write-Host 'If the browser does not open automatically, go to http://localhost:5173.'
Start-Sleep -Seconds 3
Start-Process 'http://localhost:5173'
$codeCommand = Get-Command code.cmd -ErrorAction SilentlyContinue
if (-not $codeCommand) { $codeCommand = Get-Command code -ErrorAction SilentlyContinue }
if ($codeCommand) {
    Start-Process -FilePath $codeCommand.Source -ArgumentList "`"$ProjectRoot`""
    Write-Host 'Opened the project in Visual Studio Code.' -ForegroundColor Green
} else {
    Write-Host 'Visual Studio Code command was not found in PATH; the app is still starting.' -ForegroundColor Yellow
}
Write-Host ''
Write-Host 'This launcher does not stop services when you close this window.'
