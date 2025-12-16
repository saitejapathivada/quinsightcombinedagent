#!/usr/bin/env python3
"""
Personal Loan (PL) Questions Testing Script

Tests all Personal Loan non-FAQ questions with component timing tracking and output capture.
Extracts ACTUAL component timings from CloudWatch logs.

Usage:
    python model-optimization/test_pl_questions.py llama4-scout [--token TOKEN]
"""

import requests
import boto3
import json
import sys
import time
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote
from typing import Dict, List, Any, Optional

# Try to import msal for OAuth
try:
    import msal
    MSAL_AVAILABLE = True
except ImportError:
    MSAL_AVAILABLE = False

# Color codes
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_header(text):
    print(f"\n{Colors.HEADER}{Colors.BOLD}{text}{Colors.ENDC}")

def print_success(text):
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_error(text):
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")

def print_info(text):
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")

def print_warning(text):
    print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")

# Personal Loan Questions organized by category
# Total: 69 non-FAQ questions across 10 categories
PL_QUESTIONS = {
    "Revenue Insights": [
        "Show month-over-month revenue for all data.",
        "Show month-over-month revenue for the last 13 months.",
        "What is the revenue for Turndown for 2024 (month wise)?",
        "What is the revenue for Turndown publisher category for 2024 month wise?",
        "Show revenue month wise for all publisher categories for 2024.",
        "Show revenue month wise breakdown for all publisher categories for the entire dataset.",
        "For Apr '25, show inquiries, revenue, and RPI for top 10 publishers by revenue share.",
        "Show revenue for Credible publishers in April 2025.",
        "Get revenue for Turndown for May 2024.",
        "Revenue for 23 June 2025.",
        "Revenue for June 2023.",
        "Revenue for October 2024 from Credible.",
    ],
    "Publisher Performance": [
        "Show top 10 publishers by revenue for a given month (e.g., May, March, April, June).",
        "Show top 10 publishers by commission for a specific month.",
        "Show top 10 publishers by media cost for a month.",
        "Group publisher sub-accounts into top-level publishers, then show top 10.",
        "Why is revenue inconsistent across publisher accounts?",
        "Why is the RPI different across sub-accounts (e.g., Credible G1_PLDP)?",
        "Show inquiries, revenue, and RPI by sub-account for a given publisher.",
        "Break down revenue for a publisher by different client categories.",
        "What are the top 5 publishers under each category by revenue?",
        "Show injuries (inquiries), revenue, cost, RPI, margin $, margin % for top 10 publishers for a month.",
        "Show the affiliate key when publisher name is missing.",
        "Do you find duplicate classification in publisher metadata?",
        "How many metadata records exist for a given publisher?",
        "Which publishers generated at least $100K margin in April 2025?",
    ],
    "Inquiry / Click / Lead Metrics": [
        "How many true inquiries were recorded on a specific date?",
        "What publisher generated the truest inquiries on a specific date?",
        "How many clicks were recorded on a specific date?",
        "Which client generated the most clicks on a specific date?",
        "Which lender client generated the most clicks in a given month?",
        "What was their click-through rate (CTR)?",
        "Did these clients have higher CTR in the prior month?",
        "What publishers contributed the most to the CTR increase?",
        "Show inquiries month-over-month for a specific publisher (e.g., EPCVIP).",
        "Has any publisher stopped producing shipped leads this month compared to earlier in the year?",
        "Compare shipped leads between two months.",
        "What client had the most shipped leads in a month?",
        "Which client had the largest percentage increase in shipped leads month-to-month?",
    ],
    "Loan Purpose Insights": [
        "What are the most profitable loan purposes for the last 6 months?",
        "For the first three months of 2025, what loan purposes were the most profitable?",
        "For \"Medical/Dental\" loan purpose, what are the top 10 clients by revenue & shipped leads?",
        "Who are the top publishers for the \"Medical/Dental\" loan purpose?",
    ],
    "State / Geography Analytics": [
        "Show revenue by state for a specific month (e.g., June, April).",
        "What are the most profitable states for debt consolidation loans?",
        "What are the most profitable geographic states for the last 6 months?",
        "Show top 10 states by revenue for a specific month.",
        "For Q2 2025, which states were the most profitable?",
        "For Q2 2025, which states were the least profitable?",
        "Which states have the lowest margin percentage?",
        "Show revenue breakdown by client for a specific state (e.g., MS).",
    ],
    "Profitability / Margin Analysis": [
        "Which states are most profitable (highest margin dollars) for a given month?",
        "Why do some states have unusually high margin per inquiry?",
        "Show margin metrics (margin $, margin %, RPI, RPL) for publishers or states.",
    ],
    "Client-Level Performance": [
        "Which lenders generated the most revenue for specific publishers?",
        "For selected lenders, show revenue breakdown by loan purpose.",
        "For selected lenders, break down revenue by publisher.",
        "What client types are available?",
        "What are the different client groupings used?",
    ],
    "Data Dictionary / Metadata Questions": [
        "What dimensions are available in this data source?",
        "What measures exist in this data source?",
        "What is the database start date and end date?",
    ],
    "Filtering / Data Logic Questions": [
        "Don't apply true inquiry filters when calculating certain metrics.",
        "Why were certain publishers grouped together?",
        "What logic was used to group specific publisher accounts?",
        "Why is the RPI or revenue inconsistent between two similar queries?",
    ],
    "CPI, Conversion, and Cost Metrics": [
        "What is the CPI for Turndown for 2024 and 2025?",
        "Get form submit-rates for turndown/marketing for a given year.",
        "Show whether conversions explain a revenue drop for a given month.",
    ],
}

