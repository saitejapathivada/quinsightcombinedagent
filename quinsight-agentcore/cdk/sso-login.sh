#!/bin/bash
# SSO Login script for AWS deployment

set -e

PROFILE="651706758254_quinstreet-poc-admin"
SSO_START_URL="https://ptg-poc-internal.awsapps.com/start/#"
SSO_REGION="us-west-2"

echo "=========================================="
echo "AWS SSO Login"
echo "=========================================="
echo ""
echo "Profile: $PROFILE"
echo "SSO Start URL: $SSO_START_URL"
echo "Region: $SSO_REGION"
echo ""

# Check if profile exists
if ! aws configure list-profiles | grep -q "$PROFILE"; then
    echo "Configuring AWS SSO profile..."
    aws configure sso --profile "$PROFILE"
fi

# Login to SSO
echo "Logging in to AWS SSO..."
aws sso login --profile "$PROFILE"

# Verify credentials
echo ""
echo "Verifying credentials..."
IDENTITY=$(aws sts get-caller-identity --profile "$PROFILE")
ACCOUNT=$(echo "$IDENTITY" | grep -o '"Account": "[^"]*"' | cut -d'"' -f4)
echo "✓ Successfully authenticated"
echo "✓ AWS Account: $ACCOUNT"
echo ""

# Set as default for this session
export AWS_PROFILE="$PROFILE"
export AWS_DEFAULT_REGION="$SSO_REGION"

echo "Credentials configured. You can now run:"
echo "  ./deploy.sh"
echo ""
echo "Or set the profile manually:"
echo "  export AWS_PROFILE=$PROFILE"
echo "  export AWS_DEFAULT_REGION=$SSO_REGION"
echo ""

