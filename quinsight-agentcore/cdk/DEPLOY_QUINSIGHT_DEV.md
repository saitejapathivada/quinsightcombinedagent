# Deploy QueryExec Agent to QuinSight Dev Account (635442761850)

## Prerequisites

1. AWS Account: `635442761850` (QuinSight Dev)
2. AWS Region: `us-west-2`
3. Valid AWS credentials configured

## Step 1: Authenticate with AWS

Choose one of the following methods:

### Option A: SSO Login (Recommended)

```bash
# Login via SSO
aws sso login --profile quinstreet-dev

# Verify credentials
export AWS_PROFILE=quinstreet-dev
aws sts get-caller-identity

# Should show account: 635442761850
```

### Option B: Use Profile with Credentials

```bash
# Set profile
export AWS_PROFILE=635442761850_QuinSight_Dev_Permissions

# Verify credentials (may need to refresh if expired)
aws sts get-caller-identity
```

### Option C: Use Environment Variables

If you have fresh temporary credentials:

```bash
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_SESSION_TOKEN="your-session-token"
export AWS_DEFAULT_REGION="us-west-2"

# Verify
aws sts get-caller-identity
```

## Step 2: Deploy

Once authenticated:

```bash
cd quinsight-agentcore/cdk

# Run deployment script
./deploy.sh
```

The deployment script will:
1. Verify AWS credentials
2. Check Python and CDK CLI
3. Install CDK dependencies
4. Bootstrap CDK (if needed)
5. Deploy all stacks:
   - `QuinstreetAgentCoreInfra` (Infrastructure)
   - `QuinstreetAgentCoreRuntime` (Runtime - includes QueryExec Agent)
   - `QuinstreetAPI` (API Gateway)

## Step 3: Verify Deployment

After deployment, check the stack outputs for:
- `AgentCoreRuntimeArn` - Supervisor Agent Runtime ARN
- `SupervisorEndpoint` - HTTPS endpoint for the agent
- `FAQTableName` - DynamoDB table name
- `ApiEndpoint` - API Gateway endpoint

## Troubleshooting

### Credentials Expired

If you get "Token has expired":
```bash
# For SSO
aws sso login --profile quinstreet-dev

# Or refresh your credentials from AWS Console
```

### CDK Not Installed

```bash
npm install -g aws-cdk
```

### Bootstrap CDK

If bootstrap is needed:
```bash
cdk bootstrap aws://635442761850/us-west-2
```

