$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "Running GrowthSphere Stage 1 checks..."
Write-Host ""

Write-Host "1. Running the application health check"
python -m growthsphere

Write-Host ""
Write-Host "2. Running unit tests"
python -m pytest

Write-Host ""
Write-Host "3. Running Ruff linting"
python -m ruff check src tests

Write-Host ""
Write-Host "4. Checking Python formatting"
python -m ruff format --check src tests

Write-Host ""
Write-Host "5. Running mypy type checking"
python -m mypy src

Write-Host ""
Write-Host "All GrowthSphere Stage 1 checks passed."