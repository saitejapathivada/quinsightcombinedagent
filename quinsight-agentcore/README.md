# Quinstreet Supervisor with AgentCore

**AI-powered Supervisor Agent for data analytics using AWS Bedrock AgentCore**

Multi-agent system with Supervisor orchestration for FAQ and custom analytics queries.

Based on [AWS AgentCore Sample](https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp)

---

## Architecture

### New Flow (Supervisor-based)

```
User Request (HTTPS POST with AWS SigV4)
  ↓
Supervisor AgentCore Runtime (Direct HTTPS endpoint)
  ↓
Supervisor Agent (Strands Agent + Claude 3 Sonnet)
  ├─ FAQ Path (if question_id provided)
  │   ├─ @tool fetch_faq_data() → FAQ Lambda → DynamoDB + Redshift
  │   └─ @tool visualization_agent_tool() → Recharts visualization + KPIs + Insights
  └─ Custom Path (if question provided)
      └─ Conversational responses (uses agent's LLM)
```

### Request Format

**FAQ Path:**
```json
{
  "question_id": "faq_001",
  "question": null
}
```

Response includes:
- `query`: SQL query executed
- `data`: Query results array
- `visualization`: Recharts-compatible visualization with KPIs, insights, and recommendations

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
- Claude 3 Sonnet model (anthropic.claude-3-sonnet-20240229-v1:0)
- ARM64 Docker container

### 2. FAQ Lambda (`lambda/faq_redshift_handler.py`)
- Tool for Supervisor agent
- Fetches SQL from DynamoDB
- Executes on Redshift Serverless
- Returns results to agent

### 3. Specialized Agents (Existing)
- **Viz Agent** (`agents/viz/`): Visualization generation tool (Recharts-compatible)
  - Integrated as a tool within Supervisor Agent
  - Generates charts, KPIs, and insights from query results
  - Uses pandas, numpy, scipy for data analysis
- **Metadata Agent** (`agents/metadata/`): Schema discovery
- **QueryExec Agent** (`agents/queryexec/`): SQL execution

### 4. CDK Infrastructure (`cdk/`)
Two-stack pattern following AWS best practices:
- **Infra Stack**: CodeBuild + ECR + S3 (source bucket)
- **Runtime Stack**: AgentCore + Lambda + DynamoDB (automated build & deploy)
- **Auth Stack**: (To be added later - Cognito)

---

## Quick Start

### Prerequisites

- AWS CLI configured
- Python 3.12+
- Node.js (for CDK)
- AWS Account with Bedrock access

**Note:** Docker is NOT required locally. CodeBuild handles Docker image builds in the cloud automatically.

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
3. Deploy Infra Stack (ECR, CodeBuild, S3)
4. Deploy Runtime Stack (automatically builds Docker image, creates AgentCore Runtime)
5. Output HTTPS endpoint

**Deployment Process:**
- CDK bundles agent code and uploads to S3
- Lambda custom resource triggers CodeBuild
- CodeBuild builds ARM64 Docker image in the cloud and pushes to ECR (no local Docker needed)
- AgentCore Runtime is created with the built image
- **Total time: 10-15 minutes** (mostly Docker build in CodeBuild)

**Note**: Currently uses AWS SigV4 authentication for direct HTTPS access. Cognito auth will be added later.

---

## Post-Deployment Steps

### 1. Populate DynamoDB

Seed the FAQ table with sample questions:

```bash
python scripts/seed_dynamodb.py
```

---

## Usage

### Test the Supervisor Agent

Use the provided test scripts that handle Azure AD OAuth or AWS SigV4 authentication:

**Test FAQ path (pre-configured SQL):**
```bash
python scripts/test_faq_flow.py faq_001
python scripts/test_faq_flow.py faq_001 --verbose
```

**Test Non-FAQ path (dynamic SQL generation):**
```bash
python scripts/test_non_faq_flow.py "Revenue this month"
python scripts/test_non_faq_flow.py "Revenue this month" --verbose
```

