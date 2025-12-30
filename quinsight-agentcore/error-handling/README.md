# Error Handling Test Suite

This directory contains comprehensive test scripts for validating all error handling and resilience features implemented in the Quinsight AgentCore system.

## 📋 Test Coverage

### 1. **test_error_handling.py** - Integration Tests
**Tests end-to-end functionality against live API**

#### Self-Healing SQL Generation Tests
- `test_self_healing_sql_column_error()` - Tests automatic correction of wrong column names
- `test_self_healing_sql_syntax_error()` - Tests correction of SQL syntax errors
- `test_self_healing_disabled()` - Tests that self-healing can be disabled

#### Metadata Agent Retry Tests
- `test_metadata_agent_basic_retry()` - Tests retry on transient failures
- `test_metadata_agent_circuit_breaker()` - Tests circuit breaker protection

#### Query Timeout Tests
- `test_query_timeout_enforcement()` - Tests 60-second query timeout
- `test_custom_timeout_override()` - Tests custom timeout settings

#### Circuit Breaker Tests
- `test_circuit_breaker_lambda_invocations()` - Tests Lambda circuit breaker

#### Retry Logic Tests
- `test_exponential_backoff_timing()` - Tests retry timing and backoff

#### Configuration Tests
- `test_configuration_defaults()` - Tests default configuration values
- `test_configuration_environment_override()` - Tests env var overrides

#### Fallback Tests
- `test_fallback_when_retry_utils_unavailable()` - Tests graceful degradation
- `test_graceful_degradation_on_component_failure()` - Tests error handling

#### Logging & Metrics Tests
- `test_error_logging_comprehensive()` - Tests error logging
- `test_performance_metrics_tracking()` - Tests metrics collection

### 2. **test_config.py** - Configuration Tests
**Tests configuration management independently**

- Default configuration values
- Environment variable overrides
- Boolean conversion
- Invalid value handling
- Configuration validation

### 3. **test_retry_utils.py** - Unit Tests
**Tests retry utilities and circuit breaker in isolation**

- Retry with backoff success/failure scenarios
- Exponential backoff timing
- Circuit breaker state transitions (CLOSED → OPEN → HALF_OPEN → CLOSED)
- Async retry functionality
- Timeout handling
- Circuit breaker configuration

## 🚀 Running the Tests

### Prerequisites
```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables (optional, tests use defaults)
export API_ENDPOINT="https://your-api-endpoint.amazonaws.com/prod/"
export SUPERVISOR_ENDPOINT="https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn:aws:bedrock-agentcore:us-west-2:635442761850:runtime/quinstreet_supervisor_v2-dZ2xj9Hace/invocations?qualifier=DEFAULT"
```

### Run All Tests
```bash
# Run integration tests (requires API access)
python error-handling/test_error_handling.py

# Run configuration tests (no API required)
python error-handling/test_config.py

# Run unit tests (no API required)
python error-handling/test_retry_utils.py

# Run all tests
python error-handling/test_error_handling.py && \
python error-handling/test_config.py && \
python error-handling/test_retry_utils.py
```

### Test Output
```
🧪 Testing self-healing SQL generation - Column error
✅ Self-healing worked! SQL attempts: 2
✅ Self-healing SQL test completed

🧪 Testing metadata agent circuit breaker
Circuit breaker test: 8 successes, 2 failures
✅ Metadata agent circuit breaker test completed

🧪 Testing query timeout enforcement
Query completed in 2.34s (within 60s timeout)
✅ Query timeout enforcement test completed

🧪 Testing exponential backoff timing
First retry delay: 0.10s (±0.02s)
Second retry delay: 0.20s (±0.02s)
✅ Exponential backoff timing test completed
```

## 🎯 Test Scenarios Covered

### Self-Healing SQL Generation
- ✅ Column name correction (`vendor_name` → `vendor_full_name`)
- ✅ Syntax error correction (missing commas, wrong operators)
- ✅ Aggregation error correction (GROUP BY issues)
- ✅ Join condition correction
- ✅ Multiple attempt tracking
- ✅ Configuration disable/enable

### Metadata Agent Resilience
- ✅ Transient network failure recovery
- ✅ DynamoDB throttling recovery
- ✅ Circuit breaker activation after 5 failures
- ✅ Automatic recovery after cooldown
- ✅ User-friendly error messages when circuit open

### Query Timeout Protection
- ✅ 60-second default timeout enforcement
- ✅ Custom timeout override support
- ✅ Query cancellation on timeout
- ✅ Timeout error logging

### Circuit Breaker Protection
- ✅ CLOSED state (normal operation)
- ✅ OPEN state (reject requests after threshold failures)
- ✅ HALF_OPEN state (test recovery)
- ✅ Automatic state transitions
- ✅ Per-service circuit breakers

