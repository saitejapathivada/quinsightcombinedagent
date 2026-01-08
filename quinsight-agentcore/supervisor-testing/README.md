# Supervisor Agent Testing Suite

This directory contains comprehensive tests to verify that the Supervisor Agent is working correctly and handling all request/response routing.

## Overview

The test suite verifies:
1. ✅ Supervisor Agent endpoint is accessible
2. ✅ Authentication and authorization are enforced
3. ✅ FAQ path routing (question_id) works correctly
4. ✅ Non-FAQ path routing (question) works correctly
5. ✅ Invalid requests are handled properly
6. ✅ Streaming responses work
7. ✅ Role-based routing functions correctly

## Prerequisites

1. **Python 3.8+** with the following packages:
   ```bash
   pip install requests boto3 msal
   ```

2. **AWS Credentials** configured (via `~/.aws/credentials` or environment variables)

3. **Azure AD Configuration** in `env/dev.json`:
   ```json
   {
     "azure_ad": {
       "enabled": true,
       "tenant_id": "...",
       "client_id": "..."
     }
   }
   ```

4. **Deployed Supervisor Agent** - The CloudFormation stack must be deployed:
   - `QuinstreetAgentCoreRuntimeV2` (preferred)
   - OR `QuinstreetAgentCoreRuntime` (fallback)

## Running Tests

### Run All Tests

```bash
python supervisor-testing/test_supervisor_routing.py
```

### Run Specific Test

```bash
# Test FAQ path only
python supervisor-testing/test_supervisor_routing.py --test faq

# Test Non-FAQ path only
python supervisor-testing/test_supervisor_routing.py --test non-faq

# Test authentication only
python supervisor-testing/test_supervisor_routing.py --test auth

# Test streaming responses only
python supervisor-testing/test_supervisor_routing.py --test streaming
```

### Verbose Output

```bash
python supervisor-testing/test_supervisor_routing.py --verbose
# or
python supervisor-testing/test_supervisor_routing.py -v
```

## Test Details

### Test 1: Supervisor Endpoint Accessibility

**Purpose**: Verify the Supervisor Agent endpoint is deployed and accessible.

**What it tests**:
- Endpoint URL can be retrieved from CloudFormation stack
- Endpoint responds to HTTP requests (even if unauthorized)

**Expected Result**: Endpoint returns HTTP 200, 401, 403, or 400 (any response indicates accessibility)

---

### Test 2: Authentication Requirement

**Purpose**: Verify that authentication is enforced.

**What it tests**:
- Requests without authentication token are rejected
- Unauthorized requests return 401 or 403

**Expected Result**: Unauthenticated requests fail with 401/403 status

---

### Test 3: FAQ Path Routing

**Purpose**: Verify FAQ path (question_id) routing works correctly.

**What it tests**:
- Request with `question_id` routes to FAQ path
- FAQ Lambda is invoked
- SQL query is retrieved from DynamoDB
- Query is executed on Redshift
- Results are returned in correct format
- Visualization agent is called (if data available)

**Test Payload**:
```json
{
  "question_id": "faq_001",
  "question": null
}
```

**Expected Response**:
```json
{
  "type": "final_response",
  "query": "SELECT ...",
  "data": [...],
  "visualization": {...}
}
```

---

### Test 4: Non-FAQ Path Routing

**Purpose**: Verify Non-FAQ path (question) routing works correctly.

**What it tests**:
- Request with `question` routes to Non-FAQ path
- Metadata Agent is invoked to generate grounding payload
- QueryExec Agent generates SQL from grounding payload
- SQL is authorized and executed
- Results are returned in correct format
- Visualization agent is called (if data available)

**Test Payload**:
```json
{
  "question": "Show me top 5 vendors by revenue",
  "question_id": null
}
```

**Expected Response**:
```json
{
  "type": "final_response",
  "query": "SELECT ...",
  "data": [...],
  "visualization": {...}
}
```

**Note**: If QueryExec Agent is unavailable, response may contain only `grounding_payload` (degraded mode).

---

### Test 5: Invalid Request Handling

**Purpose**: Verify invalid requests are handled gracefully.

**What it tests**:
- Request with neither `question_id` nor `question` is rejected
- Error message is returned in response

**Test Payload**:
```json
{}
```

**Expected Response**:
```json
{
  "type": "final_response",
  "query": null,
  "data": [],
  "error": "Either question_id or question must be provided"
}
```

---

### Test 6: Streaming Response

