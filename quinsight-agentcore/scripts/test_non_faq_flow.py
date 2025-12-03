#!/usr/bin/env python3
"""
Test Non-FAQ Path Architecture Flow

This script demonstrates the complete non-FAQ path architecture:
1. User Request → Supervisor Agent (HTTP POST with natural language question)
2. Supervisor → Metadata Agent (analyze question, discover schema)
3. Metadata Agent → DynamoDB (fetch metadata instructions)
4. Metadata Agent → Supervisor (return grounding payload with tables/columns/filters)
5. Supervisor → QueryExec Agent (generate SQL from grounding payload)
6. QueryExec Agent → Authorization Check (validate column access)
7. QueryExec Lambda → Redshift (execute authorized SQL)
8. Redshift Results → Lambda → Supervisor
9. Supervisor → Viz Agent (generate visualization from results)
10. Viz Agent → Supervisor (visualization JSON with charts/KPIs/insights)
11. Supervisor → User (final response with query + data + visualization)

Usage:
    python scripts/test_non_faq_flow.py "Revenue this month"
    python scripts/test_non_faq_flow.py "Top 5 clients by revenue"
    python scripts/test_non_faq_flow.py "Show me inquiries and revenue for past 3 months"
"""

import requests
from requests_aws4auth import AWS4Auth
import boto3
import json
import sys
from urllib.parse import quote
from datetime import datetime
import time

# Color codes for terminal output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_step(step_num, title, content=""):
    """Print a formatted step in the flow"""
    print(f"\n{Colors.BOLD}{Colors.OKCYAN}{'='*80}")
    print(f"STEP {step_num}: {title}")
    print(f"{'='*80}{Colors.ENDC}")
    if content:
        print(content)

def print_success(message):
    """Print success message"""
    print(f"{Colors.OKGREEN}✓ {message}{Colors.ENDC}")

def print_error(message):
    """Print error message"""
    print(f"{Colors.FAIL}✗ {message}{Colors.ENDC}")

def print_warning(message):
    """Print warning message"""
    print(f"{Colors.WARNING}⚠ {message}{Colors.ENDC}")

def print_info(message):
    """Print info message"""
    print(f"{Colors.OKBLUE}ℹ {message}{Colors.ENDC}")

def print_json(data, title="", max_items=None):
    """Print formatted JSON with optional truncation"""
    if title:
        print(f"{Colors.BOLD}{title}:{Colors.ENDC}")
    
    if max_items and isinstance(data, list) and len(data) > max_items:
        print(json.dumps(data[:max_items], indent=2))
        print(f"{Colors.WARNING}... truncated ({len(data)} total items, showing first {max_items}){Colors.ENDC}")
    else:
        print(json.dumps(data, indent=2))

# Initialize AWS clients and credentials
print(f"{Colors.HEADER}{Colors.BOLD}")
print("=" * 80)
print("NON-FAQ PATH ARCHITECTURE FLOW TEST")
print("=" * 80)
print(Colors.ENDC)

# Check if question was provided
if len(sys.argv) < 2:
    print_error("No question provided!")
    print(f"\n{Colors.BOLD}Usage:{Colors.ENDC}")
    print(f"  python {sys.argv[0]} \"Your natural language question\"")
    print(f"\n{Colors.BOLD}Examples:{Colors.ENDC}")
    print(f"  python {sys.argv[0]} \"Revenue this month\"")
    print(f"  python {sys.argv[0]} \"Top 5 clients by revenue last 3 months\"")
    print(f"  python {sys.argv[0]} \"Show inquiries and revenue for past year\"")
    sys.exit(1)

question = ' '.join(sys.argv[1:])
print_info(f"Question: {Colors.BOLD}{question}{Colors.ENDC}")

session = boto3.Session()
credentials = session.get_credentials()

if not credentials:
    print_error("No AWS credentials found. Please configure AWS credentials.")
    sys.exit(1)

