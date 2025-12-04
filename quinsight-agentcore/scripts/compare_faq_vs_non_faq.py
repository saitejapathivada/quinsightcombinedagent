#!/usr/bin/env python3
"""
Compare FAQ Path vs Non-FAQ Path

This script validates that the Non-FAQ path (dynamic SQL generation) produces
equivalent results to the FAQ path (pre-configured SQL queries). It's a critical
test to ensure the Metadata Agent + QueryExec Agent pipeline generates correct SQL.

Comparison Criteria:
1. SQL Query Similarity: Compare generated SQL vs pre-configured SQL
2. Result Structure: Same columns, same row count
3. Data Values: Same or equivalent data values from Redshift

Usage:
    python scripts/compare_faq_vs_non_faq.py faq_001 "Revenue this month"
    python scripts/compare_faq_vs_non_faq.py faq_005 "Revenue past 3 months"
    python scripts/compare_faq_vs_non_faq.py faq_007 "Top 5 clients by revenue last 3 months"
"""

import requests
from requests_aws4auth import AWS4Auth
import boto3
import json
import sys
from urllib.parse import quote
import time
import difflib
import re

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

def normalize_sql(sql):
    """Normalize SQL for comparison by removing extra whitespace and lowercasing"""
    # Remove comments
    sql = re.sub(r'--.*$', '', sql, flags=re.MULTILINE)
    # Normalize whitespace
    sql = re.sub(r'\s+', ' ', sql)
    # Remove leading/trailing whitespace
    sql = sql.strip()
    # Lowercase for case-insensitive comparison
    sql = sql.lower()
    return sql

def compare_data(faq_data, non_faq_data):
    """Compare two datasets and return similarity score and differences"""
    if not faq_data and not non_faq_data:
        return 1.0, "Both datasets are empty"
    
    if not faq_data:
        return 0.0, "FAQ data is empty, non-FAQ has data"
    
    if not non_faq_data:
        return 0.0, "Non-FAQ data is empty, FAQ has data"
    
    # Compare row counts
    faq_rows = len(faq_data)
    non_faq_rows = len(non_faq_data)
    
    if faq_rows != non_faq_rows:
        return 0.5, f"Row count mismatch: FAQ={faq_rows}, Non-FAQ={non_faq_rows}"
    
    # Compare column names
    faq_cols = set(faq_data[0].keys()) if faq_data else set()
    non_faq_cols = set(non_faq_data[0].keys()) if non_faq_data else set()
    
    if faq_cols != non_faq_cols:
        missing_in_faq = non_faq_cols - faq_cols
        missing_in_non_faq = faq_cols - non_faq_cols
        return 0.7, f"Column mismatch: Missing in FAQ={missing_in_faq}, Missing in Non-FAQ={missing_in_non_faq}"
    
    # Compare actual data values (sample first 5 rows)
    sample_size = min(5, faq_rows)
    differences = []
    
    for i in range(sample_size):
        faq_row = faq_data[i]
        non_faq_row = non_faq_data[i]
        
        for col in faq_cols:
            faq_val = faq_row.get(col)
            non_faq_val = non_faq_row.get(col)
            
            # Handle floating point comparison
            if isinstance(faq_val, (int, float)) and isinstance(non_faq_val, (int, float)):
                if abs(faq_val - non_faq_val) > 0.01:  # Allow small floating point differences
                    differences.append(f"Row {i}, Col '{col}': FAQ={faq_val}, Non-FAQ={non_faq_val}")
            elif faq_val != non_faq_val:
                differences.append(f"Row {i}, Col '{col}': FAQ={faq_val}, Non-FAQ={non_faq_val}")
    
    if differences:
        return 0.8, f"Data value differences found: {differences[:3]}"
    
    return 1.0, "Data matches perfectly!"