# Flatten all questions into a single list with category tracking
ALL_PL_QUESTIONS = []
for category, questions in PL_QUESTIONS.items():
    for idx, question in enumerate(questions, 1):
        ALL_PL_QUESTIONS.append({
            "category": category,
            "number": idx,
            "question": question,
            "full_id": f"{category}_{idx}"
        })

def get_oauth_token(azure_config: Dict[str, Any], manual_token: Optional[str] = None) -> str:
    """Get OAuth token for authentication."""
    if manual_token:
        return manual_token
    
    if not azure_config.get("enabled"):
        raise ValueError("Azure AD is not enabled in config")
    
    if not MSAL_AVAILABLE:
        print_error("MSAL library is not available. Please install it:")
        print_info("  pip install msal")
        print_info("  OR provide a token manually using --token option")
        raise ValueError("Azure AD authentication required - MSAL library not available")
    
    authority = f"https://login.microsoftonline.com/{azure_config['tenant_id']}"
    app = msal.PublicClientApplication(
        client_id=azure_config["client_id"],
        authority=authority,
    )
    scopes = [f"api://{azure_config['client_id']}/Quinstreet.Read"]
    
    accounts = app.get_accounts()
    result = None
    
    if accounts:
        result = app.acquire_token_silent(scopes, account=accounts[0])
    
    if not result:
        print_info("No cached token found. Initiating device code flow...")
        flow = app.initiate_device_flow(scopes=scopes)
        if "user_code" not in flow:
            raise ValueError("Failed to create device flow")
        
        print_info(f"Please visit: {flow['verification_uri']}")
        print_info(f"Enter code: {flow['user_code']}")
        result = app.acquire_token_by_device_flow(flow)
    
    if "access_token" in result:
        return result["access_token"]
    else:
        raise ValueError(f"Failed to acquire token: {result.get('error_description', 'Unknown error')}")

def load_config(priority: str) -> Dict[str, Any]:
    """Load configuration from env/{priority}.json"""
    config_path = Path(__file__).parent.parent / "env" / f"{priority}.json"
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, 'r') as f:
        return json.load(f)

def get_runtime_endpoint(stack_name: str = "QuinstreetAgentCoreRuntimeV2", region: str = "us-west-2") -> str:
    """Get Supervisor Agent endpoint from CloudFormation stack."""
    # Known runtime ARN from deployment (fallback if CloudFormation query fails)
    KNOWN_RUNTIME_ARN = "arn:aws:bedrock-agentcore:us-west-2:635442761850:runtime/quinstreet_supervisor_v2-dZ2xj9Hace"
    
    cf_client = boto3.client('cloudformation', region_name=region)
    try:
        response = cf_client.describe_stacks(StackName=stack_name)
        outputs = response['Stacks'][0].get('Outputs', [])
        
        runtime_arn = next((o['OutputValue'] for o in outputs if o['OutputKey'] == 'AgentCoreRuntimeArn'), None)
        if not runtime_arn:
            print_warning(f"AgentCoreRuntimeArn not found in stack outputs, using known ARN")
            runtime_arn = KNOWN_RUNTIME_ARN
        
        from urllib.parse import quote
        encoded_arn = quote(runtime_arn, safe='')
        endpoint = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
        return endpoint
    except Exception as e:
        print_warning(f"Failed to get runtime endpoint from stack {stack_name}: {e}, using known ARN")
        # Fallback to known runtime ARN
        from urllib.parse import quote
        encoded_arn = quote(KNOWN_RUNTIME_ARN, safe='')
        endpoint = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
        return endpoint

def get_runtime_log_group(stack_name: str = "QuinstreetAgentCoreRuntimeV2", region: str = "us-west-2") -> Optional[str]:
    """Get the actual CloudWatch log group name for the runtime."""
    logs_client = boto3.client('logs', region_name=region)
    cf_client = boto3.client('cloudformation', region_name=region)
    
    try:
        # Get runtime ARN from stack outputs
        response = cf_client.describe_stacks(StackName=stack_name)
        outputs = response['Stacks'][0].get('Outputs', [])
        runtime_arn = next((o['OutputValue'] for o in outputs if o['OutputKey'] == 'AgentCoreRuntimeArn'), None)
        
        if not runtime_arn:
            # Fallback to Lambda log group
            return "/aws/lambda/quinstreet-query-exec-handler-v2"
        
        # Extract runtime name from ARN (format: arn:aws:bedrock-agentcore:region:account:runtime/runtime-name)
        runtime_name = runtime_arn.split('/')[-1]
        
        # Log group format: /aws/bedrock-agentcore/runtimes/{runtime-name}-DEFAULT
        log_group = f"/aws/bedrock-agentcore/runtimes/{runtime_name}-DEFAULT"
        
        # Verify log group exists
        try:
            logs_client.describe_log_groups(logGroupNamePrefix=log_group, limit=1)
            return log_group
        except:
            # Try to find it by prefix
            prefix = f"/aws/bedrock-agentcore/runtimes/{runtime_name.split('-')[0]}"
            response = logs_client.describe_log_groups(logGroupNamePrefix=prefix)
            for lg in response.get('logGroups', []):
                if runtime_name in lg['logGroupName']:
                    return lg['logGroupName']
            # Fallback to Lambda log group
            return "/aws/lambda/quinstreet-query-exec-handler-v2"
    except Exception as e:
        print_warning(f"Could not determine log group: {e}, using Lambda log group")
        return "/aws/lambda/quinstreet-query-exec-handler-v2"

