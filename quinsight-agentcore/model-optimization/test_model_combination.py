#!/usr/bin/env python3
"""
Model Combination Testing Script

Tests a specific model combination (priority1-5) with all 8 FAQ and 8 non-FAQ questions.
Extracts ACTUAL component timings from CloudWatch logs (not estimates).

Usage:
    python model-optimization/test_model_combination.py priority1
    python model-optimization/test_model_combination.py priority2 --stack-name QuinstreetAgentCoreRuntimeV2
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

# All 8 FAQ questions
FAQ_QUESTIONS = [
    {"id": "faq_001", "description": "Revenue this month"},
    {"id": "faq_002", "description": "Revenue last month"},
    {"id": "faq_003", "description": "Revenue this week"},
    {"id": "faq_004", "description": "Revenue past 4 weeks"},
    {"id": "faq_005", "description": "Revenue past 3 months"},
    {"id": "faq_006", "description": "Show inquiries, revenue and RPI for past 13 months"},
    {"id": "faq_007", "description": "Top 5 clients by Revenue (last 3 months)"},
    {"id": "faq_008", "description": "Top 5 publishers by Media Margin$"},
]

# All 8 non-FAQ questions (matching FAQ questions in natural language)
NON_FAQ_QUESTIONS = [
    "Revenue this month",
    "Revenue last month",
    "Revenue this week",
    "Revenue past 4 weeks",
    "Revenue past 3 months",
    "Show inquiries, revenue and RPI for past 13 months",
    "Top 5 clients by Revenue last 3 months",
    "Top 5 publishers by Media Margin",
]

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
    
    # Try cached token
    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(scopes, account=accounts[0])
        if result and "access_token" in result:
            return result["access_token"]
    
    # Device code flow
    print_info("Azure AD authentication required...")
    flow = app.initiate_device_flow(scopes=scopes)
    if "user_code" in flow:
        print(f"\n1. Visit: {flow['verification_uri']}")
        print(f"2. Enter code: {flow['user_code']}")
        print("\nWaiting for authentication...")
        result = app.acquire_token_by_device_flow(flow)
        if "access_token" in result:
            return result["access_token"]
        else:
            raise ValueError(f"Authentication failed: {result.get('error_description', 'Unknown error')}")
    else:
        raise ValueError(f"Failed to initiate device flow: {flow.get('error_description', 'Unknown error')}")

def get_runtime_endpoint(stack_name: str, region: str = "us-west-2") -> str:
    """Get Supervisor Agent endpoint from CloudFormation stack."""
    cf_client = boto3.client('cloudformation', region_name=region)
    response = cf_client.describe_stacks(StackName=stack_name)
    outputs = response['Stacks'][0]['Outputs']
    
    runtime_arn = [o['OutputValue'] for o in outputs if o['OutputKey'] == 'AgentCoreRuntimeArn'][0]
    encoded_arn = quote(runtime_arn, safe='')
    return f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'

def get_runtime_log_group(stack_name: str, region: str = "us-west-2") -> Optional[str]:
    """Get the actual CloudWatch log group name for the runtime."""
    logs_client = boto3.client('logs', region_name=region)
    cf_client = boto3.client('cloudformation', region_name=region)
    
    try:
        # Get runtime ARN from stack outputs
        response = cf_client.describe_stacks(StackName=stack_name)
        outputs = response['Stacks'][0].get('Outputs', [])
        runtime_arn = next((o['OutputValue'] for o in outputs if o['OutputKey'] == 'AgentCoreRuntimeArn'), None)
        
        if not runtime_arn:
            return None
        
        # Extract runtime name from ARN (format: arn:aws:bedrock-agentcore:region:account:runtime/runtime-name)
        # Runtime name is the part after the last /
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
            return None
    except Exception as e:
        print_warning(f"Could not determine log group: {e}")
        return None

def extract_all_timings_from_cloudwatch(test_results: List[Dict], path_type: str, stack_name: str = "QuinstreetAgentCoreRuntimeV2", region: str = "us-west-2") -> Dict[int, Dict[str, float]]:
    """
    Extract all component timings from CloudWatch logs for multiple test results.
    
    This function queries CloudWatch once for all tests, then matches logs to tests by timestamp.
    More efficient than querying after each individual test.
    
    Returns: Dict mapping test index to timings dict
    """
    logs_client = boto3.client('logs', region_name=region)
    
    # Get the actual log group name dynamically
    log_group = get_runtime_log_group(stack_name, region)
    if not log_group:
        print_warning(f"Could not find log group for stack {stack_name}")
        return {}
    
    # Find the time range covering all tests
    timestamps = [r.get('request_timestamp', 0) for r in test_results if r.get('success')]
    if not timestamps:
        return {}
    
    # Use UTC for CloudWatch queries (CloudWatch logs are in UTC)
    start_time = datetime.fromtimestamp(min(timestamps) - 5, tz=timezone.utc)  # 5 seconds before first test
    end_time = datetime.fromtimestamp(max(timestamps) + 120, tz=timezone.utc)  # 120 seconds after last test (to allow for processing)
    
    # Query CloudWatch Logs Insights for all [PERF] entries in the time range
    # Logs can be in JSON format (OpenTelemetry with "body" field) or plain text format
    if path_type == "faq":
        query = """
