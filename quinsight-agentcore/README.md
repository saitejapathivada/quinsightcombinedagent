# Quinstreet Supervisor with AgentCore

**AI-powered Supervisor Agent for data analytics using AWS Bedrock AgentCore**

Multi-agent system with Supervisor orchestration for FAQ and custom analytics queries.

Based on [AWS AgentCore Sample](https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp)

---

## Architecture

### New Flow (Supervisor-based)

```
User Request (POST /supervisor)
  ↓
API Gateway (Cognito Auth)
  ↓
Proxy Lambda
  ↓
Supervisor AgentCore Runtime (HTTPS)
  ↓
Supervisor Agent (Strands Agent + Claude 3.5 Sonnet)
  ├─ FAQ Path (if question_id provided)
  │   └─ @tool fetch_faq_data() → FAQ Lambda → DynamoDB + Redshift
  └─ Custom Path (if question provided) [Future]
      └─ Route to specialized agents
```

### Request Format

**FAQ Path:**
```json
{
  "question_id": "faq_001",
  "question": null
}
```

**Custom Question Path (Future):**
```json
{
  "question_id": null,
  "question": "What is our revenue trend over the last 6 months?"
}
```

---

## Components

### 1. Supervisor Agent (`agents/supervisor/`)
- Entry point for all user interactions
- Routes to FAQ or custom paths
- Uses Strands Agent framework
- Claude 3.5 Sonnet model
- ARM64 Docker container

### 2. FAQ Lambda (`lambda/faq_redshift_handler.py`)
- Tool for Supervisor agent
- Fetches SQL from DynamoDB
- Executes on Redshift Serverless
- Returns results to agent

### 3. Specialized Agents (Existing)
- **Viz Agent** (`agents/viz/`): Visualization generation
- **Metadata Agent** (`agents/metadata/`): Schema discovery
- **QueryExec Agent** (`agents/queryexec/`): SQL execution

### 4. CDK Infrastructure (`cdk/`)
Two-stack pattern following AWS best practices:
- **Infra Stack**: CodeBuild + ECR
- **Runtime Stack**: AgentCore + Lambda + DynamoDB + API Gateway
- **Auth Stack**: (To be added later - Cognito)

---

## Quick Start

### Prerequisites

- AWS CLI configured
- Python 3.12+
- Node.js (for CDK)
- Docker (for building images)
- AWS Account with Bedrock access

### Deploy

**Linux/Mac:**
```bash
cd quinsight-agentcore
./scripts/deploy-all.sh
```

**Windows:**
```powershell
cd quinsight-agentcore
.\scripts\deploy-all.ps1
```

This will:
1. Install dependencies
2. Bootstrap CDK
3. Deploy 2 stacks (Infra, Runtime)
4. Output API endpoints and creation commands

**Note**: API is currently **open** (no authentication) for development. Auth will be added later.

---

## Post-Deployment Steps

### 1. Build and Push Docker Image

Trigger CodeBuild to build Supervisor agent image:

```bash
aws codebuild start-build \
  --project-name quinstreet-supervisor-agent-build
```

Monitor the build:

```bash
aws codebuild batch-get-builds \
  --ids $(aws codebuild list-builds-for-project \
    --project-name quinstreet-supervisor-agent-build \
    --query 'ids[0]' --output text)
```

### 2. Create AgentCore Runtime

After the Docker image is built, create the AgentCore Runtime:

```bash
# Get outputs from CDK
ECR_URI=$(aws cloudformation describe-stacks \
  --stack-name QuinstreetAgentCoreRuntime \
  --query 'Stacks[0].Outputs[?OutputKey==`ECRImageUri`].OutputValue' \
  --output text)

ROLE_ARN=$(aws cloudformation describe-stacks \
  --stack-name QuinstreetAgentCoreRuntime \
  --query 'Stacks[0].Outputs[?OutputKey==`AgentCoreRoleArn`].OutputValue' \
  --output text)

FAQ_LAMBDA_ARN=$(aws cloudformation describe-stacks \
  --stack-name QuinstreetAgentCoreRuntime \
  --query 'Stacks[0].Outputs[?OutputKey==`FAQLambdaArn`].OutputValue' \
  --output text)

# Create AgentCore Runtime
aws bedrock-agentcore create-agent-runtime \
  --name quinstreet-supervisor \
  --model-id us.anthropic.claude-3-5-sonnet-20241022-v2:0 \
  --image-uri $ECR_URI \
  --execution-role-arn $ROLE_ARN \
  --environment Variables="{FAQ_LAMBDA_ARN=$FAQ_LAMBDA_ARN}" \
  --region us-west-2
```

Get the HTTPS endpoint:

```bash
aws bedrock-agentcore describe-agent-runtime \
  --agent-runtime-name quinstreet-supervisor \
  --region us-west-2 \
  --query 'agentRuntime.httpsEndpoint' \
  --output text
```

### 3. Update Proxy Lambda

Update the proxy Lambda with the AgentCore endpoint:

