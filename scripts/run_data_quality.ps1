$ErrorActionPreference = "Stop"

function Invoke-PythonStep {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Description,

        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )

    Write-Host ""
    Write-Host $Description

    & python @Arguments

    if ($LASTEXITCODE -ne 0) {
        throw "$Description failed with exit code $LASTEXITCODE."
    }
}

Write-Host ""
Write-Host "Running GrowthSphere Stage 5 data-quality validation..."
Write-Host ""

Invoke-PythonStep `
    -Description "1. Validating the latest Stage 3 raw files" `
    -Arguments @(
        "-m",
        "growthsphere.data_quality",
        "--config",
        "config/data_quality.yaml"
    )

Invoke-PythonStep `
    -Description "2. Formatting Python files" `
    -Arguments @(
        "-m",
        "ruff",
        "format",
        "src",
        "tests"
    )

Invoke-PythonStep `
    -Description "3. Running the complete test suite" `
    -Arguments @(
        "-m",
        "pytest"
    )

Invoke-PythonStep `
    -Description "4. Running Ruff linting" `
    -Arguments @(
        "-m",
        "ruff",
        "check",
        "src",
        "tests"
    )

Invoke-PythonStep `
    -Description "5. Checking formatting" `
    -Arguments @(
        "-m",
        "ruff",
        "format",
        "--check",
        "src",
        "tests"
    )

Invoke-PythonStep `
    -Description "6. Running mypy" `
    -Arguments @(
        "-m",
        "mypy",
        "src"
    )

Write-Host ""
Write-Host "GrowthSphere Stage 5 completed successfully."