fields @timestamp, @message
| parse @message /"body":"(?<body>[^"]+)"/
| fields @timestamp, coalesce(body, @message) as log_body
| filter log_body like /\\[PERF\\].*FAQ path complete.*total_time/
| sort @timestamp asc
"""
    else:
        query = """
fields @timestamp, @message
| parse @message /"body":"(?<body>[^"]+)"/
| fields @timestamp, coalesce(body, @message) as log_body
| filter log_body like /\\[PERF\\].*Non-FAQ path complete.*total_time/
| sort @timestamp asc
"""
    
    try:
        # Start query
        start_query_response = logs_client.start_query(
            logGroupName=log_group,
            startTime=int(start_time.timestamp()),
            endTime=int(end_time.timestamp()),
            queryString=query,
            limit=50  # Should be enough for 8 tests
        )
        
        query_id = start_query_response['queryId']
        
        # Wait for query to complete (with timeout)
        max_wait = 60
        wait_time = 0
        while wait_time < max_wait:
            time.sleep(2)
            wait_time += 2
            
            response = logs_client.get_query_results(queryId=query_id)
            if response['status'] == 'Complete':
                break
            elif response['status'] == 'Failed':
                print_warning(f"CloudWatch query failed: {response.get('statistics', {})}")
                return {}
        
        if response['status'] != 'Complete':
            print_warning(f"CloudWatch query timed out after {max_wait}s")
            return {}
        
        # Parse results - match logs to tests by timestamp
        results = response.get('results', [])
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
                    # Prefer log_body (cleanest format from query)
                    message = field_value
                elif field_name == 'body' and message is None:
                    # Fallback to body if log_body not available
                    message = field_value
                elif field_name == '@message' and message is None:
                    # Last resort: use raw @message
                    message = field_value
            
            if message and timestamp:
                try:
                    # Parse timestamp - CloudWatch can return either Unix timestamp (ms) or datetime string
                    try:
                        # Try Unix timestamp first (milliseconds)
                        log_time = datetime.fromtimestamp(int(timestamp) / 1000, tz=timezone.utc)
                    except (ValueError, TypeError):
                        # Try datetime string format (e.g., "2025-12-11 18:04:17.930")
                        # Handle format: "YYYY-MM-DD HH:MM:SS.mmm"
                        # CloudWatch timestamps are in UTC
                        try:
                            # Remove microseconds if present
                            timestamp_clean = timestamp.split('.')[0] if '.' in timestamp else timestamp
                            log_time = datetime.strptime(timestamp_clean, '%Y-%m-%d %H:%M:%S').replace(tzinfo=timezone.utc)
                        except:
                            print_warning(f"Could not parse timestamp: {timestamp}")
                            continue
                    
                    # Clean up message - log_body should already be clean, but handle edge cases
                    # Remove timestamp prefix if present (e.g., "2025-12-11 18:08:16,144 - __main__ - INFO - ")
                    if message.startswith('2025-') or message.startswith('2024-'):
                        # Extract just the [PERF] message part
                        perf_match = re.search(r'\[PERF\].*', message)
                        if perf_match:
                            message = perf_match.group(0)
                    
                    log_entries.append((log_time, message))
                except Exception as e:
                    print_warning(f"Failed to parse log entry: {e}")
                    pass
        
        # Debug: Print what we found
        print_info(f"Found {len(log_entries)} log entries, matching against {len([r for r in test_results if r.get('success') and r.get('request_timestamp')])} test results")
        if log_entries:
            print_info(f"Sample log timestamps: {log_entries[0][0].strftime('%Y-%m-%d %H:%M:%S')} to {log_entries[-1][0].strftime('%Y-%m-%d %H:%M:%S')}")
            # Extract and show sample request IDs from logs
            sample_ids = []
            for log_time, log_message in log_entries[:3]:
                request_id_match = re.search(r'id=(req-\d+)', log_message)
                if request_id_match:
                    sample_ids.append(request_id_match.group(1))
            if sample_ids:
                print_info(f"Sample request IDs in logs: {', '.join(sample_ids)}")
        
        # Match each test to log entry by request ID
        # Request ID format in logs: id=req-{timestamp_in_milliseconds}
        # Our request_timestamp is in seconds, so we convert to milliseconds for matching
        # Note: Request ID might be generated slightly after we record timestamp, so allow small tolerance
        for idx, test_result in enumerate(test_results):
            if not test_result.get('success') or not test_result.get('request_timestamp'):
                continue
            
            # Calculate expected request ID (format: req-{timestamp_in_milliseconds})
            # request_timestamp is in seconds since epoch (UTC), convert to milliseconds
            expected_timestamp_ms = int(test_result['request_timestamp'] * 1000)
            expected_request_id = f"req-{expected_timestamp_ms}"
            
            # Also get test time in UTC for debugging
            test_time_utc = datetime.fromtimestamp(test_result['request_timestamp'], tz=timezone.utc)
            
            # Find log entry with matching request ID (exact match first, then try tolerance)
            best_match = None
            best_diff = float('inf')
            
            for log_time, log_message in log_entries:
                # Extract request ID from log message (format: id=req-1234567890)
                request_id_match = re.search(r'id=(req-(\d+))', log_message)
                if request_id_match:
                    log_request_id = request_id_match.group(1)
                    log_timestamp_ms = int(request_id_match.group(2))
                    
                    # Try exact match first
                    if log_request_id == expected_request_id:
                        best_match = (log_time, log_message)
                        best_diff = 0
                        break
                    
                    # If no exact match, try matching within 2 seconds tolerance
                    # (accounting for network latency and server-side processing)
                    diff_ms = abs(log_timestamp_ms - expected_timestamp_ms)
                    if diff_ms < best_diff and diff_ms < 2000:  # Within 2 seconds
                        best_diff = diff_ms
                        best_match = (log_time, log_message)
            
            if best_match:
                # Parse timings from the matched log message
                timings = parse_timings_from_log(best_match[1], path_type)
                if timings:
                    matched_timings[idx] = timings
                    if best_diff == 0:
                        print_info(f"Matched test {idx} by request ID: {expected_request_id}")
                    else:
                        print_info(f"Matched test {idx} by request ID (tolerance: {best_diff}ms): {expected_request_id}")
            else:
                print_warning(f"No match found for test {idx} (request ID: {expected_request_id}, time UTC: {test_time_utc.strftime('%Y-%m-%d %H:%M:%S')})")
        
        return matched_timings
        
    except Exception as e:
        print_warning(f"Failed to extract CloudWatch timings: {e}")
        return {}

def parse_timings_from_log(perf_message: str, path_type: str) -> Dict[str, float]:
    """Parse timings from a [PERF] log message."""
    timings = {}
    
    if path_type == "faq":
        patterns = {
            'total': r'total_time=([\d.]+)s',
            'faq_lambda_time': r'faq_lambda_time=([\d.]+)s',
            'viz_time': r'viz_time=([\d.]+)s',
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, perf_message)
            if match:
                timings[key] = float(match.group(1))
        
        if 'total' in timings:
            actual_only = {
                'total': timings['total'],
                'faq_lambda_time': timings.get('faq_lambda_time', 0),
                'viz_time': timings.get('viz_time', 0),
            }
            actual_only['overhead'] = actual_only['total'] - actual_only['faq_lambda_time'] - actual_only['viz_time']
            if actual_only['overhead'] < 0:
                actual_only['overhead'] = 0
            return actual_only
    
    elif path_type == "non_faq":
        patterns = {
            'total': r'total_time=([\d.]+)s',
            'metadata_time': r'metadata_time=([\d.]+)s',
            'queryexec_time': r'queryexec_time=([\d.]+)s',
            'viz_time': r'viz_time=([\d.]+)s',
        }
        
        for key, pattern in patterns.items():
            match = re.search(pattern, perf_message)
            if match:
                timings[key] = float(match.group(1))
        
        if 'total' in timings:
            actual_only = {
                'total': timings['total'],
                'metadata_time': timings.get('metadata_time', 0),
                'queryexec_time': timings.get('queryexec_time', 0),
                'viz_time': timings.get('viz_time', 0),
            }
            calculated = actual_only['metadata_time'] + actual_only['queryexec_time'] + actual_only['viz_time']
            actual_only['overhead'] = actual_only['total'] - calculated
            if actual_only['overhead'] < 0:
                actual_only['overhead'] = 0
            return actual_only
    
    return {}

def extract_timings_from_cloudwatch(request_timestamp: float, path_type: str, stack_name: str = "QuinstreetAgentCoreRuntimeV2", region: str = "us-west-2") -> Dict[str, float]:
    """
    Extract actual component timings from CloudWatch logs.
    
    The supervisor agent logs [PERF] entries with actual timings:
    - FAQ path: "[PERF] FAQ path complete - id=%s, total_time=%.3fs, faq_lambda_time=%.3fs, viz_time=%.3fs, response_size=%d bytes"
    - Non-FAQ path: "[PERF] Non-FAQ path complete - id=%s, total_time=%.3fs, metadata_time=%.3fs, queryexec_time=%.3fs, viz_time=%.3fs"
    
    request_id format: req-{timestamp_in_milliseconds}
    """
    logs_client = boto3.client('logs', region_name=region)
    
    # Get the actual log group name dynamically
    log_group = get_runtime_log_group(stack_name, region)
    if not log_group:
        print_warning(f"Could not find log group for stack {stack_name}")
        return {}
    
    # Calculate expected request_id (format: req-{timestamp_in_milliseconds})
    # The timestamp is when the handler starts, which is very close to when we send the request
    # We'll search in a 5-second window around the request timestamp
    start_time = datetime.fromtimestamp(request_timestamp - 2)  # 2 seconds before
    end_time = datetime.fromtimestamp(request_timestamp + 30)   # 30 seconds after (to allow for processing)
    
    # Query CloudWatch Logs Insights
    # Search for [PERF] log entries with path complete message
    if path_type == "faq":
        query = """
