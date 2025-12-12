# V2 Stack Endpoints & Configuration Details

## Overview
The V2 stack is for testing model optimization without affecting production stacks. It consists of three main stacks:
1. **AgentCoreInfraV2** - CodeBuild pipeline for Docker image (ECR)
2. **AgentCoreRuntimeV2** - Supervisor Agent + FAQ Lambda + DynamoDB
3. **APIV2** - Standalone REST APIs for frontend

---

## Endpoints Provided

### 1. API Gateway Base URL
**Environment Variable:** `VITE_API_BASE_URL`  
**Value:** `https://f4q273rej2.execute-api.us-west-2.amazonaws.com/prod`

**Stack Details:**
- **Stack Name:** `QuinstreetAPIV2` (from `api_stack_v2.py`)
- **API Name:** Quinstreet Analytics API V2
- **Stage:** `prod`
- **Export Name:** `QuinstreetAPIEndpointV2`
- **Output Key:** `APIEndpoint`
- **Region:** `us-west-2`

**Available Endpoints:**
- **Questions Endpoint:** `https://f4q273rej2.execute-api.us-west-2.amazonaws.com/prod/questions`
  - Method: `GET`
  - Lambda: `quinstreet-list-questions-v2`
  - Description: Lists all FAQ questions from DynamoDB
  - Auth: Azure AD JWT (if enabled in config)

**API Gateway Features:**
- CORS: Enabled for all origins
- Throttling: 100 requests/second (rate limit), 200 burst limit
- Tracing: Enabled (X-Ray)
- Metrics: Enabled
- Default CORS headers: `Content-Type`, `X-Amz-Date`, `Authorization`, `X-Api-Key`

---

### 2. Bedrock AgentCore Endpoint
**Environment Variable:** `VITE_BEDROCK_AGENTCORE_ENDPOINT`  
**Value:** `https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-CsMGXK5qRI/invocations?qualifier=DEFAULT`

**Decoded Details:**
- **Full URL (decoded):** `https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn:aws:bedrock-agentcore:us-west-2:635442761850:runtime/quinstreet_supervisor-CsMGXK5qRI/invocations?qualifier=DEFAULT`
- **Region:** `us-west-2`
- **Account ID:** `635442761850`
- **Runtime ARN:** `arn:aws:bedrock-agentcore:us-west-2:635442761850:runtime/quinstreet_supervisor-CsMGXK5qRI`
- **Runtime ID:** `quinstreet_supervisor-CsMGXK5qRI`
- **Qualifier:** `DEFAULT` (automatically uses latest active version)

**Stack Configuration:**
- **Stack:** `QuinstreetAgentCoreRuntimeV2` (from `runtime_stack_v2.py`)
- **Runtime Name:** `quinstreet_supervisor_v2` (configured name in CDK)
- **Export Name:** `SupervisorAgentEndpointV2`
- **Output Key:** `SupervisorEndpoint`

**Runtime Properties:**
- **Protocol:** HTTP
- **Network Mode:** PUBLIC
- **Description:** Supervisor Agent Runtime V2 for Quinstreet data analytics (model optimization testing)
- **Request Method:** POST (invoke the endpoint with POST requests)

**IAM Role:**
- **Export Name:** `SupervisorAgentCoreRoleArnV2`
- **Role Name:** SupervisorAgentCoreRole
- **Permissions:**
  - Bedrock model invocation (all priority model combinations)
  - Lambda invocation (FAQ and Query Exec)
  - DynamoDB read access (Metadata Instructions table)
  - ECR pull access
  - CloudWatch Logs
  - X-Ray tracing

---

## Lambda Functions (V2)

### 1. FAQ Lambda
- **Function Name:** `quinstreet-faq-handler-v2`
- **Export Name:** `FAQLambdaArnV2`
- **Runtime:** Python 3.12 (ARM64)
- **Memory:** 512 MB
- **Timeout:** 60 seconds
- **Purpose:** Fetches SQL from DynamoDB and executes on Redshift
- **Permissions:**
  - DynamoDB read access (`quinstreet_FAQ_V2`)
  - Redshift Data API access
  - Redshift GetClusterCredentials