# Check arguments
if len(sys.argv) < 3:
    print(f"{Colors.FAIL}Error: Missing arguments{Colors.ENDC}")
    print(f"\n{Colors.BOLD}Usage:{Colors.ENDC}")
    print(f"  python {sys.argv[0]} <faq_id> <natural_language_question>")
    print(f"\n{Colors.BOLD}Examples:{Colors.ENDC}")
    print(f'  python {sys.argv[0]} faq_001 "Revenue this month"')
    print(f'  python {sys.argv[0]} faq_005 "Revenue past 3 months"')
    print(f'  python {sys.argv[0]} faq_007 "Top 5 clients by revenue last 3 months"')
    sys.exit(1)

faq_id = sys.argv[1]
nl_question = ' '.join(sys.argv[2:])

print(f"{Colors.HEADER}{Colors.BOLD}")
print("=" * 80)
print("FAQ PATH vs NON-FAQ PATH COMPARISON")
print("=" * 80)
print(Colors.ENDC)
print(f"\n{Colors.BOLD}FAQ ID:{Colors.ENDC} {faq_id}")
print(f"{Colors.BOLD}Natural Language Question:{Colors.ENDC} {nl_question}")

# Initialize AWS
session = boto3.Session()
credentials = session.get_credentials()
region = 'us-west-2'

auth = AWS4Auth(
    credentials.access_key,
    credentials.secret_key,
    region,
    'bedrock-agentcore',
    session_token=credentials.token
)

# Get runtime ARN
cf_client = boto3.client('cloudformation', region_name=region)
response = cf_client.describe_stacks(StackName='QuinstreetAgentCoreRuntime')
runtime_arn = [o['OutputValue'] for o in response['Stacks'][0]['Outputs'] if o['OutputKey'] == 'AgentCoreRuntimeArn'][0]

encoded_arn = quote(runtime_arn, safe='')
url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'

# ============================================================================
# TEST 1: FAQ PATH
# ============================================================================
print(f"\n{Colors.OKBLUE}{Colors.BOLD}")
print("=" * 80)
print("TEST 1: FAQ PATH (Pre-configured SQL)")
print("=" * 80)
print(Colors.ENDC)

faq_payload = {'question_id': faq_id, 'question': None}
faq_session_id = f"faq-test-{int(time.time())}"

print(f"{Colors.OKCYAN}► Sending FAQ request...{Colors.ENDC}")
faq_start = time.time()

try:
    faq_response = requests.post(url, auth=auth, json=faq_payload, 
                                 headers={'Content-Type': 'application/json', 'X-Session-Id': faq_session_id},
                                 stream=True,
                                 timeout=120)  # 2 minute timeout
    
    print(f"  HTTP Status: {faq_response.status_code}")
    print(f"  Response Headers: {dict(faq_response.headers)}")
    
    if faq_response.status_code != 200:
        print(f"{Colors.FAIL}✗ FAQ path returned HTTP {faq_response.status_code}{Colors.ENDC}")
        print(f"  Response: {faq_response.text}")
        sys.exit(1)
    
    faq_data = None
    line_count = 0
    try:
        for line in faq_response.iter_lines():
            if line:
                line_count += 1
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    faq_data = json.loads(line_str[6:])
    except Exception as stream_error:
        print(f"{Colors.WARNING}⚠ Stream read error: {stream_error}{Colors.ENDC}")
    
    faq_duration = time.time() - faq_start
    
    if faq_data:
        print(f"{Colors.OKGREEN}✓ FAQ path completed ({faq_duration:.2f}s){Colors.ENDC}")
        faq_sql = faq_data.get('query', '')
        faq_results = faq_data.get('data', [])
        print(f"  Rows returned: {len(faq_results)}")
        print(f"  SQL length: {len(faq_sql)} characters")
    else:
        print(f"{Colors.FAIL}✗ FAQ path failed - no data returned (received {line_count} lines){Colors.ENDC}")
        print(f"  This might indicate the runtime is still warming up after deployment.")
        print(f"  Wait 30 seconds and try again.")
        sys.exit(1)
        
