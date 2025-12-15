#!/bin/bash
# Test FAQ endpoint with proper headers for Langfuse integration

# Get endpoint from CDK outputs (or set manually)
ENDPOINT="https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-CsMGXK5qRI/invocations?qualifier=DEFAULT"

# Get Azure AD token (you can also pass it as first argument)
if [ -n "$1" ]; then
    TOKEN="$1"
else
    echo "Usage: $0 <AZURE_AD_TOKEN> [SESSION_ID] [TRACE_ID]"
    echo "Or set TOKEN, SESSION_ID, and TRACE_ID environment variables"
    exit 1
fi

# Session ID (optional, for Langfuse session grouping)
# AWS requires session ID to be at least 33 characters
SESSION_ID="${2:-test-session-$(date +%s)-abcdefghijklmnopqrstuvwxyz}"

# Trace ID (optional, for Langfuse trace tracking)
TRACE_ID="${3:-trace-$(date +%s | sha256sum | cut -d' ' -f1 | cut -c1-20)}"

echo "Testing FAQ endpoint..."
echo "Session ID: $SESSION_ID"
echo "Trace ID: $TRACE_ID"
echo ""

curl -X POST \
  "$ENDPOINT" \
  -H 'Authorization: Bearer '"$TOKEN" \
  -H 'Content-Type: application/json' \
  -H 'Accept: text/event-stream' \
  -H 'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id: '"$SESSION_ID" \
  -H 'X-Amzn-Trace-Id: '"$TRACE_ID" \
  -d '{
    "question_id": "faq_001",
    "question": null
  }'