fields @timestamp, @message
| filter @message like /\\[PERF\\].*FAQ path complete/
| sort @timestamp desc
| limit 5
"""
    else:
        query = """
fields @timestamp, @message
| filter @message like /\\[PERF\\].*Non-FAQ path complete/
| sort @timestamp desc
| limit 5
"""
    
    try:
        # Start query
        start_query_response = logs_client.start_query(
            logGroupName=log_group,
            startTime=int(start_time.timestamp()),
            endTime=int(end_time.timestamp()),
            queryString=query,
            limit=10
        )
        
        query_id = start_query_response['queryId']
        
        # Wait for query to complete (with timeout)
        max_wait = 30
        wait_time = 0
        while wait_time < max_wait:
            time.sleep(1)
            wait_time += 1
            
            response = logs_client.get_query_results(queryId=query_id)
            if response['status'] == 'Complete':
                break
            elif response['status'] == 'Failed':
                print_warning(f"CloudWatch query failed: {response.get('statistics', {})}")
                return {}
        
        if response['status'] != 'Complete':
            print_warning(f"CloudWatch query timed out after {max_wait}s")
            return {}
        
        # Parse results
        results = response.get('results', [])
        if not results:
            print_warning("No [PERF] log entries found in CloudWatch")
            return {}
        
        # Get the most recent [PERF] entry that matches our time window
        perf_message = None
        perf_timestamp = None
        
        for result in results:
            message = None
            timestamp = None
            for field in result:
                if field['field'] == '@message':
                    message = field['value']
                elif field['field'] == '@timestamp':
                    timestamp = field['value']
            
            if message and timestamp:
                # Check if this log entry is within our time window
                try:
                    log_time = datetime.fromtimestamp(int(timestamp) / 1000)
                    if start_time <= log_time <= end_time:
                        perf_message = message
                        perf_timestamp = timestamp
                        break
                except:
                    pass
        
        if not perf_message:
            # If no exact match, use the most recent one (might be from a previous test)
            for result in results:
                for field in result:
                    if field['field'] == '@message':
                        perf_message = field['value']
                        break
                if perf_message:
                    break
        
        if not perf_message:
            return {}
        
        # Parse timings from log message
        timings = {}
        
        if path_type == "faq":
            # Format: "[PERF] FAQ path complete - id=req-1234567890, total_time=1.234s, faq_lambda_time=0.567s, viz_time=0.123s, response_size=1234 bytes"
            patterns = {
                'total': r'total_time=([\d.]+)s',
                'faq_lambda_time': r'faq_lambda_time=([\d.]+)s',
                'viz_time': r'viz_time=([\d.]+)s',
            }
            
            for key, pattern in patterns.items():
                match = re.search(pattern, perf_message)
                if match:
                    timings[key] = float(match.group(1))
            
            # Store ONLY actual logged timings (no estimates)
            # FAQ path logs: total_time, faq_lambda_time, viz_time
            # We only return what's actually logged in CloudWatch
            if 'total' in timings:
                # Only keep actual logged values
                actual_only = {
                    'total': timings['total'],
                    'faq_lambda_time': timings.get('faq_lambda_time', 0),
                    'viz_time': timings.get('viz_time', 0),
                }
                # Calculate overhead as remainder (actual calculation, not estimate)
                actual_only['overhead'] = actual_only['total'] - actual_only['faq_lambda_time'] - actual_only['viz_time']
                if actual_only['overhead'] < 0:
                    actual_only['overhead'] = 0
                return actual_only
        
        elif path_type == "non_faq":
            # Format: "[PERF] Non-FAQ path complete - id=req-1234567890, total_time=1.234s, metadata_time=0.567s, queryexec_time=0.123s, viz_time=0.456s"
            patterns = {
                'total': r'total_time=([\d.]+)s',
                'metadata_time': r'metadata_time=([\d.]+)s',
                'queryexec_time': r'queryexec_time=([\d.]+)s',
                'viz_time': r'viz_time=([\d.]+)s',
            }
            
            for key, pattern in patterns.items():
                match = re.search(pattern, perf_message)
                if match:
                    timings[key] = float(match.group(1))
            
            # Store ONLY actual logged timings (no estimates)
            # Non-FAQ path logs: total_time, metadata_time, queryexec_time, viz_time
            # We only return what's actually logged in CloudWatch
            if 'total' in timings:
                # Only keep actual logged values
                actual_only = {
                    'total': timings['total'],
                    'metadata_time': timings.get('metadata_time', 0),
                    'queryexec_time': timings.get('queryexec_time', 0),
                    'viz_time': timings.get('viz_time', 0),
                }
                # Calculate overhead as remainder (actual calculation, not estimate)
                calculated = actual_only['metadata_time'] + actual_only['queryexec_time'] + actual_only['viz_time']
                actual_only['overhead'] = actual_only['total'] - calculated
                if actual_only['overhead'] < 0:
                    actual_only['overhead'] = 0
                return actual_only
        
        print_info(f"Extracted timings from CloudWatch: {json.dumps(timings, indent=2)}")
        return timings
        
    except Exception as e:
        print_warning(f"Failed to extract CloudWatch timings: {e}")
        return {}

def test_faq_question(endpoint: str, auth_token: str, faq_id: str, stack_name: str = "QuinstreetAgentCoreRuntimeV2") -> Dict[str, Any]:
    """Test a single FAQ question and return timing data with actual CloudWatch timings."""
    payload = {'question_id': faq_id, 'question': None}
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
            timeout=300
        )
        
        if response.status_code != 200:
            return {
                'success': False,
                'error': f"HTTP {response.status_code}",
                'duration': time.time() - start_time
            }
        
        # Parse streaming response
        response_data = None
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    response_data = json.loads(line_str[6:])
                    break
        
        duration = time.time() - start_time
        
        if not response_data:
            return {
                'success': False,
                'error': 'No data received',
                'duration': duration
            }
        
        # Store request timestamp for later CloudWatch extraction
        # We'll extract CloudWatch timings after all tests complete
        # to avoid timing issues with log availability
        component_timings = {
            'total': duration,  # Client-side duration (will be replaced with CloudWatch timing)
            'faq_lambda_time': 0,  # Will be filled from CloudWatch
            'viz_time': 0,  # Will be filled from CloudWatch
            'overhead': 0,  # Will be filled from CloudWatch
        }
        
        return {
            'success': True,
            'faq_id': faq_id,
            'duration': duration,
            'request_timestamp': request_timestamp,  # Store for CloudWatch matching
            'component_timings': component_timings,
            'actual_timings_used': False,  # Will be set to True after CloudWatch extraction
            'row_count': len(response_data.get('data', [])),
            'has_viz': 'visualization' in response_data,
            'has_error': 'error' in response_data,
            'response_size': len(json.dumps(response_data)),
            'response_data': response_data,  # Store actual response for verification
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'duration': time.time() - start_time
        }

def test_non_faq_question(endpoint: str, auth_token: str, question: str, stack_name: str = "QuinstreetAgentCoreRuntimeV2") -> Dict[str, Any]:
    """Test a single non-FAQ question and return timing data with actual CloudWatch timings."""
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
            timeout=300
        )
        
        if response.status_code != 200:
            return {
                'success': False,
                'error': f"HTTP {response.status_code}",
                'duration': time.time() - start_time
            }
        
        # Parse streaming response
        response_data = None
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    response_data = json.loads(line_str[6:])
                    break
        
        duration = time.time() - start_time
        
        if not response_data:
            return {
                'success': False,
                'error': 'No data received',
                'duration': duration
            }
        
        # Store request timestamp for later CloudWatch extraction
        # We'll extract CloudWatch timings after all tests complete
        # to avoid timing issues with log availability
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
            'duration': duration,
            'request_timestamp': request_timestamp,  # Store for CloudWatch matching
            'component_timings': component_timings,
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
            'duration': time.time() - start_time
        }

def generate_report(priority: str, model_config: Dict[str, str], faq_results: List[Dict], non_faq_results: List[Dict], output_dir: Path):
    """Generate a comprehensive summary report for the model combination."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = output_dir / f"priority_{priority}_report_{timestamp}.md"
    
    # Calculate statistics
    faq_success = sum(1 for r in faq_results if r.get('success'))
    faq_total = len(faq_results)
    faq_avg_duration = sum(r.get('duration', 0) for r in faq_results) / faq_total if faq_total > 0 else 0
    faq_durations = [r.get('duration', 0) for r in faq_results if r.get('success')]
    faq_min_duration = min(faq_durations) if faq_durations else 0
    faq_max_duration = max(faq_durations) if faq_durations else 0
    faq_actual_timings_count = sum(1 for r in faq_results if r.get('actual_timings_used'))
    
    non_faq_success = sum(1 for r in non_faq_results if r.get('success'))
    non_faq_total = len(non_faq_results)
    non_faq_avg_duration = sum(r.get('duration', 0) for r in non_faq_results) / non_faq_total if non_faq_total > 0 else 0
    non_faq_durations = [r.get('duration', 0) for r in non_faq_results if r.get('success')]
    non_faq_min_duration = min(non_faq_durations) if non_faq_durations else 0
    non_faq_max_duration = max(non_faq_durations) if non_faq_durations else 0
    non_faq_actual_timings_count = sum(1 for r in non_faq_results if r.get('actual_timings_used'))
    
    # Calculate average component timings (ONLY actual from CloudWatch)
    faq_component_avg = {}
    if faq_results:
        for key in ['total', 'faq_lambda_time', 'viz_time', 'overhead']:
            values = [r.get('component_timings', {}).get(key, 0) for r in faq_results if r.get('success') and r.get('actual_timings_used')]
            faq_component_avg[key] = sum(values) / len(values) if values else 0
    
    non_faq_component_avg = {}
    if non_faq_results:
        for key in ['total', 'metadata_time', 'queryexec_time', 'viz_time', 'overhead']:
            values = [r.get('component_timings', {}).get(key, 0) for r in non_faq_results if r.get('success') and r.get('actual_timings_used')]
            non_faq_component_avg[key] = sum(values) / len(values) if values else 0
    
    # Generate markdown report
    report = f"""# Model Combination Test Report: Priority {priority.upper()}

**Generated**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## Model Configuration

| Component | Model ID |
|-----------|----------|
| Supervisor | `{model_config.get('supervisor', 'N/A')}` |
| Metadata | `{model_config.get('metadata', 'N/A')}` |
| SQL Generation | `{model_config.get('sql_generation', 'N/A')}` |
| SQL Authorization | `{model_config.get('sql_authorization', 'N/A')}` |
| Visualization | `{model_config.get('visualization', 'N/A')}` |

## Test Summary

### FAQ Path
- **Total Tests**: {faq_total}
- **Successful**: {faq_success} ({faq_success/faq_total*100:.1f}%)
- **Failed**: {faq_total - faq_success}
- **Average Duration**: {faq_avg_duration:.2f}s
- **Min Duration**: {faq_min_duration:.2f}s
- **Max Duration**: {faq_max_duration:.2f}s
- **Actual CloudWatch Timings Used**: {faq_actual_timings_count}/{faq_total} tests

### Non-FAQ Path
- **Total Tests**: {non_faq_total}
- **Successful**: {non_faq_success} ({non_faq_success/non_faq_total*100:.1f}%)
- **Failed**: {non_faq_total - non_faq_success}
- **Average Duration**: {non_faq_avg_duration:.2f}s
- **Min Duration**: {non_faq_min_duration:.2f}s
- **Max Duration**: {non_faq_max_duration:.2f}s
- **Actual CloudWatch Timings Used**: {non_faq_actual_timings_count}/{non_faq_total} tests

## Component Timing Analysis (ACTUAL from CloudWatch Logs Only)

**Note**: All timings shown below are extracted directly from CloudWatch Logs Insights. No estimated breakdowns are included.

### FAQ Path - Per-Question Component Timings

| Question | Total | FAQ Lambda | Visualization | Overhead | Source |
|----------|-------|------------|----------------|----------|--------|
"""
    
    # Add per-question FAQ timings table
    for i, result in enumerate(faq_results, 1):
        if result.get('success'):
            faq_info = next((f for f in FAQ_QUESTIONS if f['id'] == result.get('faq_id')), None)
            faq_desc = faq_info['description'] if faq_info else result.get('faq_id', 'N/A')
            comp_timings = result.get('component_timings', {})
            timing_source = "✅ CloudWatch" if result.get('actual_timings_used') else "⚠️ Failed"
            
            report += f"| {faq_desc} | {comp_timings.get('total', 0):.3f}s | {comp_timings.get('faq_lambda_time', 0):.3f}s | {comp_timings.get('viz_time', 0):.3f}s | {comp_timings.get('overhead', 0):.3f}s | {timing_source} |\n"
    
    report += f"""
**Average FAQ Path Timings**:
- FAQ Lambda Time: {faq_component_avg.get('faq_lambda_time', 0):.3f}s
- Visualization: {faq_component_avg.get('viz_time', 0):.3f}s
- Overhead: {faq_component_avg.get('overhead', 0):.3f}s
- **Total Average**: {faq_component_avg.get('total', 0):.3f}s

### Non-FAQ Path Component Timings (Average - ACTUAL from CloudWatch)

- Metadata Agent: {non_faq_component_avg.get('metadata_time', 0):.3f}s
- QueryExec Agent: {non_faq_component_avg.get('queryexec_time', 0):.3f}s
- Visualization: {non_faq_component_avg.get('viz_time', 0):.3f}s
- Overhead: {non_faq_component_avg.get('overhead', 0):.3f}s
- **Total Average**: {non_faq_component_avg.get('total', 0):.3f}s

## Detailed Test Results

### FAQ Path Results

"""
    
    for i, result in enumerate(faq_results, 1):
        faq_info = next((f for f in FAQ_QUESTIONS if f['id'] == result.get('faq_id')), None)
        faq_desc = faq_info['description'] if faq_info else result.get('faq_id', 'N/A')
        timing_source = "✅ CloudWatch" if result.get('actual_timings_used') else "⚠️ Estimated"
        
        if result.get('success'):
            comp_timings = result.get('component_timings', {})
            if result.get('actual_timings_used'):
                report += f"""
#### Test {i}: {result.get('faq_id', 'N/A')} - {faq_desc}
- **Status**: ✅ Success
- **Duration**: {result.get('duration', 0):.2f}s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: {result.get('row_count', 0)}
- **Has Visualization**: {'Yes' if result.get('has_viz') else 'No'}
- **Response Size**: {result.get('response_size', 0):,} bytes

**Component Timings (ACTUAL from CloudWatch)**:
- FAQ Lambda Time: {comp_timings.get('faq_lambda_time', 0):.3f}s (includes DynamoDB lookup + query execution)
- Visualization: {comp_timings.get('viz_time', 0):.3f}s
- Overhead: {comp_timings.get('overhead', 0):.3f}s
- **Total**: {comp_timings.get('total', 0):.3f}s
"""
            else:
                report += f"""
#### Test {i}: {result.get('faq_id', 'N/A')} - {faq_desc}
- **Status**: ✅ Success
- **Duration**: {result.get('duration', 0):.2f}s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: {result.get('row_count', 0)}
- **Has Visualization**: {'Yes' if result.get('has_viz') else 'No'}
- **Response Size**: {result.get('response_size', 0):,} bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.
"""
        else:
            report += f"""
#### Test {i}: {result.get('faq_id', 'N/A')} - {faq_desc}
- **Status**: ❌ Failed
- **Error**: {result.get('error', 'Unknown error')}
- **Duration**: {result.get('duration', 0):.2f}s
"""
    
    report += "\n### Non-FAQ Path Results\n\n"
    
    for i, result in enumerate(non_faq_results, 1):
        timing_source = "✅ CloudWatch" if result.get('actual_timings_used') else "⚠️ Estimated"
        
        if result.get('success'):
            comp_timings = result.get('component_timings', {})
            if result.get('actual_timings_used'):
                report += f"""
#### Test {i}: {result.get('question', 'N/A')}
- **Status**: ✅ Success
- **Duration**: {result.get('duration', 0):.2f}s
- **Timing Source**: ✅ CloudWatch (Actual)
- **Rows Returned**: {result.get('row_count', 0)}
- **Has Visualization**: {'Yes' if result.get('has_viz') else 'No'}
- **Has Query**: {'Yes' if result.get('has_query') else 'No'}
- **Response Size**: {result.get('response_size', 0):,} bytes

**Component Timings (ACTUAL from CloudWatch)**:
- Metadata Agent: {comp_timings.get('metadata_time', 0):.3f}s
- QueryExec Agent: {comp_timings.get('queryexec_time', 0):.3f}s (includes SQL generation + authorization + query execution)
- Visualization: {comp_timings.get('viz_time', 0):.3f}s
- Overhead: {comp_timings.get('overhead', 0):.3f}s
- **Total**: {comp_timings.get('total', 0):.3f}s
"""
            else:
                report += f"""
#### Test {i}: {result.get('question', 'N/A')}
- **Status**: ✅ Success
- **Duration**: {result.get('duration', 0):.2f}s
- **Timing Source**: ⚠️ CloudWatch extraction failed (no timings available)
- **Rows Returned**: {result.get('row_count', 0)}
- **Has Visualization**: {'Yes' if result.get('has_viz') else 'No'}
- **Has Query**: {'Yes' if result.get('has_query') else 'No'}
- **Response Size**: {result.get('response_size', 0):,} bytes

**Note**: CloudWatch timing extraction failed for this test. No component timings available.
"""
        else:
            report += f"""
#### Test {i}: {result.get('question', 'N/A')}
- **Status**: ❌ Failed
- **Error**: {result.get('error', 'Unknown error')}
- **Duration**: {result.get('duration', 0):.2f}s
"""
    
    report += f"""
## Performance Summary

### Speed Analysis
- **FAQ Path Average**: {faq_avg_duration:.2f}s
- **Non-FAQ Path Average**: {non_faq_avg_duration:.2f}s
- **Difference**: {abs(faq_avg_duration - non_faq_avg_duration):.2f}s
- **FAQ is {((non_faq_avg_duration / faq_avg_duration - 1) * 100) if faq_avg_duration > 0 else 0:.1f}% faster** (expected, as FAQ skips Metadata/SQL Gen/Authorization)

### Key Insights
1. **FAQ Path** is optimized for speed by skipping Metadata Agent, SQL Generation, and Authorization steps
2. **Non-FAQ Path** provides dynamic SQL generation but requires additional processing time
3. **All component timings shown are ACTUAL values extracted from CloudWatch Logs Insights**
4. No estimated breakdowns are included - only what's actually logged in [PERF] entries
5. If CloudWatch extraction fails, no timings are shown (no fallback estimates)

## Recommendations

Based on this test:
- Component with highest latency: Analyze component timings above
- Optimization opportunities: Review slowest components
- Model performance: Evaluate based on success rate and average duration

---
**Report Generated**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Note**: All component timings are ACTUAL values extracted from CloudWatch Logs Insights queries on [PERF] log entries. No estimated breakdowns are included.
"""
    
    # Write report
    report_file.write_text(report)
    print_success(f"Report saved to: {report_file}")
    
    return report_file