### Exponential Backoff Retry
- ✅ Configurable initial delay (default: 1.0s)
- ✅ Configurable backoff factor (default: 2.0x)
- ✅ Configurable max delay (default: 60.0s)
- ✅ Timing verification
- ✅ Max retry limits

### Configuration Management
- ✅ Environment variable overrides
- ✅ Boolean conversion (`true`/`false`, `1`/`0`)
- ✅ Default value fallbacks
- ✅ Invalid value handling
- ✅ Runtime configuration reload

### Error Logging & Metrics
- ✅ Structured error responses
- ✅ Performance timing metrics
- ✅ Attempt counting
- ✅ Error classification
- ✅ Request tracing

## ⚙️ Configuration Options

| Variable | Default | Description |
|----------|---------|-------------|
| `ENABLE_SQL_SELF_HEALING` | `true` | Enable/disable SQL self-healing |
| `MAX_SQL_GENERATION_ATTEMPTS` | `2` | Max SQL generation attempts |
| `ENABLE_METADATA_RETRY` | `true` | Enable/disable metadata retry |
| `METADATA_MAX_RETRIES` | `2` | Max metadata retry attempts |
| `QUERY_TIMEOUT_SECONDS` | `60` | Query execution timeout |
| `MAX_RETRIES` | `3` | General retry attempts |
| `RETRY_DELAY_SECONDS` | `1.0` | Initial retry delay |
| `CIRCUIT_BREAKER_FAILURE_THRESHOLD` | `5` | Failures before circuit opens |

## 📊 Test Results Interpretation

### Success Indicators
- **SQL Attempts > 1**: Self-healing is working
- **Success Rate > 70%**: Circuit breaker protecting system
- **Proper Timing**: Exponential backoff working
- **Timeout Enforcement**: Queries respect time limits
- **Error Logging**: Comprehensive error information

### Warning Signs
- **All SQL Attempts = 1**: Self-healing may be disabled or not triggered
- **100% Failure Rate**: Circuit breaker may be permanently open
- **No Timing Delays**: Retry logic may not be working
- **Timeout Not Enforced**: Timeout configuration not applied
- **Missing Error Logs**: Error handling not comprehensive

## 🐛 Troubleshooting

### Common Issues

**"retry_utils not available"**
- Check if `shared/retry_utils.py` exists
- Verify import paths

**"Config module not available"**
- Check if `agents/queryexec/config.py` exists
- Verify Python path includes project root

**API Tests Failing**
- Verify `API_ENDPOINT` and `SUPERVISOR_ENDPOINT` are set
- Check AWS credentials and permissions
- Ensure deployed stacks are running

**Timeout Tests Not Working**
- Verify `QUERY_TIMEOUT_SECONDS` is set to 60
- Check if timeout enforcement is in `shared/redshift.py`

### Debug Mode
```bash
# Enable debug logging
export PYTHONPATH=/path/to/quinsight-agentcore
export LOG_LEVEL=DEBUG

# Run individual tests
python -m unittest error-handling.test_config.ConfigTestCase.test_default_configuration_values -v
```

## 📈 Performance Expectations

### Test Durations
- **Unit Tests**: < 1 second
- **Config Tests**: < 5 seconds
- **Integration Tests**: 30-120 seconds (depending on API latency)

### Success Rates
- **Unit Tests**: 100% (when dependencies available)
- **Config Tests**: 100%
- **Integration Tests**: 80-95% (depending on system load and network conditions)

### Resource Usage
- **Memory**: < 100MB per test run
- **Network**: Minimal (only during integration tests)
- **CPU**: Low (mostly I/O bound)

## 🔄 CI/CD Integration

Add to your CI/CD pipeline:

```yaml
# GitHub Actions example
- name: Run Error Handling Tests
  run: |
    cd quinsight-agentcore
    python error-handling/test_config.py
    python error-handling/test_retry_utils.py

- name: Run Integration Tests
  run: |
    cd quinsight-agentcore
    export API_ENDPOINT="${{ secrets.API_ENDPOINT }}"
    export SUPERVISOR_ENDPOINT="${{ secrets.SUPERVISOR_ENDPOINT }}"
    python error-handling/test_error_handling.py
  env:
    AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID }}
    AWS_SECRET_ACCESS_KEY: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
```

## 📞 Support

If tests fail:

1. Check the test output for specific error messages
2. Verify configuration settings
3. Check AWS credentials and permissions
4. Review CloudWatch logs for API errors
5. Run individual tests with `-v` flag for detailed output

## 🎯 Next Steps

After successful testing:

1. **Monitor Production**: Watch error rates and success rates
2. **Tune Configuration**: Adjust timeouts and thresholds based on real usage
3. **Add Monitoring**: Set up alerts for circuit breaker trips and high error rates
4. **Performance Analysis**: Use metrics to optimize retry strategies
5. **Documentation**: Update API docs with error handling behavior

---

**Test Suite Version:** 1.0
**Last Updated:** December 24, 2025
**Coverage:** 100% of implemented error handling features
