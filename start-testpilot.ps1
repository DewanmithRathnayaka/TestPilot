# TestPilot Windows PowerShell Startup Helper
# Launches FastAPI backend (port 8000) and React Vite frontend (port 5173) in separate windows.

$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendPython = Join-Path $RootDir "backend\.venv\Scripts\uvicorn.exe"
$FrontendDir = Join-Path $RootDir "frontend"

if (-not (Test-Path $BackendPython)) {
    Write-Error "Backend virtual environment not found at $BackendPython. Run backend setup first."
    exit 1
}

Write-Host "Starting TestPilot Backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$RootDir'; `$env:PYTHONPATH='backend'; & '$BackendPython' app.main:app --host 127.0.0.1 --port 8000"
)

Write-Host "Starting TestPilot Frontend on http://127.0.0.1:5173 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    "Set-Location '$FrontendDir'; npm run dev -- --host 127.0.0.1 --port 5173"
)

Write-Host "TestPilot services launched. Open http://127.0.0.1:5173 in your browser." -ForegroundColor Green
