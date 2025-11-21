#!/bin/bash
# Deployment script for QueryExec Agent CDK Stack

set -e

echo "=========================================="
echo "QueryExec Agent CDK Deployment"
echo "=========================================="

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check for AWS credentials (environment variables or profile)
if [ -n "$AWS_PROFILE" ]; then
    echo "Using AWS profile: $AWS_PROFILE"
    export AWS_PROFILE
elif [ -n "$AWS_ACCESS_KEY_ID" ] && [ -n "$AWS_SECRET_ACCESS_KEY" ]; then
    echo "Using AWS credentials from environment variables"
else
    # Try QuinSight Dev profile first (635442761850)
    if aws configure list-profiles | grep -q "635442761850_QuinSight_Dev_Permissions"; then
        echo "Using AWS profile: 635442761850_QuinSight_Dev_Permissions"
        export AWS_PROFILE="635442761850_QuinSight_Dev_Permissions"
    elif aws configure list-profiles | grep -q "client_quinstreet"; then
        echo "Using AWS profile: client_quinstreet"
        export AWS_PROFILE="client_quinstreet"
    elif aws configure list-profiles | grep -q "651706758254_quinstreet-poc-admin"; then
        echo "Using AWS profile: 651706758254_quinstreet-poc-admin"
        export AWS_PROFILE="651706758254_quinstreet-poc-admin"
    elif aws configure list-profiles | grep -q "quinstreet-poc-admin"; then
        echo "Using AWS profile: quinstreet-poc-admin"
        export AWS_PROFILE="quinstreet-poc-admin"
    else
        echo "ERROR: AWS credentials not configured"
        echo ""
        echo "Please either:"
        echo "  1. Set AWS_PROFILE environment variable"
        echo "  2. Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY"
        echo "  3. Run ./sso-login.sh to login with SSO"
        echo ""
        exit 1
    fi
fi

# Set default region if not set
export AWS_DEFAULT_REGION=${AWS_DEFAULT_REGION:-us-west-2}

# Verify AWS credentials
echo "Verifying AWS credentials..."
if ! aws sts get-caller-identity > /dev/null 2>&1; then
    echo "ERROR: Invalid AWS credentials. Please check your credentials."
    echo ""
    echo "If using SSO, try running: ./sso-login.sh"
    exit 1
fi

ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
REGION=${AWS_DEFAULT_REGION:-us-west-2}
echo "✓ AWS Account: $ACCOUNT"
echo "✓ AWS Region: $REGION"
echo ""

# Check Python version
echo "Checking Python version..."
if ! python3 --version | grep -q "Python 3"; then
    echo "ERROR: Python 3 is required"
    exit 1
fi
echo "✓ $(python3 --version)"
echo ""

# Create virtual environment if it doesn't exist
if [ ! -d ".venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv .venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source .venv/bin/activate

# Install/upgrade dependencies
echo "Installing CDK dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "✓ Dependencies installed"
echo ""

# Check if CDK CLI is installed
if ! command -v cdk &> /dev/null; then
    echo "Installing AWS CDK CLI..."
    npm install -g aws-cdk
    echo "✓ CDK CLI installed"
    echo ""
fi

# Bootstrap CDK (if needed)
echo "Bootstrapping CDK (if needed)..."
cdk bootstrap aws://$ACCOUNT/$REGION --require-approval never || echo "CDK already bootstrapped"
echo ""

# Synthesize CloudFormation template
echo "Synthesizing CloudFormation template..."
cdk synth --quiet
echo "✓ Template synthesized"
echo ""

# Deploy all stacks
echo "=========================================="
echo "Deploying all Quinstreet stacks..."
echo "=========================================="
echo "Stacks to deploy:"
echo "  - QuinstreetAgentCoreInfra (Infrastructure)"
echo "  - QuinstreetAgentCoreRuntime (Runtime)"
echo "  - QuinstreetAPI (API Gateway)"
echo ""
cdk deploy --all --require-approval never

echo ""
echo "=========================================="
echo "Deployment Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Check the stack outputs above for:"
echo "   - SupervisorEndpoint (from Runtime stack)"
echo "   - AgentCoreRuntimeArn"
echo "   - FAQTableName"
echo "   - ApiEndpoint (from API stack)"
echo ""
echo "2. Test the Supervisor Agent endpoint:"
echo "   curl -X POST \$SupervisorEndpoint -H 'Content-Type: application/json' -d '{\"question\": \"...\"}'"
echo ""
echo "3. View resources in AWS Console:"
echo "   - Bedrock AgentCore: https://console.aws.amazon.com/bedrock/home?region=$REGION#/agentcore/runtimes"
echo "   - Lambda: https://console.aws.amazon.com/lambda/home?region=$REGION#/functions"
echo "   - DynamoDB: https://console.aws.amazon.com/dynamodbv2/home?region=$REGION#tables"
echo ""

