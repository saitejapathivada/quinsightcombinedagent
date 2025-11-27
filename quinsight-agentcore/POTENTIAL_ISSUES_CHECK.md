# Potential Issues Check - QueryExec Agent

## ✅ Fixed Issues

1. **Redshift Environment Variables** ✅
   - Added to AgentCore runtime environment variables in all three stacks
   - Configuration loaded from `env/dev.json`

2. **Supervisor Prompt** ✅
   - Updated with clear instructions on how to call `query_exec_agent_tool`
   - Added examples and workflow guidance

3. **Empty Metadata Context Handling** ✅
   - QueryExec agent now handles missing `allowed_tables` gracefully
   - Provides guidance to infer tables from question

## ⚠️ Potential Issue: Network Configuration

### Issue: AgentCore Runtime Network Mode vs Redshift Access

**Current Configuration:**
- **AgentCore Runtime**: `network_mode='PUBLIC'` (line 562 in runtime_stack.py)
- **Redshift**: Likely in VPC (based on VPC config in `env/dev.json`)
- **FAQ Lambda**: Configured with VPC access (lines 388-390)

**Potential Problem:**
If Redshift cluster is in a VPC and requires VPC access, the AgentCore runtime container (running in PUBLIC mode) may not be able to connect to it.

**FAQ Lambda vs AgentCore Runtime:**
- ✅ **FAQ Lambda**: Has VPC configuration, can access Redshift in VPC
- ❓ **AgentCore Runtime**: PUBLIC mode - may not access VPC resources

### Solutions:

**Option 1: Verify Redshift Network Configuration**
- Check if Redshift cluster allows public access
- If Redshift is publicly accessible, current configuration is fine

**Option 2: Configure AgentCore Runtime for VPC Access** (if needed)
- Change `network_mode` from `'PUBLIC'` to `'VPC'`
- Add VPC configuration similar to FAQ Lambda
- Requires security group configuration for Redshift access

**Option 3: Use Redshift Data API** (alternative)
- Use AWS Redshift Data API instead of direct connection
- Works from public network without VPC configuration
- Requires IAM permissions instead of direct network access

## 🔍 Verification Checklist

### Before Deployment:
- [ ] Verify Redshift cluster network configuration (public vs VPC-only)
- [ ] Check if Redshift security group allows connections from AgentCore runtime
- [ ] Verify Redshift cluster is accessible from public internet (if using PUBLIC mode)

### After Deployment:
- [ ] Test QueryExec agent with a simple question
- [ ] Check CloudWatch logs for connection errors
- [ ] Verify environment variables are set in AgentCore runtime
- [ ] Test Redshift connection from AgentCore container

## 📋 Code Flow Verification

### ✅ Supervisor Agent → QueryExec Agent
1. User sends: `{"question": "Show me top 10 vendors"}`
2. Supervisor agent receives question (line 404 in strands_agent.py)
3. Supervisor agent calls `supervisor_agent(question)` (line 411)
4. Supervisor agent (LLM) decides to use `query_exec_agent_tool` based on prompt
5. `query_exec_agent_tool` is called with user_question
6. QueryExec agent generates SQL, authorizes, and executes

### ✅ Environment Variables Flow
1. CDK stack loads `env/dev.json` (line 54-56)
2. Redshift config extracted (line 58)
3. Password decoded (line 62-67)
4. Environment variables set in AgentCore runtime (lines 570-574)
5. QueryExec agent reads from `os.getenv()` in `shared/redshift.py` (lines 37-41)

### ✅ Import Chain
1. `agents/supervisor/strands_agent.py` imports `query_exec_agent_tool` (line 41)
2. `agents/queryexec/__init__.py` exports `query_exec_agent_tool` (line 27)
3. `agents/queryexec/tool.py` defines the tool function
4. All imports verified ✅

## 🧪 Testing Recommendations

### 1. Test Environment Variables
```python
# In AgentCore container, verify env vars are set
import os
print(os.getenv("REDSHIFT_HOST"))
print(os.getenv("REDSHIFT_USER"))
print(os.getenv("REDSHIFT_DATABASE"))
```

### 2. Test Redshift Connection
```python
# Test connection from AgentCore container
from shared.redshift import execute_query
try:
    results = execute_query("SELECT 1 as test")
    print("✅ Connection successful")
except Exception as e:
    print(f"❌ Connection failed: {e}")
```

### 3. Test QueryExec Agent
```json
{
  "question": "Show me top 10 vendors by revenue"
}
```

## 📝 Summary

**Fixed:**
- ✅ Redshift environment variables added to AgentCore runtime
- ✅ Supervisor prompt updated
- ✅ Empty metadata context handling improved

**Needs Verification:**
- ⚠️ Network configuration (PUBLIC vs VPC access to Redshift)
- ⚠️ Redshift security group rules
- ⚠️ Actual connectivity after deployment

**Action Items:**
1. Deploy updated stacks
2. Verify environment variables in AgentCore runtime
3. Test Redshift connection from container
4. If connection fails, check network configuration and security groups

