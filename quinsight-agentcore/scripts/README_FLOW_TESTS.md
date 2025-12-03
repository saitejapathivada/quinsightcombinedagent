# Architecture Flow Test Scripts

This directory contains comprehensive test scripts that demonstrate the complete architecture flows for both FAQ and Non-FAQ paths with detailed step-by-step logging.

## Overview

These scripts provide **visual, step-by-step demonstrations** of how data flows through the entire system, from user request to final response. Perfect for:
- Understanding system architecture
- Debugging integration issues
- Demonstrating the system to stakeholders
- Training new team members
- Validating end-to-end functionality

## Scripts

### 1. FAQ Path Flow Test (`test_faq_flow.py`)

Tests the **FAQ (Fast Path)** architecture where pre-configured SQL queries are retrieved from DynamoDB.

#### Architecture Flow:
```
1. User Request → Supervisor Agent (HTTP POST with question_id)
2. Supervisor → DynamoDB (fetch pre-configured SQL query)
3. Supervisor → FAQ Lambda (execute SQL on Redshift)
4. FAQ Lambda → Redshift (query execution)
5. Redshift Results → FAQ Lambda → Supervisor
6. Supervisor → Viz Agent (generate visualization)
7. Viz Agent → Supervisor (visualization JSON)
8. Supervisor → User (final response with query + data + visualization)
```

#### Usage:

```bash
# Test all FAQs (8 questions)
python scripts/test_faq_flow.py

# Test specific FAQ by ID
python scripts/test_faq_flow.py faq_001
python scripts/test_faq_flow.py faq_005

# Test specific FAQ by number
python scripts/test_faq_flow.py 1
python scripts/test_faq_flow.py 5
```

#### Available FAQs:
- `faq_001`: Revenue this month
- `faq_002`: Revenue last month
- `faq_003`: Revenue this week
- `faq_004`: Revenue past 4 weeks
- `faq_005`: Revenue past 3 months
- `faq_006`: Show inquiries, revenue and RPI for past 13 months
- `faq_007`: Top 5 clients by Revenue (last 3 months)
- `faq_008`: Top 5 publishers by Media Margin$

#### Sample Output:
```
================================================================================
STEP 4: SEND REQUEST TO SUPERVISOR AGENT
================================================================================
Sending FAQ request with question_id: faq_001
✓ Request sent (Status: 200)

================================================================================
STEP 5: SUPERVISOR → DYNAMODB
================================================================================
Supervisor Agent fetches SQL query template from DynamoDB
✓ SQL Query Template Retrieved

================================================================================
STEP 8: ANALYZE FLOW RESULTS
================================================================================
✓ SQL Query Executed
✓ Data Retrieved: 3 row(s)
✓ Flow completed successfully!
```

---

### 2. Non-FAQ Path Flow Test (`test_non_faq_flow.py`)

Tests the **Non-FAQ (Dynamic Path)** architecture where natural language questions are converted to SQL dynamically.

#### Architecture Flow:
```
1. User Request → Supervisor Agent (HTTP POST with natural language question)
2. Supervisor → Metadata Agent (analyze question, discover schema)
3. Metadata Agent → DynamoDB (fetch metadata instructions)
4. Metadata Agent → Supervisor (return grounding payload)
5. Supervisor → QueryExec Agent (generate SQL from grounding payload)
6. QueryExec Agent → Authorization Check (validate column access)
7. QueryExec Lambda → Redshift (execute authorized SQL)
8. Redshift Results → Lambda → Supervisor
9. Supervisor → Viz Agent (generate visualization)
10. Viz Agent → Supervisor (visualization JSON)
11. Supervisor → User (final response)
```

#### Usage:

```bash
# Test with natural language questions
python scripts/test_non_faq_flow.py "Revenue this month"
python scripts/test_non_faq_flow.py "Show me top 5 clients by revenue"
python scripts/test_non_faq_flow.py "What are the inquiries and revenue for past 3 months"
python scripts/test_non_faq_flow.py "Revenue by week for October"
```

#### Sample Output:
```
================================================================================
STEP 9: ANALYZE GROUNDING PAYLOAD FROM METADATA AGENT
================================================================================
✓ Grounding payload received

Schema Discovery Results:
  Tables: bt_pl_summary_13mo_ctas
  Columns: 3 columns identified
    be_conversion_created_date, traffic_day, revenue
  Filters: 1 filter(s)
    • trx_Date >= {'relative': 'current', 'unit': 'months', 'count': 0}
  Aggregations: 1 aggregation(s)
    • SUM(revenue)

================================================================================
STEP 10: ANALYZE GENERATED SQL QUERY
================================================================================
✓ SQL query generated successfully

Generated SQL:
SELECT SUM(revenue) AS revenue_this_month
FROM bt_pl_summary_13mo_ctas
WHERE be_conversion_created_date >= DATE_TRUNC('month', CURRENT_DATE)

================================================================================
STEP 11: ANALYZE QUERY RESULTS FROM REDSHIFT
================================================================================
✓ Data retrieved: 1 row(s)
  Revenue This Month: $1.3M

✓ Non-FAQ path flow completed successfully!
```

---

## Features

### Color-Coded Output
- 🟢 **Green**: Success messages
- 🔵 **Blue**: Informational messages
- 🟡 **Yellow**: Warnings
- 🔴 **Red**: Errors
- 🟣 **Purple**: Headers and sections

