#!/bin/bash
# Quinstreet Supervisor - Deployment Script (Linux/Mac)

set -e  # Exit on error

echo "=========================================="
echo "Quinstreet Supervisor - Deployment Script"
echo "=========================================="
echo ""

# Check if AWS CLI is configured
if ! command -v aws &> /dev/null; then
    echo "[ERROR] AWS CLI is not installed. Please install it first." >&2
    exit 1
fi

if ! aws sts get-caller-identity &> /dev/null; then
    echo "[ERROR] AWS CLI is not configured. Please run 'aws configure' or set AWS_PROFILE first." >&2
    exit 1
fi

ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
REGION=$(aws configure get region || echo "us-west-2")
echo "[OK] AWS CLI configured"
echo "Account: $ACCOUNT"
echo "Region: $REGION"
echo ""

# Check if CDK is installed
if ! command -v cdk &> /dev/null; then
    echo "[WARN] AWS CDK is not installed. Installing..."
    npm install -g aws-cdk
fi
echo "[OK] AWS CDK installed"
echo ""

# Get script directory and project root
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Install Python dependencies
echo "Installing Python dependencies..."
cd "$PROJECT_ROOT"
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
else
    echo "[WARN] requirements.txt not found, skipping Python dependencies"
fi
echo ""

# Bootstrap CDK
echo "Bootstrapping CDK..."
cd "$PROJECT_ROOT/cdk"
cdk bootstrap
echo ""

# Deploy stacks
echo "Deploying stacks..."
echo ""

echo "1. Deploying Infrastructure Stack (CodeBuild + ECR)..."
cdk deploy QuinstreetAgentCoreInfra --require-approval never
echo ""

echo "2. Deploying Runtime Stack (AgentCore + Lambda + DynamoDB)..."
echo "   This will:"
echo "   - Bundle and upload agent source code to S3"
echo "   - Trigger CodeBuild to build Docker image (ARM64) - async"
echo "   - Create/update AgentCore Runtime"
echo "   - Deploy Lambda functions and DynamoDB table"
echo ""
echo "   Note: CodeBuild runs async (10-15 min), deployment completes in ~5 min"
echo ""
cdk deploy QuinstreetAgentCoreRuntime --require-approval never
echo ""

echo "3. Deploying API Stack (API Gateway + List Questions Lambda)..."
echo "   This will:"
echo "   - Create API Gateway REST API"
echo "   - Deploy List Questions Lambda"
echo "   - Create GET /questions endpoint"
echo ""
cdk deploy QuinstreetAPI --require-approval never
echo ""

echo "Waiting for Docker build to complete..."
echo "   (CodeBuild is running in background, this takes 10-15 minutes)"
echo ""

# Monitor CodeBuild status
MAX_WAIT_MINUTES=20
WAIT_START=$(date +%s)
BUILD_COMPLETE=false

while [ "$BUILD_COMPLETE" = false ] && [ $(($(date +%s) - WAIT_START)) -lt $((MAX_WAIT_MINUTES * 60)) ]; do
    sleep 30
    
    BUILD_IDS=$(aws codebuild list-builds-for-project \
        --project-name quinstreet-supervisor-agent-build \
        --region "$REGION" \
        --max-items 1 \
        --query 'ids[0]' \
        --output text 2>/dev/null || echo "")
    
    if [ -n "$BUILD_IDS" ] && [ "$BUILD_IDS" != "None" ]; then
        BUILD_ID="$BUILD_IDS"
        BUILD_STATUS=$(aws codebuild batch-get-builds \
            --ids "$BUILD_ID" \
            --region "$REGION" \
            --query 'builds[0].buildStatus' \
            --output text 2>/dev/null || echo "UNKNOWN")
        CURRENT_PHASE=$(aws codebuild batch-get-builds \
            --ids "$BUILD_ID" \
            --region "$REGION" \
            --query 'builds[0].currentPhase' \
            --output text 2>/dev/null || echo "UNKNOWN")
        
        echo "   Build status: $BUILD_STATUS, Phase: $CURRENT_PHASE"
        
        if [ "$BUILD_STATUS" = "SUCCEEDED" ]; then
            echo ""
            echo "   [OK] Docker build completed successfully!"
            BUILD_COMPLETE=true
        elif [ "$BUILD_STATUS" = "FAILED" ] || [ "$BUILD_STATUS" = "STOPPED" ] || [ "$BUILD_STATUS" = "FAULT" ] || [ "$BUILD_STATUS" = "TIMED_OUT" ]; then
            echo ""
            echo "   [ERROR] Build failed with status: $BUILD_STATUS" >&2
            echo "   Check logs: aws logs tail /aws/codebuild/quinstreet-supervisor-agent-build --follow" >&2
            exit 1
        fi
    fi
done

if [ "$BUILD_COMPLETE" = false ]; then
    echo ""
    echo "   [WARN] Build is still in progress after $MAX_WAIT_MINUTES minutes"
    echo "   You can monitor it manually:"
    echo "   aws logs tail /aws/codebuild/quinstreet-supervisor-agent-build --follow"
    echo ""
fi

echo ""

echo "=========================================="
echo "[OK] Deployment Complete!"
echo "=========================================="
echo ""

# Get outputs
echo "Stack Outputs:"
aws cloudformation describe-stacks \
    --stack-name QuinstreetAgentCoreInfra \
    --query 'Stacks[0].Outputs' \
    --output table
echo ""
aws cloudformation describe-stacks \
    --stack-name QuinstreetAgentCoreRuntime \
    --query 'Stacks[0].Outputs' \
    --output table
echo ""
aws cloudformation describe-stacks \
    --stack-name QuinstreetAPI \
    --query 'Stacks[0].Outputs' \
    --output table
echo ""

echo "Next Steps:"
echo "1. Populate DynamoDB table with FAQ data:"
echo "   python scripts/seed_dynamodb.py"
echo ""
echo "2. Test the Supervisor Agent:"
echo "   python scripts/test_faq_http.py              # Test FAQ path"
echo "   python scripts/test_conversational_http.py   # Test conversational path"
echo ""
echo "3. Test the API Gateway:"
echo "   GET <APIEndpoint>/questions          # List all FAQ questions"
echo "   (Check stack outputs above for API endpoint URL)"
echo ""
echo "4. View logs:"
echo "   aws logs tail /aws/bedrock-agentcore/runtimes/quinstreet_supervisor --follow"
echo "   aws logs tail /aws/lambda/quinstreet-list-questions --follow"
echo ""
echo "5. To redeploy after code changes:"
echo "   cdk deploy QuinstreetAgentCoreRuntime --require-approval never  # Agent changes"
echo "   cdk deploy QuinstreetAPI --require-approval never               # API changes"
echo "   (CDK will detect code changes and automatically rebuild)"
echo ""