### 2. Query Execution Lambda
- **Function Name:** `quinstreet-query-exec-handler-v2`
- **Export Name:** `QueryExecLambdaArnV2`
- **Runtime:** Python 3.12 (ARM64)
- **Memory:** 512 MB
- **Timeout:** 300 seconds (5 minutes)
- **Purpose:** Executes SQL queries on Redshift
- **Permissions:**
  - Redshift Data API access
  - Redshift GetClusterCredentials

### 3. List Questions Lambda
- **Function Name:** `quinstreet-list-questions-v2`
- **Runtime:** Python 3.12 (ARM64)
- **Memory:** 256 MB
- **Timeout:** 30 seconds
- **Purpose:** Lists all FAQ questions for the frontend
- **Endpoint:** `GET /questions`
- **Handler:** `list_questions_handler.lambda_handler`

### 4. Azure AD Authorizer Lambda (if enabled)
- **Function Name:** `quinstreet-list-questions-v2-authorizer`
- **Runtime:** Python 3.12 (ARM64)
- **Memory:** 256 MB
- **Timeout:** 10 seconds
- **Purpose:** Validates Azure AD JWT tokens
- **Handler:** `azure_ad_authorizer.lambda_handler`
- **Cache TTL:** 5 minutes

---

## DynamoDB Tables (V2)

### 1. FAQ Table
- **Table Name:** `quinstreet_FAQ_V2`
- **Export Name:** `FAQTableNameV2`
- **Partition Key:** `question_id` (String)
- **Billing Mode:** PAY_PER_REQUEST
- **Point-in-Time Recovery:** Enabled
- **Removal Policy:** DESTROY

### 2. Metadata Instructions Table
- **Table Name:** `quinstreet_metadata_instructions_V2`
- **Export Name:** `MetadataInstructionsTableNameV2`
- **Partition Key:** `instructions_type` (String)
- **Billing Mode:** PAY_PER_REQUEST
- **Point-in-Time Recovery:** Enabled
- **Removal Policy:** DESTROY

---

## Infrastructure Components

### CodeBuild Project
- **Import Name:** `SupervisorAgentBuildProjectV2`
- **Purpose:** Builds Docker image for Supervisor Agent
- **Trigger:** Custom Resource that triggers build on source code changes
- **Image Tag:** Based on source code hash

### ECR Repository
- **Export Name:** `SupervisorAgentECRImageUriV2`
- **Purpose:** Stores Docker image for AgentCore Runtime
- **Image Tag:** Based on source code hash (not `:latest`)

### S3 Source Bucket
- **Import Name:** `SupervisorAgentSourceBucketV2`
- **Purpose:** Stores agent source code for CodeBuild

---

## Environment Configuration

The V2 stack loads configuration from `env/{environment}.json`:
- **Default Environment:** `dev` (from CDK context `env`)
- **Default Prompt Version:** `v4` (from CDK context `prompt_version`)

**Configuration Sections:**
- `redshift` - Redshift connection details
- `vpc` - VPC configuration for Lambda VPC access
- `azure_ad` - Azure AD authentication settings
- `langfuse` - Langfuse observability configuration
- `models` - Model IDs for different priorities (supervisor, sql_generation, sql_authorization, metadata, visualization)
- `role_mappings` - Role mappings for authorization

---

## Model Configuration

The V2 stack supports multiple model priority combinations loaded from config files:
- **Priority 1:** Ultra-Fast (All Qwen models)
- **Priority 2:** Fast + Quality (Qwen + Mistral)
- **Priority 3:** Balanced Speed (Mixed Providers)
- **Priority 4:** Fast + Proven (Qwen + Claude)
- **Priority 5:** Conservative Fast (Mistral + Claude)

