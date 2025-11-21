#!/bin/bash
# Quick script to set AWS profile for development

export AWS_PROFILE="651706758254_quinstreet-poc-admin"
export AWS_DEFAULT_REGION="us-west-2"

echo "✓ AWS Profile set to: $AWS_PROFILE"
echo "✓ AWS Region set to: $AWS_DEFAULT_REGION"
echo ""
echo "To use in your current shell, run:"
echo "  source scripts/set_aws_profile.sh"
echo ""
echo "Or manually:"
echo "  export AWS_PROFILE=\"651706758254_quinstreet-poc-admin\""
echo "  export AWS_DEFAULT_REGION=\"us-west-2\""

