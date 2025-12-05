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
    Write-Host "[OK] AWS CLI configured" -ForegroundColor Green
    Write-Host "Account: $account"
    Write-Host "Region: $region"
} catch {
    Write-Host "[ERROR] AWS CLI is not configured. Please run 'aws configure' first." -ForegroundColor Red
    exit 1
}
Write-Host ""

# Check if CDK is installed
if (-not (Get-Command cdk -ErrorAction SilentlyContinue)) {
    Write-Host "[WARN] AWS CDK is not installed. Installing..." -ForegroundColor Yellow
    npm install -g aws-cdk
}
Write-Host "[OK] AWS CDK installed" -ForegroundColor Green
Write-Host ""

# Install Python dependencies
Write-Host "Installing Python dependencies..." -ForegroundColor Cyan
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $scriptDir
Set-Location $projectRoot
pip install -r requirements.txt
Write-Host ""

# Bootstrap CDK
Write-Host "Bootstrapping CDK..." -ForegroundColor Cyan
Set-Location cdk
cdk bootstrap
Write-Host ""

# Deploy stacks
Write-Host "Deploying stacks..." -ForegroundColor Cyan
Write-Host ""

Write-Host "1. Deploying Infrastructure Stack (CodeBuild + ECR)..." -ForegroundColor Yellow
cdk deploy QuinstreetAgentCoreInfra --require-approval never
Write-Host ""

Write-Host "2. Deploying Runtime Stack (AgentCore + Lambda + DynamoDB)..." -ForegroundColor Yellow
Write-Host "   This will:" -ForegroundColor Gray
Write-Host "   - Bundle and upload agent source code to S3" -ForegroundColor Gray
Write-Host "   - Trigger CodeBuild to build Docker image (ARM64) - async" -ForegroundColor Gray
Write-Host "   - Create/update AgentCore Runtime" -ForegroundColor Gray
Write-Host "   - Deploy Lambda functions and DynamoDB table" -ForegroundColor Gray
Write-Host ""
Write-Host "   Note: CodeBuild runs async (10-15 min), deployment completes in ~5 min" -ForegroundColor Gray
Write-Host ""
cdk deploy QuinstreetAgentCoreRuntime --require-approval never
Write-Host ""

Write-Host "3. Deploying API Stack (API Gateway + List Questions Lambda)..." -ForegroundColor Yellow
Write-Host "   This will:" -ForegroundColor Gray
Write-Host "   - Create API Gateway REST API" -ForegroundColor Gray
Write-Host "   - Deploy List Questions Lambda" -ForegroundColor Gray
Write-Host "   - Create GET /questions endpoint" -ForegroundColor Gray
Write-Host ""
cdk deploy QuinstreetAPI --require-approval never
Write-Host ""

Write-Host "Waiting for Docker build to complete..." -ForegroundColor Yellow
Write-Host "   (CodeBuild is running in background, this takes 10-15 minutes)" -ForegroundColor Gray
Write-Host ""

# Monitor CodeBuild status
$maxWaitMinutes = 20
$waitStart = Get-Date
$buildComplete = $false

while (-not $buildComplete -and ((Get-Date) - $waitStart).TotalMinutes -lt $maxWaitMinutes) {
    Start-Sleep -Seconds 30
    
    $builds = aws codebuild list-builds-for-project --project-name quinstreet-supervisor-agent-build --region us-west-2 --max-items 1 | ConvertFrom-Json
    if ($builds.ids.Count -gt 0) {
        $buildId = $builds.ids[0]
        $buildDetails = aws codebuild batch-get-builds --ids $buildId --region us-west-2 | ConvertFrom-Json
        $buildStatus = $buildDetails.builds[0].buildStatus
        $currentPhase = $buildDetails.builds[0].currentPhase
        
        Write-Host "   Build status: $buildStatus, Phase: $currentPhase" -ForegroundColor Gray
        
        if ($buildStatus -eq "SUCCEEDED") {
            Write-Host ""
            Write-Host "   [OK] Docker build completed successfully!" -ForegroundColor Green
            $buildComplete = $true
        } elseif ($buildStatus -in @("FAILED", "STOPPED", "FAULT", "TIMED_OUT")) {
            Write-Host ""
            Write-Host "   [ERROR] Build failed with status: $buildStatus" -ForegroundColor Red
            Write-Host "   Check logs: aws logs tail /aws/codebuild/quinstreet-supervisor-agent-build --follow" -ForegroundColor Yellow
            exit 1
        }
    }
}

if (-not $buildComplete) {
    Write-Host ""
    Write-Host "   [WARN] Build is still in progress after $maxWaitMinutes minutes" -ForegroundColor Yellow
    Write-Host "   You can monitor it manually:" -ForegroundColor Gray
    Write-Host "   aws logs tail /aws/codebuild/quinstreet-supervisor-agent-build --follow" -ForegroundColor Gray
    Write-Host ""
}

Write-Host ""

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "[OK] Deployment Complete!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Get outputs
Write-Host "Stack Outputs:" -ForegroundColor Cyan
aws cloudformation describe-stacks --stack-name QuinstreetAgentCoreInfra --query 'Stacks[0].Outputs' --output table
Write-Host ""
aws cloudformation describe-stacks --stack-name QuinstreetAgentCoreRuntime --query 'Stacks[0].Outputs' --output table
Write-Host ""
aws cloudformation describe-stacks --stack-name QuinstreetAPI --query 'Stacks[0].Outputs' --output table
Write-Host ""

Write-Host "Next Steps:" -ForegroundColor Cyan
Write-Host "1. Populate DynamoDB table with FAQ data:"
Write-Host "   python scripts/seed_dynamodb.py"
Write-Host ""
Write-Host "2. Test the Supervisor Agent:"
Write-Host "   python scripts/test_faq_flow.py faq_001      # Test FAQ path"
Write-Host "   python scripts/test_non_faq_flow.py `"question`"  # Test Non-FAQ path"
Write-Host ""
Write-Host "3. Test the API Gateway:"
Write-Host "   GET <APIEndpoint>/questions          # List all FAQ questions"
Write-Host "   (Check stack outputs above for API endpoint URL)"
Write-Host ""
Write-Host "4. View logs:"
Write-Host "   aws logs tail /aws/bedrock-agentcore/runtimes/quinstreet_supervisor --follow"
Write-Host "   aws logs tail /aws/lambda/quinstreet-list-questions --follow"
Write-Host ""
Write-Host "5. To redeploy after code changes:"
Write-Host "   cdk deploy QuinstreetAgentCoreRuntime --require-approval never  # Agent changes"
Write-Host "   cdk deploy QuinstreetAPI --require-approval never               # API changes"
Write-Host "   (CDK will detect code changes and automatically rebuild)"
Write-Host ""

