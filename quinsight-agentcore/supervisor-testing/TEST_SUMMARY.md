# Test Suite Summary

## Created Files

1. **`test_supervisor_routing.py`** - Main comprehensive test script
   - Tests Supervisor Agent endpoint accessibility
   - Tests authentication and authorization
   - Tests FAQ path routing (question_id)
   - Tests Non-FAQ path routing (question)
   - Tests invalid request handling
   - Tests streaming responses
   - Tests role-based routing

2. **`README.md`** - Comprehensive documentation
   - Usage instructions
   - Test descriptions
   - Troubleshooting guide
   - Architecture verification

3. **`run_tests.sh`** - Quick test runner script
   - Handles dependencies check
   - Provides easy command-line interface

4. **`__init__.py`** - Python package marker

## Test Coverage

### ✅ Endpoint Accessibility
- Verifies Supervisor Agent endpoint can be discovered from CloudFormation
- Verifies endpoint is accessible via HTTPS

### ✅ Authentication & Authorization
- Verifies authentication is required
- Tests Azure AD JWT token validation
- Tests role-based access control (RBAC)

### ✅ FAQ Path Routing
- Tests routing with `question_id` parameter
- Verifies FAQ Lambda is invoked
- Verifies SQL is retrieved from DynamoDB
- Verifies query execution on Redshift
- Verifies response structure (`query`, `data`, `visualization`)

### ✅ Non-FAQ Path Routing
- Tests routing with `question` parameter
- Verifies Metadata Agent is invoked
- Verifies grounding payload generation
- Verifies QueryExec Agent is invoked
- Verifies SQL generation and authorization
- Verifies query execution
- Verifies response structure

### ✅ Error Handling
- Tests invalid requests (neither question_id nor question)
- Verifies graceful error responses

### ✅ Streaming Responses
- Verifies multiple events are streamed
- Verifies pipeline progress events
- Verifies final response is included

### ✅ Role-Based Routing
- Tests different roles (Personal Loans, Credit)
- Verifies role-based metadata instructions

## How to Run

### Quick Start
```bash
# Run all tests
python3 supervisor-testing/test_supervisor_routing.py

# Run with verbose output
python3 supervisor-testing/test_supervisor_routing.py --verbose

# Run specific test
python3 supervisor-testing/test_supervisor_routing.py --test faq
python3 supervisor-testing/test_supervisor_routing.py --test non-faq
```

### Using Shell Script
```bash
# Run all tests
./supervisor-testing/run_tests.sh

# Run with verbose output
./supervisor-testing/run_tests.sh --verbose

# Run specific test
./supervisor-testing/run_tests.sh --test faq
```

## Expected Results

When running the test suite, you should see:

1. **Setup Phase**:
   - Location of Supervisor Agent endpoint from CloudFormation
   - Azure AD authentication (device code flow if needed)

2. **Test Execution**:
   - Each test runs and displays status (PASS/FAIL/SKIP/ERROR)
   - Duration for each test
   - Details (if verbose mode)

3. **Summary**:
   - Total tests run
   - Passed/Failed/Errors/Skipped counts
   - Total duration
   - Failed test details

## Architecture Verification

The test suite verifies this architecture:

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

## Key Findings

The test suite verifies that:
- ✅ **Supervisor Agent IS the entry point** - All requests go through it
- ✅ **Routing works correctly** - FAQ vs Non-FAQ paths are differentiated
- ✅ **Agent orchestration works** - Specialized agents are invoked correctly
- ✅ **Responses are unified** - Single response format regardless of path
- ✅ **Streaming works** - Progress events and final response streamed correctly

## Next Steps

1. **Run the tests** to verify your deployment:
   ```bash
   python3 supervisor-testing/test_supervisor_routing.py --verbose
   ```

2. **Check test results** - If any tests fail, review the error messages

3. **Review logs** - Check CloudWatch logs for Supervisor Agent for detailed execution flow

4. **Verify Langfuse traces** - Check Langfuse for distributed tracing of requests

## Dependencies

- `requests` - HTTP client
- `boto3` - AWS SDK
- `msal` - Azure AD authentication

Install with:
```bash
pip install requests boto3 msal
```

