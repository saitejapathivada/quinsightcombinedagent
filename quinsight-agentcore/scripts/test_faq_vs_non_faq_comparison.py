#!/usr/bin/env python3
"""
Compare FAQ Path vs Non-FAQ Path
Tests the same question through both paths to validate query generation

Usage:
    python scripts/test_faq_vs_non_faq_comparison.py faq_001
    python scripts/test_faq_vs_non_faq_comparison.py faq_006
"""

import requests
from requests_aws4auth import AWS4Auth
import boto3
import json
import uuid
import sys
from urllib.parse import quote

# FAQ question mappings (from seed_dynamodb.py)
FAQ_QUESTIONS = {
    'faq_001': 'Revenue this month',
    'faq_002': 'Revenue last month',
    'faq_003': 'Revenue this week',
    'faq_004': 'Revenue past 4 weeks',
    'faq_005': 'Revenue past 3 months',
    'faq_006': 'Show inquiries, revenue and RPI for past 13 months',
    'faq_007': 'Top 5 clients by Revenue (last 3 months)',
    'faq_008': 'Revenue by publisher for last month'
}

print("=" * 80)
print("FAQ vs Non-FAQ Path Comparison Test")
print("=" * 80)

# Get question_id from command line or use default
question_id = sys.argv[1] if len(sys.argv) > 1 else 'faq_001'

if question_id not in FAQ_QUESTIONS:
    print(f"ERROR: Unknown question_id '{question_id}'")
    print(f"Available: {', '.join(FAQ_QUESTIONS.keys())}")
    sys.exit(1)

natural_language_question = FAQ_QUESTIONS[question_id]

print(f"Question ID: {question_id}")
print(f"Natural Language: {natural_language_question}")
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
    stack_name = 'QuinstreetAgentCoreRuntimeV2'  # Updated for V2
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
    print("Please ensure the QuinstreetAgentCoreRuntimeV2 stack is deployed.")
    sys.exit(1)

# URL encode the ARN
encoded_arn = quote(runtime_arn, safe='')

# Correct URL format from AWS sample repo
url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'

# Get stored FAQ SQL for comparison
print("\n[INFO] Fetching stored FAQ SQL from DynamoDB...")
try:
    dynamodb = boto3.resource('dynamodb', region_name=region)
    faq_table = dynamodb.Table('quinstreet_FAQ_v2')  # Updated for V2
    response = faq_table.get_item(Key={'question_id': question_id})
    
    if 'Item' in response:
        faq_sql = response['Item'].get('sql_query', '').strip()
        print(f"[INFO] Found stored SQL for {question_id}")
    else:
        faq_sql = None
        print(f"[WARNING] No stored SQL found for {question_id}")
except Exception as e:
    print(f"[WARNING] Could not fetch FAQ SQL: {e}")
    faq_sql = None

# ============================================================================
# Test FAQ Path
# ============================================================================
print(f"\n{'='*80}")
print("TEST 1: FAQ Path (Pre-stored SQL from DynamoDB)")
print('='*80)

faq_session_id = f'test-faq-{uuid.uuid4().hex}'
faq_payload = {
    'question_id': question_id,
    'question': None
}

headers = {
    'Content-Type': 'application/json',
    'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': faq_session_id,
}

print(f"\nEndpoint: {url}")
print(f"Session ID: {faq_session_id}")
print(f"Question ID: {question_id}")
print(f"Payload: {json.dumps(faq_payload, indent=2)}")
print("\nSending request...\n")

