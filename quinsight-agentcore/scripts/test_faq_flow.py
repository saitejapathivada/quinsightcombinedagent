#!/usr/bin/env python3
"""
Test FAQ Path Architecture Flow

This script demonstrates the complete FAQ path architecture:
1. User Request → Supervisor Agent (HTTP POST with question_id)
2. Supervisor → DynamoDB (fetch pre-configured SQL query)
3. Supervisor → FAQ Lambda (execute SQL on Redshift)
4. FAQ Lambda → Redshift (query execution)
5. Redshift Results → FAQ Lambda → Supervisor
6. Supervisor → Viz Agent (generate visualization from results)
7. Viz Agent → Supervisor (visualization JSON)
8. Supervisor → User (final response with query + data + visualization)

Usage:
    python scripts/test_faq_flow.py                    # Test all FAQs
    python scripts/test_faq_flow.py faq_001            # Test specific FAQ
    python scripts/test_faq_flow.py 1                  # Test FAQ #1 (faq_001)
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

def print_info(message):
    """Print info message"""
    print(f"{Colors.OKBLUE}ℹ {message}{Colors.ENDC}")

def print_json(data, title=""):
    """Print formatted JSON"""
    if title:
        print(f"{Colors.BOLD}{title}:{Colors.ENDC}")
    print(json.dumps(data, indent=2))

# Initialize AWS clients and credentials
print(f"{Colors.HEADER}{Colors.BOLD}")
print("=" * 80)
print("FAQ PATH ARCHITECTURE FLOW TEST")
print("=" * 80)
print(Colors.ENDC)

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
# STEP 2: Get FAQ questions from DynamoDB
# ============================================================================
print_step(2, "FETCH AVAILABLE FAQ QUESTIONS FROM DYNAMODB")

try:
    dynamodb = boto3.resource('dynamodb', region_name=region)
    faq_table = dynamodb.Table('quinstreet_FAQ')
    
    # Scan to get all FAQ questions
    response = faq_table.scan(ProjectionExpression='question_id, question_text')
    faq_questions = response.get('Items', [])
    
    # Sort by question_id
    faq_questions.sort(key=lambda x: x['question_id'])
    
    print_success(f"Found {len(faq_questions)} FAQ questions in DynamoDB")
    print(f"\n{Colors.BOLD}Available FAQs:{Colors.ENDC}")
    for faq in faq_questions:
        print(f"  • {faq['question_id']}: {faq['question_text']}")
    
except Exception as e:
    print_error(f"Failed to fetch FAQ questions: {e}")
    sys.exit(1)

# ============================================================================
# STEP 3: Determine which FAQs to test
# ============================================================================
print_step(3, "SELECT FAQ(S) TO TEST")

if len(sys.argv) > 1:
    question_id_arg = sys.argv[1]
    # If it's just a number, convert to faq_XXX format
    if question_id_arg.isdigit():
        question_id = f'faq_{question_id_arg.zfill(3)}'
    else:
        question_id = question_id_arg
    test_questions = [q for q in faq_questions if q['question_id'] == question_id]
    if not test_questions:
        print_error(f"Question ID '{question_id}' not found in DynamoDB")
        sys.exit(1)
    print_info(f"Testing single FAQ: {question_id}")
else:
    test_questions = faq_questions
    print_info(f"Testing all {len(test_questions)} FAQs")

# ============================================================================
# STEP 4-8: Execute FAQ Flow for Each Question
# ============================================================================
print(f"\n{Colors.HEADER}{Colors.BOLD}")
print("=" * 80)
print("EXECUTING FAQ FLOW")
print("=" * 80)
print(Colors.ENDC)

results = []
for idx, faq in enumerate(test_questions, 1):
    question_id = faq['question_id']
    question_text = faq['question_text']
    
    print(f"\n{Colors.BOLD}{Colors.HEADER}")
    print("=" * 80)
    print(f"FAQ {idx}/{len(test_questions)}: {question_id}")
    print(f"Question: {question_text}")
    print("=" * 80)
    print(Colors.ENDC)
    
    # ------------------------------------------------------------------------
    # STEP 4: Send request to Supervisor Agent with question_id
    # ------------------------------------------------------------------------
    print_step(4, "SEND REQUEST TO SUPERVISOR AGENT", 
               f"Sending FAQ request with question_id: {question_id}")
    
    payload = {
        'question_id': question_id,
        'question': None  # For FAQ path, we only need question_id
    }
    
    session_id = f"test-session-{int(time.time())}"
    print(f"  Session ID: {session_id}")
    print_json(payload, "  Request Payload")
    
    try:
        start_time = time.time()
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
            continue
        
        # ------------------------------------------------------------------------
        # STEP 5: Supervisor queries DynamoDB for SQL template
        # ------------------------------------------------------------------------
        print_step(5, "SUPERVISOR → DYNAMODB", 
                   "Supervisor Agent fetches SQL query template from DynamoDB")
        print_info("(This happens inside the Supervisor Agent)")
        
        # Get the SQL from DynamoDB to show what was fetched
        try:
            faq_item = faq_table.get_item(Key={'question_id': question_id})
            sql_query = faq_item.get('Item', {}).get('sql_query', 'N/A')
            print(f"\n{Colors.BOLD}SQL Query Template Retrieved:{Colors.ENDC}")
            print(sql_query[:200] + "..." if len(sql_query) > 200 else sql_query)
        except:
            pass
        
        # ------------------------------------------------------------------------
        # STEP 6: Supervisor invokes FAQ Lambda to execute SQL
        # ------------------------------------------------------------------------
        print_step(6, "SUPERVISOR → FAQ LAMBDA → REDSHIFT",
                   "Supervisor invokes FAQ Lambda which executes SQL on Redshift")
        print_info("(FAQ Lambda connects to Redshift and executes the query)")
        
        # ------------------------------------------------------------------------
        # STEP 7: Parse streaming response from Supervisor
        # ------------------------------------------------------------------------
        print_step(7, "PARSE SUPERVISOR RESPONSE (SSE STREAM)")
        
        response_data = None
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    response_data = json.loads(line_str[6:])
        
        elapsed_time = time.time() - start_time
        
        if not response_data:
            print_error("No data received in response")
            continue
        
        print_success(f"Response received ({elapsed_time:.2f}s)")
        
        # ------------------------------------------------------------------------
        # STEP 8: Analyze complete flow results
        # ------------------------------------------------------------------------
        print_step(8, "ANALYZE FLOW RESULTS")
        
        # Check if SQL query was executed
        if 'query' in response_data:
            print_success("SQL Query Executed")
            print(f"{Colors.BOLD}Query:{Colors.ENDC}")
            print(response_data['query'][:200] + "..." if len(response_data['query']) > 200 else response_data['query'])
        else:
            print_error("No SQL query in response")
        
        # Check if data was returned
        if 'data' in response_data:
            row_count = len(response_data['data'])
            if row_count > 0:
                print_success(f"Data Retrieved: {row_count} row(s)")
                print(f"{Colors.BOLD}Sample Data (first 3 rows):{Colors.ENDC}")
                print_json(response_data['data'][:3])
            else:
                print_info("Query returned 0 rows (no data for this time period)")
        else:
            print_error("No data in response")
        
        # Check if visualization was generated
        if 'visualization' in response_data:
            viz = response_data['visualization']
            if 'visualization' in viz:
                viz_inner = viz['visualization']
                print_success("Visualization Generated by Viz Agent")
                
                # Show visualization type
                if 'visualization' in viz_inner and 'type' in viz_inner['visualization']:
                    viz_type = viz_inner['visualization']['type']
                    print(f"  Type: {viz_type}")
                
                # Show KPIs if any
                if 'kpis' in viz_inner and viz_inner['kpis']:
                    kpi_count = len(viz_inner['kpis'])
                    print(f"  KPIs: {kpi_count}")
                    for kpi in viz_inner['kpis']:
                        print(f"    • {kpi.get('label', 'N/A')}: {kpi.get('value', 'N/A')}")
                
                # Show insights
                if 'insights' in viz_inner and 'key_findings' in viz_inner['insights']:
                    findings = viz_inner['insights']['key_findings']
                    print(f"  Key Findings: {len(findings)}")
                    for finding in findings[:2]:  # Show first 2
                        print(f"    • {finding}")
            else:
                print_info("Visualization structure incomplete")
        else:
            print_info("No visualization in response")
        
        # Check for errors
        if 'error' in response_data:
            print_error(f"Error: {response_data['error']}")
            status = response_data.get('status', 'UNKNOWN')
            print(f"  Status: {status}")
        else:
            print_success("Flow completed successfully!")
        
        # ========================================================================
        # COMPLETE JSON RESPONSE FOR FRONTEND
        # ========================================================================
        print_step("FINAL", "COMPLETE JSON RESPONSE FOR FRONTEND REACT APPLICATION")
        print_info("This is the exact JSON structure the React frontend receives")
        print(f"\n{Colors.BOLD}Response Structure:{Colors.ENDC}")
        print(f"  Keys: {list(response_data.keys())}")
        print(f"  Size: {len(json.dumps(response_data))} bytes")
        print(f"\n{Colors.BOLD}Full JSON Response:{Colors.ENDC}")
        print_json(response_data)
        
        # Store result
        results.append({
            'question_id': question_id,
            'question_text': question_text,
            'success': 'error' not in response_data,
            'row_count': len(response_data.get('data', [])),
            'has_visualization': 'visualization' in response_data,
            'elapsed_time': elapsed_time
        })
        
    except Exception as e:
        print_error(f"Error during flow execution: {e}")
        import traceback
        traceback.print_exc()

# ============================================================================
# SUMMARY
# ============================================================================
print(f"\n{Colors.HEADER}{Colors.BOLD}")
print("=" * 80)
print("FLOW TEST SUMMARY")
print("=" * 80)
print(Colors.ENDC)

successful = [r for r in results if r['success']]
failed = [r for r in results if not r['success']]

print(f"\n{Colors.BOLD}Results:{Colors.ENDC}")
print(f"  Total Tests: {len(results)}")
print(f"  {Colors.OKGREEN}Successful: {len(successful)}{Colors.ENDC}")
print(f"  {Colors.FAIL}Failed: {len(failed)}{Colors.ENDC}")

if successful:
    print(f"\n{Colors.BOLD}{Colors.OKGREEN}✓ Successful FAQs:{Colors.ENDC}")
    for r in successful:
        print(f"  • {r['question_id']}: {r['question_text']}")
        print(f"    Rows: {r['row_count']}, Time: {r['elapsed_time']:.2f}s, Viz: {'Yes' if r['has_visualization'] else 'No'}")

if failed:
    print(f"\n{Colors.BOLD}{Colors.FAIL}✗ Failed FAQs:{Colors.ENDC}")
    for r in failed:
        print(f"  • {r['question_id']}: {r['question_text']}")

print(f"\n{Colors.BOLD}FAQ Path Architecture Flow:{Colors.ENDC}")
print("  1. User Request → Supervisor Agent (HTTP POST with question_id)")
print("  2. Supervisor → DynamoDB (fetch SQL query template)")
print("  3. Supervisor → FAQ Lambda (execute SQL on Redshift)")
print("  4. Redshift Results → FAQ Lambda → Supervisor")
print("  5. Supervisor → Viz Agent (generate visualization)")
print("  6. Viz Agent → Supervisor (visualization JSON)")
print("  7. Supervisor → User (complete response)")

print(f"\n{Colors.OKGREEN}✓ Flow test complete!{Colors.ENDC}\n")

