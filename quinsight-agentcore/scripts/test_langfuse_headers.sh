#!/bin/bash
# Test Langfuse integration with UUID v4 format for trace_id and session_id
# Supports multiple invocations with the same session_id for session grouping

set -e

# Configuration
REGION="us-west-2"
STACK_NAME="QuinstreetAgentCoreRuntimeV2"
SESSION_ID_FILE="/tmp/langfuse_session_id.txt"  # File to persist session ID

# Get Azure AD token (required as first argument)
if [ -z "$1" ]; then
    echo "Usage: $0 <AZURE_AD_TOKEN> [USER_ID] [ROLE] [RUNTIME_ARN] [NUM_INVOCATIONS] [SESSION_ID]"
    echo ""
    echo "Arguments:"
    echo "  AZURE_AD_TOKEN  - Azure AD JWT token (required)"
    echo "  USER_ID         - User ID from JWT 'oid' field (optional, will try to extract from token)"
    echo "  ROLE            - User role (optional, defaults to 'Analyst')"
    echo "  RUNTIME_ARN     - Runtime ARN (optional, will try to get from CloudFormation stacks)"
    echo "  NUM_INVOCATIONS - Number of requests to send (optional, defaults to 1)"
    echo "  SESSION_ID      - Session ID to reuse (optional, will generate new if not provided)"
    echo ""
    echo "Examples:"
    echo "  $0 <token>                                    # Single request with new session"
    echo "  $0 <token> <user_id> <role>                  # Single request"
    echo "  $0 <token> <user_id> <role> <arn> 3          # 3 requests with same session"
    echo "  $0 <token> <user_id> <role> <arn> 5 <session> # 5 requests with specific session"
    exit 1
fi

TOKEN="$1"
USER_ID="${2:-}"
ROLE="${3:-Analyst}"
MANUAL_RUNTIME_ARN="${4:-}"
NUM_INVOCATIONS="${5:-1}"
PROVIDED_SESSION_ID="${6:-}"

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
    # Get runtime ARN from V2 stack
    echo "📡 Getting runtime ARN from V2 stack: $STACK_NAME..."
    RUNTIME_ARN=$(aws cloudformation describe-stacks \
        --stack-name "$STACK_NAME" \
        --query "Stacks[0].Outputs[?OutputKey=='AgentCoreRuntimeArn'].OutputValue" \
        --output text \
        --region "$REGION" 2>/dev/null || echo "")
    
    if [ -z "$RUNTIME_ARN" ]; then
        echo "❌ Failed to get runtime ARN from V2 stack: $STACK_NAME"
        echo ""
        echo "Please provide runtime ARN manually as 4th argument:"
        echo "  $0 <TOKEN> [USER_ID] [ROLE] <RUNTIME_ARN> [NUM_INVOCATIONS]"
        echo ""
        echo "Or set RUNTIME_ARN environment variable:"
        echo "  export RUNTIME_ARN=\"arn:aws:bedrock-agentcore:us-west-2:ACCOUNT:runtime/NAME\""
        echo "  $0 <TOKEN> [USER_ID] [ROLE] \"\" [NUM_INVOCATIONS]"
        echo ""
        echo "To get the V2 runtime ARN:"
        echo "  aws cloudformation describe-stacks --stack-name QuinstreetAgentCoreRuntimeV2 \\"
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

# Handle session ID: use provided, load from file, or generate new
if [ -n "$PROVIDED_SESSION_ID" ]; then
    SESSION_ID="$PROVIDED_SESSION_ID"
    echo "✅ Using provided session ID: $SESSION_ID"
    # Save for future use
    echo "$SESSION_ID" > "$SESSION_ID_FILE"
elif [ -f "$SESSION_ID_FILE" ]; then
    SESSION_ID=$(cat "$SESSION_ID_FILE")
    echo "✅ Reusing session ID from previous run: $SESSION_ID"
else
    SESSION_ID=$(uuidgen)
    echo "✅ Generated new session ID: $SESSION_ID"
    # Save for future use
    echo "$SESSION_ID" > "$SESSION_ID_FILE"
fi

echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "  Langfuse Test with Multiple Invocations"
echo "═══════════════════════════════════════════════════════════════"
echo ""
echo "📋 Session Configuration:"
echo "  Session ID:                $SESSION_ID (reused for all $NUM_INVOCATIONS request(s))"
echo "  Number of Invocations:     $NUM_INVOCATIONS"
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

# Function to send a single request
send_request() {
    local invocation_num=$1
    local trace_id=$(uuidgen | tr -d '-')  # New trace ID for each request
    local custom_trace_id="$trace_id"
    
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "  Request $invocation_num/$NUM_INVOCATIONS"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "📋 Request Headers:"
    echo "  Trace ID:                $trace_id (new for each request)"
    echo "  Session ID:              $SESSION_ID (same for all requests)"
    echo ""
    echo "🚀 Sending request $invocation_num/$NUM_INVOCATIONS..."
    echo ""
    
    curl -X POST \
      "$ENDPOINT" \
      -H "Authorization: Bearer $TOKEN" \
      -H 'Content-Type: application/json' \
      -H 'Accept: text/event-stream' \
      -H "X-Amzn-Trace-Id: $trace_id" \
      -H "X-Amzn-Bedrock-AgentCore-Runtime-Session-Id: $SESSION_ID" \
      -H "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Trace-Id: $custom_trace_id" \
      -H "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Session-Id: $SESSION_ID" \
      -H "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid: $USER_ID" \
      -H "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role: $ROLE" \
      -d '{
        "question_id": "faq_003",
        "question": null
      }' \
      --no-buffer \
      -s \
      -w "\n\n✅ Request $invocation_num completed (HTTP: %{http_code}, Time: %{time_total}s)\n"
    
    # Small delay between requests to avoid overwhelming the service
    if [ $invocation_num -lt $NUM_INVOCATIONS ]; then
        sleep 1
    fi
}

# Send multiple requests
for i in $(seq 1 $NUM_INVOCATIONS); do
    send_request $i
done

echo ""
echo ""
echo "═══════════════════════════════════════════════════════════════"
echo "  All Requests Completed"
echo "═══════════════════════════════════════════════════════════════"
echo ""
echo "✅ Sent $NUM_INVOCATIONS request(s) with session ID: $SESSION_ID"
echo ""
echo "📊 Check CloudWatch logs for header extraction:"
echo "   aws logs tail /aws/bedrock-agentcore/runtimes/$(echo $RUNTIME_ARN | cut -d'/' -f2) --follow --region $REGION"
echo ""
echo "🔍 Look for these log messages:"
echo "   ✅ [DEBUG] Found trace_id from header: ..."
echo "   ✅ [DEBUG] Found session_id from header: ..."
echo ""
echo "💡 Session ID saved to: $SESSION_ID_FILE"
echo "   To use a new session ID, delete this file or provide a different one as 6th argument"
echo ""
