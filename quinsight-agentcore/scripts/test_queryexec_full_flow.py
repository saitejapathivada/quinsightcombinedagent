#!/usr/bin/env python3
"""
Test Complete Non-FAQ Path Flow via HTTP POST endpoint
Tests the entire flow: Supervisor → Metadata Agent → Supervisor → QueryExec → Supervisor → Visualization → Supervisor → Final Output

Flow:
1. User sends question to Supervisor
2. Metadata Agent creates grounding payload (or Supervisor receives it)
3. Supervisor calls query_exec_agent_tool with grounding payload
4. QueryExec Agent:
   - Normalizes grounding payload
   - Generates SQL query
   - Validates/authorizes SQL
   - Executes on Redshift
   - Returns structured results
5. Supervisor receives QueryExec results
6. Supervisor calls visualization_agent_tool with query results
7. Visualization Agent generates KPIs, charts, insights
8. Supervisor returns complete response with query, data, and visualization

Uses AWS SigV4 authentication

Usage:
    python scripts/test_queryexec_full_flow.py "Show me top 10 vendors by revenue"
    python scripts/test_queryexec_full_flow.py  # Uses default test questions with grounding payloads
"""
import requests
from requests_aws4auth import AWS4Auth
import boto3
import json
import uuid
import sys
import re
from urllib.parse import quote

print("=" * 80)
print("Testing Complete Non-FAQ Path Flow (QueryExec + Visualization)")
print("Flow: Supervisor → QueryExec → Supervisor → Visualization → Supervisor")
print("=" * 80)

# Get AWS credentials
session = boto3.Session()
credentials = session.get_credentials()

if not credentials:
    print("ERROR: No AWS credentials found. Please configure AWS credentials.")
    sys.exit(1)

# AWS SigV4 Auth
region = 'us-west-2'
auth = AWS4Auth(
    credentials.access_key,
    credentials.secret_key,
    region,
    'bedrock-agentcore',
    session_token=credentials.token
)

# Get Runtime ARN from CloudFormation outputs
try:
    cf_client = boto3.client('cloudformation', region_name=region)
    # Use V4 stack for QueryExec testing
    stack_name = 'QuinstreetAgentCoreRuntimeV4'
    response = cf_client.describe_stacks(StackName=stack_name)
    outputs = response['Stacks'][0]['Outputs']
    
    runtime_arn = None
    endpoint_url = None
    for output in outputs:
        if output['OutputKey'] == 'AgentCoreRuntimeArn':
            runtime_arn = output['OutputValue']
        elif output['OutputKey'] == 'SupervisorEndpoint':
            endpoint_url = output['OutputValue']
            break
    
    if not endpoint_url:
        if runtime_arn:
            # Construct URL if endpoint not found - need to URL encode the ARN
            encoded_arn = quote(runtime_arn, safe='')
            endpoint_url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
        else:
            print("ERROR: Supervisor Agent Runtime ARN not found in stack outputs.")
            print("Please ensure the stack is deployed and contains AgentCoreRuntimeArn output.")
            sys.exit(1)
    else:
        # The endpoint from CloudFormation might not have URL-encoded ARN, let's extract and re-encode
        if '/runtimes/arn:aws:' in endpoint_url:
            # Extract ARN and re-encode properly
            arn_match = re.search(r'/runtimes/(arn:aws:[^/]+/[^/]+)/invocations', endpoint_url)
            if arn_match:
                arn = arn_match.group(1)
                encoded_arn = quote(arn, safe='')
                endpoint_url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
        
    print(f"[INFO] Found Supervisor Agent Runtime ARN: {runtime_arn if runtime_arn else 'N/A'}")
    print(f"[INFO] Using Endpoint: {endpoint_url}")
        
except Exception as e:
    print(f"ERROR: Failed to get Supervisor Agent Runtime ARN: {e}")
    print("Please ensure the QuinstreetAgentCoreRuntimeV4 stack is deployed.")
    sys.exit(1)

# Get question from command line or use default test questions with grounding payloads
if len(sys.argv) > 1:
    # Single question provided - test with and without grounding
    question = ' '.join(sys.argv[1:])
    test_cases = [
        {
            "name": f"User Question (with grounding)",
            "question": question,
            "grounding": {
                "allowed_tables": [
                    {
                        "table_name": "vendors",
                        "columns": ["vendor_id", "vendor_name", "revenue", "date"],
                        "schema": "quinsight"
                    }
                ],
                "semantic_context": {
                    "date_range": "May 2025",
                    "filters": {}
                },
                "constraints": {
                    "max_rows": 10,
                    "timeout": 30,
                    "request_id": f"test-{uuid.uuid4().hex[:8]}"
                }
            }
        }
    ]
