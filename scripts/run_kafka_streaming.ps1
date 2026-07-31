$ErrorActionPreference = "Stop"

function Assert-NativeSuccess {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Step
    )

    if ($LASTEXITCODE -ne 0) {
        throw "$Step failed with exit code $LASTEXITCODE."
    }
}

Write-Host ""
Write-Host "Running GrowthSphere Stage 4 Kafka streaming workflow..."
Write-Host ""

Write-Host "1. Confirming required Stage 2 Parquet sources exist"

$requiredSources = @(
    "data\synthetic\parquet\customers.parquet",
    "data\synthetic\parquet\orders.parquet",
    "data\synthetic\parquet\digital_events.parquet"
)

foreach ($sourcePath in $requiredSources) {
    if (-not (Test-Path $sourcePath)) {
        throw "Missing Stage 2 source file: $sourcePath"
    }
}

Write-Host ""
Write-Host "2. Clearing previous Stage 4 runtime output"

if (Test-Path "data\streaming\consumed") {
    Remove-Item `
        "data\streaming\consumed" `
        -Recurse `
        -Force
}

if (Test-Path "data\interim\streaming_checkpoint.json") {
    Remove-Item `
        "data\interim\streaming_checkpoint.json" `
        -Force
}

if (Test-Path "data\interim") {
    Get-ChildItem `
        "data\interim" `
        -Filter ".streaming_checkpoint.json.*.tmp" `
        -ErrorAction SilentlyContinue |
        Remove-Item -Force
}

Write-Host ""
Write-Host "3. Resetting and starting the local Apache Kafka broker"

docker compose `
    -f infrastructure/docker/docker-compose.kafka.yml `
    down `
    --remove-orphans

Assert-NativeSuccess `
    "Stopping the previous Kafka environment"

docker compose `
    -f infrastructure/docker/docker-compose.kafka.yml `
    up -d

Assert-NativeSuccess `
    "Starting the Kafka environment"

Write-Host ""
Write-Host "4. Waiting for the Kafka container health check"

$kafkaReady = $false

for ($attempt = 1; $attempt -le 60; $attempt++) {
    $healthStatus = docker inspect `
        --format "{{.State.Health.Status}}" `
        growthsphere-kafka `
        2>$null

    $inspectExitCode = $LASTEXITCODE

    if (
        $inspectExitCode -eq 0 `
        -and $healthStatus -eq "healthy"
    ) {
        $kafkaReady = $true
        break
    }

    Start-Sleep -Seconds 2
}

if (-not $kafkaReady) {
    docker compose `
        -f infrastructure/docker/docker-compose.kafka.yml `
        logs kafka

    throw "Kafka did not become healthy."
}

Start-Sleep -Seconds 5

Write-Host ""
Write-Host "5. Creating the Kafka topics"

python -m growthsphere.streaming `
    --config config/streaming.yaml `
    topics

Assert-NativeSuccess `
    "Creating Kafka topics"

Write-Host ""
Write-Host "6. Publishing 100 events from each business stream and one invalid demo message"

python -m growthsphere.streaming `
    --config config/streaming.yaml `
    produce `
    --stream all `
    --limit-per-stream 100 `
    --include-invalid-demo

Assert-NativeSuccess `
    "Publishing Kafka events"

Write-Host ""
Write-Host "7. Consuming 301 messages with a new demonstration consumer group"

$groupId = (
    "growthsphere-stage4-demo-" +
    [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
)

python -m growthsphere.streaming `
    --config config/streaming.yaml `
    consume `
    --group-id $groupId `
    --max-messages 301 `
    --max-idle-polls 15

Assert-NativeSuccess `
    "Consuming Kafka events"

Write-Host ""
Write-Host "8. Showing topic offsets"

docker exec growthsphere-kafka `
    /opt/kafka/bin/kafka-get-offsets.sh `
    --bootstrap-server localhost:9092 `
    --topic growthsphere.customer-events.v1

Assert-NativeSuccess `
    "Reading customer-topic offsets"

docker exec growthsphere-kafka `
    /opt/kafka/bin/kafka-get-offsets.sh `
    --bootstrap-server localhost:9092 `
    --topic growthsphere.order-events.v1

Assert-NativeSuccess `
    "Reading order-topic offsets"

docker exec growthsphere-kafka `
    /opt/kafka/bin/kafka-get-offsets.sh `
    --bootstrap-server localhost:9092 `
    --topic growthsphere.website-events.v1

Assert-NativeSuccess `
    "Reading website-topic offsets"

docker exec growthsphere-kafka `
    /opt/kafka/bin/kafka-get-offsets.sh `
    --bootstrap-server localhost:9092 `
    --topic growthsphere.dead-letter.v1

Assert-NativeSuccess `
    "Reading dead-letter-topic offsets"

Write-Host ""
Write-Host "9. Verifying local streaming output"

$eventFiles = @(
    Get-ChildItem `
        "data\streaming\consumed" `
        -Recurse `
        -Filter "events.jsonl" `
        -ErrorAction SilentlyContinue
)

if ($eventFiles.Count -lt 1) {
    throw (
        "No validated JSONL streaming " +
        "output was created."
    )
}

$validEventCount = 0

foreach ($eventFile in $eventFiles) {
    $validEventCount += (
        Get-Content $eventFile.FullName |
        Measure-Object -Line
    ).Lines
}

if ($validEventCount -ne 300) {
    throw (
        "Expected 300 valid consumed events, " +
        "found $validEventCount."
    )
}

if (
    -not (
        Test-Path `
            "data\interim\streaming_checkpoint.json"
    )
) {
    throw (
        "The streaming checkpoint file " +
        "was not created."
    )
}

Write-Host "Validated JSONL files: $($eventFiles.Count)"
Write-Host "Validated event records: $validEventCount"
Write-Host "Checkpoint: data\interim\streaming_checkpoint.json"

Write-Host ""
Write-Host "10. Formatting Python source files"

python -m ruff format src tests

Assert-NativeSuccess `
    "Formatting Python files"

Write-Host ""
Write-Host "11. Running the complete project test suite"

python -m pytest

Assert-NativeSuccess `
    "Running the project test suite"

Write-Host ""
Write-Host "12. Running Ruff linting"

python -m ruff check src tests

Assert-NativeSuccess `
    "Running Ruff linting"

Write-Host ""
Write-Host "13. Checking Python formatting"

python -m ruff format --check src tests

Assert-NativeSuccess `
    "Checking Python formatting"

Write-Host ""
Write-Host "14. Running mypy type checking"

python -m mypy src

Assert-NativeSuccess `
    "Running mypy type checking"

Write-Host ""
Write-Host "GrowthSphere Stage 4 completed successfully."