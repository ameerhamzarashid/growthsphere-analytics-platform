$ErrorActionPreference = "Stop"

function Invoke-CheckedCommand {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Description,

        [Parameter(Mandatory = $true)]
        [scriptblock]$Command
    )

    Write-Host ""
    Write-Host $Description

    & $Command

    if ($LASTEXITCODE -ne 0) {
        Write-Host ""
        Write-Error "$Description failed with exit code $LASTEXITCODE."
        exit $LASTEXITCODE
    }
}

Write-Host ""
Write-Host "Running GrowthSphere Stage 2 synthetic-data pipeline..."
Write-Host ""

Invoke-CheckedCommand `
    -Description "1. Running complete synthetic-data generation" `
    -Command {
        python -m growthsphere.data_generation `
            --config config/data_generation.yaml
    }

Invoke-CheckedCommand `
    -Description "2. Running all automated tests" `
    -Command {
        python -m pytest
    }

Invoke-CheckedCommand `
    -Description "3. Running Ruff linting" `
    -Command {
        python -m ruff check src tests
    }

Invoke-CheckedCommand `
    -Description "4. Checking Python formatting" `
    -Command {
        python -m ruff format --check src tests
    }

Invoke-CheckedCommand `
    -Description "5. Running mypy type checking" `
    -Command {
        python -m mypy src
    }

Write-Host ""
Write-Host "GrowthSphere Stage 2 completed successfully."