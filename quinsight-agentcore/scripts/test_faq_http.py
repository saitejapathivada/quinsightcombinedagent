#!/usr/bin/env python3
"""
Test FAQ Path via HTTP POST endpoint with Visualization Agent
Uses AWS SigV4 authentication

Verifies:
1. Supervisor Agent HTTP endpoint
2. FAQ Lambda invocation + SQL result handling
3. Viz Agent tool invocation + visualization parsing
"""
import requests
from requests_aws4auth import AWS4Auth
import boto3
import json
import uuid
import sys
from urllib.parse import quote

print("=" * 80)
print("Testing FAQ Path via HTTP POST (with Viz Agent)")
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
    for output in outputs:
        if output['OutputKey'] == 'AgentCoreRuntimeArn':
            runtime_arn = output['OutputValue']
            break
    
    if not runtime_arn:
        print("ERROR: Supervisor Agent Runtime ARN not found in stack outputs.")
        print("Please ensure the stack is deployed and contains AgentCoreRuntimeArn output.")
        sys.exit(1)
        
    print(f"[INFO] Found Supervisor Agent Runtime ARN: {runtime_arn}")
        
except Exception as e:
    print(f"ERROR: Failed to get Supervisor Agent Runtime ARN: {e}")
    print("Please ensure the QuinstreetAgentCoreRuntime stack is deployed.")
    sys.exit(1)

# URL encode the ARN
encoded_arn = quote(runtime_arn, safe='')

# Correct URL format from AWS sample repo
url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'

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
print(f"Testing {total_questions} question(s)")
print('='*80)

for idx, question_id in enumerate(question_ids, 1):
    print(f"\n{'='*80}")
    print(f"Test {idx}/{total_questions}: {question_id}")
    print('='*80)
    
    # Generate unique session ID for each request
    session_id = f'test-session-{uuid.uuid4().hex}'
    
    # Test FAQ request
    payload = {
        'question_id': question_id,
        'question': None
    }
    
    headers = {
        'Content-Type': 'application/json',
        'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': session_id,
    }
    
    print(f"\nEndpoint: {url}")
    print(f"Session ID: {session_id}")
    print(f"Question ID: {question_id}")
    print(f"Payload: {json.dumps(payload, indent=2)}")
    print("\nSending request...\n")
    
    try:
        response = requests.post(
            url,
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
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    print(line_str)
                    
                    # Extract data from SSE format
                    if line_str.startswith('data: '):
                        full_response = line_str[6:]
            
            print("-" * 80)
            
            # Parse and display JSON (double-encoded, need to parse twice)
            if full_response:
                try:
                    parsed = json.loads(full_response)
                    
                    # Check if it's still a string (double-encoded)
                    if isinstance(parsed, str):
                        parsed = json.loads(parsed)
                    
                    print("\n" + "=" * 80)
                    print("Parsed Response:")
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
                    
                    # Check for visualization (Viz Agent output)
                    if 'visualization' in parsed:
                        viz = parsed['visualization']
                        print("\n[INFO] Visualization Generated (Viz Agent):")
                        if isinstance(viz, dict):
                            if 'status' in viz:
                                print(f"  Status: {viz['status']}")
                            
                            # Check for chart visualization
                            if 'visualization' in viz:
                                chart = viz['visualization']
                                if isinstance(chart, dict):
                                    print(f"  Chart Type: {chart.get('type', 'N/A')}")
                            
                            # Check for KPIs
                            if 'kpis' in viz:
                                kpis = viz['kpis']
                                print(f"  KPIs: {len(kpis)}")
                                if kpis:
                                    print(f"  KPI Details:")
                                    for kpi in kpis:
                                        print(f"    - {kpi.get('label', 'N/A')}: {kpi.get('value', 'N/A')}")
                            
                            # Check for insights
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
                                        print(f"  Recommendations ({len(recs)}):")
                                        for rec in recs:
                                            if isinstance(rec, dict):
                                                print(f"    - [{rec.get('category', 'N/A')}] {rec.get('text', 'N/A')}")
                                            else:
                                                print(f"    - {rec}")
                    
                    # Print full JSON response (only for single question to avoid clutter)
                    if total_questions == 1:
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
                    
                    print("\n[INFO] Response Summary:")
                    print(f"  - Has query: {'query' in parsed}")
                    print(f"  - Has data: {'data' in parsed or 'result' in parsed}")
                    print(f"  - Has visualization: {'visualization' in parsed}")
                    if 'visualization' in parsed and isinstance(parsed['visualization'], dict):
                        viz = parsed['visualization']
                        print(f"  - Visualization status: {viz.get('status', 'N/A')}")
                        if viz.get('status') == 'complete':
                            print(f"  - Chart type: {viz.get('visualization', {}).get('type', 'N/A')}")
                            print(f"  - KPIs: {len(viz.get('kpis', []))}")
                            print(f"  - Insights: {len(viz.get('insights', {}).get('key_findings', []))}")
                    
                    # Debug trace (lambda/viz payloads) - only show for single question
                    if total_questions == 1 and 'debug_trace' in parsed:
                        debug = parsed['debug_trace']
                        print("\n[DEBUG] Debug Trace (Lambda & Viz interactions):")
                        if 'request_payload' in debug:
                            print("  • Supervisor Request Payload:")
                            print(json.dumps(debug['request_payload'], indent=2))
                        if 'lambda' in debug:
                            print("  • Lambda Invocation:")
                            print(json.dumps(debug['lambda'], indent=2))
                        if 'viz_request' in debug:
                            print("  • Viz Agent Request Metadata:")
                            print(json.dumps(debug['viz_request'], indent=2))
                        if 'viz_response_raw' in debug:
                            print("  • Viz Agent Raw Response:")
                            print(json.dumps(debug['viz_response_raw'], indent=2))
                    
                    print(f"\n[SUCCESS] Question {question_id} completed successfully")
                        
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
print(f"[INFO] All Tests Complete - Tested {total_questions} question(s)")
print("=" * 80)