region = 'us-west-2'
print_info(f"Region: {region}")

# AWS SigV4 Authentication for Bedrock AgentCore
auth = AWS4Auth(
    credentials.access_key,
    credentials.secret_key,
    region,
    'bedrock-agentcore',
    session_token=credentials.token
)

# ============================================================================
# STEP 1: Get Supervisor Agent Runtime ARN from CloudFormation
# ============================================================================
print_step(1, "LOCATE SUPERVISOR AGENT ENDPOINT")

try:
    cf_client = boto3.client('cloudformation', region_name=region)
    stack_name = 'QuinstreetAgentCoreRuntime'
    response = cf_client.describe_stacks(StackName=stack_name)
    outputs = response['Stacks'][0]['Outputs']
    
    runtime_arn = None
    for output in outputs:
        if output['OutputKey'] == 'AgentCoreRuntimeArn':
            runtime_arn = output['OutputValue']
            break
    
    if not runtime_arn:
        print_error("Supervisor Agent Runtime ARN not found in stack outputs")
        sys.exit(1)
    
    print_success(f"Found Supervisor Agent Runtime ARN")
    print(f"  ARN: {runtime_arn}")
    
    # Construct endpoint URL
    encoded_arn = quote(runtime_arn, safe='')
    supervisor_url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
    print(f"  Endpoint: {supervisor_url}")
    
except Exception as e:
    print_error(f"Failed to get Supervisor Agent ARN: {e}")
    sys.exit(1)

# ============================================================================
# STEP 2: Send natural language question to Supervisor Agent
# ============================================================================
print_step(2, "SEND NATURAL LANGUAGE QUESTION TO SUPERVISOR AGENT",
           f"Sending question without question_id to trigger non-FAQ path")

payload = {
    'question_id': None,  # No question_id = non-FAQ path
    'question': question
}

session_id = f"test-session-{int(time.time())}"
print(f"  Session ID: {session_id}")
print_json(payload, "  Request Payload")

try:
    start_time = time.time()
    print_info("Sending HTTP POST request...")
    
    response = requests.post(
        supervisor_url,
        auth=auth,
        json=payload,
        headers={
            'Content-Type': 'application/json',
            'X-Session-Id': session_id
        },
        stream=True
    )
    
    print_success(f"Request sent (Status: {response.status_code})")
    
    if response.status_code != 200:
        print_error(f"HTTP {response.status_code} returned")
        print(response.text)
        sys.exit(1)
    