def extract_all_timings_from_cloudwatch(
    log_group: str,
    start_time: datetime,
    end_time: datetime,
    test_results: List[Dict[str, Any]],
    stack_name: str = "QuinstreetAgentCoreRuntimeV2"
) -> Dict[str, Dict[str, Any]]:
    """
    Extract ALL component timings and Strands metrics from CloudWatch logs for all test results.
    Returns a dict mapping request_timestamp to component timings and agent metrics.
    """
    logs_client = boto3.client('logs')
    
    # Query for both PERF and METRICS logs (FAQ and Non-FAQ paths)
    query = """
fields @timestamp, @message
| parse @message /"body":"(?<body>[^"]+)"/
| fields @timestamp, coalesce(body, @message) as log_body
| filter log_body like /\\[PERF\\]/ 
    or log_body like /\\[METRICS\\]/
| sort @timestamp asc
"""
    
    try:
        # Start query
        start_query_response = logs_client.start_query(
            logGroupName=log_group,
            startTime=int(start_time.timestamp()),
            endTime=int(end_time.timestamp()),
            queryString=query,
            limit=200  # Should be enough for all PL questions
        )
        
        query_id = start_query_response['queryId']
        
        # Wait for query to complete (with timeout)
        max_wait = 90  # Increased from 60 to 90 seconds for better reliability
        wait_time = 0
        print_info(f"Started CloudWatch query: {query_id}")
        while wait_time < max_wait:
            time.sleep(2)
            wait_time += 2
            
            response = logs_client.get_query_results(queryId=query_id)
            if response['status'] == 'Complete':
                print_success(f"CloudWatch query completed in {wait_time}s")
                break
            elif response['status'] == 'Failed':
                print_warning(f"CloudWatch query failed: {response.get('statistics', {})}")
                return {}
        
        if response['status'] != 'Complete':
            print_warning(f"CloudWatch query timed out after {max_wait}s")
            return {}
        
        # Parse results - match logs to tests by request ID
        results = response.get('results', [])
        print_info(f"Found {len(results)} log entries in CloudWatch query")
        matched_timings = {}
        
        # Extract all log entries with timestamps
        log_entries = []
        for result in results:
            message = None
            timestamp = None
            # Extract fields from query results
            for field in result:
                field_name = field['field']
                field_value = field['value']
                
                if field_name == '@timestamp':
                    timestamp = field_value
                elif field_name == 'log_body':
                    message = field_value
                elif field_name == 'body' and message is None:
                    message = field_value
                elif field_name == '@message' and message is None:
                    message = field_value
            
            if message and timestamp:
                try:
                    # Parse timestamp
                    try:
                        log_time = datetime.fromtimestamp(int(timestamp) / 1000, tz=timezone.utc)
                    except (ValueError, TypeError):
                        try:
                            timestamp_clean = timestamp.split('.')[0] if '.' in timestamp else timestamp
                            log_time = datetime.strptime(timestamp_clean, '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)
                        except:
                            continue
                    
                    # Clean up message
                    if message.startswith('2025-') or message.startswith('2024-'):
                        perf_match = re.search(r'\[(?:PERF|METRICS)\].*', message)
                        if perf_match:
                            message = perf_match.group(0)
                    
                    log_entries.append((log_time, message))
                except Exception as e:
                    continue
        
        # Match log entries to test results by request ID
        for test_result in test_results:
            request_timestamp = test_result.get('request_timestamp')
            if not request_timestamp:
                continue
            
            # Generate request ID pattern (server-side format: req-{timestamp_ms})
            request_id_pattern = f"req-{int(request_timestamp * 1000)}"
            
            # Find matching log entries (within 2 seconds tolerance) - collect all related logs
            matching_logs = []
            
            for log_time, log_message in log_entries:
                # Extract request ID from log message
                id_match = re.search(r'id=([^,\s]+)', log_message)
                if id_match:
                    log_request_id = id_match.group(1)
                    # Check if request IDs match (with tolerance)
                    try:
                        # Extract timestamp from request ID
                        if log_request_id.startswith('req-'):
                            log_id_ts = int(log_request_id[4:]) / 1000
                            diff_ms = abs((log_id_ts - request_timestamp) * 1000)
                            if diff_ms < 2000:  # 2 second tolerance
                                matching_logs.append((log_time, log_message))
                    except:
                        pass
            
            if matching_logs:
                # Parse all matching logs to extract timings and metrics
                timings = {}
                agent_metrics = {}
                
                for _, log_message in matching_logs:
                    # Parse PERF logs for component timings (both FAQ and Non-FAQ paths)
                    if '[PERF]' in log_message:
                        perf_timings = parse_timings_from_log(log_message)
                        if perf_timings:
                            timings.update(perf_timings)
                            path_type = perf_timings.get('path_type', 'unknown')
                            # Log which path type was detected (for debugging)
                            if len(matching_logs) <= 3:  # Only log for small sets to avoid spam
                                print_info(f"Parsed {path_type.upper()} path timings for request {request_id_pattern}")
                    
                    # Parse METRICS logs for Strands agent metrics
                    if '[METRICS]' in log_message:
                        metrics = parse_strands_metrics_from_log(log_message)
                        if metrics:
                            agent_name = metrics.pop('agent_name', 'unknown')
                            agent_metrics[agent_name] = metrics
                            # Log which agent metrics were found (for debugging)
                            if len(matching_logs) <= 3:  # Only log for small sets to avoid spam
                                print_info(f"Found {agent_name.capitalize()} Agent metrics for request {request_id_pattern}")
                
                if timings or agent_metrics:
                    matched_timings[request_timestamp] = {
                        'component_timings': timings,
                        'agent_metrics': agent_metrics
                    }
                    test_result['actual_timings_used'] = True
        
        print_info(f"Matched {len(matched_timings)}/{len(test_results)} CloudWatch timing entries")
        return matched_timings
        
    except Exception as e:
        print_warning(f"Failed to extract CloudWatch timings: {e}")
        return {}

def parse_timings_from_log(log_message: str) -> Optional[Dict[str, float]]:
    """Parse component timings from a [PERF] log message (both FAQ and Non-FAQ paths)."""
    try:
        # Pattern 1: Non-FAQ path complete - total_time=X.XXXs, metadata_time=Y.YYYs, queryexec_time=Z.ZZZs, viz_time=W.WWWs, overhead=U.UUUs
        pattern1 = r'Non-FAQ path complete.*?total_time=([\d.]+)s.*?metadata_time=([\d.]+)s.*?queryexec_time=([\d.]+)s.*?viz_time=([\d.]+)s.*?overhead=([\d.]+)s'
        match1 = re.search(pattern1, log_message)
        if match1:
            return {
                'total': float(match1.group(1)),
                'metadata_time': float(match1.group(2)),
                'queryexec_time': float(match1.group(3)),
                'viz_time': float(match1.group(4)),
                'overhead': float(match1.group(5)),
                'path_type': 'non-faq'
            }
        
        # Pattern 2: Non-FAQ path complete (without overhead) - total_time=X.XXX, metadata_time=Y.YYY, queryexec_time=Z.ZZZ, viz_time=W.WWW
        pattern2 = r'Non-FAQ path complete.*?total_time=([\d.]+).*?metadata_time=([\d.]+).*?queryexec_time=([\d.]+).*?viz_time=([\d.]+)'
        match2 = re.search(pattern2, log_message)
        if match2:
            total = float(match2.group(1))
            metadata_time = float(match2.group(2))
            queryexec_time = float(match2.group(3))
            viz_time = float(match2.group(4))
            overhead = total - metadata_time - queryexec_time - viz_time
            if overhead < 0:
                overhead = 0
            return {
                'total': total,
                'metadata_time': metadata_time,
                'queryexec_time': queryexec_time,
                'viz_time': viz_time,
                'overhead': overhead,
                'path_type': 'non-faq'
            }
        
        # Pattern 3: FAQ path complete - total_time=X.XXXs, faq_lambda_time=Y.YYYs, viz_time=Z.ZZZs
        pattern3 = r'FAQ path complete.*?total_time=([\d.]+)s.*?faq_lambda_time=([\d.]+)s.*?viz_time=([\d.]+)s'
        match3 = re.search(pattern3, log_message)
        if match3:
            total = float(match3.group(1))
            faq_lambda_time = float(match3.group(2))
            viz_time = float(match3.group(3))
            overhead = total - faq_lambda_time - viz_time
            if overhead < 0:
                overhead = 0
            return {
                'total': total,
                'faq_lambda_time': faq_lambda_time,
                'queryexec_time': faq_lambda_time,  # FAQ lambda includes query execution
                'viz_time': viz_time,
                'metadata_time': 0.0,  # FAQ path skips metadata
                'overhead': overhead,
                'path_type': 'faq'
            }
    except Exception as e:
        pass
    
    return None

def parse_strands_metrics_from_log(log_message: str) -> Optional[Dict[str, Any]]:
    """
    Parse Strands agent metrics from a [METRICS] log message.
    
    Format: [METRICS] <Agent Name> - duration=X.XXXs, cycles=N, tokens=T (in=I, out=O), latency=X.Xms
    """
    try:
        # Pattern: [METRICS] <Agent Name> - duration=X.XXXs, cycles=N, tokens=T (in=I, out=O), latency=X.Xms
        pattern = r'\[METRICS\]\s+(\w+\s+Agent)\s+-\s+duration=([\d.]+)s,\s+cycles=(\d+),\s+tokens=(\d+)\s+\(in=(\d+),\s+out=(\d+)\),\s+latency=([\d.]+)ms'
        match = re.search(pattern, log_message)
        
        if match:
            agent_name = match.group(1).strip()  # e.g., "Metadata Agent", "QueryExec Agent", "Viz Agent"
            duration = float(match.group(2))
            cycles = int(match.group(3))
            total_tokens = int(match.group(4))
            input_tokens = int(match.group(5))
            output_tokens = int(match.group(6))
            latency_ms = float(match.group(7))
            
            # Normalize agent name
            agent_name = agent_name.replace(' Agent', '').lower()  # "metadata", "queryexec", "viz"
            
            return {
                'agent_name': agent_name,
                'duration': duration,
                'cycles': cycles,
                'tokens': {
                    'total': total_tokens,
                    'input': input_tokens,
                    'output': output_tokens
                },
                'latency_ms': latency_ms
            }
    except Exception as e:
        pass
    
    return None

def test_pl_question(endpoint: str, auth_token: str, question: str, question_info: Dict, stack_name: str = "QuinstreetAgentCoreRuntimeV2") -> Dict[str, Any]:
    """Test a single PL question and return timing data with actual CloudWatch timings."""
    payload = {'question_id': None, 'question': question}
    session_id = f"test-{int(time.time())}"
    
    headers = {
        'Content-Type': 'application/json',
        'X-Session-Id': session_id,
        'Authorization': f'Bearer {auth_token}'
    }
    
    # Record timestamp for CloudWatch log lookup
    request_timestamp = time.time()
    start_time = request_timestamp
    
    try:
        response = requests.post(
            endpoint,
            json=payload,
            headers=headers,
            stream=True,
            timeout=120  # 2 minute timeout per question
        )
        
        if response.status_code != 200:
            return {
                'success': False,
                'error': f"HTTP {response.status_code}",
                'duration': time.time() - start_time,
                'question': question,
                'question_info': question_info
            }
        
        # Parse streaming response
        # The supervisor sends multiple data: lines (pipeline_progress, final_response)
        # We need to find the final_response which contains query, data, and visualization
        # The final_response is the LAST message with type='final_response'
        response_data = None
        last_progress = None
        line_count = 0
        
        try:
            for line in response.iter_lines(decode_unicode=True):
                if line:
                    line_count += 1
                    if line.startswith('data: '):
                        try:
                            data = json.loads(line[6:])
                            # Look for final_response message which contains the actual results
                            # Keep updating to get the LAST final_response (in case there are multiple)
                            if data.get('type') == 'final_response':
                                response_data = data
                            elif data.get('type') == 'pipeline_progress':
                                # Keep track of last progress message for debugging
                                last_progress = data
                        except json.JSONDecodeError as e:
                            # Log but continue - might be partial JSON
                            continue
        except requests.exceptions.Timeout:
            duration = time.time() - start_time
            print_warning(f"Request timeout after {duration:.1f}s for question: {question[:50]}...")
            return {
                'success': False,
                'error': f'Request timeout after {duration:.1f}s',
                'duration': duration,
                'question': question,
                'question_info': question_info
            }
        except Exception as e:
            print_warning(f"Error reading stream: {e} for question: {question[:50]}...")
        
        # If we didn't find final_response, that's an error - we should always get one
        if not response_data:
            # Log what we did receive for debugging
            if last_progress:
                print_warning(f"No final_response found in stream (received {line_count} lines, last progress: {last_progress.get('stage', 'unknown')}) for question: {question[:50]}...")
            else:
                print_warning(f"No final_response found in stream (received {line_count} lines) for question: {question[:50]}...")
        
        duration = time.time() - start_time
        
        if not response_data:
            return {
                'success': False,
                'error': 'No data received',
                'duration': duration,
                'question': question,
                'question_info': question_info
            }
        
        # Extract agent metrics directly from response (if available)
        # The supervisor now includes agent_metrics in the final_response
        agent_metrics = {}
        if response_data and 'agent_metrics' in response_data:
            # Convert from supervisor format to test script format
            # Supervisor format: {"metadata": {...}, "queryexec": {...}, "viz": {...}}
            # Test script format: {"metadata": {...}, "queryexec": {...}, "viz": {...}}
            supervisor_metrics = response_data.get('agent_metrics', {})
            for agent_name, metrics in supervisor_metrics.items():
                # Convert supervisor format to test script format
                agent_metrics[agent_name] = {
                    'duration': metrics.get('duration', 0),
                    'cycles': metrics.get('cycles', 0),
                    'tokens': metrics.get('tokens', {}),
                    'latency_ms': metrics.get('latency_ms', 0)
                }
        
        # Store request timestamp for later CloudWatch extraction (for PERF logs only)
        component_timings = {
            'total': duration,  # Client-side duration (will be replaced with CloudWatch timing)
            'metadata_time': 0,  # Will be filled from CloudWatch
            'queryexec_time': 0,  # Will be filled from CloudWatch
            'viz_time': 0,  # Will be filled from CloudWatch
            'overhead': 0,  # Will be filled from CloudWatch
        }
        
        return {
            'success': True,
            'question': question,
            'question_info': question_info,
            'duration': duration,
            'request_timestamp': request_timestamp,  # Store for CloudWatch matching (PERF logs only)
            'component_timings': component_timings,
            'agent_metrics': agent_metrics,  # Extracted directly from response
            'actual_timings_used': False,  # Will be set to True after CloudWatch extraction
            'row_count': len(response_data.get('data', [])),
            'has_viz': 'visualization' in response_data,
            'has_error': 'error' in response_data,
            'has_query': 'query' in response_data,
            'response_size': len(json.dumps(response_data)),
            'response_data': response_data,  # Store actual response for verification
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'duration': time.time() - start_time,
            'question': question,
            'question_info': question_info
        }

def generate_report(priority: str, model_config: Dict[str, str], test_results: List[Dict], output_dir: Path):
    """Generate a comprehensive summary report for PL questions."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = output_dir / f"pl_questions_{priority}_{timestamp}.md"
    
    # Calculate statistics
    success_count = sum(1 for r in test_results if r.get('success'))
    total_count = len(test_results)
    avg_duration = sum(r.get('duration', 0) for r in test_results) / total_count if total_count > 0 else 0
    durations = [r.get('duration', 0) for r in test_results if r.get('success')]
    min_duration = min(durations) if durations else 0
    max_duration = max(durations) if durations else 0
    actual_timings_count = sum(1 for r in test_results if r.get('actual_timings_used'))
    
    # Calculate average component timings (ONLY actual from CloudWatch)
    component_avg = {}
    if actual_timings_count > 0:
        valid_timings = [r['component_timings'] for r in test_results if r.get('actual_timings_used')]
        if valid_timings:
            component_avg = {
                'total': sum(t.get('total', 0) for t in valid_timings) / len(valid_timings),
                'metadata_time': sum(t.get('metadata_time', 0) for t in valid_timings) / len(valid_timings),
                'queryexec_time': sum(t.get('queryexec_time', 0) for t in valid_timings) / len(valid_timings),
                'viz_time': sum(t.get('viz_time', 0) for t in valid_timings) / len(valid_timings),
                'overhead': sum(t.get('overhead', 0) for t in valid_timings) / len(valid_timings),
            }
    
    # Calculate average Strands agent metrics
    agent_metrics_avg = {}
    if actual_timings_count > 0:
        valid_metrics = [r.get('agent_metrics', {}) for r in test_results if r.get('actual_timings_used') and r.get('agent_metrics')]
        if valid_metrics:
            # Aggregate metrics by agent
            agent_totals = {}
            agent_counts = {}
            
            for metrics_dict in valid_metrics:
                for agent_name, metrics in metrics_dict.items():
                    if agent_name not in agent_totals:
                        agent_totals[agent_name] = {
                            'duration': 0,
                            'cycles': 0,
                            'tokens_total': 0,
                            'tokens_input': 0,
                            'tokens_output': 0,
                            'latency_ms': 0
                        }
                        agent_counts[agent_name] = 0
                    
                    agent_totals[agent_name]['duration'] += metrics.get('duration', 0)
                    agent_totals[agent_name]['cycles'] += metrics.get('cycles', 0)
                    agent_totals[agent_name]['tokens_total'] += metrics.get('tokens', {}).get('total', 0)
                    agent_totals[agent_name]['tokens_input'] += metrics.get('tokens', {}).get('input', 0)
                    agent_totals[agent_name]['tokens_output'] += metrics.get('tokens', {}).get('output', 0)
                    agent_totals[agent_name]['latency_ms'] += metrics.get('latency_ms', 0)
                    agent_counts[agent_name] += 1
            
            # Calculate averages
            for agent_name in agent_totals:
                count = agent_counts[agent_name]
                if count > 0:
                    agent_metrics_avg[agent_name] = {
                        'duration': agent_totals[agent_name]['duration'] / count,
                        'cycles': agent_totals[agent_name]['cycles'] / count,
                        'tokens': {
                            'total': agent_totals[agent_name]['tokens_total'] / count,
                            'input': agent_totals[agent_name]['tokens_input'] / count,
                            'output': agent_totals[agent_name]['tokens_output'] / count
                        },
                        'latency_ms': agent_totals[agent_name]['latency_ms'] / count
                    }
    
    # Group results by category
    results_by_category = {}
    for result in test_results:
        category = result.get('question_info', {}).get('category', 'Unknown')
        if category not in results_by_category:
            results_by_category[category] = []
        results_by_category[category].append(result)
    
    with open(report_file, 'w') as f:
        f.write(f"# Personal Loan (PL) Questions Test Report\n\n")
        f.write(f"**Priority:** {priority}\n")
        f.write(f"**Test Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**Total Questions:** {total_count}\n\n")
        
        f.write(f"## Model Configuration\n\n")
        for key, value in model_config.items():
            f.write(f"- **{key}**: `{value}`\n")
        f.write("\n")
        
        f.write(f"## Summary Statistics\n\n")
        f.write(f"- **Success Rate:** {success_count}/{total_count} ({success_count/total_count*100:.1f}%)\n")
        f.write(f"- **Average Duration:** {avg_duration:.3f}s\n")
        f.write(f"- **Min Duration:** {min_duration:.3f}s\n")
        f.write(f"- **Max Duration:** {max_duration:.3f}s\n")
        f.write(f"- **CloudWatch Timings Extracted:** {actual_timings_count}/{total_count}\n")
        f.write(f"- **Metrics Sources:** PERF logs (component timings) + METRICS logs (Strands agent metrics)\n\n")
        
        # Combined PERF and METRICS section
        f.write(f"## Performance Metrics Summary (PERF + METRICS)\n\n")
        f.write(f"This section shows both component-level timings from PERF logs and detailed agent metrics from METRICS logs.\n\n")
        
        if component_avg:
            f.write(f"### Component Timings (PERF Logs)\n\n")
            f.write(f"- **Total Time:** {component_avg['total']:.3f}s\n")
            f.write(f"- **Metadata Time:** {component_avg['metadata_time']:.3f}s ({component_avg['metadata_time']/component_avg['total']*100:.1f}%)\n")
            f.write(f"- **Query Execution Time:** {component_avg['queryexec_time']:.3f}s ({component_avg['queryexec_time']/component_avg['total']*100:.1f}%)\n")
            f.write(f"- **Visualization Time:** {component_avg['viz_time']:.3f}s ({component_avg['viz_time']/component_avg['total']*100:.1f}%)\n")
            f.write(f"- **Overhead:** {component_avg['overhead']:.3f}s ({component_avg['overhead']/component_avg['total']*100:.1f}%)\n\n")
        else:
            f.write(f"### Component Timings (PERF Logs)\n\n")
            f.write(f"⚠ No PERF timing data available from CloudWatch\n\n")
        
        if agent_metrics_avg:
            f.write(f"### Strands Agent Metrics (METRICS Logs)\n\n")
            for agent_name, metrics in sorted(agent_metrics_avg.items()):
                agent_display = agent_name.capitalize() + " Agent"
                f.write(f"#### {agent_display}\n\n")
                f.write(f"- **Duration:** {metrics['duration']:.3f}s\n")
                f.write(f"- **Cycles:** {metrics['cycles']:.1f}\n")
                f.write(f"- **Tokens:** {int(metrics['tokens']['total'])} total ({int(metrics['tokens']['input'])} in, {int(metrics['tokens']['output'])} out)\n")
                f.write(f"- **Latency:** {metrics['latency_ms']:.1f}ms\n\n")
        else:
            f.write(f"### Strands Agent Metrics (METRICS Logs)\n\n")
            f.write(f"⚠ No METRICS data available from CloudWatch\n\n")
        
        # Per-category results
        f.write(f"## Results by Category\n\n")
        for category, category_results in sorted(results_by_category.items()):
            f.write(f"### {category}\n\n")
            f.write(f"| # | Question | Success | Duration | Total | Metadata | QueryExec | Viz | Overhead | Rows | Has Viz |\n")
            f.write(f"|---|----------|---------|----------|-------|----------|-----------|-----|----------|------|---------|\n")
            
            for result in sorted(category_results, key=lambda x: x.get('question_info', {}).get('number', 0)):
                q_info = result.get('question_info', {})
                q_num = q_info.get('number', '?')
                question = result.get('question', 'N/A')[:60] + '...' if len(result.get('question', '')) > 60 else result.get('question', 'N/A')
                success = '✓' if result.get('success') else '✗'
                duration = f"{result.get('duration', 0):.3f}s"
                
                timings = result.get('component_timings', {})
                total_t = f"{timings.get('total', 0):.3f}s" if result.get('actual_timings_used') else f"{result.get('duration', 0):.3f}s*"
                metadata_t = f"{timings.get('metadata_time', 0):.3f}s"
                queryexec_t = f"{timings.get('queryexec_time', 0):.3f}s"
                viz_t = f"{timings.get('viz_time', 0):.3f}s"
                overhead_t = f"{timings.get('overhead', 0):.3f}s"
                
                rows = result.get('row_count', 0)
                has_viz = '✓' if result.get('has_viz') else '✗'
                
                f.write(f"| {q_num} | {question} | {success} | {duration} | {total_t} | {metadata_t} | {queryexec_t} | {viz_t} | {overhead_t} | {rows} | {has_viz} |\n")
            
            f.write("\n")
        
        # Detailed per-question results
        f.write(f"## Detailed Results\n\n")
        for category, category_results in sorted(results_by_category.items()):
            f.write(f"### {category}\n\n")
            for result in sorted(category_results, key=lambda x: x.get('question_info', {}).get('number', 0)):
                q_info = result.get('question_info', {})
                q_num = q_info.get('number', '?')
                question = result.get('question', 'N/A')
                
                f.write(f"#### {q_num}. {question}\n\n")
                
                if result.get('success'):
                    timings = result.get('component_timings', {})
                    f.write(f"- **Status:** Success\n")
                    f.write(f"- **Duration:** {result.get('duration', 0):.3f}s\n")
                    
                    if result.get('actual_timings_used'):
                        # PERF Logs - Component Timings
                        f.write(f"- **Component Timings (PERF Logs):**\n")
                        if timings:
                            f.write(f"  - Total: {timings.get('total', 0):.3f}s\n")
                            f.write(f"  - Metadata: {timings.get('metadata_time', 0):.3f}s\n")
                            f.write(f"  - Query Execution: {timings.get('queryexec_time', 0):.3f}s\n")
                            f.write(f"  - Visualization: {timings.get('viz_time', 0):.3f}s\n")
                            f.write(f"  - Overhead: {timings.get('overhead', 0):.3f}s\n")
                        else:
                            f.write(f"  ⚠ No PERF timing data available\n")
                        f.write("\n")
                        
                        # METRICS Logs - Strands Agent Metrics
                        agent_metrics = result.get('agent_metrics', {})
                        f.write(f"- **Strands Agent Metrics (METRICS Logs):**\n")
                        if agent_metrics:
                            for agent_name, metrics in sorted(agent_metrics.items()):
                                agent_display = agent_name.capitalize() + " Agent"
                                f.write(f"  - {agent_display}:\n")
                                f.write(f"    - Duration: {metrics.get('duration', 0):.3f}s\n")
                                f.write(f"    - Cycles: {metrics.get('cycles', 0)}\n")
                                f.write(f"    - Tokens: {metrics.get('tokens', {}).get('total', 0)} total ({metrics.get('tokens', {}).get('input', 0)} in, {metrics.get('tokens', {}).get('output', 0)} out)\n")
                                f.write(f"    - Latency: {metrics.get('latency_ms', 0):.1f}ms\n")
                        else:
                            f.write(f"  ⚠ No METRICS data available\n")
                    else:
                        f.write(f"- **Component Timings (PERF Logs):** CloudWatch extraction failed (no timings available)\n")
                        f.write(f"- **Strands Agent Metrics (METRICS Logs):** CloudWatch extraction failed (no metrics available)\n")
                    
                    f.write(f"- **Row Count:** {result.get('row_count', 0)}\n")
                    f.write(f"- **Has Visualization:** {result.get('has_viz', False)}\n")
                    f.write(f"- **Has Query:** {result.get('has_query', False)}\n")
                    f.write(f"- **Response Size:** {result.get('response_size', 0)} bytes\n")
                else:
                    f.write(f"- **Status:** Failed\n")
                    f.write(f"- **Error:** {result.get('error', 'Unknown error')}\n")
                
                f.write("\n")
    
    print_success(f"Report generated: {report_file}")
    return report_file

def main():
    if len(sys.argv) < 2:
        print_error("Usage: python test_pl_questions.py <priority> [--token TOKEN]")
        sys.exit(1)
    
    priority = sys.argv[1]
    manual_token = None
    
    # Check for manual token
    if '--token' in sys.argv:
        token_idx = sys.argv.index('--token')
        if token_idx + 1 < len(sys.argv):
            manual_token = sys.argv[token_idx + 1]
    
    print_header(f"Testing Personal Loan Questions - {priority}")
    
    # Load configuration
    try:
        config = load_config(priority)
    except Exception as e:
        print_error(f"Failed to load config: {e}")
        sys.exit(1)
    
    # Get runtime endpoint from CloudFormation stack
    try:
        runtime_endpoint = get_runtime_endpoint("QuinstreetAgentCoreRuntimeV2")
        print_success(f"Runtime Endpoint: {runtime_endpoint}")
    except Exception as e:
        print_error(f"Failed to get runtime endpoint: {e}")
        sys.exit(1)
    
    # Get Azure AD config
    azure_config = config.get('azure_ad', {})
    
    # Get OAuth token
    try:
        auth_token = get_oauth_token(azure_config, manual_token)
        print_success("Authentication successful")
    except Exception as e:
        print_error(f"Authentication failed: {e}")
        sys.exit(1)
    
    # Get model config
    model_config = config.get('models', {})
    
    # Output directory
    output_dir = Path(__file__).parent / "reports" / "PL metrics"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Test all questions
    print_header(f"Testing {len(ALL_PL_QUESTIONS)} PL Questions")
    test_results = []
    start_time = datetime.now(timezone.utc)
    
    for idx, q_info in enumerate(ALL_PL_QUESTIONS, 1):
        question = q_info['question']
        category = q_info['category']
        q_num = q_info['number']
        
        print_info(f"[{idx}/{len(ALL_PL_QUESTIONS)}] Testing: {category} - {q_num}. {question[:60]}...")
        
        result = test_pl_question(runtime_endpoint, auth_token, question, q_info)
        test_results.append(result)
        
        if result.get('success'):
            print_success(f"  ✓ Success ({result.get('duration', 0):.3f}s)")
        else:
            print_error(f"  ✗ Failed: {result.get('error', 'Unknown')}")
        
        # Small delay between requests
        time.sleep(1)
    
    end_time = datetime.now(timezone.utc)
    
    # Wait for CloudWatch logs to be available
    print_header("Waiting for CloudWatch logs to be available...")
    time.sleep(60)
    
    # Extract CloudWatch timings
    print_header("Extracting component timings from CloudWatch...")
    log_group = get_runtime_log_group("QuinstreetAgentCoreRuntimeV2")
    if not log_group:
        print_warning("Could not determine log group, skipping CloudWatch timing extraction")
        matched_timings = {}
    else:
        print_info(f"Log Group: {log_group}")
        print_info(f"Test window: {start_time.isoformat()} to {end_time.isoformat()}")
        
        # Expand query window: 2 minutes before start, 5 minutes after end (for log propagation)
        query_start = start_time - timedelta(minutes=2)
        query_end = end_time + timedelta(minutes=5)
        print_info(f"Query window: {query_start.isoformat()} to {query_end.isoformat()}")
        
        matched_timings = extract_all_timings_from_cloudwatch(
            log_group, query_start, query_end, test_results
        )
    
    # Update test results with CloudWatch timings and metrics
    for result in test_results:
        request_ts = result.get('request_timestamp')
        if request_ts and request_ts in matched_timings:
            timing_data = matched_timings[request_ts]
            if 'component_timings' in timing_data:
                result['component_timings'] = timing_data['component_timings']
            if 'agent_metrics' in timing_data:
                result['agent_metrics'] = timing_data['agent_metrics']
            result['actual_timings_used'] = True
    
    # Save detailed log file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = output_dir / f"pl_questions_{priority}_{timestamp}.json"
    with open(log_file, 'w') as f:
        json.dump({
            'priority': priority,
            'model_config': model_config,
            'test_timestamp': datetime.now().isoformat(),
            'total_questions': len(ALL_PL_QUESTIONS),
            'test_results': test_results
        }, f, indent=2)
    print_success(f"Detailed log saved: {log_file}")
    
    # Generate report
    print_header("Generating report...")
    generate_report(priority, model_config, test_results, output_dir)
    
    print_header("Testing Complete!")
    print_success(f"Results saved to: {output_dir}")

if __name__ == "__main__":
    main()
