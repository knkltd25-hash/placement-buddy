# Load environment variables from .env file
Get-Content .env | ForEach-Object {
    if ($_ -match '^([^=]+)=(.*)$') {
        $name = $matches[1]
        $value = $matches[2]
        [Environment]::SetEnvironmentVariable($name, $value, "Process")
    }
}

# Start backend
Write-Host "Starting backend on port $env:BACKEND_PORT..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-Command", "cd backend; uvicorn main:app --host 0.0.0.0 --port $env:BACKEND_PORT --reload"

# Wait a bit for backend to start
Start-Sleep -Seconds 3

# Start frontend
Write-Host "Starting frontend on port $env:FRONTEND_PORT..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-Command", "cd frontend; npm start"

Write-Host "Backend running on: http://localhost:$env:BACKEND_PORT" -ForegroundColor Yellow
Write-Host "Frontend running on: http://localhost:$env:FRONTEND_PORT" -ForegroundColor Yellow