def main():
    """Main testing function."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Test model combination with FAQ and non-FAQ questions')
    parser.add_argument('priority', choices=['priority1', 'priority2', 'priority3', 'priority4', 'priority5'],
                       help='Priority combination to test')
    parser.add_argument('--stack-name', default='QuinstreetAgentCoreRuntimeV2',
                       help='CloudFormation stack name (default: QuinstreetAgentCoreRuntimeV2)')
    parser.add_argument('--token', help='Azure AD token (if not provided, will attempt MSAL authentication)')
    
    args = parser.parse_args()
    
    priority = args.priority
    stack_name = args.stack_name
    manual_token = args.token
    
    print_header(f"Testing Model Combination: {priority.upper()}")
    print_info(f"Stack: {stack_name}")
    print_info("Will extract ONLY ACTUAL component timings from CloudWatch logs (no estimates)")
    
    # Load model configuration
    config_path = Path(__file__).parent.parent / "env" / f"{priority}.json"
    if not config_path.exists():
        print_error(f"Config file not found: {config_path}")
        sys.exit(1)
    
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    model_config = config.get('models', {})
    azure_config = config.get('azure_ad', {})
    
    print_info(f"Models: {json.dumps(model_config, indent=2)}")
    
    # Get OAuth token
    try:
        auth_token = get_oauth_token(azure_config, manual_token=manual_token)
        if manual_token:
            print_success("Using provided Azure AD token")
        else:
            print_success("Authentication successful")
    except Exception as e:
        print_error(f"Authentication failed: {e}")
        sys.exit(1)
    
    # Get endpoint
    try:
        endpoint = get_runtime_endpoint(stack_name)
        print_success(f"Endpoint: {endpoint}")
    except Exception as e:
        print_error(f"Failed to get endpoint: {e}")
        sys.exit(1)
    
    # Test FAQ questions
    print_header(f"Testing FAQ Path ({len(FAQ_QUESTIONS)} questions)")
    faq_results = []
    for i, faq in enumerate(FAQ_QUESTIONS, 1):
        print_info(f"[{i}/{len(FAQ_QUESTIONS)}] Testing: {faq['id']} - {faq['description']}")
        result = test_faq_question(endpoint, auth_token, faq['id'], stack_name)
        faq_results.append(result)
        if result.get('success'):
            if result.get('actual_timings_used'):
                print_success(f"  ✓ {result.get('duration', 0):.2f}s (CloudWatch timings extracted)")
            else:
                print_warning(f"  ✓ {result.get('duration', 0):.2f}s (CloudWatch extraction failed - no timings)")
        else:
            print_error(f"  ✗ {result.get('error', 'Unknown')}")
        time.sleep(2)  # Brief pause between requests
    
    # Test non-FAQ questions
    print_header(f"Testing Non-FAQ Path ({len(NON_FAQ_QUESTIONS)} questions)")
    non_faq_results = []
    for i, question in enumerate(NON_FAQ_QUESTIONS, 1):
        print_info(f"[{i}/{len(NON_FAQ_QUESTIONS)}] Testing: {question}")
        result = test_non_faq_question(endpoint, auth_token, question, stack_name)
        non_faq_results.append(result)
        if result.get('success'):
            print_success(f"  ✓ {result.get('duration', 0):.2f}s")
        else:
            print_error(f"  ✗ {result.get('error', 'Unknown')}")
        time.sleep(2)  # Brief pause between requests
    
    # Extract CloudWatch timings AFTER all tests complete
    print_header("Extracting Component Timings from CloudWatch Logs")
    print_info("Waiting 60 seconds for CloudWatch logs to be available...")
    time.sleep(60)
    
    print_info("Querying CloudWatch Logs Insights for FAQ path timings...")
    faq_timings = extract_all_timings_from_cloudwatch(faq_results, "faq", stack_name)
    
    print_info("Querying CloudWatch Logs Insights for Non-FAQ path timings...")
    non_faq_timings = extract_all_timings_from_cloudwatch(non_faq_results, "non_faq", stack_name)
    
    # Update results with CloudWatch timings
    for idx, timings in faq_timings.items():
        if idx < len(faq_results) and faq_results[idx].get('success'):
            # Update component timings
            faq_results[idx]['component_timings'] = {
                'total': timings.get('total', faq_results[idx]['duration']),
                'faq_lambda_time': timings.get('faq_lambda_time', 0),
                'viz_time': timings.get('viz_time', 0),
                'overhead': timings.get('overhead', 0),
            }
            faq_results[idx]['actual_timings_used'] = True
    
    for idx, timings in non_faq_timings.items():
        if idx < len(non_faq_results) and non_faq_results[idx].get('success'):
            # Update component timings
            non_faq_results[idx]['component_timings'] = {
                'total': timings.get('total', non_faq_results[idx]['duration']),
                'metadata_time': timings.get('metadata_time', 0),
                'queryexec_time': timings.get('queryexec_time', 0),
                'viz_time': timings.get('viz_time', 0),
                'overhead': timings.get('overhead', 0),
            }
            non_faq_results[idx]['actual_timings_used'] = True
    
    # Print summary of CloudWatch extraction
    faq_extracted = sum(1 for r in faq_results if r.get('actual_timings_used'))
    non_faq_extracted = sum(1 for r in non_faq_results if r.get('actual_timings_used'))
    print_success(f"Extracted CloudWatch timings: {faq_extracted}/{len(faq_results)} FAQ, {non_faq_extracted}/{len(non_faq_results)} Non-FAQ")
    
    # Save detailed log file to test2 folder
    output_dir = Path(__file__).parent / "reports" / "test2"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = output_dir / f"priority_{priority}_log_{timestamp}.json"
    
    log_data = {
        'priority': priority,
        'model_config': model_config,
        'test_timestamp': datetime.now().isoformat(),
        'faq_results': faq_results,
        'non_faq_results': non_faq_results,
    }
    
    with open(log_file, 'w') as f:
        json.dump(log_data, f, indent=2, default=str)
    
    print_success(f"Detailed log saved: {log_file}")
    
    # Generate report
    report_file = generate_report(priority, model_config, faq_results, non_faq_results, output_dir)
    
    print_header("Testing Complete!")
    print_success(f"Report: {report_file}")
    print_success(f"Log file: {log_file}")
    
    # Print summary
    faq_avg = sum(r.get('duration', 0) for r in faq_results) / len(faq_results) if faq_results else 0
    non_faq_avg = sum(r.get('duration', 0) for r in non_faq_results) / len(non_faq_results) if non_faq_results else 0
    
    print(f"\n{Colors.BOLD}Summary:{Colors.ENDC}")
    print(f"  FAQ Path Average: {faq_avg:.2f}s")
    print(f"  Non-FAQ Path Average: {non_faq_avg:.2f}s")
    faq_actual_count = sum(1 for r in faq_results if r.get('actual_timings_used'))
    non_faq_actual_count = sum(1 for r in non_faq_results if r.get('actual_timings_used'))
    print(f"  FAQ CloudWatch timings extracted: {faq_actual_count}/{len(faq_results)} (only actual timings used)")
    print(f"  Non-FAQ CloudWatch timings extracted: {non_faq_actual_count}/{len(non_faq_results)} (only actual timings used)")

if __name__ == "__main__":
    main()