faq_result = None
try:
    response = requests.post(
        url,
        auth=auth,
        headers=headers,
        json=faq_payload,
        timeout=180,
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
                
                faq_result = parsed
                
                print("\n[INFO] FAQ Path Response Summary:")
                print(f"  - Has query: {'query' in parsed and parsed.get('query')}")
                print(f"  - Has data: {'data' in parsed or 'result' in parsed}")
                print(f"  - Has visualization: {'visualization' in parsed}")
                if 'query' in parsed:
                    query = parsed['query']
                    print(f"  - Query length: {len(query) if query else 0} chars")
                if 'data' in parsed:
                    data = parsed['data']
                    print(f"  - Data rows: {len(data) if isinstance(data, list) else 0}")
                    
            except json.JSONDecodeError as e:
                print(f"\n[ERROR] Could not parse JSON: {e}")
                print(f"Raw response (first 500 chars): {full_response[:500]}...")
    else:
        print(f"\n[ERROR] HTTP {response.status_code} returned:")
        print(response.text[:500])
        
except Exception as e:
    print(f"\n[ERROR] {type(e).__name__}: {str(e)}")
    import traceback
    traceback.print_exc()

# ============================================================================
# Test Non-FAQ Path
# ============================================================================
print(f"\n\n{'='*80}")
print("TEST 2: Non-FAQ Path (Dynamic SQL Generation via Metadata + QueryExec)")
print('='*80)

non_faq_session_id = f'test-nonfaq-{uuid.uuid4().hex}'
non_faq_payload = {
    'question_id': None,
    'question': natural_language_question
}

headers = {
    'Content-Type': 'application/json',
    'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': non_faq_session_id,
}

print(f"\nEndpoint: {url}")
print(f"Session ID: {non_faq_session_id}")
print(f"Question: {natural_language_question}")
print(f"Payload: {json.dumps(non_faq_payload, indent=2)}")
print("\nSending request...\n")

non_faq_result = None
try:
    response = requests.post(
        url,
        auth=auth,
        headers=headers,
        json=non_faq_payload,
        timeout=300,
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
                
                non_faq_result = parsed
                
                print("\n[INFO] Non-FAQ Path Response Summary:")
                print(f"  - Has query: {'query' in parsed and parsed.get('query')}")
                print(f"  - Has data: {'data' in parsed or 'result' in parsed}")
                print(f"  - Has visualization: {'visualization' in parsed}")
                if 'query' in parsed:
                    query = parsed['query']
                    print(f"  - Query length: {len(query) if query else 0} chars")
                if 'data' in parsed:
                    data = parsed['data']
                    print(f"  - Data rows: {len(data) if isinstance(data, list) else 0}")
                if 'error' in parsed:
                    print(f"  - Error: {parsed['error'][:200]}...")
                    
            except json.JSONDecodeError as e:
                print(f"\n[ERROR] Could not parse JSON: {e}")
                print(f"Raw response (first 500 chars): {full_response[:500]}...")
    else:
        print(f"\n[ERROR] HTTP {response.status_code} returned:")
        print(response.text[:500])
        
except Exception as e:
    print(f"\n[ERROR] {type(e).__name__}: {str(e)}")
    import traceback
    traceback.print_exc()

# ============================================================================
# Comparison Results
# ============================================================================
print(f"\n\n{'='*80}")
print("COMPARISON RESULTS")
print('='*80)

# Extract SQL queries
faq_query = faq_result.get('query', '') if faq_result and isinstance(faq_result, dict) else None
non_faq_query = non_faq_result.get('query', '') if non_faq_result and isinstance(non_faq_result, dict) else None

print("\n1. SQL Query Comparison:")
print("-" * 80)

print("\n📋 FAQ Path SQL (from DynamoDB - stored):")
if faq_sql:
    print(faq_sql[:300] + ("..." if len(faq_sql) > 300 else ""))
    print(f"   Length: {len(faq_sql)} chars")
else:
    print("   ⚠️  Could not fetch stored SQL")

print("\n📋 FAQ Path SQL (from response):")
if faq_query:
    print(faq_query[:300] + ("..." if len(faq_query) > 300 else ""))
    print(f"   Length: {len(faq_query)} chars")
else:
    print("   ⚠️  No SQL in FAQ response")

print("\n📋 Non-FAQ Path SQL (generated dynamically):")
if non_faq_query:
    print(non_faq_query[:300] + ("..." if len(non_faq_query) > 300 else ""))
    print(f"   Length: {len(non_faq_query)} chars")
else:
    print("   ⚠️  No SQL in Non-FAQ response")
    if non_faq_result and 'error' in non_faq_result:
        print(f"   Error: {non_faq_result['error'][:200]}...")

# Compare SQL similarity
print("\n2. SQL Similarity Analysis:")
print("-" * 80)
if faq_sql and non_faq_query:
    # Simple comparison - check for key SQL elements
    faq_lower = faq_sql.lower()
    non_faq_lower = non_faq_query.lower()
    
    common_tables = []
    if 'bt_pl_summary_13mo_ctas' in faq_lower and 'bt_pl_summary_13mo_ctas' in non_faq_lower:
        common_tables.append('bt_pl_summary_13mo_ctas')
    
    common_columns = []
    for col in ['revenue', 'be_conversion_created_date', 'traffic_day']:
        if col in faq_lower and col in non_faq_lower:
            common_columns.append(col)
    
    print(f"   ✅ Common tables: {', '.join(common_tables) if common_tables else 'None'}")
    print(f"   ✅ Common columns: {', '.join(common_columns) if common_columns else 'None'}")
    
    if 'select' in faq_lower and 'select' in non_faq_lower:
        print("   ✅ Both queries use SELECT")
    if 'sum' in faq_lower and 'sum' in non_faq_lower:
        print("   ✅ Both queries use SUM aggregation")
    if 'group by' in faq_lower and 'group by' in non_faq_lower:
        print("   ✅ Both queries use GROUP BY")
else:
    print("   ⚠️  Cannot compare - missing SQL from one or both paths")

# Compare data
print("\n3. Data Comparison:")
print("-" * 80)
faq_data = faq_result.get('data', []) if faq_result and isinstance(faq_result, dict) else []
non_faq_data = non_faq_result.get('data', []) if non_faq_result and isinstance(non_faq_result, dict) else []

print(f"   FAQ Path: {len(faq_data) if isinstance(faq_data, list) else 0} rows")
print(f"   Non-FAQ Path: {len(non_faq_data) if isinstance(non_faq_data, list) else 0} rows")

if faq_data and non_faq_data:
    print(f"\n   ✅ Both paths returned data!")
    if len(faq_data) == len(non_faq_data):
        print("   ✅ Row counts match!")
    else:
        print(f"   ⚠️  Row counts differ: FAQ={len(faq_data)}, Non-FAQ={len(non_faq_data)}")
    
    # Compare first row structure
    if len(faq_data) > 0 and len(non_faq_data) > 0:
        faq_keys = set(faq_data[0].keys()) if isinstance(faq_data[0], dict) else set()
        non_faq_keys = set(non_faq_data[0].keys()) if isinstance(non_faq_data[0], dict) else set()
        common_keys = faq_keys & non_faq_keys
        print(f"   ✅ Common columns: {len(common_keys)} ({', '.join(list(common_keys)[:5])}...)")
elif faq_data:
    print("   ⚠️  Only FAQ path returned data")
elif non_faq_data:
    print("   ⚠️  Only Non-FAQ path returned data")
else:
    print("   ⚠️  Neither path returned data")

# Check for visualization
print("\n4. Visualization Comparison:")
print("-" * 80)
faq_viz = faq_result.get('visualization', {}) if faq_result and isinstance(faq_result, dict) else {}
non_faq_viz = non_faq_result.get('visualization', {}) if non_faq_result and isinstance(non_faq_result, dict) else {}

faq_has_viz = bool(faq_viz and isinstance(faq_viz, dict) and faq_viz.get('status') == 'complete')
non_faq_has_viz = bool(non_faq_viz and isinstance(non_faq_viz, dict) and non_faq_viz.get('status') == 'complete')

print(f"   FAQ Path: {'✅ Has visualization' if faq_has_viz else '❌ No visualization'}")
print(f"   Non-FAQ Path: {'✅ Has visualization' if non_faq_has_viz else '❌ No visualization'}")

if faq_has_viz:
    viz = faq_viz
    print(f"     - Chart type: {viz.get('visualization', {}).get('type', 'N/A')}")
    print(f"     - KPIs: {len(viz.get('kpis', []))}")
if non_faq_has_viz:
    viz = non_faq_viz
    print(f"     - Chart type: {viz.get('visualization', {}).get('type', 'N/A')}")
    print(f"     - KPIs: {len(viz.get('kpis', []))}")

# Final summary
print(f"\n{'='*80}")
print("VALIDATION SUMMARY")
print('='*80)

validation_passed = True
issues = []

if not faq_query:
    validation_passed = False
    issues.append("❌ FAQ path did not return SQL query")
if not non_faq_query:
    validation_passed = False
    issues.append("❌ Non-FAQ path did not generate SQL query")
if not faq_data:
    validation_passed = False
    issues.append("❌ FAQ path did not return data")
if not non_faq_data:
    validation_passed = False
    issues.append("❌ Non-FAQ path did not return data")

if validation_passed:
    print("✅ VALIDATION PASSED!")
    print("   ✅ FAQ path: Working correctly (uses stored SQL)")
    print("   ✅ Non-FAQ path: Working correctly (generates SQL dynamically)")
    print("   ✅ Both paths return data")
    if faq_has_viz and non_faq_has_viz:
        print("   ✅ Both paths generate visualizations")
    elif faq_has_viz or non_faq_has_viz:
        print("   ⚠️  Only one path generates visualization")
else:
    print("⚠️  VALIDATION ISSUES FOUND:")
    for issue in issues:
        print(f"   {issue}")

print(f"\n{'='*80}")
print("Test Complete!")
print('='*80)