```bash
AGENTCORE_ENDPOINT="<https-endpoint-from-above>"

aws lambda update-function-configuration \
  --function-name quinstreet-agentcore-proxy \
  --environment Variables={AGENTCORE_ENDPOINT=$AGENTCORE_ENDPOINT,FAQ_LAMBDA_ARN=$FAQ_LAMBDA_ARN}
```

### 4. Populate DynamoDB

Seed the FAQ table with sample questions:

```bash
python scripts/seed_dynamodb.py
```

---

## Usage

### Test FAQ Request

Get the API endpoint:

```bash
API_ENDPOINT=$(aws cloudformation describe-stacks \
  --stack-name QuinstreetAgentCoreRuntime \
  --query 'Stacks[0].Outputs[?OutputKey==`SupervisorEndpoint`].OutputValue' \
  --output text)
```

Test FAQ path:

```bash
curl -X POST $API_ENDPOINT \
  -H "Content-Type: application/json" \
  -d '{
    "question_id": "faq_001",
    "question": null
  }'
```

Test with different FAQ:

```bash
curl -X POST $API_ENDPOINT \
  -H "Content-Type: application/json" \
  -d '{
    "question_id": "faq_003",
    "question": null
  }'
```

**Note**: API is open for now (no auth). Authentication will be added later.

---

## Development

### Local Testing

```bash
# Install dependencies
pip install -r requirements.txt

# Test Supervisor agent locally
cd agents/supervisor
python -c "from strands_agent import handler; print(handler({'question_id': 'faq_001'}, None))"
```

### Build Docker Image Locally

```bash
cd quinsight-agentcore
docker build --platform linux/arm64 -f agents/supervisor/Dockerfile -t supervisor-agent:local .
```

### CDK Commands

```bash
cd cdk

# Synthesize CloudFormation
cdk synth

# Deploy specific stack
cdk deploy QuinstreetAgentCoreInfra

# Destroy all stacks
cdk destroy --all
```

---

## Configuration

### Environment Variables

**Supervisor Agent:**
- `FAQ_LAMBDA_ARN`: ARN of the FAQ Lambda function

**FAQ Lambda:**
- `DYNAMODB_TABLE`: DynamoDB table name (default: `quinstreet_query_cache`)
- `REDSHIFT_WORKGROUP`: Redshift Serverless workgroup
- `REDSHIFT_DATABASE`: Database name

### Redshift Configuration

Update in `cdk/stacks/runtime_stack.py`:

```python
environment={
    "DYNAMODB_TABLE": faq_table.table_name,
    "REDSHIFT_WORKGROUP": "your-workgroup-name",
    "REDSHIFT_DATABASE": "your-database",
}
```

---

## Monitoring

### View Logs

**Supervisor Agent:**
```bash
aws logs tail /aws/bedrock/agentcore/quinstreet-supervisor --follow
```

**FAQ Lambda:**
```bash
aws logs tail /aws/lambda/quinstreet-faq-handler --follow
```

**Proxy Lambda:**
```bash
aws logs tail /aws/lambda/quinstreet-agentcore-proxy --follow
```

---

## Troubleshooting

### Agent not responding

1. Check AgentCore Runtime status:
```bash
aws bedrock-agentcore describe-agent-runtime \
  --agent-runtime-name quinstreet-supervisor
```

2. Verify Docker image exists:
```bash
aws ecr describe-images \
  --repository-name quinstreet-supervisor-agent
```

### FAQ Lambda errors

Check DynamoDB table:
```bash
aws dynamodb scan \
  --table-name quinstreet_query_cache \
  --limit 5
```

Test Redshift connection:
```bash
aws redshift-data execute-statement \
  --workgroup-name your-workgroup \
  --database dev \
  --sql "SELECT 1"
```

---

## Cost Estimate

Monthly costs with light usage (100-500 requests):

- **AgentCore Runtime**: ~$1-3 (consumption-based)
- **Lambda**: Free tier covers most dev usage
- **Cognito**: Free tier (< 10,000 MAU)
- **DynamoDB**: ~$1 (on-demand)
- **Redshift Serverless**: ~$10-50 (based on RPU-hours)
- **ECR**: ~$0.10 (image storage)
- **CodeBuild**: ~$0.05 per build

**Total**: ~$12-55/month for development

---

## Next Steps

- [ ] Implement custom question path with query generation
- [ ] Add streaming responses for better UX
- [ ] Integrate Viz agent for automatic visualizations
- [ ] Build frontend UI (React + Cloudscape)
- [ ] Add monitoring dashboards
- [ ] Implement conversation memory
- [ ] Add multi-turn dialogue support

---

## References

- [AWS AgentCore Sample](https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp)
- [Bedrock AgentCore Docs](https://docs.aws.amazon.com/bedrock/latest/userguide/agentcore.html)
- [Strands Agents Framework](https://github.com/strands-ai/strands-agents)
- [AWS CDK Documentation](https://docs.aws.amazon.com/cdk/)

---

## License

MIT-0

## Support

For issues, open a GitHub issue in the repository.