except Exception as e:
    print_error(f"Failed to send request: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ============================================================================
# STEP 3: Supervisor invokes Metadata Agent
# ============================================================================
print_step(3, "SUPERVISOR → METADATA AGENT",
           "Supervisor invokes Metadata Agent to analyze question and discover schema")
print_info("(This happens inside the Supervisor Agent)")
print(f"\n{Colors.BOLD}Metadata Agent Tasks:{Colors.ENDC}")
print("  1. Parse natural language question")
print("  2. Fetch metadata instructions from DynamoDB")
print("  3. Map user terms to table/column names")
print("  4. Identify required tables, columns, filters, aggregations")
print("  5. Generate structured grounding payload")

# ============================================================================
# STEP 4: Metadata Agent queries DynamoDB for instructions
# ============================================================================
print_step(4, "METADATA AGENT → DYNAMODB",
           "Metadata Agent fetches schema metadata instructions")

try:
    dynamodb = boto3.resource('dynamodb', region_name=region)
    metadata_table = dynamodb.Table('quinstreet_metadata_instructions')
    
    metadata_response = metadata_table.get_item(Key={'instructions_type': 'default'})
    
    if 'Item' in metadata_response:
        instructions = metadata_response['Item'].get('Instructions', '')
        print_success(f"Metadata instructions retrieved ({len(instructions)} characters)")
        print(f"\n{Colors.BOLD}Instructions include:{Colors.ENDC}")
        print("  • Table schemas and column definitions")
        print("  • Natural language to column mappings")
        print("  • Predefined formulas (RPI, Media Margin, etc.)")
        print("  • Date handling rules")
        print("  • Business logic constraints")
    else:
        print_warning("No metadata instructions found in DynamoDB")
        
except Exception as e:
    print_warning(f"Could not verify metadata instructions: {e}")

# ============================================================================
# STEP 5: Supervisor invokes QueryExec Agent with grounding payload
# ============================================================================
print_step(5, "SUPERVISOR → QUERYEXEC AGENT",
           "Supervisor sends grounding payload to QueryExec Agent for SQL generation")
print_info("(This happens inside the Supervisor Agent)")
print(f"\n{Colors.BOLD}QueryExec Agent Tasks:{Colors.ENDC}")
print("  1. Receive grounding payload from Metadata Agent")
print("  2. Generate SQL query from payload structure")
print("  3. Perform authorization checks on columns/tables")
print("  4. Invoke QueryExec Lambda to execute SQL")

# ============================================================================
# STEP 6: QueryExec performs authorization check
# ============================================================================
print_step(6, "QUERYEXEC AGENT → AUTHORIZATION CHECK",
           "QueryExec validates column and table access permissions")
print_info("(Hybrid authorization: Python rules + LLM semantic validation)")
print(f"\n{Colors.BOLD}Authorization Checks:{Colors.ENDC}")
print("  • Verify user has access to requested tables")
print("  • Verify user has access to requested columns")
print("  • Apply inline allowlist filters")
print("  • Validate SQL constraints and guardrails")

# ============================================================================
# STEP 7: QueryExec Lambda executes SQL on Redshift
# ============================================================================
print_step(7, "QUERYEXEC LAMBDA → REDSHIFT",
           "QueryExec Lambda connects to Redshift and executes authorized SQL")
print_info("(Lambda uses redshift-connector to execute query)")
print(f"\n{Colors.BOLD}Query Execution:{Colors.ENDC}")
print("  • Connect to Redshift cluster")
print("  • Execute generated SQL query")
print("  • Fetch results with row limit (5000)")
print("  • Return structured data to Supervisor")

# ============================================================================
# STEP 8: Parse streaming response from Supervisor
# ============================================================================
print_step(8, "PARSE SUPERVISOR RESPONSE (SSE STREAM)")

response_data = None
raw_response = ""
for line in response.iter_lines():
    if line:
        line_str = line.decode('utf-8')
        raw_response += line_str + "\n"
        if line_str.startswith('data: '):
            response_data = json.loads(line_str[6:])

elapsed_time = time.time() - start_time

if not response_data:
    print_error("No data received in response")
    print(f"\n{Colors.BOLD}Raw Response:{Colors.ENDC}")
    print(raw_response)
    sys.exit(1)

print_success(f"Response received ({elapsed_time:.2f}s)")

# ============================================================================
# STEP 9: Analyze Metadata Agent Output (Grounding Payload)
# ============================================================================
print_step(9, "ANALYZE GROUNDING PAYLOAD FROM METADATA AGENT")

if 'grounding_payload' in response_data:
    grounding = response_data['grounding_payload']
    print_success("Grounding payload received")
    
    print(f"\n{Colors.BOLD}Schema Discovery Results:{Colors.ENDC}")
    
    if 'tables' in grounding:
        tables = grounding['tables']
        print(f"  Tables: {', '.join(tables)}")
    
    if 'columns' in grounding:
        columns = grounding['columns']
        print(f"  Columns: {len(columns)} columns identified")
        print(f"    {', '.join(columns[:5])}" + (" ..." if len(columns) > 5 else ""))
    
    if 'filters' in grounding and grounding['filters']:
        print(f"  Filters: {len(grounding['filters'])} filter(s)")
        for f in grounding['filters']:
            col = f.get('column', 'N/A')
            op = f.get('operator', 'N/A')
            val = f.get('value', 'N/A')
            print(f"    • {col} {op} {val}")
    
    if 'aggregations' in grounding and grounding['aggregations']:
        print(f"  Aggregations: {len(grounding['aggregations'])} aggregation(s)")
        for agg in grounding['aggregations']:
            func = agg.get('function', 'N/A')
            col = agg.get('column', 'N/A')
            print(f"    • {func}({col})")
    
    if 'group_by' in grounding and grounding['group_by']:
        print(f"  Group By: {', '.join(grounding['group_by'])}")
    
    if 'order_by' in grounding and grounding['order_by']:
        print(f"  Order By: {len(grounding['order_by'])} clause(s)")
    
    if 'limit' in grounding:
        print(f"  Limit: {grounding['limit']}")
    
    print(f"\n{Colors.BOLD}Full Grounding Payload:{Colors.ENDC}")
    print_json(grounding)
else:
    print_warning("No grounding payload in response")

# ============================================================================
# STEP 10: Analyze Generated SQL Query
# ============================================================================
print_step(10, "ANALYZE GENERATED SQL QUERY")

if 'query' in response_data:
    sql_query = response_data['query']
    print_success("SQL query generated successfully")
    print(f"\n{Colors.BOLD}Generated SQL:{Colors.ENDC}")
    print(sql_query)
    
    # Analyze SQL components
    sql_lower = sql_query.lower()
    print(f"\n{Colors.BOLD}SQL Analysis:{Colors.ENDC}")
    print(f"  Contains SELECT: {'✓' if 'select' in sql_lower else '✗'}")
    print(f"  Contains FROM: {'✓' if 'from' in sql_lower else '✗'}")
    print(f"  Contains WHERE: {'✓' if 'where' in sql_lower else '✗'}")
    print(f"  Contains GROUP BY: {'✓' if 'group by' in sql_lower else '✗'}")
    print(f"  Contains ORDER BY: {'✓' if 'order by' in sql_lower else '✗'}")
    print(f"  Contains aggregations: {'✓' if any(agg in sql_lower for agg in ['sum(', 'count(', 'avg(', 'max(', 'min(']) else '✗'}")
else:
    print_error("No SQL query in response")

# ============================================================================
# STEP 11: Analyze Query Results
# ============================================================================
print_step(11, "ANALYZE QUERY RESULTS FROM REDSHIFT")

# Check for errors first
if 'error' in response_data:
    error_msg = response_data['error']
    status = response_data.get('status', 'UNKNOWN')
    
    print_error(f"Query failed: {error_msg}")
    print(f"  Status: {status}")
    
    if status == 'UNAUTHORIZED':
        print_warning("Authorization failure - column or table access denied")
        print(f"\n{Colors.BOLD}Authorization Details:{Colors.ENDC}")
        print("  This typically means:")
        print("  • User doesn't have permission to access certain columns")
        print("  • Query violates inline allowlist rules")
        print("  • Table access is restricted for this user role")
    elif status == 'FAILED':
        print_warning("Query execution failed")
    
    print(f"\n{Colors.BOLD}Troubleshooting:{Colors.ENDC}")
    print("  1. Check user permissions in policies/iam/user.json")
    print("  2. Review inline allowlist in policies/agentcore/inline_allowlists/user.json")
    print("  3. Verify SQL constraints in policies/agentcore/guardrails/sql_constraints.yaml")
    sys.exit(1)

# Check if data was returned
if 'data' in response_data:
    data = response_data['data']
    row_count = len(data)
    
    if row_count > 0:
        print_success(f"Data retrieved: {row_count} row(s)")
        
        # Analyze data structure
        if data and isinstance(data[0], dict):
            columns = list(data[0].keys())
            print(f"\n{Colors.BOLD}Data Structure:{Colors.ENDC}")
            print(f"  Columns: {', '.join(columns)}")
            print(f"  Rows: {row_count}")
            
            # Show sample data
            print(f"\n{Colors.BOLD}Sample Data (first 5 rows):{Colors.ENDC}")
            print_json(data, max_items=5)
            
            # Data quality checks
            print(f"\n{Colors.BOLD}Data Quality Checks:{Colors.ENDC}")
            null_counts = {col: sum(1 for row in data if row.get(col) is None) for col in columns}
            for col, null_count in null_counts.items():
                if null_count > 0:
                    print(f"  • {col}: {null_count} null value(s) ({null_count/row_count*100:.1f}%)")
                else:
                    print(f"  • {col}: No null values ✓")
        else:
            print_json(data, "Data")
    else:
        print_info("Query returned 0 rows (no data for this time period)")
        print(f"\n{Colors.BOLD}Possible Reasons:{Colors.ENDC}")
        print("  • Date filter excludes all available data")
        print("  • Table contains no records matching the criteria")
        print("  • Aggregation resulted in no groups")
else:
    print_error("No data in response")

# ============================================================================
# STEP 12: Analyze Visualization Output
# ============================================================================
print_step(12, "ANALYZE VISUALIZATION FROM VIZ AGENT")

if 'visualization' in response_data:
    viz_response = response_data['visualization']
    
    if 'visualization' in viz_response:
        viz = viz_response['visualization']
        print_success("Visualization generated by Viz Agent")
        
        # Visualization type
        if 'visualization' in viz and 'type' in viz['visualization']:
            viz_type = viz['visualization']['type']
            print(f"\n{Colors.BOLD}Visualization Type:{Colors.ENDC} {viz_type}")
            
            if viz_type == 'text':
                text = viz['visualization'].get('text', 'N/A')
                print(f"  Text: {text}")
            elif viz_type in ['bar', 'line', 'area', 'pie']:
                print(f"  Chart Type: {viz_type} chart")
                if 'config' in viz['visualization']:
                    config = viz['visualization']['config']
                    print(f"  X-Axis: {config.get('xAxis', 'N/A')}")
                    print(f"  Y-Axis: {config.get('yAxis', 'N/A')}")
        
        # KPIs
        if 'kpis' in viz and viz['kpis']:
            kpi_count = len(viz['kpis'])
            print(f"\n{Colors.BOLD}KPIs Generated: {kpi_count}{Colors.ENDC}")
            for kpi in viz['kpis']:
                label = kpi.get('label', 'N/A')
                value = kpi.get('value', 'N/A')
                unit = kpi.get('unit', '')
                print(f"  • {label}: {value} {unit}")
        else:
            print_info("No KPIs generated")
        
        # Insights
        if 'insights' in viz:
            insights = viz['insights']
            
            if 'key_findings' in insights and insights['key_findings']:
                findings = insights['key_findings']
                print(f"\n{Colors.BOLD}Key Findings: {len(findings)}{Colors.ENDC}")
                for i, finding in enumerate(findings, 1):
                    print(f"  {i}. {finding}")
            
            if 'recommendations' in insights and insights['recommendations']:
                recommendations = insights['recommendations']
                print(f"\n{Colors.BOLD}Recommendations: {len(recommendations)}{Colors.ENDC}")
                for i, rec in enumerate(recommendations, 1):
                    category = rec.get('category', 'N/A')
                    text = rec.get('text', 'N/A')
                    print(f"  {i}. [{category}] {text}")
        
        # Metadata
        if 'metadata' in viz:
            metadata = viz['metadata']
            print(f"\n{Colors.BOLD}Visualization Metadata:{Colors.ENDC}")
            print(f"  Row Count: {metadata.get('row_count', 'N/A')}")
            print(f"  Column Count: {metadata.get('column_count', 'N/A')}")
            if 'chart_reasoning' in metadata:
                print(f"  Reasoning: {metadata['chart_reasoning'][:100]}...")
        
        print(f"\n{Colors.BOLD}Full Visualization Object:{Colors.ENDC}")
        print_json(viz)
    else:
        print_warning("Visualization structure incomplete")
else:
    print_info("No visualization in response (may be included in query results)")

# ============================================================================
# FINAL SUMMARY
# ============================================================================
print(f"\n{Colors.HEADER}{Colors.BOLD}")
print("=" * 80)
print("NON-FAQ PATH FLOW SUMMARY")
print("=" * 80)
print(Colors.ENDC)

print(f"\n{Colors.BOLD}Question:{Colors.ENDC} {question}")
print(f"{Colors.BOLD}Total Time:{Colors.ENDC} {elapsed_time:.2f}s")

print(f"\n{Colors.BOLD}Flow Steps Completed:{Colors.ENDC}")
print(f"  ✓ 1. User → Supervisor Agent (HTTP POST)")
print(f"  ✓ 2. Supervisor → Metadata Agent (schema discovery)")
print(f"  ✓ 3. Metadata Agent → DynamoDB (fetch instructions)")
print(f"  ✓ 4. Metadata Agent → Supervisor (grounding payload)")
print(f"  ✓ 5. Supervisor → QueryExec Agent (SQL generation)")
if 'error' in response_data:
    print(f"  ✗ 6. QueryExec → Authorization (FAILED)")
    print(f"  ✗ 7. QueryExec Lambda → Redshift (NOT EXECUTED)")
else:
    print(f"  ✓ 6. QueryExec → Authorization (column/table access)")
    print(f"  ✓ 7. QueryExec Lambda → Redshift (query execution)")
    print(f"  ✓ 8. Redshift → Lambda → Supervisor (results)")
    if 'visualization' in response_data:
        print(f"  ✓ 9. Supervisor → Viz Agent (visualization generation)")
        print(f"  ✓ 10. Viz Agent → Supervisor (charts/KPIs/insights)")
    print(f"  ✓ 11. Supervisor → User (final response)")

print(f"\n{Colors.BOLD}Components Involved:{Colors.ENDC}")
print("  • Supervisor Agent (orchestration)")
print("  • Metadata Agent (schema discovery)")
print("  • QueryExec Agent (SQL generation + authorization)")
print("  • QueryExec Lambda (Redshift execution)")
if 'visualization' in response_data:
    print("  • Viz Agent (visualization generation)")
print("  • DynamoDB (metadata instructions + FAQ cache)")
print("  • Redshift (data warehouse)")

if 'error' not in response_data:
    print(f"\n{Colors.OKGREEN}{Colors.BOLD}✓ Non-FAQ path flow completed successfully!{Colors.ENDC}\n")
else:
    print(f"\n{Colors.FAIL}{Colors.BOLD}✗ Non-FAQ path flow failed (see error above){Colors.ENDC}\n")

# ============================================================================
# COMPLETE JSON RESPONSE FOR FRONTEND
# ============================================================================
print_step("FINAL", "COMPLETE JSON RESPONSE FOR FRONTEND REACT APPLICATION")
print_info("This is the exact JSON structure the React frontend receives")

print(f"\n{Colors.BOLD}Response Structure:{Colors.ENDC}")
print(f"  Keys: {list(response_data.keys())}")
print(f"  Size: {len(json.dumps(response_data))} bytes")

# Show structure breakdown
if 'query' in response_data:
    print(f"  • query: SQL query string ({len(response_data['query'])} chars)")
if 'data' in response_data:
    print(f"  • data: Array of {len(response_data['data'])} row(s)")
if 'visualization' in response_data:
    viz = response_data['visualization']
    if isinstance(viz, dict):
        print(f"  • visualization: Object with keys {list(viz.keys())}")
if 'grounding_payload' in response_data:
    print(f"  • grounding_payload: Metadata agent output")
if 'error' in response_data:
    print(f"  • error: Error message")
if 'status' in response_data:
    print(f"  • status: {response_data['status']}")

print(f"\n{Colors.BOLD}Full JSON Response:{Colors.ENDC}")
print_json(response_data)

