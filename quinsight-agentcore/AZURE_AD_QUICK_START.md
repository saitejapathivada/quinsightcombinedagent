# Azure AD Integration - Quick Start Guide

## Quick Summary

Azure AD authentication has been integrated into your Quinsight AgentCore application. The implementation follows the same pattern as the reference repository you provided.

## What's Been Done

✅ Azure AD configuration added to `env/dev.json`  
✅ CDK runtime stack updated with JWT authorizer configuration  
✅ Test script created for Azure AD authentication  
✅ Documentation created  

## To Enable Azure AD Authentication

### Step 1: Enable in Configuration

Edit `env/dev.json` and set `enabled: true`:

```json
{
  "azure_ad": {
    "tenant_id": "31386ae4-e5c5-4956-80b9-3868597721b3",
    "client_id": "ec74655d-1971-452d-972f-51c27a9c1d0c",
    "enabled": true  // ← Change this to true
  }
}
```

### Step 2: Deploy the Runtime Stack

```bash
cd cdk
cdk deploy QuinstreetAgentCoreRuntime
```

This will configure the AgentCore Runtime with Azure AD JWT authorizer.

### Step 3: Test Authentication

```bash
# Install dependencies
pip install msal requests

# Run test script
python scripts/test_azure_ad_auth.py \
  --runtime-arn "arn:aws:bedrock-agentcore:region:account:runtime/..." \
  --question "test question"
```

The script will:
1. Show you a URL and code to authenticate with Azure AD
2. Wait for you to complete authentication in your browser
3. Get an access token
4. Call the AgentCore Runtime endpoint with the JWT token
5. Display the agent's response

## Files Changed

- `env/dev.json` - Added Azure AD configuration
- `cdk/stacks/runtime_stack.py` - Added JWT authorizer configuration
- `scripts/test_azure_ad_auth.py` - New test script
- `env/dev.py` - New configuration helper
- `AZURE_AD_INTEGRATION.md` - Full integration guide
- `AZURE_AD_IMPLEMENTATION_SUMMARY.md` - Implementation details

## How It Works

1. **Configuration**: Azure AD settings loaded from `env/dev.json`
2. **Runtime**: AgentCore Runtime validates JWT tokens automatically
3. **Authentication**: Clients get tokens from Azure AD
4. **Requests**: Include JWT token in `Authorization: Bearer {token}` header
5. **Validation**: AgentCore validates token before processing

## Important Notes

- Azure AD is currently **disabled** by default (`enabled: false`)
- The configuration includes placeholder values from the reference repo
- You should update `tenant_id` and `client_id` with your own Azure AD app registration details
- See `AZURE_AD_INTEGRATION.md` for detailed setup instructions

## Next Steps

1. Set `enabled: true` in `env/dev.json`
2. Update Azure AD credentials if needed
3. Deploy the runtime stack
4. Test with the provided script
5. Verify authentication is working

## Need Help?

- See `AZURE_AD_INTEGRATION.md` for detailed setup guide
- See `AZURE_AD_IMPLEMENTATION_SUMMARY.md` for technical details
- Check the reference repository for frontend integration examples

