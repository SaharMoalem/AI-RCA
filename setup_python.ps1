# PowerShell script to set up Python 3.14 for this project

Write-Host "Setting up Python 3.14 for AI-RCA project..." -ForegroundColor Green

# Check if Python 3.14 is available
$python314 = py -3.14 --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Python 3.14 not found!" -ForegroundColor Red
    exit 1
}

Write-Host "Found: $python314" -ForegroundColor Green

# Install/upgrade Poetry
Write-Host "`nInstalling/upgrading Poetry..." -ForegroundColor Yellow
py -3.14 -m pip install --upgrade pip poetry

# Configure Poetry to use Python 3.14
Write-Host "`nConfiguring Poetry to use Python 3.14..." -ForegroundColor Yellow
$pythonPath = py -3.14 -c "import sys; print(sys.executable)"
py -3.14 -m poetry env use $pythonPath

# Install project dependencies
Write-Host "`nInstalling project dependencies..." -ForegroundColor Yellow
poetry install

Write-Host "`nSetup complete! You can now use:" -ForegroundColor Green
Write-Host "  poetry run pytest           # Run tests" -ForegroundColor Cyan
Write-Host "  poetry run uvicorn app.main:app --reload  # Start API server" -ForegroundColor Cyan
Write-Host "  poetry shell                # Activate Poetry environment" -ForegroundColor Cyan


