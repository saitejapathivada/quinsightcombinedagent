# Quinsight Bedrock AgentCore

Multi-agent system for data analytics and visualization using AWS Bedrock AgentCore.

---

## Agents

### Visualization Agent
Location: `agents/viz/`

Generates intelligent visualizations and business insights from SQL query results using Claude AI.

**Features:**
- Claude-driven chart type selection
- Dynamic KPI generation
- Business insights with specific numbers
- Actionable recommendations
- Chart.js-compatible output

**Documentation:** See `agents/viz/README.md`

### Metadata Agent
Location: `agents/metadata/`

Schema discovery and metadata management.

### Query Execution Agent
Location: `agents/queryexec/`

SQL generation and query execution.

---

## Deployment

All agents deployed via CDK:

```bash
cd cdk
cdk deploy --all
```

See `READY_FOR_DEPLOYMENT.md` for deployment status.

---

## Architecture

```
API Gateway
    ↓
Lambda Functions
    ↓
Bedrock AgentCore API
    ↓
Agent Containers
    ↓
Claude AI + Tools
```

---

## Documentation

- **Viz Agent:** `agents/viz/README.md`
- **Deployment:** `../READY_FOR_DEPLOYMENT.md`
- **CDK:** `cdk/`
- **Prompts:** `prompts/`

---

**Version:** 2.0 - Pro AgentCore Architecture  
**Last Updated:** November 12, 2025