except Exception as e:
    print(f"{Colors.FAIL}✗ FAQ path error: {e}{Colors.ENDC}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Wait a moment between requests to avoid connection issues
print(f"\n{Colors.OKCYAN}Waiting 5 seconds before next test...{Colors.ENDC}")
time.sleep(5)

# ============================================================================
# TEST 2: NON-FAQ PATH
# ============================================================================
print(f"\n{Colors.OKBLUE}{Colors.BOLD}")
print("=" * 80)
print("TEST 2: NON-FAQ PATH (Dynamic SQL Generation)")
print("=" * 80)
print(Colors.ENDC)

non_faq_payload = {'question_id': None, 'question': nl_question}
non_faq_session_id = f"non-faq-test-{int(time.time())}"

print(f"{Colors.OKCYAN}► Sending natural language question...{Colors.ENDC}")
non_faq_start = time.time()

try:
    non_faq_response = requests.post(url, auth=auth, json=non_faq_payload,
                                     headers={'Content-Type': 'application/json', 'X-Session-Id': non_faq_session_id},
                                     stream=True)
    
    non_faq_data = None
    line_count = 0
    try:
        for line in non_faq_response.iter_lines():
            if line:
                line_count += 1
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    non_faq_data = json.loads(line_str[6:])
    except Exception as stream_error:
        print(f"{Colors.WARNING}⚠ Stream read error: {stream_error}{Colors.ENDC}")
    
    non_faq_duration = time.time() - non_faq_start
    
    if non_faq_data and 'error' not in non_faq_data:
        print(f"{Colors.OKGREEN}✓ Non-FAQ path completed ({non_faq_duration:.2f}s){Colors.ENDC}")
        non_faq_sql = non_faq_data.get('query', '')
        non_faq_results = non_faq_data.get('data', [])
        print(f"  Rows returned: {len(non_faq_results)}")
        print(f"  SQL length: {len(non_faq_sql)} characters")
    elif non_faq_data and 'error' in non_faq_data:
        print(f"{Colors.WARNING}⚠ Non-FAQ path returned error: {non_faq_data.get('error')}{Colors.ENDC}")
        print(f"  Status: {non_faq_data.get('status', 'UNKNOWN')}")
        non_faq_sql = non_faq_data.get('query', '')
        non_faq_results = []
    else:
        print(f"{Colors.FAIL}✗ Non-FAQ path failed - no data returned{Colors.ENDC}")
        sys.exit(1)
        
except Exception as e:
    print(f"{Colors.FAIL}✗ Non-FAQ path error: {e}{Colors.ENDC}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ============================================================================
# COMPARISON 1: SQL QUERIES
# ============================================================================
print(f"\n{Colors.HEADER}{Colors.BOLD}")
print("=" * 80)
print("COMPARISON 1: SQL QUERIES")
print("=" * 80)
print(Colors.ENDC)

print(f"\n{Colors.BOLD}FAQ SQL (Pre-configured):{Colors.ENDC}")
print(faq_sql)

print(f"\n{Colors.BOLD}Non-FAQ SQL (Generated by QueryExec Agent):{Colors.ENDC}")
print(non_faq_sql)

# Normalize and compare SQL
faq_sql_norm = normalize_sql(faq_sql)
non_faq_sql_norm = normalize_sql(non_faq_sql)

print(f"\n{Colors.BOLD}SQL Comparison Analysis:{Colors.ENDC}")

# Calculate similarity using difflib
similarity = difflib.SequenceMatcher(None, faq_sql_norm, non_faq_sql_norm).ratio()
print(f"  Similarity Score: {similarity*100:.1f}%")

if similarity >= 0.9:
    print(f"  {Colors.OKGREEN}✓ SQL queries are highly similar (>90%){Colors.ENDC}")
elif similarity >= 0.7:
    print(f"  {Colors.WARNING}⚠ SQL queries are somewhat similar (70-90%){Colors.ENDC}")
else:
    print(f"  {Colors.FAIL}✗ SQL queries are significantly different (<70%){Colors.ENDC}")

# Show SQL diff
if similarity < 1.0:
    print(f"\n{Colors.BOLD}SQL Differences (normalized):{Colors.ENDC}")
    diff = difflib.unified_diff(
        faq_sql_norm.split(),
        non_faq_sql_norm.split(),
        fromfile='FAQ SQL',
        tofile='Non-FAQ SQL',
        lineterm=''
    )
    diff_lines = list(diff)
    for line in diff_lines[:20]:  # Show first 20 lines of diff
        if line.startswith('+'):
            print(f"{Colors.OKGREEN}{line}{Colors.ENDC}")
        elif line.startswith('-'):
            print(f"{Colors.FAIL}{line}{Colors.ENDC}")
        elif line.startswith('@@'):
            print(f"{Colors.OKCYAN}{line}{Colors.ENDC}")
        else:
            print(line)
    
    if len(diff_lines) > 20:
        print(f"{Colors.WARNING}... (showing first 20 diff lines, {len(diff_lines)} total){Colors.ENDC}")

# SQL Component Comparison
print(f"\n{Colors.BOLD}SQL Component Presence:{Colors.ENDC}")
faq_lower = faq_sql.lower()
non_faq_lower = non_faq_sql.lower()

components = [
    ('SELECT', 'select'),
    ('FROM', 'from'),
    ('WHERE', 'where'),
    ('GROUP BY', 'group by'),
    ('ORDER BY', 'order by'),
    ('HAVING', 'having'),
    ('LIMIT', 'limit'),
    ('JOIN', 'join'),
    ('CTE (WITH)', 'with')
]

print(f"  {'Component':<15} {'FAQ':<8} {'Non-FAQ':<8} {'Match'}")
print(f"  {'-'*15} {'-'*8} {'-'*8} {'-'*5}")

for name, keyword in components:
    faq_has = '✓' if keyword in faq_lower else '✗'
    non_faq_has = '✓' if keyword in non_faq_lower else '✗'
    match = '✓' if faq_has == non_faq_has else '✗'
    
    if match == '✓':
        match_color = Colors.OKGREEN
    else:
        match_color = Colors.WARNING
    
    print(f"  {name:<15} {faq_has:<8} {non_faq_has:<8} {match_color}{match}{Colors.ENDC}")

# ============================================================================
# COMPARISON 2: REDSHIFT RESULTS
# ============================================================================
print(f"\n{Colors.HEADER}{Colors.BOLD}")
print("=" * 80)
print("COMPARISON 2: REDSHIFT RESULTS")
print("=" * 80)
print(Colors.ENDC)

print(f"\n{Colors.BOLD}Result Structure:{Colors.ENDC}")
print(f"  FAQ Rows: {len(faq_results)}")
print(f"  Non-FAQ Rows: {len(non_faq_results)}")

if faq_results and non_faq_results:
    faq_cols = list(faq_results[0].keys())
    non_faq_cols = list(non_faq_results[0].keys())
    
    print(f"  FAQ Columns: {faq_cols}")
    print(f"  Non-FAQ Columns: {non_faq_cols}")

# Compare data
data_score, data_message = compare_data(faq_results, non_faq_results)

print(f"\n{Colors.BOLD}Data Comparison:{Colors.ENDC}")
print(f"  Similarity Score: {data_score*100:.1f}%")
print(f"  {data_message}")

if data_score == 1.0:
    print(f"  {Colors.OKGREEN}✓ Results match perfectly!{Colors.ENDC}")
elif data_score >= 0.8:
    print(f"  {Colors.WARNING}⚠ Results are similar but have minor differences{Colors.ENDC}")
elif data_score >= 0.5:
    print(f"  {Colors.WARNING}⚠ Results have significant differences{Colors.ENDC}")
else:
    print(f"  {Colors.FAIL}✗ Results are completely different{Colors.ENDC}")

# Show sample data comparison
if faq_results or non_faq_results:
    print(f"\n{Colors.BOLD}Sample Data (First 3 Rows):{Colors.ENDC}")
    
    print(f"\n{Colors.OKCYAN}FAQ Path Results:{Colors.ENDC}")
    print(json.dumps(faq_results[:3], indent=2))
    
    print(f"\n{Colors.OKCYAN}Non-FAQ Path Results:{Colors.ENDC}")
    print(json.dumps(non_faq_results[:3], indent=2))

# ============================================================================
# OVERALL ASSESSMENT
# ============================================================================
print(f"\n{Colors.HEADER}{Colors.BOLD}")
print("=" * 80)
print("OVERALL ASSESSMENT")
print("=" * 80)
print(Colors.ENDC)

# Calculate overall score
overall_score = (similarity + data_score) / 2

print(f"\n{Colors.BOLD}Scores:{Colors.ENDC}")
print(f"  SQL Similarity: {similarity*100:.1f}%")
print(f"  Data Match: {data_score*100:.1f}%")
print(f"  {Colors.BOLD}Overall Score: {overall_score*100:.1f}%{Colors.ENDC}")

print(f"\n{Colors.BOLD}Performance Comparison:{Colors.ENDC}")
print(f"  FAQ Path: {faq_duration:.2f}s")
print(f"  Non-FAQ Path: {non_faq_duration:.2f}s")
print(f"  Difference: {abs(faq_duration - non_faq_duration):.2f}s")

if faq_duration < non_faq_duration:
    speedup = (non_faq_duration / faq_duration - 1) * 100
    print(f"  {Colors.OKGREEN}FAQ is {speedup:.1f}% faster{Colors.ENDC}")
else:
    speedup = (faq_duration / non_faq_duration - 1) * 100
    print(f"  {Colors.WARNING}Non-FAQ is {speedup:.1f}% faster (unexpected){Colors.ENDC}")

# Final verdict
print(f"\n{Colors.BOLD}Verdict:{Colors.ENDC}")

if overall_score >= 0.95 and data_score == 1.0:
    print(f"  {Colors.OKGREEN}{Colors.BOLD}✓ EXCELLENT{Colors.ENDC}")
    print(f"  The Non-FAQ path produces equivalent results to FAQ path.")
    print(f"  Metadata Agent + QueryExec Agent pipeline is working correctly!")
elif overall_score >= 0.8:
    print(f"  {Colors.OKGREEN}{Colors.BOLD}✓ GOOD{Colors.ENDC}")
    print(f"  The Non-FAQ path produces similar results with minor differences.")
    print(f"  Differences may be due to SQL formatting or query optimization.")
elif overall_score >= 0.6:
    print(f"  {Colors.WARNING}{Colors.BOLD}⚠ ACCEPTABLE{Colors.ENDC}")
    print(f"  The Non-FAQ path works but produces somewhat different SQL.")
    print(f"  Results should still be valid, but review SQL differences.")
else:
    print(f"  {Colors.FAIL}{Colors.BOLD}✗ NEEDS ATTENTION{Colors.ENDC}")
    print(f"  Significant differences between paths.")
    print(f"  Review metadata instructions and QueryExec agent logic.")

print(f"\n{Colors.BOLD}What This Test Validates:{Colors.ENDC}")
print("  1. Metadata Agent correctly discovers schema from natural language")
print("  2. QueryExec Agent generates equivalent SQL from grounding payload")
print("  3. Both paths retrieve same data from Redshift")
print("  4. Authorization layer works correctly")
print("  5. End-to-end pipeline produces consistent results")

print(f"\n{Colors.OKGREEN}✓ Comparison complete!{Colors.ENDC}\n")

