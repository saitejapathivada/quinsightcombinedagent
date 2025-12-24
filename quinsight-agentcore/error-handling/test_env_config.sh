#!/bin/bash
# Error Handling Test Environment Configuration
# Source this file to set up test environment variables

# API Endpoints (update with your actual deployed endpoints)
export API_ENDPOINT="https://0sika7q9z0.execute-api.us-west-2.amazonaws.com/prod/"
export SUPERVISOR_ENDPOINT="https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn:aws:bedrock-agentcore:us-west-2:635442761850:runtime/quinstreet_supervisor_v2-dZ2xj9Hace/invocations?qualifier=DEFAULT"

# AWS Configuration (ensure AWS CLI is configured)
export AWS_DEFAULT_REGION="us-west-2"

# Test Configuration
export LOG_LEVEL="INFO"
export PYTHONPATH="$(cd .. && pwd)"

# Error Handling Configuration Overrides (uncomment to test)
# export ENABLE_SQL_SELF_HEALING=false
# export ENABLE_METADATA_RETRY=false
# export QUERY_TIMEOUT_SECONDS=30
# export MAX_SQL_GENERATION_ATTEMPTS=1
# export METADATA_MAX_RETRIES=0

echo "✅ Error handling test environment configured"
echo "API Endpoint: $API_ENDPOINT"
echo "Supervisor Endpoint: $SUPERVISOR_ENDPOINT"
echo "Python Path: $PYTHONPATH"
echo ""
echo "Run tests with: python error-handling/run_all_tests.py"