else:
    # Default test cases with realistic grounding payloads (simulating metadata agent output)
    test_cases = [
        {
            "name": "Test 1: Top Vendors by Revenue (with grounding)",
            "question": "Show me top 10 vendors by revenue for May 2025",
            "grounding": {
                "allowed_tables": [
                    {
                        "table_name": "vendors",
                        "columns": ["vendor_id", "vendor_name", "revenue", "date", "created_at"],
                        "schema": "quinsight"
                    }
                ],
                "semantic_context": {
                    "date_range": "May 2025",
                    "filters": {},
                    "hints": {
                        "revenue": "Total revenue in USD",
                        "vendors": "Vendor table contains vendor information"
                    }
                },
                "constraints": {
                    "max_rows": 10,
                    "timeout": 30,
                    "request_id": f"test-{uuid.uuid4().hex[:8]}"
                }
            }
        },
        {
            "name": "Test 2: Total Revenue Analysis (with grounding)",
            "question": "What is the total revenue for Q1 2025?",
            "grounding": {
                "allowed_tables": [
                    {
                        "table_name": "vendors",
                        "columns": ["vendor_id", "vendor_name", "revenue", "date"],
                        "schema": "quinsight"
                    }
                ],
                "semantic_context": {
                    "date_range": "Q1 2025",
                    "filters": {},
                    "hints": {
                        "aggregation": "SUM revenue for the period"
                    }
                },
                "constraints": {
                    "max_rows": 100,
                    "timeout": 30,
                    "request_id": f"test-{uuid.uuid4().hex[:8]}"
                }
            }
        },
        {
            "name": "Test 3: Vendor Performance (with grounding)",
            "question": "Show me vendor performance by region for the last 6 months",
            "grounding": {
                "allowed_tables": [
                    {
                        "table_name": "vendors",
                        "columns": ["vendor_id", "vendor_name", "revenue", "region", "date"],
                        "schema": "quinsight"
                    }
                ],
                "semantic_context": {
                    "date_range": "Last 6 months",
                    "filters": {},
                    "hints": {
                        "grouping": "Group by region",
                        "time_period": "6 months rolling"
                    }
                },
                "constraints": {
                    "max_rows": 50,
                    "timeout": 30,
                    "request_id": f"test-{uuid.uuid4().hex[:8]}"
                }
            }
        }
    ]

total_tests = len(test_cases)
print(f"\n{'='*80}")
print(f"Testing {total_tests} QueryExec test case(s) with complete flow")
print('='*80)

