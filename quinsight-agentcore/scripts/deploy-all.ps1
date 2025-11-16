# Quinstreet Supervisor - Deployment Script (Windows)
$ErrorActionPreference = "Stop"

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Quinstreet Supervisor - Deployment Script" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check if AWS CLI is configured
try {
    $account = aws sts get-caller-identity --query Account --output text
    $region = aws configure get region
    Write-Host "✅ AWS CLI configured" -ForegroundColor Green
    Write-Host "Account: $account"
    Write-Host "Region: $region"
} catch {
    Write-Host "❌ AWS CLI is not configured. Please run 'aws configure' first." -ForegroundColor Red
    exit 1
}
Write-Host ""

# Check if CDK is installed
if (-not (Get-Command cdk -ErrorAction SilentlyContinue)) {
    Write-Host "❌ AWS CDK is not installed. Installing..." -ForegroundColor Yellow
    npm install -g aws-cdk
}
Write-Host "✅ AWS CDK installed" -ForegroundColor Green
Write-Host ""

# Install Python dependencies
Write-Host "📦 Installing Python dependencies..." -ForegroundColor Cyan
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $scriptDir
Set-Location $projectRoot
pip install -r requirements.txt
Write-Host ""

# Bootstrap CDK
Write-Host "🔧 Bootstrapping CDK..." -ForegroundColor Cyan
Set-Location cdk
cdk bootstrap
Write-Host ""

# Deploy stacks
Write-Host "🚀 Deploying stacks..." -ForegroundColor Cyan
Write-Host ""

Write-Host "1️⃣  Deploying Infrastructure Stack (CodeBuild + ECR)..." -ForegroundColor Yellow
cdk deploy QuinstreetAgentCoreInfra --require-approval never
Write-Host ""

Write-Host "2️⃣  Deploying Runtime Stack (AgentCore + Lambda + DynamoDB)..." -ForegroundColor Yellow
cdk deploy QuinstreetAgentCoreRuntime --require-approval never
Write-Host ""

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "✅ Deployment Complete!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Get outputs
Write-Host "📋 Stack Outputs:" -ForegroundColor Cyan
aws cloudformation describe-stacks --stack-name QuinstreetAgentCoreInfra --query 'Stacks[0].Outputs' --output table
Write-Host ""
aws cloudformation describe-stacks --stack-name QuinstreetAgentCoreRuntime --query 'Stacks[0].Outputs' --output table
Write-Host ""

Write-Host "📝 Next Steps:" -ForegroundColor Cyan
Write-Host "1. Build and push Docker image:"
Write-Host "   aws codebuild start-build --project-name quinstreet-supervisor-agent-build"
Write-Host ""
Write-Host "2. Create AgentCore Runtime (see ManualAgentCoreCreationCommand output above)"
Write-Host ""
Write-Host "3. Populate DynamoDB table:"
Write-Host "   python scripts/seed_dynamodb.py"
Write-Host ""
Write-Host "4. Test the API endpoint (see SupervisorEndpoint output above)"
Write-Host ""

