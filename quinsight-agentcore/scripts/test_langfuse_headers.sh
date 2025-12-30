#!/bin/bash
# Test Langfuse integration with UUID v4 format for trace_id and session_id
# This script generates random UUIDs for all Langfuse headers

set -e

# Configuration
REGION="us-west-2"
STACK_NAME="QuinstreetAgentCoreRuntimeV12"

# Get Azure AD token (required as first argument)
if [ -z "$1" ]; then
    echo "Usage: $0 <AZURE_AD_TOKEN> [USER_ID] [ROLE] [RUNTIME_ARN]"
    echo ""
    echo "Arguments:"
    echo "  AZURE_AD_TOKEN  - Azure AD JWT token (required)"
    echo "  USER_ID         - User ID from JWT 'oid' field (optional, will try to extract from token)"
    echo "  ROLE            - User role (optional, defaults to 'Analyst')"
    echo "  RUNTIME_ARN     - Runtime ARN (optional, will try to get from CloudFormation stacks)"
    echo ""
    echo "Examples:"
    echo "  $0 <token>"
    echo "  $0 <token> eaa67b04-524e-40ec-bc24-a0f6af3c6086 Analyst"
    echo "  $0 <token> eaa67b04-524e-40ec-bc24-a0f6af3c6086 Analyst <runtime-arn>"
    exit 1
fi

TOKEN="$1"
USER_ID="${2:-}"
ROLE="${3:-Analyst}"
MANUAL_RUNTIME_ARN="${4:-}"

# Try to extract user_id from JWT token if not provided
if [ -z "$USER_ID" ]; then
    echo "⚠️  User ID not provided, attempting to extract from JWT token..."
    # Extract 'oid' field from JWT (second part, base64 decoded)
    JWT_PAYLOAD=$(echo "$TOKEN" | cut -d'.' -f2)
    # Add padding if needed
    case $((${#JWT_PAYLOAD} % 4)) in
        2) JWT_PAYLOAD="${JWT_PAYLOAD}==" ;;
        3) JWT_PAYLOAD="${JWT_PAYLOAD}=" ;;
    esac
    USER_ID=$(echo "$JWT_PAYLOAD" | base64 -d 2>/dev/null | python3 -c "import sys, json; print(json.load(sys.stdin).get('oid', ''))" 2>/dev/null || echo "")
    
    if [ -z "$USER_ID" ]; then
        echo "❌ Failed to extract user_id from token. Please provide it as second argument."
        echo "   User ID should match the 'oid' field in your JWT token."
        exit 1
    fi
    echo "✅ Extracted user_id from token: $USER_ID"
fi

# Get runtime ARN (use manual if provided, otherwise try stacks)
if [ -n "$MANUAL_RUNTIME_ARN" ]; then
    RUNTIME_ARN="$MANUAL_RUNTIME_ARN"
    echo "✅ Using provided runtime ARN: $RUNTIME_ARN"
elif [ -n "$RUNTIME_ARN" ]; then
    echo "✅ Using runtime ARN from environment: $RUNTIME_ARN"
else
    # Get runtime ARN from V12 stack only
    echo "📡 Getting runtime ARN from V12 stack: $STACK_NAME..."
    RUNTIME_ARN=$(aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --query "Stacks[0].Outputs[?OutputKey=='AgentCoreRuntimeArn'].OutputValue" \
        --output text \
        --region "$REGION" 2>/dev/null || echo "")
    
    if [ -z "$RUNTIME_ARN" ]; then
        echo "❌ Failed to get runtime ARN from V12 stack: $STACK_NAME"
        echo ""
        echo "Please provide runtime ARN manually as 4th argument:"
        echo "  $0 <TOKEN> [USER_ID] [ROLE] <RUNTIME_ARN>"
        echo ""
        echo "Or set RUNTIME_ARN environment variable:"
        echo "  export RUNTIME_ARN=\"arn:aws:bedrock-agentcore:us-west-2:ACCOUNT:runtime/NAME\""
        echo "  $0 <TOKEN> [USER_ID] [ROLE]"
        echo ""
        echo "To get the V12 runtime ARN:"
        echo "  aws cloudformation describe-stacks --stack-name QuinstreetAgentCoreRuntimeV12 \\"
        echo "    --query \"Stacks[0].Outputs[?OutputKey=='AgentCoreRuntimeArn'].OutputValue\" \\"
        echo "    --output text --region us-west-2"
        exit 1
    fi
    
    echo "✅ Found runtime ARN: $RUNTIME_ARN"
fi

# URL encode the runtime ARN
ENCODED_ARN=$(echo -n "$RUNTIME_ARN" | python3 -c "import sys, urllib.parse; print(urllib.parse.quote(sys.stdin.read().strip(), safe=''))" 2>/dev/null || \
    echo -n "$RUNTIME_ARN" | jq -sRr @uri 2>/dev/null || \
    echo "$RUNTIME_ARN" | sed 's|/|%2F|g' | sed 's|:|%3A|g')

ENDPOINT="https://bedrock-agentcore.${REGION}.amazonaws.com/runtimes/${ENCODED_ARN}/invocations?qualifier=DEFAULT"

# Generate UUID v4 format IDs
echo ""
echo "🔢 Generating UUID v4 format IDs..."
TRACE_ID=$(uuidgen | tr -d '-')                    # 32-char hex (no dashes)
SESSION_ID=$(uuidgen)                               # 36-char UUID (with dashes, ≥33 chars)
CUSTOM_TRACE_ID="$TRACE_ID"                         # Use same trace ID for backward compatibility
CUSTOM_SESSION_ID="$SESSION_ID"                     # Use same session ID for backward compatibility

echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "  Langfuse Test with UUID v4 Format"
echo "═══════════════════════════════════════════════════════════════"
echo ""
echo "📋 Generated Headers:"
echo "  Standard Trace ID:        $TRACE_ID"
echo "  Standard Session ID:      $SESSION_ID"
echo "  Custom Trace ID:          $CUSTOM_TRACE_ID"
echo "  Custom Session ID:        $CUSTOM_SESSION_ID"
echo ""
echo "📋 Required Headers:"
echo "  User ID:                  $USER_ID"
echo "  Role:                     $ROLE"
echo ""
echo "🌐 Endpoint:"
echo "  $ENDPOINT"
echo ""
echo "═══════════════════════════════════════════════════════════════"
echo ""

# Make the request
echo "🚀 Sending request..."
echo ""

curl -X POST \
  "$ENDPOINT" \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -H 'Accept: text/event-stream' \
  -H "X-Amzn-Trace-Id: $TRACE_ID" \
  -H "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id: $SESSION_ID" \
  -H "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Trace-Id: $CUSTOM_TRACE_ID" \
  -H "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Session-Id: $CUSTOM_SESSION_ID" \
  -H "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid: $USER_ID" \
  -H "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role: $ROLE" \
  -d '{
    "question_id": "faq_001",
    "question": null
  }' \
  --no-buffer \
  -v

echo ""
echo ""
echo "✅ Request completed!"
echo ""
echo "📊 Check CloudWatch logs for header extraction:"
echo "   aws logs tail /aws/bedrock-agentcore/runtimes/$(echo $RUNTIME_ARN | cut -d'/' -f2) --follow --region $REGION"
echo ""
echo "🔍 Look for these log messages:"
echo "   ✅ [DEBUG] Found trace_id from header: ..."
echo "   ✅ [DEBUG] Found session_id from header: ..."