**Compare FAQ vs Non-FAQ paths:**
```bash
python scripts/compare_faq_vs_non_faq.py faq_001 "Revenue this month"
python scripts/batch_compare_faq_vs_non_faq.py  # Test all FAQs
```

**Manual testing with AWS CLI:**
```bash
# Get the runtime ARN
RUNTIME_ARN=$(aws cloudformation describe-stacks \
  --stack-name QuinstreetAgentCoreRuntime \
  --query 'Stacks[0].Outputs[?OutputKey==`AgentCoreRuntimeArn`].OutputValue' \
  --output text)

# Test FAQ path
aws bedrock-agentcore invoke-agent-runtime \
  --agent-runtime-arn "$RUNTIME_ARN" \
  --runtime-session-id "test-session-$(uuidgen)" \
  --input '{"question_id": "faq_001", "question": null}' \
  --region us-west-2 \
  output.json

cat output.json
```

**Note**: Requires AWS credentials with `bedrock-agentcore:InvokeAgentRuntime` permission.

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

### Build Docker Image Locally (Optional - for testing only)

**Note:** Local Docker builds are optional and only needed for local testing. Deployment uses CodeBuild in the cloud.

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
- `DYNAMODB_TABLE`: DynamoDB table name (default: `quinstreet_FAQ`)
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
aws logs tail /aws/bedrock-agentcore/runtimes/quinstreet_supervisor --follow
```

**FAQ Lambda:**
```bash
aws logs tail /aws/lambda/quinstreet-faq-handler --follow
```

**CodeBuild (Docker builds):**
```bash
aws logs tail /aws/codebuild/quinstreet-supervisor-agent-build --follow
```

---

## Troubleshooting

### Agent not responding

1. Check AgentCore Runtime status:
```bash
aws bedrock-agentcore-control get-agent-runtime \
  --agent-runtime-id quinstreet_supervisor \
  --region us-west-2
```

2. Verify Docker image exists:
```bash
aws ecr describe-images \
  --repository-name quinstreet-supervisor-agent \
  --region us-west-2
```

3. Check CloudWatch logs for errors:
```bash
aws logs tail "/aws/bedrock-agentcore/runtimes/quinstreet_supervisor-Oj1amQ252F-DEFAULT" --follow
```

### Visualization not generating

If visualizations are not being generated, check logs for:
- Missing dependencies (pandas, numpy, scipy should be in requirements.txt)
- Import errors for `visualization_agent_tool`
- Ensure the Docker image includes all dependencies from requirements.txt

Check logs:
```bash
aws logs tail "/aws/bedrock-agentcore/runtimes/quinstreet_supervisor-Oj1amQ252F-DEFAULT" --follow | grep -i "visualization\|pandas"
```

### FAQ Lambda errors

Check DynamoDB table:
```bash
aws dynamodb scan \
  --table-name quinstreet_FAQ \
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

## Redeploy After Code Changes

The deployment is **fully automated**. To update after code changes:

```bash
# Single command to deploy everything
cd quinsight-agentcore/cdk
cdk deploy QuinstreetAgentCoreRuntime --require-approval never
```

CDK automatically:
1. **Detects code changes** (via source hash)
2. **Uploads new code to S3** (via BucketDeployment)
3. **Triggers CodeBuild** (via Lambda Custom Resource)
4. **Waits for build completion** (10-15 min)
5. **Updates AgentCore Runtime** (new IMAGE_VERSION env var)
6. **Runtime pulls fresh Docker image** (automatically restarts)

**Timeline:**
- Upload to S3: ~10s
- Docker build (ARM64): ~10-15 min
- Runtime update: ~2-3 min
- **Total: ~15-20 minutes**

**No manual steps, no git push required!** Just `cdk deploy` and wait.

---

## Next Steps

- [x] Supervisor agent with FAQ and conversational paths
- [x] Direct HTTPS endpoint with AWS SigV4 auth
- [x] Automated deployment via CDK
- [x] Integrate Viz agent for automatic visualizations (Recharts-compatible)
- [ ] Add Cognito authentication layer
- [ ] Implement custom SQL generation path
- [ ] Build frontend UI (React + Recharts)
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
