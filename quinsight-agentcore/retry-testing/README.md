# Retry Logic Testing Suite

This folder contains comprehensive tests for verifying retry logic across all components of the quinsight-agentcore system.

## Test Files

### Core Test Files

1. **`test_all_retry_components.py`** - Main test suite for all retry components
   - Lambda invocation retry
   - QueryExec Lambda retry
   - Metadata agent retry
   - Redshift manual retry
   - Circuit breaker integration
   - Retry logs verification

2. **`test_retry_logic.py`** - Basic retry logic verification tests
   - Lambda retry with non-200 status codes
   - Lambda retry with 200 status codes (should succeed)
   - QueryExec Lambda retry with errors
   - Retry logs appearance

### Specialized Test Files

3. **`test_lambda_invocation_retry.py`** - Detailed Lambda invocation retry tests
   - Status code validation
   - Error payload parsing
   - Circuit breaker integration
   - Exponential backoff verification

4. **`test_queryexec_retry.py`** - QueryExec Lambda retry tests
   - Application-level error handling
   - Status code checks
   - Error message extraction
   - Success path verification

5. **`test_metadata_agent_retry.py`** - Metadata agent retry tests
   - Retry configuration
   - Circuit breaker integration
   - Error handling

6. **`test_sql_self_healing.py`** - Self-healing SQL generation tests
   - SQL generation retry loop
   - Error feedback mechanism
   - Query execution retry with error feedback
   - Max attempts verification

7. **`test_circuit_breaker.py`** - Circuit breaker pattern tests
   - State transitions (CLOSED → OPEN → HALF_OPEN)
   - Failure threshold
   - Recovery timeout
   - Integration with retry logic

8. **`test_redshift_retry.py`** - Redshift manual retry tests
   - ResourceNotFoundException handling
   - Manual retry loop verification
   - Backoff mechanism

9. **`test_end_to_end_retry.py`** - End-to-end retry integration tests
   - Full pipeline retry scenarios
   - Multiple component failures
   - Success path verification

10. **`test_retry_config.py`** - Configuration and settings tests
    - Retry configuration loading
    - Environment variable overrides
    - Default values verification

11. **`test_retry_utils.py`** - Retry utility functions tests
    - `retry_with_backoff` decorator
    - `retry_async_with_backoff` decorator
    - Exception handling
    - Retry callback functions

## Running Tests

### Run All Tests

```bash
cd quinsight-agentcore/retry-testing
python3 test_all_retry_components.py
```

### Run Specific Test File

```bash
python3 test_lambda_invocation_retry.py
python3 test_sql_self_healing.py
python3 test_circuit_breaker.py
```

### Run with Detailed Logging

```bash
python3 test_all_retry_components.py 2>&1 | tee test_output.log
```

## Test Coverage

### Components Tested

1. **Lambda Invocation Retry** (`_invoke_lambda_with_retry`)
   - ✅ Non-200 status code handling
   - ✅ Error payload parsing
   - ✅ Retry loop execution
   - ✅ Circuit breaker integration

2. **QueryExec Lambda Retry** (`execute_query_via_lambda`)
   - ✅ Status code validation
   - ✅ Application-level error detection
   - ✅ Error message extraction
   - ✅ Success path

3. **Metadata Agent Retry** (`_invoke_metadata_agent_with_retry`)
   - ✅ Retry configuration
   - ✅ Circuit breaker integration
   - ✅ Error handling

4. **Self-Healing SQL Generation** (`process_query`)
   - ✅ SQL generation retry loop
   - ✅ Error feedback mechanism
   - ✅ Query execution retry with error feedback
   - ✅ Max attempts configuration

5. **Circuit Breaker**
   - ✅ State management
   - ✅ Failure threshold
   - ✅ Recovery timeout
   - ✅ Integration with retry logic

6. **Redshift Manual Retry**
   - ✅ ResourceNotFoundException handling
   - ✅ Manual retry loop
   - ✅ Backoff mechanism

## Test Scenarios

### Success Scenarios
- First attempt succeeds
- Retry succeeds after initial failure
- Circuit breaker allows retry when CLOSED

### Failure Scenarios
- All retry attempts exhausted
- Circuit breaker OPEN prevents retries
- Permanent failures (non-retryable errors)

### Edge Cases
- Empty error messages
- Malformed error payloads
- Concurrent retry attempts
- Configuration edge cases

## Expected Output

Successful test runs should show:
- ✅ PASS for each component test
- Retry attempt logs (e.g., "Retry attempt 1/3 for ...")
- Detailed error messages
- Test summary with pass/fail counts

## Configuration

Tests use mock objects to avoid actual AWS API calls. Configuration is loaded from:
- `agents.queryexec.config.Config`
- `shared.retry_utils` default values
- Environment variables (when applicable)

## Dependencies

- `unittest.mock` - For mocking AWS services
- `logging` - For test output
- `json` - For parsing test data
- All retry utilities from `shared.retry_utils`
- Component modules from `agents.*`

## Notes

- All tests use mocked AWS services (no real API calls)
- Tests verify retry logic behavior, not actual AWS service behavior
- Logs are captured to verify retry attempts are logged correctly
- Circuit breaker tests verify state transitions

