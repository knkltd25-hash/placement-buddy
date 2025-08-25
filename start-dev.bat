@echo off
echo Loading environment variables...

REM Read .env file and set variables
for /f "tokens=1,2 delims==" %%a in (.env) do (
    set %%a=%%b
)

echo Starting backend on port %BACKEND_PORT%...
start cmd /k "cd backend && uvicorn main:app --host 0.0.0.0 --port %BACKEND_PORT% --reload"

timeout /t 3 /nobreak > nul

echo Starting frontend on port %FRONTEND_PORT%...
start cmd /k "cd frontend && set PORT=%FRONTEND_PORT% && npm start"

echo.
echo Backend running on: http://localhost:%BACKEND_PORT%
echo Frontend running on: http://localhost:%FRONTEND_PORT%
pause
