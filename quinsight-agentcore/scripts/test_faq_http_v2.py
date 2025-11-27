#!/usr/bin/env python3
"""
Test FAQ Path via HTTP POST endpoint with Visualization Agent V2 (Enhanced Prompts)
Uses AWS SigV4 authentication

Verifies:
1. Supervisor Agent V2 HTTP endpoint
2. FAQ Lambda invocation + SQL result handling
3. Viz Agent V2 tool invocation with enhanced prompts
"""
import requests
from requests_aws4auth import AWS4Auth
import boto3
import json
import uuid
import sys
from urllib.parse import quote

print("=" * 80)
print("Testing FAQ Path via HTTP POST (V2 - Enhanced Prompts)")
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

# Get Runtime ARN from CloudFormation outputs (V2 stack)
try:
    cf_client = boto3.client('cloudformation', region_name=region)
    stack_name = 'QuinstreetAgentCoreRuntimeV2'
    response = cf_client.describe_stacks(StackName=stack_name)
    outputs = response['Stacks'][0]['Outputs']
    
    runtime_arn = None
    endpoint_url = None
    for output in outputs:
        if output['OutputKey'] == 'AgentCoreRuntimeArnV2':
            runtime_arn = output['OutputValue']
        elif output['OutputKey'] == 'SupervisorEndpointV2':
            endpoint_url = output['OutputValue']
            break
    
    if not endpoint_url:
        if runtime_arn:
            # Construct URL if endpoint not found - need to URL encode the ARN
            encoded_arn = quote(runtime_arn, safe='')
            endpoint_url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
        else:
            print("ERROR: Supervisor Agent V2 Runtime ARN not found in stack outputs.")
            print("Please ensure the stack is deployed and contains AgentCoreRuntimeArnV2 output.")
            sys.exit(1)
    else:
        # The endpoint from CloudFormation might not have URL-encoded ARN, let's extract and re-encode
        # If it's already in the format, use it as-is, otherwise encode
        if '/runtimes/arn:aws:' in endpoint_url:
            # Extract ARN and re-encode properly
            import re
            arn_match = re.search(r'/runtimes/(arn:aws:[^/]+/[^/]+)/invocations', endpoint_url)
            if arn_match:
                arn = arn_match.group(1)
                encoded_arn = quote(arn, safe='')
                endpoint_url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
        
    print(f"[INFO] Found Supervisor Agent V2 Runtime ARN: {runtime_arn if runtime_arn else 'N/A'}")
    print(f"[INFO] Using V2 Endpoint: {endpoint_url}")
        
except Exception as e:
    print(f"ERROR: Failed to get Supervisor Agent V2 Runtime ARN: {e}")
    print("Please ensure the QuinstreetAgentCoreRuntimeV2 stack is deployed.")
    sys.exit(1)

# Get question_id from command line or fetch all from DynamoDB
if len(sys.argv) > 1:
    question_id_arg = sys.argv[1]
    # If it's just a number, convert to faq_XXX format
    if question_id_arg.isdigit():
        question_id = f'faq_{question_id_arg.zfill(3)}'
    else:
        question_id = question_id_arg
    question_ids = [question_id]  # Single question to test
else:
    # No argument provided - fetch all question_ids from DynamoDB
    print("[INFO] No question_id provided, fetching all questions from DynamoDB...")
    try:
        dynamodb = boto3.resource('dynamodb', region_name=region)
        faq_table = dynamodb.Table('quinstreet_FAQ')
        
        question_ids = []
        last_evaluated_key = None
        
        while True:
            scan_kwargs = {
                "ProjectionExpression": "question_id"
            }
            if last_evaluated_key:
                scan_kwargs["ExclusiveStartKey"] = last_evaluated_key
            
            response = faq_table.scan(**scan_kwargs)
            items = response.get("Items", [])
            for item in items:
                qid = item.get("question_id")
                if qid:
                    question_ids.append(str(qid))
            
            last_evaluated_key = response.get("LastEvaluatedKey")
            if not last_evaluated_key:
                break
        
        question_ids.sort()  # Sort for consistent ordering
        print(f"[INFO] Found {len(question_ids)} questions: {', '.join(question_ids)}")
        
    except Exception as e:
        print(f"[ERROR] Failed to fetch questions from DynamoDB: {e}")
        print("[INFO] Falling back to default question_id: faq_006")
        question_ids = ['faq_006']

# Test all question_ids
total_questions = len(question_ids)
print(f"\n{'='*80}")
print(f"Testing {total_questions} question(s) with V2 Enhanced Prompts")
print('='*80)

