$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "Running GrowthSphere Stage 3 batch-ingestion pipeline..."
Write-Host ""

Write-Host "1. Confirming all Stage 2 Parquet sources exist"

$requiredTables = @(
    "customers",
    "products",
    "campaigns",
    "orders",
    "order_items",
    "payments",
    "returns",
    "website_sessions",
    "digital_events",
    "subscriptions",
    "support_cases",
    "loyalty_activities"
)

foreach ($table in $requiredTables) {
    $sourcePath = "data\synthetic\parquet\$table.parquet"

    if (-not (Test-Path $sourcePath)) {
        throw "Missing Stage 2 source file: $sourcePath"
    }
}

Write-Host ""
Write-Host "2. Running batch ingestion"

python -m growthsphere.data_ingestion `
    --config config/ingestion.yaml

Write-Host ""
Write-Host "3. Running all automated tests"

python -m pytest

Write-Host ""
Write-Host "4. Running Ruff linting"

python -m ruff check src tests

Write-Host ""
Write-Host "5. Checking Python formatting"

python -m ruff format --check src tests

Write-Host ""
Write-Host "6. Running mypy type checking"

python -m mypy src

Write-Host ""
Write-Host "GrowthSphere Stage 3 completed successfully."