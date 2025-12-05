# Azure AD Integration Implementation Summary

## Overview

This document summarizes the Azure AD integration that has been implemented in the Quinsight AgentCore application. The implementation follows the pattern from the reference repository (`agentcore-identity`) and integrates Azure AD (Microsoft Entra ID) as the identity provider for JWT-based authentication.

## What Was Implemented

### 1. Configuration Updates

**File: `env/dev.json`**
- Added Azure AD configuration section with:
  - `tenant_id`: Azure AD tenant ID
  - `client_id`: Azure AD application (client) ID
  - `enabled`: Flag to enable/disable Azure AD authentication

### 2. CDK Infrastructure Updates

**File: `cdk/stacks/runtime_stack.py`**
- Added Azure AD configuration loading from `env/dev.json`
- Implemented conditional JWT authorizer configuration for AgentCore Runtime:
  - Azure AD discovery URL construction
  - API audience format (`api://{client-id}`)
  - JWT authorizer with allowed audiences (client ID and API audience)
- The authorizer is only added when Azure AD is enabled in configuration

### 3. Test Script

**File: `scripts/test_azure_ad_auth.py`**
- Python script to test Azure AD authentication
- Uses MSAL (Microsoft Authentication Library) for Python
- Implements device code flow for command-line authentication
- Authenticates with Azure AD and gets access token
- Calls AgentCore Runtime endpoint with JWT bearer token
- Supports both FAQ (`--question-id`) and natural language (`--question`) queries

**File: `env/dev.py`**
- Configuration helper module
- Functions to load Azure AD config
- Function to retrieve AgentCore Runtime ARN from CloudFormation

### 4. Documentation

**File: `AZURE_AD_INTEGRATION.md`**
- Complete setup guide
- Step-by-step instructions for Azure AD app registration
- Testing instructions
- Troubleshooting guide
- Security considerations

## How It Works

1. **Configuration**: Azure AD settings are loaded from `env/dev.json`
2. **Deployment**: CDK stack configures AgentCore Runtime with JWT authorizer:
   - Discovery URL points to Azure AD's OpenID Connect configuration
   - Allowed audiences include client ID and API audience
3. **Authentication**: Clients authenticate with Azure AD and receive JWT access tokens
4. **Validation**: AgentCore Runtime validates JWT tokens:
   - Fetches Azure AD's public keys from discovery URL
   - Validates token signature
   - Checks token expiration
   - Verifies audience claim
5. **Request Processing**: Validated requests are processed by the agent

## Key Features

- **Conditional Enablement**: Azure AD can be enabled/disabled via configuration
- **Token Validation**: Automatic JWT validation by AgentCore Runtime
- **Device Code Flow**: Test script uses device code flow (better for CLI)
- **Multiple Audience Support**: Accepts both client ID and API audience tokens
- **Discovery URL**: Uses Azure AD's standard OpenID Connect discovery endpoint

## Usage

### Enable Azure AD

1. Update `env/dev.json`:
```json
{
  "azure_ad": {
    "tenant_id": "your-tenant-id",
    "client_id": "your-client-id",
    "enabled": true
  }
}
```

2. Deploy the runtime stack:
```bash
cd cdk
cdk deploy QuinstreetAgentCoreRuntime
```

### Test Authentication

```bash
# Install test dependencies
pip install msal requests

# Run test script
python scripts/test_azure_ad_auth.py \
  --runtime-arn "arn:aws:bedrock-agentcore:..." \
  --question "test question"
```

## Configuration Reference

### Azure AD Settings

| Setting | Description | Example |
|---------|-------------|---------|
| `tenant_id` | Azure AD tenant (directory) ID | `31386ae4-e5c5-4956-80b9-3868597721b3` |
| `client_id` | Azure AD application (client) ID | `ec74655d-1971-452d-972f-51c27a9c1d0c` |
| `enabled` | Enable/disable Azure AD authentication | `true` or `false` |

### Runtime Configuration

When Azure AD is enabled, the runtime is configured with:
- **Discovery URL**: `https://login.microsoftonline.com/{tenant_id}/.well-known/openid-configuration`
- **Allowed Audiences**: 
  - Client ID (for ID tokens)
  - `api://{client_id}` (for access tokens)

## Differences from Reference Implementation

The reference implementation used a frontend with MSAL Browser library. This implementation:
- Provides a command-line test script instead of a frontend
- Uses MSAL Python with device code flow
- Maintains the same backend JWT authorizer configuration
- Follows the same Azure AD app registration pattern

## Next Steps

1. **Enable Azure AD**: Update configuration and deploy
2. **Test Authentication**: Use the test script to verify integration
3. **Frontend Integration**: When a frontend is built, integrate MSAL Browser library
4. **Group Authorization**: If needed, add group-based access control
5. **Token Refresh**: Implement token refresh in client applications

## Files Modified/Created

### Modified Files
- `env/dev.json` - Added Azure AD configuration
- `cdk/stacks/runtime_stack.py` - Added JWT authorizer configuration

### New Files
- `scripts/test_azure_ad_auth.py` - Azure AD authentication test script
- `env/dev.py` - Configuration helper module
- `AZURE_AD_INTEGRATION.md` - Integration guide
- `AZURE_AD_IMPLEMENTATION_SUMMARY.md` - This file

## Notes

- Azure AD must be enabled in configuration (`azure_ad.enabled: true`) for the authorizer to be configured
- The test script requires `msal` and `requests` Python packages
- AgentCore Runtime automatically validates JWT tokens - no manual validation needed in agent code
- Token validation uses Azure AD's public keys fetched from the discovery URL

