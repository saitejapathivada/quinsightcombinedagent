#!/bin/bash
# Quick one-liner curl command with UUID v4 generation for Langfuse headers
# Usage: ./curl_langfuse_uuid.sh <TOKEN> <RUNTIME_ARN> <USER_ID> <ROLE>

TOKEN="${1:-<YOUR_TOKEN>}"
RUNTIME_ARN="${2:-<YOUR_RUNTIME_ARN>}"
USER_ID="${3:-<USER_ID>}"
ROLE="${4:-Analyst}"

# URL encode runtime ARN
ENCODED_ARN=$(echo -n "$RUNTIME_ARN" | python3 -c "import sys, urllib.parse; print(urllib.parse.quote(sys.stdin.read().strip(), safe=''))" 2>/dev/null || \
    echo -n "$RUNTIME_ARN" | jq -sRr @uri 2>/dev/null || \
    echo "$RUNTIME_ARN" | sed 's|/|%2F|g' | sed 's|:|%3A|g')

ENDPOINT="https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/${ENCODED_ARN}/invocations?qualifier=DEFAULT"

echo "🔢 Generating UUIDs..."
echo "Trace ID: $(uuidgen | tr -d '-')"
echo "Session ID: $(uuidgen)"
echo ""

curl -X POST \
  "$ENDPOINT" \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -H 'Accept: text/event-stream' \
  -H "X-Amzn-Trace-Id: $(uuidgen | tr -d '-')" \
  -H "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id: $(uuidgen)" \
  -H "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Trace-Id: $(uuidgen | tr -d '-')" \
  -H "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Session-Id: $(uuidgen)" \
  -H "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid: $USER_ID" \
  -H "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role: $ROLE" \
  -d '{"question_id": "faq_001", "question": null}'