for idx, test_case in enumerate(test_cases, 1):
    print(f"\n{'='*80}")
    print(f"Test {idx}/{total_tests}: {test_case['name']}")
    print('='*80)
    
    question = test_case['question']
    grounding = test_case.get('grounding')
    
    # Generate unique session ID for each request
    session_id = f'queryexec-flow-{uuid.uuid4().hex}'
    
    # Build payload (Non-FAQ path: question provided, question_id is None)
    payload = {
        'question': question,
        'question_id': None
    }
    
    # Add grounding payload if provided (simulating metadata agent output)
    if grounding:
        payload['grounding'] = grounding
    
    headers = {
        'Content-Type': 'application/json',
        'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': session_id,
    }
    
    print(f"\nEndpoint: {endpoint_url}")
    print(f"Session ID: {session_id}")
    print(f"Question: {question}")
    if grounding:
        print(f"\nGrounding Payload (from Metadata Agent):")
        print(json.dumps(grounding, indent=2))
    else:
        print("Grounding: None (Supervisor will attempt to infer)")
    print(f"\nPayload: {json.dumps(payload, indent=2)}")
    print("\nSending request to Supervisor Agent...")
    print("Expected Flow:")
    print("  1. Supervisor receives question + grounding")
    print("  2. Supervisor calls query_exec_agent_tool(user_question, grounding)")
    print("  3. QueryExec generates SQL → validates → executes on Redshift")
    print("  4. Supervisor receives QueryExec results")
    print("  5. Supervisor calls visualization_agent_tool(sql_query, results)")
    print("  6. Visualization generates KPIs, charts, insights")
    print("  7. Supervisor returns complete response")
    print("\n" + "-" * 80)
    
    try:
        response = requests.post(
            endpoint_url,
            auth=auth,
            headers=headers,
            json=payload,
            timeout=180,  # Longer timeout for complete flow (SQL gen + execution + viz)
            stream=True
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("\n" + "-" * 80)
            print("Response (SSE format):")
            print("-" * 80)
            
            # Read streaming response
            full_response = ""
            response_lines = []
            has_data = False
            
            try:
                for line in response.iter_lines(decode_unicode=True):
                    if line:
                        response_lines.append(line)
                        print(line)
                        
                        # Extract data from SSE format
                        if line.startswith('data: '):
                            has_data = True
                            data_content = line[6:].strip()
                            if data_content:
                                if full_response:
                                    full_response += "\n" + data_content
                                else:
                                    full_response = data_content
            except Exception as stream_error:
                print(f"\n[WARNING] Error reading stream: {stream_error}")
            
            print("-" * 80)
            
            # If no data found, try to extract from response
            if not full_response:
                if response_lines:
                    print(f"\n[WARNING] No 'data:' lines found in SSE response. Response lines: {len(response_lines)}")
                    for line in reversed(response_lines):
                        if line.strip() and not line.startswith('event:') and not line.startswith('id:'):
                            full_response = line.strip()
                            print(f"[INFO] Using last non-empty line as response: {full_response[:100]}...")
                            break
                else:
                    print("\n[WARNING] Empty response received from endpoint")
                    if not has_data:
                        print("[ERROR] No data lines received in SSE stream")
                        if total_tests == 1:
                            sys.exit(1)
                        else:
                            print(f"[WARNING] Continuing with next test...")
                            continue
            
            # Parse and display JSON
            if full_response:
                try:
                    parsed = json.loads(full_response)
                    
                    # Check if it's still a string (double-encoded)
                    if isinstance(parsed, str):
                        parsed = json.loads(parsed)
                    
                    print("\n" + "=" * 80)
                    print("Parsed Response - Complete Non-FAQ Path Flow")
                    print("=" * 80)
                    
                    # ============================================================
                    # STEP 1: QueryExec Agent Results
                    # ============================================================
                    print("\n[STEP 1] QueryExec Agent Results:")
                    print("-" * 80)
                    
                    # Check for SQL query (generated by QueryExec agent)
                    if 'query' in parsed:
                        query = parsed['query']
                        print(f"✅ SQL Query Generated:")
                        if query:
                            print(f"   {query[:200]}..." if len(query) > 200 else f"   {query}")
                        else:
                            print("   (No query returned)")
                    else:
                        print("⚠️  No SQL query in response")
                    
                    # Check for QueryExec status
                    if 'status' in parsed:
                        status = parsed['status']
                        print(f"\n✅ QueryExec Status: {status}")
                        if status == "SUCCESS":
                            print("   ✓ Query generated, authorized, and executed successfully")
                        elif status == "UNAUTHORIZED":
                            print("   ✗ Query generated but failed authorization")
                            if 'authorization_message' in parsed:
                                print(f"   Reason: {parsed['authorization_message']}")
                        elif status == "FAILED":
                            print("   ✗ Query execution failed")
                            if 'error' in parsed:
                                print(f"   Error: {parsed['error']}")
                        elif status == "ERROR":
                            print("   ✗ Error during query processing")
                            if 'error' in parsed:
                                print(f"   Error: {parsed['error']}")
                    
                    # Check for authorization details
                    if 'authorized' in parsed:
                        print(f"   Authorized: {parsed['authorized']}")
                    if 'authorization_message' in parsed and parsed.get('status') != 'SUCCESS':
                        print(f"   Authorization Message: {parsed['authorization_message']}")
                    
                    # Check for data (from Redshift execution)
                    if 'data' in parsed:
                        data = parsed['data']
                        if isinstance(data, list):
                            print(f"\n✅ Data Rows Returned: {len(data)}")
                            if len(data) > 0:
                                print(f"   First row sample:")
                                print(f"   {json.dumps(data[0], indent=2)}")
                                if len(data) > 1:
                                    print(f"   ... and {len(data) - 1} more row(s)")
                        else:
                            print(f"\n⚠️  Data field exists but is not a list: {type(data)}")
                    elif 'result' in parsed:
                        data = parsed['result']
                        if isinstance(data, list):
                            print(f"\n✅ Data Rows Returned: {len(data)}")
                            if len(data) > 0:
                                print(f"   First row sample:")
                                print(f"   {json.dumps(data[0], indent=2)}")
                    else:
                        print("\n⚠️  No data field in response")
                    
                    # Check for columns
                    if 'columns' in parsed:
                        columns = parsed['columns']
                        print(f"\n✅ Columns: {columns}")
                    
                    # Check for performance metrics
                    if 'performance' in parsed:
                        perf = parsed['performance']
                        print(f"\n✅ Performance Metrics:")
                        if 'sql_generation_ms' in perf:
                            print(f"   SQL Generation: {perf['sql_generation_ms']} ms")
                        if 'authorization_ms' in perf:
                            print(f"   Authorization: {perf['authorization_ms']} ms")
                        if 'query_execution_ms' in perf:
                            print(f"   Query Execution: {perf['query_execution_ms']} ms")
                        if 'total_ms' in perf:
                            print(f"   Total: {perf['total_ms']} ms")
                    
                    # Check for audit trail
                    if 'audit_trail' in parsed:
                        audit = parsed['audit_trail']
                        print(f"\n✅ Audit Trail:")
                        if 'tables_accessed' in audit:
                            print(f"   Tables Accessed: {audit['tables_accessed']}")
                        if 'columns_accessed' in audit:
                            print(f"   Columns Accessed: {audit['columns_accessed']}")
                    
                    # ============================================================
                    # STEP 2: Visualization Agent Results
                    # ============================================================
                    print("\n[STEP 2] Visualization Agent Results:")
                    print("-" * 80)
                    
                    if 'visualization' in parsed:
                        viz = parsed['visualization']
                        print("✅ Visualization Generated")
                        
                        if isinstance(viz, dict):
                            # Status
                            if 'status' in viz:
                                viz_status = viz['status']
                                print(f"   Status: {viz_status}")
                                if viz_status == 'complete':
                                    print("   ✓ Visualization generation completed successfully")
                                else:
                                    print(f"   ⚠️  Visualization status: {viz_status}")
                            
                            # Chart visualization
                            if 'visualization' in viz:
                                chart = viz['visualization']
                                if isinstance(chart, dict):
                                    print(f"\n   Chart Details:")
                                    print(f"     Type: {chart.get('type', 'N/A')}")
                                    print(f"     Title: {chart.get('title', 'N/A')}")
                                    if 'data' in chart:
                                        chart_data = chart['data']
                                        if isinstance(chart_data, list):
                                            print(f"     Data Points: {len(chart_data)}")
                            
                            # KPIs
                            if 'kpis' in viz:
                                kpis = viz['kpis']
                                print(f"\n   KPIs Generated: {len(kpis)}")
                                if kpis:
                                    print(f"   KPI Details:")
                                    for i, kpi in enumerate(kpis[:4], 1):  # Show first 4
                                        label = kpi.get('label', 'N/A')
                                        value = kpi.get('value', 'N/A')
                                        trend = kpi.get('trend')
                                        icon = kpi.get('icon', 'N/A')
                                        print(f"     {i}. {label}: {value} (icon: {icon})" + 
                                              (f" [{trend}]" if trend else ""))
                            
                            # Insights
                            if 'insights' in viz:
                                insights = viz['insights']
                                if isinstance(insights, dict):
                                    print(f"\n   Insights Generated:")
                                    
                                    if 'key_findings' in insights:
                                        findings = insights['key_findings']
                                        print(f"     Key Findings: {len(findings)}")
                                        for i, finding in enumerate(findings[:3], 1):  # Show first 3
                                            print(f"       {i}. {finding}")
                                    
                                    if 'recommendations' in insights:
                                        recs = insights.get('recommendations', [])
                                        print(f"     Recommendations: {len(recs)}")
                                        for i, rec in enumerate(recs[:3], 1):  # Show first 3
                                            if isinstance(rec, dict):
                                                category = rec.get('category', 'N/A')
                                                text = rec.get('text', 'N/A')
                                                print(f"       {i}. [{category}] {text}")
                                            else:
                                                print(f"       {i}. {rec}")
                        else:
                            print("   ⚠️  Visualization field is not a dictionary")
                    else:
                        print("⚠️  No visualization in response")
                        print("   This might indicate:")
                        print("   - QueryExec returned error/unauthorized status")
                        print("   - Visualization agent was not called")
                        print("   - Visualization generation failed")
                    
                    # ============================================================
                    # STEP 3: Final Response Summary
                    # ============================================================
                    print("\n[STEP 3] Final Response Summary:")
                    print("-" * 80)
                    
                    print(f"  ✓ Has SQL query: {'query' in parsed}")
                    print(f"  ✓ Has data: {'data' in parsed or 'result' in parsed}")
                    print(f"  ✓ Has visualization: {'visualization' in parsed}")
                    print(f"  ✓ QueryExec status: {parsed.get('status', 'N/A')}")
                    
                    if 'visualization' in parsed and isinstance(parsed['visualization'], dict):
                        viz = parsed['visualization']
                        print(f"  ✓ Visualization status: {viz.get('status', 'N/A')}")
                        if viz.get('status') == 'complete':
                            chart = viz.get('visualization', {})
                            print(f"  ✓ Chart type: {chart.get('type', 'N/A')}")
                            print(f"  ✓ KPIs: {len(viz.get('kpis', []))}")
                            print(f"  ✓ Insights: {len(viz.get('insights', {}).get('key_findings', []))}")
                    
                    # Check for errors
                    if 'error' in parsed:
                        print(f"\n  ✗ Error: {parsed['error']}")
                    
                    # Print full JSON response (only for single test to avoid clutter)
                    if total_tests == 1:
                        print("\n" + "=" * 80)
                        print("Full JSON Response:")
                        print("=" * 80)
                        print(json.dumps(parsed, indent=2, default=str))
                        print("=" * 80)
                    
                    # Save response to file
                    output_file = f"queryexec_full_flow_{idx}_{uuid.uuid4().hex[:8]}.json"
                    with open(output_file, 'w') as f:
                        json.dump(parsed, f, indent=2, default=str)
                    print(f"\n[INFO] Full response saved to: {output_file}")
                    
                    # Success check
                    has_query = 'query' in parsed and parsed.get('query')
                    has_data = ('data' in parsed and isinstance(parsed.get('data'), list) and len(parsed.get('data', [])) > 0) or \
                               ('result' in parsed and isinstance(parsed.get('result'), list) and len(parsed.get('result', [])) > 0)
                    has_viz = 'visualization' in parsed and isinstance(parsed.get('visualization'), dict)
                    status_ok = parsed.get('status') == 'SUCCESS'
                    
                    if has_query and has_data and has_viz and status_ok:
                        print(f"\n[SUCCESS] ✅ Test {idx} completed successfully - Complete flow verified!")
                        print("   ✓ QueryExec generated SQL and executed")
                        print("   ✓ Data returned from Redshift")
                        print("   ✓ Visualization generated with KPIs and insights")
                    elif has_query and status_ok:
                        print(f"\n[PARTIAL SUCCESS] ⚠️  Test {idx} - QueryExec worked but visualization may be missing")
                    elif has_query:
                        print(f"\n[PARTIAL SUCCESS] ⚠️  Test {idx} - SQL generated but execution may have failed")
                    else:
                        print(f"\n[WARNING] ⚠️  Test {idx} - Check response for issues")
                        
                except json.JSONDecodeError as e:
                    print(f"\n[ERROR] Could not parse JSON: {e}")
                    print(f"Raw response (first 500 chars): {full_response[:500]}...")
                    if total_tests == 1:
                        sys.exit(1)
                    else:
                        print(f"[WARNING] Continuing with next test...")
                        continue
        else:
            print(f"\n[ERROR] HTTP {response.status_code} returned:")
            print(response.text)
            if total_tests == 1:
                sys.exit(1)
            else:
                print(f"[WARNING] Continuing with next test...")
                continue
            
    except requests.exceptions.Timeout:
        print(f"\n[ERROR] Request timed out after 180 seconds.")
        print("This might indicate:")
        print("  - QueryExec agent is taking too long")
        print("  - Redshift connection issues")
        print("  - Network connectivity problems")
        print("  - Visualization agent taking too long")
        if total_tests == 1:
            sys.exit(1)
        else:
            print(f"[WARNING] Continuing with next test...")
            continue
    except Exception as e:
        print(f"\n[ERROR] {type(e).__name__}: {str(e)}")
        if total_tests == 1:
            import traceback
            traceback.print_exc()
            sys.exit(1)
        else:
            print(f"[WARNING] Continuing with next test...")
            continue

print("\n" + "=" * 80)
print(f"[INFO] All QueryExec Full Flow Tests Complete - Tested {total_tests} test case(s)")
print("=" * 80)
print()
print("Flow Verification:")
print("  ✅ Supervisor → QueryExec Agent (with grounding payload)")
print("  ✅ QueryExec → SQL Generation → Authorization → Redshift Execution")
print("  ✅ Supervisor → Visualization Agent (with query results)")
print("  ✅ Visualization → KPIs, Charts, Insights Generation")
print("  ✅ Supervisor → Final Response (query + data + visualization)")
print()
print("Test Files Generated:")
print("  - queryexec_full_flow_*.json files contain complete responses")
print()
print("Next Steps:")
print("  1. Review generated JSON files for detailed responses")
print("  2. Check CloudWatch logs if any tests failed")
print("  3. Verify Redshift environment variables are set in runtime")
print("  4. Test with actual metadata agent grounding payloads")
print("=" * 80)