**Purpose**: Verify streaming responses work correctly.

**What it tests**:
- Multiple events are streamed during processing
- Pipeline progress events are included
- Final response is the last event

**Expected Events**:
- `pipeline_progress` events (router, metadata, sql, execution, results)
- `final_response` event (last event)

---

### Test 7: Role-Based Routing

**Purpose**: Verify role-based metadata instructions work.

**What it tests**:
- Different roles can access the system
- Role is passed through headers correctly
- Metadata instructions may vary by role

**Test Roles**: "Personal Loans", "Credit"

**Expected Result**: All roles process requests successfully

---

## Understanding Test Results

### Test Status

- ✅ **PASS**: Test passed successfully
- ✗ **FAIL**: Test failed (logic issue)
- ✗ **ERROR**: Test errored (exception occurred)
- ⊘ **SKIP**: Test skipped (prerequisites not met)

### Summary Output

At the end of the test run, a summary is displayed:

```
================================================================================
TEST SUMMARY
================================================================================

Total Tests: 7
Passed: 6
Failed: 1
Errors: 0
Skipped: 0

Total Duration: 45.23s
Average Duration: 6.46s

FAILED/ERROR TESTS:
  - Non-FAQ Path Routing: Response indicates routing issue...
```

---

## Troubleshooting

### "Endpoint not found" error

**Solution**: Verify the CloudFormation stack is deployed:
```bash
aws cloudformation describe-stacks --stack-name QuinstreetAgentCoreRuntimeV2 --region us-west-2
```

### "Authentication failed" error

**Solutions**:
1. Verify Azure AD configuration in `env/dev.json`
2. Ensure `msal` is installed: `pip install msal`
3. Complete device code flow when prompted

### "Connection refused" error

**Solution**: The endpoint may not be deployed or may be in a different region. Check:
```bash
aws cloudformation describe-stacks --stack-name QuinstreetAgentCoreRuntimeV2 --region us-west-2 --query 'Stacks[0].Outputs[?OutputKey==`SupervisorEndpoint`].OutputValue' --output text
```

### FAQ path fails with "question_id not found"

**Solution**: Ensure FAQ exists in DynamoDB. Check:
```bash
aws dynamodb get-item --table-name quinstreet_FAQ_V2 --key '{"question_id": {"S": "faq_001"}}' --region us-west-2
```

### Non-FAQ path returns only grounding_payload

**Solution**: This is expected if QueryExec Agent is unavailable. Check:
- QueryExec Lambda function exists and is configured
- QueryExec Agent tool is properly imported in Supervisor Agent

---

## Architecture Verification

The test suite verifies the following architecture:

```
Client Request
    ↓
Bedrock AgentCore Runtime (HTTPS Endpoint)
    ↓
Supervisor Agent Handler (@app.entrypoint)
    ↓
Routing Logic
    ├─ question_id → FAQ Path
    │   ├─ fetch_faq_data tool
    │   ├─ FAQ Lambda → DynamoDB → Redshift
    │   └─ Visualization Agent
    │
    └─ question → Non-FAQ Path
        ├─ Metadata Agent (grounding payload)
        ├─ QueryExec Agent (SQL generation)
        ├─ QueryExec Lambda → Redshift
        └─ Visualization Agent
    ↓
Unified Response Stream
```

All tests verify that:
- ✅ Supervisor Agent handler is invoked
- ✅ Routing logic works correctly
- ✅ Agents are orchestrated properly
- ✅ Responses are in correct format
- ✅ Streaming works as expected

---

## Continuous Integration

To run tests in CI/CD:

```bash
# Install dependencies
pip install requests boto3 msal

# Run tests (non-interactive - requires token)
python supervisor-testing/test_supervisor_routing.py --test all
```

For CI, you may need to:
1. Pass authentication token via environment variable
2. Set AWS credentials via environment variables
3. Configure Azure AD service principal (instead of device code flow)

---

## Contributing

When adding new tests:
1. Follow the naming convention: `test_<feature_name>()`
2. Use `_record_result()` to record test outcomes
3. Include verbose details in the `details` parameter
4. Handle exceptions gracefully
5. Update this README with test description

---

## References

- Supervisor Agent Code: `agents/supervisor/strands_agent.py`
- FAQ Lambda: `lambda/faq_redshift_handler.py`
- QueryExec Lambda: `lambda/query_exec_redshift_handler.py`
- Test Scripts: `scripts/test_faq_flow.py`, `scripts/test_non_faq_flow.py`

