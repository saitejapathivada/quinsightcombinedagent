# Azure AD Integration Guide

This document describes how to integrate Azure AD (Microsoft Entra ID) authentication with the Quinsight AgentCore application.

## Overview

The integration uses Azure AD as the identity provider with JWT token-based authentication. The AgentCore Runtime validates JWT tokens from Azure AD before processing requests.

## Architecture

1. **Client Authentication**: Client authenticates with Azure AD and receives a JWT access token
2. **Token Validation**: AgentCore Runtime validates the JWT token using Azure AD's public keys
3. **Request Processing**: Validated requests are processed by the agent with user context

## Prerequisites

- Azure AD tenant with admin access
- Azure AD app registration created
- AgentCore Runtime deployed (or ready to deploy)

## Setup Steps

### 1. Register Application in Azure AD

1. Navigate to [Azure Portal](https://portal.azure.com/)
2. Go to **Azure Active Directory** > **App registrations** > **New registration**
3. Configure:
   - **Name**: Quinsight AgentCore (or your preferred name)
   - **Supported account types**: Your organization's directory only (or as needed)
   - **Platform type**: Single-page application (SPA) - for web apps, or Mobile and desktop applications - for command-line scripts
4. Note the **Application (client) ID** and **Directory (tenant) ID**

### 2. Configure API Permissions

1. In your app registration, go to **API permissions**
2. Click **Add a permission** > **APIs my organization uses**
3. Find and select your API (or create a custom API scope)
4. Add permission: `Quinstreet.Read` (or your custom scope)
5. Grant admin consent if required

### 3. Configure Token Settings

1. In app registration, go to **Token configuration**
2. Click **Add optional claim**
3. Add **Groups** claim (if you need group-based authorization)
4. Configure groups to appear as **Object IDs** (not group names)

### 4. Update Configuration

Update `env/dev.json` with your Azure AD settings:

```json
{
  "azure_ad": {
    "tenant_id": "your-tenant-id-here",
    "client_id": "your-client-id-here",
    "enabled": true
  }
}
```

### 5. Deploy Infrastructure

Deploy the CDK stack with Azure AD enabled:

```bash
cd cdk
cdk deploy QuinstreetAgentCoreRuntime
```

The stack will automatically configure the AgentCore Runtime with JWT authorizer using:
- Discovery URL: `https://login.microsoftonline.com/{tenant-id}/.well-known/openid-configuration`
- Allowed Audience: Client ID and API audience (`api://{client-id}`)

## Testing Authentication

### Using the Test Script

A Python test script is provided to verify Azure AD authentication:

```bash
# Install dependencies
pip install msal requests

# Run test script
python scripts/test_azure_ad_auth.py \
  --runtime-arn "arn:aws:bedrock-agentcore:region:account:runtime/..." \
  --question "Show me top 10 vendors by revenue"
```

The script will:
1. Authenticate with Azure AD using device code flow
2. Get an access token
3. Call the AgentCore Runtime endpoint with the JWT token
4. Display the agent's response

### Manual Testing

You can also test manually using curl or any HTTP client:

```bash
# 1. Get access token from Azure AD (using MSAL or Azure CLI)
TOKEN="your-access-token-here"

# 2. Call AgentCore Runtime
curl -X POST \
  "https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/{runtime-arn}/invocations?qualifier=DEFAULT" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Show me top 10 vendors by revenue"
  }'
```

## Agent Context

When Azure AD authentication is enabled, the AgentCore Identity feature automatically:
- Validates the JWT token signature
- Extracts user claims from the token
- Passes user information to the agent handler

The agent can access user information from the request context (if supported by BedrockAgentCoreApp).

## Troubleshooting

### Authentication Failures

**Error: "Token validation failed"**
- Verify tenant ID and client ID in configuration
- Check that the discovery URL is accessible
- Ensure token audience matches configured client ID or API audience

**Error: "Invalid audience"**
- Verify the token's `aud` claim matches either:
  - Client ID (for ID tokens)
  - API audience `api://{client-id}` (for access tokens)
- Check Azure AD app registration API permissions

**Error: "Token expired"**
- Access tokens typically expire after 1 hour
- Implement token refresh in your client application

### Configuration Issues

**Azure AD not enabled**
- Set `azure_ad.enabled` to `true` in `env/dev.json`
- Ensure `tenant_id` and `client_id` are configured

**Runtime ARN not found**
- Verify the runtime stack is deployed
- Check CloudFormation outputs for `AgentCoreRuntimeArn`
- Or provide `--runtime-arn` argument to test script

## Security Considerations

1. **Token Storage**: Store tokens securely (session storage, secure cookies)
2. **HTTPS Only**: All communication must use HTTPS
3. **Token Expiration**: Implement token refresh logic
4. **Audience Validation**: AgentCore validates token audience automatically
5. **Signature Verification**: AgentCore validates token signature using Azure AD's public keys

## Reference

- [Azure AD Documentation](https://docs.microsoft.com/en-us/azure/active-directory/)
- [MSAL Python Documentation](https://msal-python.readthedocs.io/)
- [AgentCore Documentation](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore.html)

## Next Steps

- Implement token refresh in client applications
- Add group-based authorization (if needed)
- Configure custom API scopes for fine-grained permissions
- Integrate with frontend application (when available)

