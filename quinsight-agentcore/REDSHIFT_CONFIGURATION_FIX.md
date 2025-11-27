# Redshift Configuration - Issue Found and Fixed

## Summary

The Redshift configuration details **were already present** in the codebase, but they were **not being passed** to the AgentCore runtime container where the QueryExec agent runs.

## Configuration Location

### ✅ Found: `env/dev.json`
```json
{
  "redshift": {
    "host": "quinsight-dev.c6v5dx0r0cci.us-west-2.redshift.amazonaws.com",
    "port": 5439,
    "user": "quinsightuser",
    "password": "Q3NiTSEkRlJhM2NRdVpOWUJJI1NCQ0RUb21UMXlWI3M=",  # Base64 encoded
    "password_encoded": true,
    "database": "quinsight"
  }
}
```

## The Problem

1. **FAQ Lambda** ✅ - Had Redshift environment variables (lines 381-385 in `runtime_stack.py`)
2. **AgentCore Runtime Container** ❌ - Missing Redshift environment variables

The QueryExec agent runs inside the AgentCore runtime container (Docker), but the container wasn't receiving the Redshift connection details, causing queries to fail with:
```
ValueError: Redshift connection details are missing from environment variables
```

## The Fix

Added Redshift environment variables to **all three runtime stacks**:

### 1. `runtime_stack.py` (V1)
```python
environment_variables={
    "FAQ_LAMBDA_ARN": faq_lambda.function_arn,
    "LOG_LEVEL": "INFO",
    "IMAGE_VERSION": f"v{source_hash}",
    # ✅ ADDED: Redshift configuration for QueryExec Agent
    "REDSHIFT_HOST": redshift_config.get("host", ""),
    "REDSHIFT_PORT": str(redshift_config.get("port", 5439)),
    "REDSHIFT_USER": redshift_config.get("user", ""),
    "REDSHIFT_PASSWORD": redshift_password,  # Decoded password
    "REDSHIFT_DATABASE": redshift_config.get("database", ""),
},
```

### 2. `runtime_stack_v2.py` (V2)
Same fix applied - added Redshift environment variables.

### 3. `runtime_stack_v3.py` (V3)
Same fix applied - added Redshift environment variables.

## How It Works

1. **Configuration Loading**: CDK stacks load `env/dev.json` at deployment time
2. **Password Decoding**: Base64-encoded password is decoded before use
3. **Environment Variables**: Redshift config is passed to:
   - ✅ FAQ Lambda (already working)
   - ✅ AgentCore Runtime Container (now fixed)

## Redshift Connection Details

From `env/dev.json`:
- **Host**: `quinsight-dev.c6v5dx0r0cci.us-west-2.redshift.amazonaws.com`
- **Port**: `5439`
- **User**: `quinsightuser`
- **Database**: `quinsight`
- **Password**: Base64 encoded (decoded at runtime)

## Files Modified

1. ✅ `cdk/stacks/runtime_stack.py` - Added Redshift env vars to V1 runtime
2. ✅ `cdk/stacks/runtime_stack_v2.py` - Added Redshift env vars to V2 runtime
3. ✅ `cdk/stacks/runtime_stack_v3.py` - Added Redshift env vars to V3 runtime

## Next Steps

1. **Deploy the updated stacks**:
   ```bash
   cd cdk
   cdk deploy QuinstreetAgentCoreRuntime
   # Or for v2/v3:
   cdk deploy QuinstreetAgentCoreRuntimeV2
   cdk deploy QuinstreetAgentCoreRuntimeV3
   ```

2. **Verify environment variables** are set in the AgentCore runtime:
   - Check CloudFormation stack outputs
   - Verify in AWS Console: Bedrock AgentCore → Runtimes → Environment Variables

3. **Test QueryExec Agent**:
   ```json
   {
     "question": "Show me top 10 vendors by revenue"
   }
   ```

## Verification

After deployment, the QueryExec agent should now be able to:
- ✅ Read Redshift connection details from environment variables
- ✅ Connect to Redshift cluster
- ✅ Execute SQL queries generated from natural language questions
- ✅ Return query results

## Notes

- The password in `env/dev.json` is Base64 encoded for security
- The CDK stack automatically decodes it before setting as environment variable
- All three runtime versions (v1, v2, v3) now have Redshift configuration
- The configuration is loaded from `env/dev.json` at CDK deployment time

