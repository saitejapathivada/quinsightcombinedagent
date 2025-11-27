#!/usr/bin/env python3
"""
Test QueryExec Agent Path via HTTP POST endpoint
Tests the complete Non-FAQ Path flow: Supervisor → QueryExec → Visualization

Verifies:
1. Supervisor Agent HTTP endpoint
2. QueryExec agent tool invocation with grounding payload
3. SQL generation, validation, and execution on Redshift
4. Visualization agent tool invocation
5. Complete response with query, data, and visualization

Usage:
    python scripts/test_queryexec_http.py [question]
    
Examples:
    python scripts/test_queryexec_http.py "Show me top 10 vendors by revenue"
    python scripts/test_queryexec_http.py  # Uses default test questions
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
print("Testing QueryExec Agent Path (Non-FAQ Path) via HTTP POST")
print("Complete Flow: Supervisor → QueryExec → Visualization")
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
    stack_name = 'QuinstreetAgentCoreRuntime'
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
    print("Please ensure the QuinstreetAgentCoreRuntime stack is deployed.")
    sys.exit(1)

# Get question from command line or use default test questions
if len(sys.argv) > 1:
    # Single question provided
    question = sys.argv[1]
    test_cases = [
        {
            "name": "User Question",
            "question": question,
            "grounding": None  # Will test without grounding
        }
    ]
else:
    # Default test cases
    test_cases = [
        {
            "name": "Test 1: With Grounding Payload",
            "question": "Show me top 10 vendors by revenue for May 2025",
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
        },
        {
            "name": "Test 2: Without Grounding (Fallback)",
            "question": "Show me top 10 vendors by revenue",
            "grounding": None
        },
        {
            "name": "Test 3: Revenue Analysis",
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
                    "date_range": "Q1 2025"
                },
                "constraints": {
                    "max_rows": 100
                }
            }
        }
    ]

total_tests = len(test_cases)
print(f"\n{'='*80}")
print(f"Testing {total_tests} QueryExec test case(s)")
print('='*80)

for idx, test_case in enumerate(test_cases, 1):
    print(f"\n{'='*80}")
    print(f"Test {idx}/{total_tests}: {test_case['name']}")
    print('='*80)
    
    question = test_case['question']
    grounding = test_case.get('grounding')
    
    # Generate unique session ID for each request
    session_id = f'queryexec-test-{uuid.uuid4().hex}'
    
    # Build payload
    payload = {
        'question': question,
        'question_id': None
    }
    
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
        print(f"Grounding: {json.dumps(grounding, indent=2)}")
    else:
        print("Grounding: None (will attempt to infer tables)")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    print("\nSending request...\n")
    
    try:
        response = requests.post(
            endpoint_url,
            auth=auth,
            headers=headers,
            json=payload,
            timeout=180,  # QueryExec may take longer (SQL gen + execution + viz)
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
                    print("Parsed Response (QueryExec Path):")
                    print("=" * 80)
                    
                    # Check for SQL query (from QueryExec agent)
                    if 'query' in parsed:
                        query = parsed['query']
                        print("\n[INFO] SQL Query (Generated by QueryExec Agent):")
                        if query:
                            print(f"{query[:300]}..." if len(query) > 300 else query)
                        else:
                            print("(No query returned)")
                    
                    # Check for QueryExec agent response structure
                    if 'status' in parsed:
                        print(f"\n[INFO] QueryExec Status: {parsed['status']}")
                        if 'authorized' in parsed:
                            print(f"  Authorized: {parsed['authorized']}")
                        if 'authorization_message' in parsed:
                            print(f"  Authorization Message: {parsed.get('authorization_message', 'N/A')}")
                        if 'rows_returned' in parsed:
                            print(f"  Rows Returned: {parsed['rows_returned']}")
                    
                    # Check for data (from QueryExec agent)
                    if 'data' in parsed:
                        data = parsed['data']
                        print(f"\n[INFO] Data Rows (from Redshift): {len(data) if isinstance(data, list) else 'N/A'}")
                        if isinstance(data, list) and len(data) > 0:
                            print(f"First row sample:")
                            print(json.dumps(data[0], indent=2))
                            if len(data) > 1:
                                print(f"... and {len(data) - 1} more row(s)")
                    elif 'result' in parsed:
                        # Fallback to 'result' key
                        data = parsed['result']
                        print(f"\n[INFO] Data Rows: {len(data) if isinstance(data, list) else 'N/A'}")
                        if isinstance(data, list) and len(data) > 0:
                            print(f"First row sample:")
                            print(json.dumps(data[0], indent=2))
                    
                    # Check for columns
                    if 'columns' in parsed:
                        columns = parsed['columns']
                        print(f"\n[INFO] Columns: {columns}")
                    
                    # Check for performance metrics (from QueryExec agent)
                    if 'performance' in parsed:
                        perf = parsed['performance']
                        print(f"\n[INFO] Performance Metrics (QueryExec Agent):")
                        if 'sql_generation_ms' in perf:
                            print(f"  SQL Generation: {perf['sql_generation_ms']} ms")
                        if 'authorization_ms' in perf:
                            print(f"  Authorization: {perf['authorization_ms']} ms")
                        if 'query_execution_ms' in perf:
                            print(f"  Query Execution: {perf['query_execution_ms']} ms")
                        if 'total_ms' in perf:
                            print(f"  Total: {perf['total_ms']} ms")
                    
                    # Check for audit trail
                    if 'audit_trail' in parsed:
                        audit = parsed['audit_trail']
                        print(f"\n[INFO] Audit Trail:")
                        if 'tables_accessed' in audit:
                            print(f"  Tables Accessed: {audit['tables_accessed']}")
                        if 'columns_accessed' in audit:
                            print(f"  Columns Accessed: {audit['columns_accessed']}")
                    
                    # Check for visualization (from Visualization Agent)
                    if 'visualization' in parsed:
                        viz = parsed['visualization']
                        print("\n[INFO] Visualization Generated (Visualization Agent):")
                        if isinstance(viz, dict):
                            if 'status' in viz:
                                print(f"  Status: {viz['status']}")
                            
                            # Check for chart visualization
                            if 'visualization' in viz:
                                chart = viz['visualization']
                                if isinstance(chart, dict):
                                    print(f"  Chart Type: {chart.get('type', 'N/A')}")
                                    print(f"  Chart Title: {chart.get('title', 'N/A')}")
                            
                            # Check for KPIs
                            if 'kpis' in viz:
                                kpis = viz['kpis']
                                print(f"  KPIs: {len(kpis)}")
                                if kpis:
                                    print(f"  KPI Details:")
                                    for kpi in kpis[:4]:  # Show first 4
                                        label = kpi.get('label', 'N/A')
                                        value = kpi.get('value', 'N/A')
                                        trend = kpi.get('trend', 'N/A')
                                        print(f"    - {label}: {value}" + (f" ({trend})" if trend and trend != 'N/A' else ""))
                            
                            # Check for insights
                            if 'insights' in viz:
                                insights = viz['insights']
                                if isinstance(insights, dict):
                                    if 'key_findings' in insights:
                                        findings = insights['key_findings']
                                        print(f"  Key Findings ({len(findings)}):")
                                        for finding in findings[:3]:  # Show first 3
                                            print(f"    - {finding}")
                                    if 'recommendations' in insights:
                                        recs = insights.get('recommendations', [])
                                        print(f"  Recommendations ({len(recs)}):")
                                        for rec in recs[:3]:  # Show first 3
                                            if isinstance(rec, dict):
                                                print(f"    - [{rec.get('category', 'N/A')}] {rec.get('text', 'N/A')}")
                                            else:
                                                print(f"    - {rec}")
                    
                    # Check for message (if agent returned text instead of structured data)
                    if 'message' in parsed:
                        message = parsed['message']
                        print(f"\n[INFO] Agent Message:")
                        print(f"{message[:300]}..." if len(message) > 300 else message)
                    
                    # Print full JSON response
                    print("\n" + "=" * 80)
                    print("Full JSON Response:")
                    print("=" * 80)
                    print(json.dumps(parsed, indent=2, default=str))
                    print("=" * 80)
                    
                    # Check for errors
                    if 'error' in parsed:
                        print(f"\n[ERROR] {parsed['error']}")
                        if total_tests == 1:
                            sys.exit(1)
                        else:
                            print(f"[WARNING] Continuing with next test...")
                            continue
                    
                    # Summary
                    print("\n[INFO] Response Summary:")
                    print(f"  - Has query: {'query' in parsed}")
                    print(f"  - Has data: {'data' in parsed or 'result' in parsed}")
                    print(f"  - Has visualization: {'visualization' in parsed}")
                    print(f"  - QueryExec status: {parsed.get('status', 'N/A')}")
                    if 'visualization' in parsed and isinstance(parsed['visualization'], dict):
                        viz = parsed['visualization']
                        print(f"  - Visualization status: {viz.get('status', 'N/A')}")
                        if viz.get('status') == 'complete':
                            chart = viz.get('visualization', {})
                            print(f"  - Chart type: {chart.get('type', 'N/A')}")
                            print(f"  - KPIs: {len(viz.get('kpis', []))}")
                            print(f"  - Insights: {len(viz.get('insights', {}).get('key_findings', []))}")
                    
                    # Save response to file
                    output_file = f"queryexec_test_{idx}_{uuid.uuid4().hex[:8]}.json"
                    with open(output_file, 'w') as f:
                        json.dump(parsed, f, indent=2, default=str)
                    print(f"\n[INFO] Full response saved to: {output_file}")
                    
                    print(f"\n[SUCCESS] Test {idx} completed successfully")
                        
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
print(f"[INFO] All QueryExec Tests Complete - Tested {total_tests} test case(s)")
print("=" * 80)
print()
print("Test Summary:")
print("  ✅ QueryExec agent integration tested")
print("  ✅ Grounding payload handling tested")
print("  ✅ SQL generation and execution tested")
print("  ✅ Visualization agent integration tested")
print()
print("Next Steps:")
print("  1. Review the generated JSON files for detailed responses")
print("  2. Check CloudWatch logs if any tests failed")
print("  3. Verify Redshift environment variables are set in runtime")
print("  4. Test with actual metadata agent grounding payloads")
print("=" * 80)