for idx, question_id in enumerate(question_ids, 1):
    print(f"\n{'='*80}")
    print(f"Test {idx}/{total_questions}: {question_id} (V2)")
    print('='*80)
    
    # Generate unique session ID for each request
    session_id = f'test-v2-session-{uuid.uuid4().hex}'
    
    # Test FAQ request
    payload = {
        'question_id': question_id,
        'question': None
    }
    
    headers = {
        'Content-Type': 'application/json',
        'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': session_id,
    }
    
    print(f"\nEndpoint: {endpoint_url}")
    print(f"Session ID: {session_id}")
    print(f"Question ID: {question_id}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    print("\nSending request to V2 endpoint...\n")
    
    try:
        response = requests.post(
            endpoint_url,
            auth=auth,
            headers=headers,
            json=payload,
            timeout=120,  # Increased timeout for full FAQ + Viz path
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
                                # If we already have a response, this might be a continuation
                                if full_response:
                                    full_response += "\n" + data_content
                                else:
                                    full_response = data_content
            except Exception as stream_error:
                print(f"\n[WARNING] Error reading stream: {stream_error}")
            
            print("-" * 80)
            
            # If no data found, check if response is empty or in different format
            if not full_response:
                if response_lines:
                    print(f"\n[WARNING] No 'data:' lines found in SSE response. Response lines: {len(response_lines)}")
                    print(f"First few lines: {response_lines[:5]}")
                    # Try to use the last non-empty line as response
                    for line in reversed(response_lines):
                        if line.strip() and not line.startswith('event:') and not line.startswith('id:'):
                            full_response = line.strip()
                            print(f"[INFO] Using last non-empty line as response: {full_response[:100]}...")
                            break
                else:
                    print("\n[WARNING] Empty response received from endpoint")
                    print(f"Response headers: {dict(response.headers)}")
                    # Don't try to access response.text after iterating - it's already consumed
                    if not has_data:
                        print("[ERROR] No data lines received in SSE stream")
                        print("[INFO] This might indicate the runtime is not responding or there's an issue with the request")
                        if total_questions == 1:
                            sys.exit(1)
                        else:
                            print(f"[WARNING] Continuing with next question...")
                            continue
            
            # Parse and display JSON (double-encoded, need to parse twice)
            if full_response:
                try:
                    parsed = json.loads(full_response)
                    
                    # Check if it's still a string (double-encoded)
                    if isinstance(parsed, str):
                        parsed = json.loads(parsed)
                    
                    print("\n" + "=" * 80)
                    print("Parsed Response (V2 Enhanced Prompts):")
                    print("=" * 80)
                    
                    # Check for SQL query
                    if 'query' in parsed:
                        query = parsed['query']
                        print("\n[INFO] SQL Query:")
                        if query:
                            print(f"{query[:200]}..." if len(query) > 200 else query)
                        else:
                            print("(No query returned)")
                    
                    # Check for data (matches expected format)
                    if 'data' in parsed:
                        data = parsed['data']
                        print(f"\n[INFO] Data Rows: {len(data)}")
                        if data:
                            print(f"First row sample:")
                            print(json.dumps(data[0], indent=2))
                    elif 'result' in parsed:
                        # Fallback to 'result' key
                        data = parsed['result']
                        print(f"\n[INFO] Data Rows: {len(data)}")
                        if data:
                            print(f"First row sample:")
                            print(json.dumps(data[0], indent=2))
                    
                    # Check for visualization (Viz Agent V2 output with enhanced prompts)
                    if 'visualization' in parsed:
                        viz = parsed['visualization']
                        print("\n[INFO] Visualization Generated (Viz Agent V2 - Enhanced Prompts):")
                        if isinstance(viz, dict):
                            if 'status' in viz:
                                print(f"  Status: {viz['status']}")
                            
                            # Check for chart visualization
                            if 'visualization' in viz:
                                chart = viz['visualization']
                                if isinstance(chart, dict):
                                    print(f"  Chart Type: {chart.get('type', 'N/A')}")
                                    print(f"  Chart Title: {chart.get('title', 'N/A')}")
                                    
                                    # Check for enhanced features
                                    if 'gradients' in chart:
                                        print(f"  Gradients: {len(chart.get('gradients', []))} gradient(s)")
                                    if 'referenceLines' in chart:
                                        print(f"  Reference Lines: {len(chart.get('referenceLines', []))} line(s)")
                                    if 'referenceAreas' in chart:
                                        print(f"  Reference Areas: {len(chart.get('referenceAreas', []))} area(s)")
                            
                            # Check for KPIs (with enhanced structure)
                            if 'kpis' in viz:
                                kpis = viz['kpis']
                                print(f"  KPIs: {len(kpis)}")
                                if kpis:
                                    print(f"  KPI Details (Enhanced):")
                                    for kpi in kpis:
                                        label = kpi.get('label', 'N/A')
                                        value = kpi.get('value', 'N/A')
                                        trend = kpi.get('trend', 'N/A')
                                        status = kpi.get('status', 'N/A')
                                        subtitle = kpi.get('subtitle', '')
                                        has_comparison = 'comparison' in kpi
                                        has_sparkline = 'sparkline_data' in kpi
                                        print(f"    - {label}: {value}")
                                        if trend and trend != 'N/A':
                                            print(f"      Trend: {trend}")
                                        if status and status != 'N/A':
                                            print(f"      Status: {status}")
                                        if subtitle:
                                            print(f"      Subtitle: {subtitle}")
                                        if has_comparison:
                                            print(f"      Comparison: Yes")
                                        if has_sparkline:
                                            print(f"      Sparkline: Yes")
                            
                            # Check for insights (with enhanced structure)
                            if 'insights' in viz:
                                insights = viz['insights']
                                if isinstance(insights, dict):
                                    if 'key_findings' in insights:
                                        findings = insights['key_findings']
                                        print(f"  Key Findings ({len(findings)}):")
                                        for finding in findings:
                                            print(f"    - {finding}")
                                    if 'recommendations' in insights:
                                        recs = insights.get('recommendations', [])
                                        print(f"  Recommendations ({len(recs)}) - Enhanced Structure:")
                                        for rec in recs:
                                            if isinstance(rec, dict):
                                                category = rec.get('category', 'N/A')
                                                text = rec.get('text', 'N/A')
                                                color = rec.get('color', 'N/A')
                                                priority = rec.get('priority', 'N/A')
                                                has_metrics = 'metrics' in rec
                                                has_actions = 'actions' in rec
                                                print(f"    - [{category}] {text}")
                                                if priority and priority != 'N/A':
                                                    print(f"      Priority: {priority}")
                                                if has_metrics:
                                                    print(f"      Metrics: Yes")
                                                if has_actions:
                                                    actions = rec.get('actions', [])
                                                    print(f"      Actions: {len(actions)} action(s)")
                                            else:
                                                print(f"    - {rec}")
                                    
                                    # Check for statistical summary
                                    if 'statistical_summary' in insights:
                                        print(f"  Statistical Summary: Yes")
                    
                    # Print full JSON response
                    print("\n" + "=" * 80)
                    print("Full JSON Response:")
                    print("=" * 80)
                    print(json.dumps(parsed, indent=2))
                    print("=" * 80)
                    
                    # Check for errors
                    if 'error' in parsed:
                        print(f"\n[ERROR] {parsed['error']}")
                        if total_questions == 1:
                            sys.exit(1)
                        else:
                            print(f"[WARNING] Continuing with next question...")
                            continue
                    
                    print("\n[INFO] Response Summary (V2):")
                    print(f"  - Has query: {'query' in parsed}")
                    print(f"  - Has data: {'data' in parsed or 'result' in parsed}")
                    print(f"  - Has visualization: {'visualization' in parsed}")
                    if 'visualization' in parsed and isinstance(parsed['visualization'], dict):
                        viz = parsed['visualization']
                        print(f"  - Visualization status: {viz.get('status', 'N/A')}")
                        if viz.get('status') == 'complete':
                            chart = viz.get('visualization', {})
                            print(f"  - Chart type: {chart.get('type', 'N/A')}")
                            print(f"  - KPIs: {len(viz.get('kpis', []))}")
                            print(f"  - Insights: {len(viz.get('insights', {}).get('key_findings', []))}")
                            print(f"  - Enhanced features: Gradients={bool(chart.get('gradients'))}, RefLines={bool(chart.get('referenceLines'))}, RefAreas={bool(chart.get('referenceAreas'))}")
                    
                    print(f"\n[SUCCESS] Question {question_id} completed successfully with V2 Enhanced Prompts")
                        
                except json.JSONDecodeError as e:
                    print(f"\n[ERROR] Could not parse JSON: {e}")
                    print(f"Raw response (first 500 chars): {full_response[:500]}...")
                    if total_questions == 1:
                        sys.exit(1)
                    else:
                        print(f"[WARNING] Continuing with next question...")
                        continue
        else:
            print(f"\n[ERROR] HTTP {response.status_code} returned:")
            print(response.text)
            if total_questions == 1:
                sys.exit(1)
            else:
                print(f"[WARNING] Continuing with next question...")
                continue
            
    except requests.exceptions.Timeout:
        print(f"\n[ERROR] Request timed out after 120 seconds for {question_id}.")
        if total_questions == 1:
            sys.exit(1)
        else:
            print(f"[WARNING] Continuing with next question...")
            continue
    except Exception as e:
        print(f"\n[ERROR] {type(e).__name__}: {str(e)} for {question_id}")
        if total_questions == 1:
            import traceback
            traceback.print_exc()
            sys.exit(1)
        else:
            print(f"[WARNING] Continuing with next question...")
            continue

print("\n" + "=" * 80)
print(f"[INFO] All V2 Tests Complete - Tested {total_questions} question(s)")
print("=" * 80)

