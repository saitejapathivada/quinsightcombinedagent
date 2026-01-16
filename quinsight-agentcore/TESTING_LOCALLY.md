# Testing Your Agent Locally

Your Supervisor Agent uses `BedrockAgentCoreApp` which provides built-in local testing capabilities. Here are the different ways to test your agent locally.

## Method 1: Run the Server Directly (Simplest)

Since your `strands_agent.py` has `app.run()` at the bottom, you can start the local server directly:

```powershell
# Navigate to the supervisor agent directory
cd agents\supervisor

# Run the agent (this starts a local server on http://localhost:8080)
python strands_agent.py
```

The server will start on `http://localhost:8080` by default.

### Test the Agent with HTTP Request

In another terminal, test your agent:

**PowerShell:**
```powershell
# Test with a question
Invoke-WebRequest -Uri "http://localhost:8080" -Method POST -ContentType "application/json" -Body '{"question": "show me revenue for January 1, 2025 to January 23, 2025"}' | Select-Object -ExpandProperty Content

# Test with FAQ ID
Invoke-WebRequest -Uri "http://localhost:8080" -Method POST -ContentType "application/json" -Body '{"question_id": "faq_001"}' | Select-Object -ExpandProperty Content
```

**Or using curl (if available):**
```bash
curl -X POST http://localhost:8080 \
  -H "Content-Type: application/json" \
  -d '{"question": "show me revenue for January 1, 2025 to January 23, 2025"}'
```

## Method 2: Using Python Test Script

Use the provided test script that directly calls the handler:

```powershell
# From the project root
cd quinsight-bedrock-agentcore\quinsight-agentcore

# Test Non-FAQ path
python scripts\test_pipeline_streaming_local.py "show me revenue for January 1, 2025 to January 23, 2025"

# Test FAQ path
python scripts\test_pipeline_streaming_local.py --faq-id faq_001

# With verbose output
python scripts\test_pipeline_streaming_local.py "show me revenue for January 1, 2025 to January 23, 2025" --verbose
```

## Method 3: Using AgentCore CLI (`agentcore dev`)

If you have the Bedrock AgentCore CLI installed, you can use the `agentcore dev` command. However, this requires a `.bedrock_agentcore.yaml` configuration file.

### Setup for `agentcore dev`:

1. **Install AgentCore CLI** (if not already installed):
   ```powershell
   pip install bedrock-agentcore-cli
   ```

2. **Create configuration file** (in `agents/supervisor/` directory):
   ```yaml
   # .bedrock_agentcore.yaml (optional - only needed for agentcore CLI)
   name: supervisor-agent
   version: 1.0.0
   ```

3. **Run the dev server**:
   ```powershell
   cd agents\supervisor
   agentcore dev
   ```

4. **Test with CLI**:
   ```powershell
   agentcore invoke --dev "show me revenue for January 1, 2025 to January 23, 2025"
   ```

## Method 4: Direct Handler Invocation (For Testing Logic)

Test the handler function directly in Python:

```python
import asyncio
from agents.supervisor.strands_agent import handler

async def test_handler():
    payload = {
        "question": "show me revenue for January 1, 2025 to January 23, 2025",
        "headers": "{}"
    }
    
    # Handler is an async generator, so iterate over events
    async for event in handler(payload, None):
        print(event)

# Run the test
asyncio.run(test_handler())
```

## Environment Variables Required

Make sure you have these environment variables set (or they're configured in your AWS credentials):

- AWS credentials configured (for Bedrock and Lambda access)
- `FAQ_LAMBDA_ARN` - ARN of your FAQ Lambda function (if using FAQ path)
- `QUERY_EXEC_LAMBDA_ARN` - ARN of your QueryExec Lambda function (if using non-FAQ path)
- Bedrock model access configured

## Troubleshooting

### Import Error: `No module named 'observability'`

This is now fixed! The script automatically adds the project root to `sys.path`. Make sure you're running from the correct directory or the path is set correctly.

### Connection Errors

- Make sure AWS credentials are configured: `aws configure`
- Check that your Bedrock model is accessible in your region
- Verify Lambda ARNs are correct if using Lambda functions

### Port Already in Use

If port 8080 is already in use, the `BedrockAgentCoreApp` will automatically try other ports or you can specify a port in the `app.run()` call.

## Next Steps

After testing locally, you can deploy to AWS using:
- `agentcore launch` (if using AgentCore CLI)
- Or your CDK deployment scripts