### Detailed Logging
Both scripts provide:
- **Step-by-step flow visualization**: See exactly what happens at each stage
- **Component interactions**: Understand how Supervisor, Metadata, QueryExec, and Viz agents work together
- **Data quality checks**: Verify null values, row counts, column counts
- **SQL analysis**: Validate query structure (SELECT, WHERE, GROUP BY, etc.)
- **Visualization insights**: Review generated KPIs, charts, and recommendations
- **Performance metrics**: See execution time for each query
- **Error handling**: Clear error messages with troubleshooting guidance

### Authorization Testing
The Non-FAQ path script demonstrates:
- ✅ **Successful authorization**: When user has column access
- ❌ **Failed authorization**: When query violates permissions
- 📋 **Authorization details**: Clear explanation of why access was denied

---

## Understanding the Output

### FAQ Path Key Indicators
- **Row count**: Number of data rows returned from Redshift
- **Execution time**: Total time from request to response
- **Visualization**: Whether Viz Agent generated charts/KPIs

### Non-FAQ Path Key Indicators
- **Grounding payload**: Schema discovery results (tables, columns, filters)
- **SQL generation**: Generated query with analysis
- **Authorization status**: AUTHORIZED, UNAUTHORIZED, or FAILED
- **Data quality**: Null value checks and column validation
- **Visualization output**: KPIs, charts, insights, recommendations

---

## Architecture Components

### Supervisor Agent
- **Role**: Central orchestrator
- **Function**: Routes requests, coordinates agents, assembles final response
- **Technology**: AWS Bedrock AgentCore Runtime (Docker container)

### Metadata Agent (Non-FAQ only)
- **Role**: Schema discovery and grounding
- **Function**: Converts NL questions to structured grounding payloads
- **Input**: Natural language question + metadata instructions
- **Output**: Grounding payload (tables, columns, filters, aggregations)

### QueryExec Agent (Non-FAQ only)
- **Role**: SQL generation and authorization
- **Function**: Generates SQL from grounding payload, validates permissions
- **Authorization**: Hybrid (Python rules + LLM semantic validation)
- **Output**: Authorized SQL query

### FAQ Lambda (FAQ only)
- **Role**: Pre-configured query execution
- **Function**: Executes SQL from DynamoDB cache
- **Technology**: AWS Lambda with Redshift connector

### QueryExec Lambda (Non-FAQ only)
- **Role**: Dynamic query execution
- **Function**: Executes generated SQL on Redshift
- **Technology**: AWS Lambda with Redshift connector

### Viz Agent
- **Role**: Visualization generation
- **Function**: Creates charts, KPIs, insights from query results
- **Technology**: Claude Sonnet with heuristics-based analysis
- **Output**: Recharts-compatible visualization JSON

---

## Troubleshooting

### Common Issues

#### 1. HTTP 424 - Runtime Failed to Start
**Symptom**: `HTTP 424 returned: runtime failed to start`
**Solution**: Check runtime CloudWatch logs for Python errors

#### 2. Authorization Failures
**Symptom**: `Status: UNAUTHORIZED`
**Causes**:
- User doesn't have permission to access columns (check `policies/iam/user.json`)
- Query violates inline allowlist rules (check `policies/agentcore/inline_allowlists/user.json`)
- Table access restricted (check SQL constraints)

#### 3. No Data Returned
**Symptom**: `Query returned 0 rows`
**Possible Reasons**:
- Date filter excludes all available data
- Table has no matching records
- Aggregation resulted in no groups

#### 4. Redshift Connection Errors
**Symptom**: `Failed to connect to Redshift`
**Solution**: 
- Verify Lambda has VPC access to Redshift
- Check security group rules
- Validate Redshift credentials in Lambda environment variables

---

## Requirements

### Python Dependencies
```bash
pip install boto3 requests requests-aws4auth
```

### AWS Permissions Required
- CloudFormation: `DescribeStacks`
- DynamoDB: `GetItem`, `Scan`
- Bedrock AgentCore: `InvokeRuntime`
- AWS SigV4 authentication (via `aws sso login`)

---

## Advanced Usage

### Custom Question Testing
Create a file with test questions and iterate:

```bash
# Create test questions file
cat > test_questions.txt << EOF
Revenue this month
Top 5 clients by revenue
Show inquiries and RPI for past year
Revenue by publisher for October
EOF

# Test each question
while read question; do
    echo "Testing: $question"
    python scripts/test_non_faq_flow.py "$question"
    echo "---"
done < test_questions.txt
```

### Performance Benchmarking
```bash
# Time multiple FAQ executions
for i in {1..5}; do
    echo "Run $i:"
    time python scripts/test_faq_flow.py faq_001
done
```

### Authorization Testing Matrix
```bash
# Test different user roles (modify JWT token or IAM role)
questions=(
    "Revenue this month"           # Should succeed
    "Show all vendor data"         # Should fail (unauthorized columns)
    "Top 5 clients"                # Should fail (vendor columns)
)

for q in "${questions[@]}"; do
    python scripts/test_non_faq_flow.py "$q"
done
```

---

## Next Steps

1. **Modify questions**: Try your own natural language questions
2. **Check authorization**: Test with different user roles
3. **Analyze visualizations**: Review generated charts and insights
4. **Debug issues**: Use detailed logs to trace problems
5. **Performance testing**: Measure response times at scale

---

## Related Documentation
- [Supervisor Agent Architecture](../agents/supervisor/README.md)
- [Metadata Agent Design](../agents/metadata/README.md)
- [QueryExec Agent Authorization](../agents/queryexec/README.md)
- [Visualization Agent Spec](../agents/viz/README.md)

---

**Last Updated**: December 2025  
**Version**: 1.0  
**Status**: ✅ Production Ready

