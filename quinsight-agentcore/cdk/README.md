# Quinstreet Supervisor CDK Deployment

This directory contains the AWS CDK (Python) stacks for deploying the Quinstreet Supervisor system to AWS Bedrock AgentCore.

The CDK app deploys three stacks:
1. **QuinstreetAgentCoreInfra** - Infrastructure (CodeBuild, ECR)
2. **QuinstreetAgentCoreRuntime** - Runtime (Supervisor Agent, FAQ Lambda, DynamoDB)
3. **QuinstreetAPI** - API Gateway (Standalone REST APIs)

## Prerequisites

1. **AWS Account**: Account ID `651706758254` (PTG-QuinStreet)
2. **AWS Region**: `us-west-2`
3. **Python 3.11+**: For CDK and dependencies
4. **AWS CLI**: Configured with appropriate credentials
5. **CDK CLI**: Installed globally (`npm install -g aws-cdk`)

## Quick Start

### Option 1: Using SSO (Recommended)

If you have AWS SSO configured:

```bash
# Login to AWS SSO
./sso-login.sh

# Deploy the stack
./deploy.sh
```

### Option 2: Using Environment Variables

If you have temporary AWS credentials:

```bash
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_SESSION_TOKEN="your-session-token"  # If using temporary credentials
export AWS_DEFAULT_REGION="us-west-2"

# Deploy the stack
./deploy.sh
```

### Option 3: Using AWS Profile

If you have an AWS profile configured:

```bash
export AWS_PROFILE="651706758254_quinstreet-poc-admin"
export AWS_DEFAULT_REGION="us-west-2"

# Deploy the stack
./deploy.sh
```

**Note:** The profile name `651706758254_quinstreet-poc-admin` matches the profile in your `~/.aws/credentials` file. If you're using SSO profiles, you may need to use `quinstreet-poc-admin` instead.

## Manual Deployment Steps

If you prefer to deploy manually:

```bash
# Navigate to project root
cd quinsight-agentcore

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies (includes CDK dependencies)
pip install -r requirements.txt

# Navigate to CDK directory
cd cdk

# Bootstrap CDK (first time only)
cdk bootstrap aws://651706758254/us-west-2

# Synthesize CloudFormation template
cdk synth

# Deploy all stacks
cdk deploy --all

# Or deploy specific stacks
cdk deploy QuinstreetAgentCoreInfra QuinstreetAgentCoreRuntime QuinstreetAPI
```

## Stack Resources

### QuinstreetAgentCoreInfra Stack
- **ECR Repository**: Stores Docker images for Supervisor agent
- **CodeBuild Project**: Builds and pushes Docker images
- **S3 Bucket**: For CodeBuild artifacts

### QuinstreetAgentCoreRuntime Stack
- **DynamoDB Table**: FAQ queries storage
- **FAQ Lambda Function**: Tool for Supervisor agent
- **Bedrock AgentCore Runtime**: Supervisor Agent with direct HTTPS endpoint
- **IAM Roles**: Permissions for Bedrock, Redshift, DynamoDB, CloudWatch Logs
- **CloudWatch Log Groups**: For agent and Lambda logs

### QuinstreetAPI Stack
- **API Gateway REST API**: Public REST endpoints
- **List Questions Lambda**: GET /questions endpoint

## Post-Deployment

After the stack is deployed, you'll need to create the Bedrock AgentCore runtime. The stack outputs will include instructions, or you can use:

```bash
# Get stack outputs (example for Runtime stack)
aws cloudformation describe-stacks \
  --stack-name QuinstreetAgentCoreRuntime \
  --region us-west-2 \
  --query 'Stacks[0].Outputs'

# Create AgentCore runtime (use values from outputs)
aws bedrock-agent create-runtime \
  --runtime-name queryexec-runtime \
  --image-uri <DockerImageUri-from-output> \
  --execution-role-arn <ExecutionRoleArn-from-output> \
  --region us-west-2
```

Or use the AWS Console:
https://console.aws.amazon.com/bedrock/home?region=us-west-2#/agentcore/runtimes

## Stack Outputs

After deployment, each stack provides outputs:

### QuinstreetAgentCoreInfra
- `ECRRepositoryUri`: ECR repository URI
- `CodeBuildProjectName`: CodeBuild project name

### QuinstreetAgentCoreRuntime
- `SupervisorEndpoint`: HTTPS endpoint for Supervisor Agent
- `AgentCoreRuntimeArn`: Bedrock AgentCore runtime ARN
- `FAQTableName`: DynamoDB table name
- `AgentCoreRoleArn`: IAM role ARN for runtime
- `FAQLambdaArn`: FAQ Lambda function ARN

### QuinstreetAPI
- `ApiEndpoint`: API Gateway endpoint URL
- `ListQuestionsEndpoint`: GET /questions endpoint URL

## Troubleshooting

### Expired AWS Credentials

If you see "expired AWS credentials" errors:

```bash
# For SSO
./sso-login.sh

# Or refresh your temporary credentials
export AWS_SESSION_TOKEN="new-token"
```

### CDK Bootstrap Required

If you see bootstrap errors:

```bash
cdk bootstrap aws://651706758254/us-west-2
```

### Docker Build Issues

If Docker image build fails:

1. Check that Docker is running: `docker ps`
2. Verify Dockerfile exists: `ls agents/queryexec/Dockerfile`
3. Check `.dockerignore` excludes unnecessary files

## Cleanup

To remove all resources:

```bash
# Destroy all stacks
cdk destroy --all

# Or destroy specific stacks
cdk destroy QuinstreetAgentCoreInfra QuinstreetAgentCoreRuntime QuinstreetAPI
```

Note: The ECR repository is set to RETAIN, so Docker images will remain even after stack deletion.

