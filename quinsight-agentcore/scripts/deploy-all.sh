#!/bin/bash
set -e

echo "=========================================="
echo "Quinstreet Supervisor - Deployment Script"
echo "=========================================="
echo ""

# Check if AWS CLI is configured
if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo "❌ AWS CLI is not configured. Please run 'aws configure' first."
    exit 1
fi

echo "✅ AWS CLI configured"
AWS_ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION=$(aws configure get region)
echo "Account: $AWS_ACCOUNT"
echo "Region: $AWS_REGION"
echo ""

# Check if CDK is installed
if ! command -v cdk &> /dev/null; then
    echo "❌ AWS CDK is not installed. Installing..."
    npm install -g aws-cdk
fi

echo "✅ AWS CDK installed"
echo ""

# Install Python dependencies
echo "📦 Installing Python dependencies..."
cd "$(dirname "$0")/.."
pip install -r requirements.txt
echo ""

# Bootstrap CDK (if not already done)
echo "🔧 Bootstrapping CDK..."
cd cdk
cdk bootstrap
echo ""

# Deploy stacks
echo "🚀 Deploying stacks..."
echo ""

echo "1️⃣  Deploying Infrastructure Stack (CodeBuild + ECR)..."
cdk deploy QuinstreetAgentCoreInfra --require-approval never
echo ""

echo "2️⃣  Deploying Runtime Stack (AgentCore + Lambda + DynamoDB)..."
cdk deploy QuinstreetAgentCoreRuntime --require-approval never
echo ""

echo "=========================================="
echo "✅ Deployment Complete!"
echo "=========================================="
echo ""

# Get outputs
echo "📋 Stack Outputs:"
aws cloudformation describe-stacks --stack-name QuinstreetAgentCoreInfra --query 'Stacks[0].Outputs' --output table
echo ""
aws cloudformation describe-stacks --stack-name QuinstreetAgentCoreRuntime --query 'Stacks[0].Outputs' --output table
echo ""

echo "📝 Next Steps:"
echo "1. Build and push Docker image:"
echo "   aws codebuild start-build --project-name quinstreet-supervisor-agent-build"
echo ""
echo "2. Create AgentCore Runtime (see ManualAgentCoreCreationCommand output above)"
echo ""
echo "3. Populate DynamoDB table:"
echo "   python scripts/seed_dynamodb.py"
echo ""
echo "4. Test the API endpoint (see SupervisorEndpoint output above)"
echo ""

