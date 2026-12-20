$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Starting Presidency University - Campus Connect 3D Backend..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\backend'; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
Start-Sleep -Seconds 2
Write-Host "Starting Frontend Dev Server..." -ForegroundColor Cyan
Set-Location "$root\frontend"
npm run dev
