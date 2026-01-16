# Quick Test Script for Local AgentCore Server
# Usage: .\test_server.ps1 "your question here"

param(
    [Parameter(Mandatory=$false)]
    [string]$Question = "show me revenue for January 1, 2025 to January 23, 2025",
    
    [Parameter(Mandatory=$false)]
    [string]$FaqId = "",
    
    [Parameter(Mandatory=$false)]
    [string]$Url = "http://localhost:8080"
)

Write-Host "=" * 80
Write-Host "Testing Quinsight Supervisor Agent" -ForegroundColor Cyan
Write-Host "=" * 80
Write-Host "Server URL: $Url" -ForegroundColor Yellow
Write-Host ""

# Build payload
if ($FaqId) {
    $payload = @{
        question_id = $FaqId
    } | ConvertTo-Json -Compress
    Write-Host "Testing FAQ ID: $FaqId" -ForegroundColor Green
} else {
    $payload = @{
        question = $Question
    } | ConvertTo-Json -Compress
    Write-Host "Testing Question: $Question" -ForegroundColor Green
}

Write-Host ""
Write-Host "Sending request..." -ForegroundColor Yellow
Write-Host ""

try {
    # Send POST request
    $response = Invoke-WebRequest -Uri $Url `
        -Method POST `
        -ContentType "application/json" `
        -Body $payload `
        -UseBasicParsing
    
    Write-Host "Response Status: $($response.StatusCode)" -ForegroundColor Green
    Write-Host ""
    Write-Host "=" * 80
    Write-Host "RESPONSE CONTENT:" -ForegroundColor Cyan
    Write-Host "=" * 80
    
    # Pretty print JSON if possible
    try {
        $jsonResponse = $response.Content | ConvertFrom-Json
        $response.Content | ConvertTo-Json -Depth 10 | Write-Host
    } catch {
        # If not JSON, just print as-is
        Write-Host $response.Content
    }
    
} catch {
    Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.Exception.Response) {
        $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
        $responseBody = $reader.ReadToEnd()
        Write-Host "Response Body: $responseBody" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "=" * 80