Models are configured via the `models` section in `env/{priority}.json` files or fall back to `model_config.py`.

**Environment Variables in Runtime:**
- `SUPERVISOR_MODEL_ID`
- `SQL_GENERATION_MODEL_ID`
- `SQL_AUTHORIZATION_MODEL_ID`
- `METADATA_MODEL_ID`
- `VISUALIZATION_MODEL_ID`
- `PROMPT_VERSION` (default: `v4`)

---

## Security

### Authentication
- **Azure AD JWT:** Optional (configured via `azure_ad.enabled` in config)
- **API Gateway Authorizer:** Token-based authorizer for Azure AD tokens
- **Bedrock AgentCore:** Custom JWT authorizer if Azure AD enabled

### Network
- **Lambda VPC:** Optional (configured via `vpc` section in config)
- **Security Groups:** Created for Lambda VPC access
- **Network Mode:** PUBLIC (for AgentCore Runtime)

---

## Monitoring & Logging

### CloudWatch Logs
- **FAQ Lambda:** 1 week retention
- **Query Exec Lambda:** 1 week retention
- **List Questions Lambda:** 1 week retention
- **Authorizer Lambda:** 1 week retention
- **AgentCore Runtime:** Log group pattern `/aws/bedrock-agentcore/runtimes/*`

### Observability
- **Langfuse:** Optional (configured via `langfuse` section)
- **X-Ray Tracing:** Enabled for API Gateway and AgentCore Runtime
- **ADOT Observability:** Disabled (using Langfuse OTEL instead)

---

## Stack Dependencies

```
QuinstreetAgentCoreInfraV2
    ↓
QuinstreetAgentCoreRuntimeV2
    ↓
QuinstreetAPIV2
```

---

## Key Differences from V1 Stack

1. **Naming:** All resources have `V2` suffix in names and export names
2. **Isolation:** Separate stacks prevent interference with production
3. **Model Testing:** Designed for testing different model priority combinations
4. **Configuration:** Loads models from config files for easy priority testing
5. **Table Names:** `quinstreet_FAQ_V2` and `quinstreet_metadata_instructions_V2`

---

## Usage Examples

### Invoking the Bedrock AgentCore Endpoint

```bash
curl -X POST \
  "https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn:aws:bedrock-agentcore:us-west-2:635442761850:runtime/quinstreet_supervisor-CsMGXK5qRI/invocations?qualifier=DEFAULT" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{
    "message": {
      "role": "user",
      "content": "What is the total revenue?"
    }
  }'
```

### Calling the Questions API

```bash
curl -X GET \
  "https://f4q273rej2.execute-api.us-west-2.amazonaws.com/prod/questions" \
  -H "Authorization: Bearer <azure-ad-token>"
```

---

## CloudFormation Outputs (V2 Exports)

### From Runtime Stack V2:
- `FAQTableNameV2` - DynamoDB FAQ table name
- `FAQLambdaArnV2` - FAQ Lambda ARN
- `QueryExecLambdaArnV2` - Query Exec Lambda ARN
- `MetadataInstructionsTableNameV2` - Metadata instructions table name
- `SupervisorAgentCoreRoleArnV2` - IAM role ARN
- `SupervisorAgentECRImageUriV2` - ECR image URI
- `SupervisorAgentRuntimeArnV2` - Runtime ARN
- `SupervisorAgentRuntimeIdV2` - Runtime ID
- `SupervisorAgentEndpointV2` - HTTPS endpoint URL

### From API Stack V2:
- `QuinstreetAPIEndpointV2` - API Gateway base URL
- `QuestionsEndpointV2` - Questions endpoint URL

---

## Notes

- The Bedrock AgentCore endpoint uses the `DEFAULT` qualifier, which automatically uses the latest active version
- All Lambda functions use ARM64 architecture for cost optimization
- The V2 stack is designed for testing and model optimization without affecting production
- Configuration is loaded from `env/dev.json` by default, but can be overridden via CDK context
