#!/usr/bin/env python3
"""
V1 vs V2 vs V3 Comprehensive Comparison Test

Tests all three versions and generates a detailed comparison report.
Skips questions that previously returned empty responses.
"""

import requests
from requests_aws4auth import AWS4Auth
import boto3
import json
import uuid
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from typing import Dict, Any, Optional, List

print("=" * 100)
print("V1 vs V2 vs V3 Comprehensive Visualization Comparison")
print("=" * 100)

# Questions to skip (based on previous empty response issues)
SKIP_QUESTIONS = ['faq_007']  # Both V1 and V2 had empty responses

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

# Get Runtime ARNs from CloudFormation
cf_client = boto3.client('cloudformation', region_name=region)

def get_runtime_endpoint(stack_name: str, endpoint_key: str) -> Optional[str]:
    """Get runtime endpoint from CloudFormation stack."""
    try:
        response = cf_client.describe_stacks(StackName=stack_name)
        outputs = response['Stacks'][0]['Outputs']
        
        endpoint_url = None
        runtime_arn = None
        
        for output in outputs:
            if output['OutputKey'] == endpoint_key:
                endpoint_url = output['OutputValue']
            elif 'RuntimeArn' in output['OutputKey']:
                runtime_arn = output['OutputValue']
        
        if endpoint_url:
            # Check if ARN needs encoding
            if '/runtimes/arn:aws:' in endpoint_url:
                import re
                arn_match = re.search(r'/runtimes/(arn:aws:[^/]+/[^/]+)/invocations', endpoint_url)
                if arn_match:
                    arn = arn_match.group(1)
                    encoded_arn = quote(arn, safe='')
                    endpoint_url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
            return endpoint_url
        
        if runtime_arn:
            encoded_arn = quote(runtime_arn, safe='')
            return f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
        
        return None
    except Exception as e:
        print(f"ERROR: Failed to get {stack_name} endpoint: {e}")
        return None

# Get endpoints
v1_endpoint = get_runtime_endpoint('QuinstreetAgentCoreRuntime', 'SupervisorEndpoint')
v2_endpoint = get_runtime_endpoint('QuinstreetAgentCoreRuntimeV2', 'SupervisorEndpointV2')
v3_endpoint = get_runtime_endpoint('QuinstreetAgentCoreRuntimeV3', 'SupervisorEndpointV3')

if not v1_endpoint:
    print("ERROR: Could not get V1 endpoint")
    sys.exit(1)

if not v2_endpoint:
    print("ERROR: Could not get V2 endpoint")
    sys.exit(1)

if not v3_endpoint:
    print("ERROR: Could not get V3 endpoint")
    sys.exit(1)

print(f"\n[INFO] V1 Endpoint: {v1_endpoint}")
print(f"[INFO] V2 Endpoint: {v2_endpoint}")
print(f"[INFO] V3 Endpoint: {v3_endpoint}\n")

# Get question_ids from command line or DynamoDB
if len(sys.argv) > 1:
    question_id_arg = sys.argv[1]
    if question_id_arg.isdigit():
        question_id = f'faq_{question_id_arg.zfill(3)}'
    else:
        question_id = question_id_arg
    question_ids = [question_id] if question_id not in SKIP_QUESTIONS else []
else:
    # Fetch all from DynamoDB, excluding skipped questions
    print("[INFO] No question_id provided, fetching all questions from DynamoDB...")
    try:
        dynamodb = boto3.resource('dynamodb', region_name=region)
        faq_table = dynamodb.Table('quinstreet_FAQ')
        
        question_ids = []
        last_evaluated_key = None
        
        while True:
            scan_kwargs = {"ProjectionExpression": "question_id"}
            if last_evaluated_key:
                scan_kwargs["ExclusiveStartKey"] = last_evaluated_key
            
            response = faq_table.scan(**scan_kwargs)
            items = response.get("Items", [])
            for item in items:
                qid = item.get("question_id")
                if qid and str(qid) not in SKIP_QUESTIONS:
                    question_ids.append(str(qid))
            
            last_evaluated_key = response.get("LastEvaluatedKey")
            if not last_evaluated_key:
                break
        
        question_ids.sort()
        print(f"[INFO] Found {len(question_ids)} questions (skipped: {', '.join(SKIP_QUESTIONS)}): {', '.join(question_ids)}")
        
    except Exception as e:
        print(f"[ERROR] Failed to fetch questions: {e}")
        print("[INFO] Using default: faq_001, faq_003, faq_004, faq_005, faq_008")
        question_ids = ['faq_001', 'faq_003', 'faq_004', 'faq_005', 'faq_008']

def test_endpoint(endpoint_url: str, question_id: str, version: str) -> Dict[str, Any]:
    """Test a single endpoint and return detailed metrics."""
    session_id = f'test-{version}-{uuid.uuid4().hex}'
    payload = {
        'question_id': question_id,
        'question': None
    }
    
    headers = {
        'Content-Type': 'application/json',
        'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': session_id,
    }
    
    result = {
        'version': version,
        'question_id': question_id,
        'endpoint': endpoint_url,
        'session_id': session_id,
        'start_time': time.time(),
        'end_time': None,
        'duration_seconds': None,
        'status_code': None,
        'response_received': False,
        'error': None,
        'full_json_response': None,
        'parsed_response': None,
        'visualization_output': None
    }
    
    try:
        print(f"  [{version.upper()}] Sending request...")
        response = requests.post(
            endpoint_url,
            auth=auth,
            headers=headers,
            json=payload,
            timeout=180,
            stream=True
        )
        
        result['status_code'] = response.status_code
        result['response_received'] = True
        
        if response.status_code == 200:
            # Read streaming response
            full_response = ""
            response_lines = []
            first_data_time = None
            last_data_time = None
            
            try:
                for line in response.iter_lines(decode_unicode=True):
                    if line:
                        response_lines.append(line)
                        
                        # Extract data from SSE format
                        if line.startswith('data: '):
                            if first_data_time is None:
                                first_data_time = time.time()
                            last_data_time = time.time()
                            
                            data_content = line[6:].strip()
                            if data_content:
                                # Use the last data line (most complete)
                                full_response = data_content
                        
            except Exception as stream_error:
                result['error'] = f"Stream read error: {str(stream_error)}"
                print(f"  [{version.upper()}] Stream error: {stream_error}")
            
            # If no data found, try to use last non-empty line
            if not full_response and response_lines:
                for line in reversed(response_lines):
                    if line.strip() and not line.startswith('event:') and not line.startswith('id:'):
                        if line.startswith('data: '):
                            full_response = line[6:].strip()
                        else:
                            full_response = line.strip()
                        break
            
            result['end_time'] = time.time()
            result['duration_seconds'] = result['end_time'] - result['start_time']
            result['time_to_first_data'] = (first_data_time - result['start_time']) if first_data_time else None
            result['time_to_last_data'] = (last_data_time - result['start_time']) if last_data_time else None
            
            if full_response:
                try:
                    parsed = json.loads(full_response)
                    if isinstance(parsed, str):
                        parsed = json.loads(parsed)
                    
                    result['parsed_response'] = parsed
                    result['full_json_response'] = parsed
                    
                    # Extract visualization output
                    viz = parsed.get('visualization', {})
                    result['visualization_output'] = viz
                    
                except json.JSONDecodeError as e:
                    result['error'] = f"JSON parse error: {str(e)}"
                    result['full_json_response'] = full_response[:500] if full_response else "No response"
            else:
                result['error'] = "Empty response received"
                result['response_lines_count'] = len(response_lines)
        else:
            result['end_time'] = time.time()
            result['duration_seconds'] = result['end_time'] - result['start_time']
            result['error'] = f"HTTP {response.status_code}: {response.text[:500]}"
            
    except requests.exceptions.Timeout:
        result['end_time'] = time.time()
        result['duration_seconds'] = result['end_time'] - result['start_time']
        result['error'] = "Request timed out after 180 seconds"
    except Exception as e:
        result['end_time'] = time.time()
        result['duration_seconds'] = (result['end_time'] - result['start_time']) if result['end_time'] else None
        result['error'] = f"{type(e).__name__}: {str(e)}"
    
    return result

def compare_visualizations(v1_viz: Dict, v2_viz: Dict, v3_viz: Dict) -> Dict[str, Any]:
    """Compare three visualization outputs in detail."""
    comparison = {
        'status': {
            'v1': v1_viz.get('status', 'unknown'),
            'v2': v2_viz.get('status', 'unknown'),
            'v3': v3_viz.get('status', 'unknown'),
            'all_match': v1_viz.get('status') == v2_viz.get('status') == v3_viz.get('status')
        },
        'chart_type': {
            'v1': v1_viz.get('visualization', {}).get('type', 'N/A'),
            'v2': v2_viz.get('visualization', {}).get('type', 'N/A'),
            'v3': v3_viz.get('visualization', {}).get('type', 'N/A'),
            'all_match': v1_viz.get('visualization', {}).get('type') == v2_viz.get('visualization', {}).get('type') == v3_viz.get('visualization', {}).get('type')
        },
        'kpis': {
            'v1_count': len(v1_viz.get('kpis', [])),
            'v2_count': len(v2_viz.get('kpis', [])),
            'v3_count': len(v3_viz.get('kpis', [])),
            'v1_has_sparklines': sum(1 for k in v1_viz.get('kpis', []) if isinstance(k, dict) and 'sparkline_data' in k),
            'v2_has_sparklines': sum(1 for k in v2_viz.get('kpis', []) if isinstance(k, dict) and 'sparkline_data' in k),
            'v3_has_sparklines': sum(1 for k in v3_viz.get('kpis', []) if isinstance(k, dict) and 'sparkline_data' in k),
            'v1_has_status': sum(1 for k in v1_viz.get('kpis', []) if isinstance(k, dict) and 'status' in k),
            'v2_has_status': sum(1 for k in v2_viz.get('kpis', []) if isinstance(k, dict) and 'status' in k),
            'v3_has_status': sum(1 for k in v3_viz.get('kpis', []) if isinstance(k, dict) and 'status' in k),
            'v1_has_subtitles': sum(1 for k in v1_viz.get('kpis', []) if isinstance(k, dict) and 'subtitle' in k),
            'v2_has_subtitles': sum(1 for k in v2_viz.get('kpis', []) if isinstance(k, dict) and 'subtitle' in k),
            'v3_has_subtitles': sum(1 for k in v3_viz.get('kpis', []) if isinstance(k, dict) and 'subtitle' in k)
        },
        'insights': {
            'v1_findings_count': len(v1_viz.get('insights', {}).get('key_findings', [])),
            'v2_findings_count': len(v2_viz.get('insights', {}).get('key_findings', [])),
            'v3_findings_count': len(v3_viz.get('insights', {}).get('key_findings', [])),
            'v1_recommendations_count': len(v1_viz.get('insights', {}).get('recommendations', [])),
            'v2_recommendations_count': len(v2_viz.get('insights', {}).get('recommendations', [])),
            'v3_recommendations_count': len(v3_viz.get('insights', {}).get('recommendations', [])),
            'v1_has_statistical_summary': 'statistical_summary' in v1_viz.get('insights', {}),
            'v2_has_statistical_summary': 'statistical_summary' in v2_viz.get('insights', {}),
            'v3_has_statistical_summary': 'statistical_summary' in v3_viz.get('insights', {}),
            'v1_enhanced_recommendations': sum(1 for r in v1_viz.get('insights', {}).get('recommendations', []) 
                                             if isinstance(r, dict) and any(k in r for k in ['actions', 'metrics', 'priority', 'estimated_resolution'])),
            'v2_enhanced_recommendations': sum(1 for r in v2_viz.get('insights', {}).get('recommendations', []) 
                                             if isinstance(r, dict) and any(k in r for k in ['actions', 'metrics', 'priority', 'estimated_resolution'])),
            'v3_enhanced_recommendations': sum(1 for r in v3_viz.get('insights', {}).get('recommendations', []) 
                                             if isinstance(r, dict) and any(k in r for k in ['actions', 'metrics', 'priority', 'estimated_resolution']))
        },
        'chart_features': {
            'v1_has_gradients': 'gradients' in v1_viz.get('visualization', {}),
            'v2_has_gradients': 'gradients' in v2_viz.get('visualization', {}),
            'v3_has_gradients': 'gradients' in v3_viz.get('visualization', {}),
            'v1_has_reference_lines': 'referenceLines' in v1_viz.get('visualization', {}),
            'v2_has_reference_lines': 'referenceLines' in v2_viz.get('visualization', {}),
            'v3_has_reference_lines': 'referenceLines' in v3_viz.get('visualization', {}),
            'v1_reference_lines_count': len(v1_viz.get('visualization', {}).get('referenceLines', [])),
            'v2_reference_lines_count': len(v2_viz.get('visualization', {}).get('referenceLines', [])),
            'v3_reference_lines_count': len(v3_viz.get('visualization', {}).get('referenceLines', []))
        },
        'errors': {
            'v1_error': v1_viz.get('error'),
            'v2_error': v2_viz.get('error'),
            'v3_error': v3_viz.get('error'),
            'all_have_errors': bool(v1_viz.get('error') and v2_viz.get('error') and v3_viz.get('error')),
            'any_has_error': bool(v1_viz.get('error') or v2_viz.get('error') or v3_viz.get('error'))
        }
    }
    
    return comparison

# Run comparison tests
all_results = []
comparison_report = {
    'test_timestamp': datetime.now().isoformat(),
    'region': region,
    'v1_endpoint': v1_endpoint,
    'v2_endpoint': v2_endpoint,
    'v3_endpoint': v3_endpoint,
    'questions_tested': question_ids,
    'questions_skipped': SKIP_QUESTIONS,
    'results': []
}

print(f"\n{'='*100}")
print(f"Testing {len(question_ids)} question(s) (skipped: {', '.join(SKIP_QUESTIONS)})")
print('='*100)

for idx, question_id in enumerate(question_ids, 1):
    print(f"\n{'='*100}")
    print(f"Test {idx}/{len(question_ids)}: {question_id}")
    print('='*100)
    
    # Test V1
    print(f"\n[V1] Testing...")
    v1_result = test_endpoint(v1_endpoint, question_id, 'v1')
    print(f"  [V1] Completed in {v1_result['duration_seconds']:.2f}s" if v1_result['duration_seconds'] else "  [V1] Failed")
    
    time.sleep(2)
    
    # Test V2
    print(f"\n[V2] Testing...")
    v2_result = test_endpoint(v2_endpoint, question_id, 'v2')
    print(f"  [V2] Completed in {v2_result['duration_seconds']:.2f}s" if v2_result['duration_seconds'] else "  [V2] Failed")
    
    time.sleep(2)
    
    # Test V3
    print(f"\n[V3] Testing...")
    v3_result = test_endpoint(v3_endpoint, question_id, 'v3')
    print(f"  [V3] Completed in {v3_result['duration_seconds']:.2f}s" if v3_result['duration_seconds'] else "  [V3] Failed")
    
    # Extract visualization outputs
    v1_viz = v1_result.get('visualization_output') or {}
    v2_viz = v2_result.get('visualization_output') or {}
    v3_viz = v3_result.get('visualization_output') or {}
    
    # Compare visualizations
    viz_comparison = compare_visualizations(v1_viz, v2_viz, v3_viz)
    
    # Build comparison result
    comparison = {
        'question_id': question_id,
        'performance': {
            'v1_duration_seconds': v1_result.get('duration_seconds'),
            'v2_duration_seconds': v2_result.get('duration_seconds'),
            'v3_duration_seconds': v3_result.get('duration_seconds'),
            'v1_time_to_first_data': v1_result.get('time_to_first_data'),
            'v2_time_to_first_data': v2_result.get('time_to_first_data'),
            'v3_time_to_first_data': v3_result.get('time_to_first_data'),
            'fastest': min([v for v in [v1_result.get('duration_seconds'), v2_result.get('duration_seconds'), v3_result.get('duration_seconds')] if v], default=None),
            'slowest': max([v for v in [v1_result.get('duration_seconds'), v2_result.get('duration_seconds'), v3_result.get('duration_seconds')] if v], default=None)
        },
        'response_status': {
            'v1_status_code': v1_result.get('status_code'),
            'v2_status_code': v2_result.get('status_code'),
            'v3_status_code': v3_result.get('status_code'),
            'v1_error': v1_result.get('error'),
            'v2_error': v2_result.get('error'),
            'v3_error': v3_result.get('error')
        },
        'visualization_comparison': viz_comparison,
        'full_json_responses': {
            'v1': v1_result.get('full_json_response'),
            'v2': v2_result.get('full_json_response'),
            'v3': v3_result.get('full_json_response')
        },
        'thinking': {
            'v1_length': len((v1_result.get('parsed_response') or {}).get('agent_thinking', '') or ''),
            'v2_length': len((v2_result.get('parsed_response') or {}).get('agent_thinking', '') or ''),
            'v3_length': len((v3_result.get('parsed_response') or {}).get('agent_thinking', '') or ''),
            'v1_has_thinking': bool((v1_result.get('parsed_response') or {}).get('agent_thinking')),
            'v2_has_thinking': bool((v2_result.get('parsed_response') or {}).get('agent_thinking')),
            'v3_has_thinking': bool((v3_result.get('parsed_response') or {}).get('agent_thinking'))
        }
    }
    
    all_results.append(comparison)
    comparison_report['results'].append(comparison)
    
    # Print quick summary
    print(f"\n[SUMMARY] {question_id}:")
    print(f"  V1: {v1_result['duration_seconds']:.2f}s, Status: {v1_viz.get('status', 'unknown')}, Thinking: {comparison['thinking']['v1_length']} chars")
    print(f"  V2: {v2_result['duration_seconds']:.2f}s, Status: {v2_viz.get('status', 'unknown')}, Thinking: {comparison['thinking']['v2_length']} chars")
    print(f"  V3: {v3_result['duration_seconds']:.2f}s, Status: {v3_viz.get('status', 'unknown')}, Thinking: {comparison['thinking']['v3_length']} chars")
    
    # Print visualization differences
    if any(viz.get('status', 'unknown') != 'unknown' for viz in [v1_viz, v2_viz, v3_viz]):
        print(f"\n  Visualization Differences:")
        print(f"    Chart Type: V1={viz_comparison['chart_type']['v1']}, V2={viz_comparison['chart_type']['v2']}, V3={viz_comparison['chart_type']['v3']}")
        print(f"    KPIs: V1={viz_comparison['kpis']['v1_count']}, V2={viz_comparison['kpis']['v2_count']}, V3={viz_comparison['kpis']['v3_count']}")
        print(f"    Findings: V1={viz_comparison['insights']['v1_findings_count']}, V2={viz_comparison['insights']['v2_findings_count']}, V3={viz_comparison['insights']['v3_findings_count']}")
        print(f"    Recommendations: V1={viz_comparison['insights']['v1_recommendations_count']}, V2={viz_comparison['insights']['v2_recommendations_count']}, V3={viz_comparison['insights']['v3_recommendations_count']}")
        print(f"    Enhanced Recs: V1={viz_comparison['insights']['v1_enhanced_recommendations']}, V2={viz_comparison['insights']['v2_enhanced_recommendations']}, V3={viz_comparison['insights']['v3_enhanced_recommendations']}")

# Calculate summary statistics
successful_results = [r for r in all_results if r['response_status']['v1_status_code'] == 200 and r['response_status']['v2_status_code'] == 200 and r['response_status']['v3_status_code'] == 200 and not r['response_status']['v1_error'] and not r['response_status']['v2_error'] and not r['response_status']['v3_error']]

summary = {
    'total_questions': len(question_ids),
    'v1_successful': sum(1 for r in all_results if r['response_status']['v1_status_code'] == 200 and not r['response_status']['v1_error']),
    'v2_successful': sum(1 for r in all_results if r['response_status']['v2_status_code'] == 200 and not r['response_status']['v2_error']),
    'v3_successful': sum(1 for r in all_results if r['response_status']['v3_status_code'] == 200 and not r['response_status']['v3_error']),
    'all_successful': len(successful_results),
    'v1_avg_duration': sum(r['performance']['v1_duration_seconds'] or 0 for r in all_results) / len([r for r in all_results if r['performance']['v1_duration_seconds']]) if any(r['performance']['v1_duration_seconds'] for r in all_results) else 0,
    'v2_avg_duration': sum(r['performance']['v2_duration_seconds'] or 0 for r in all_results) / len([r for r in all_results if r['performance']['v2_duration_seconds']]) if any(r['performance']['v2_duration_seconds'] for r in all_results) else 0,
    'v3_avg_duration': sum(r['performance']['v3_duration_seconds'] or 0 for r in all_results) / len([r for r in all_results if r['performance']['v3_duration_seconds']]) if any(r['performance']['v3_duration_seconds'] for r in all_results) else 0,
    'v1_avg_thinking_length': sum(r['thinking']['v1_length'] for r in all_results) / len([r for r in all_results if r['thinking']['v1_length'] > 0]) if any(r['thinking']['v1_length'] > 0 for r in all_results) else 0,
    'v2_avg_thinking_length': sum(r['thinking']['v2_length'] for r in all_results) / len([r for r in all_results if r['thinking']['v2_length'] > 0]) if any(r['thinking']['v2_length'] > 0 for r in all_results) else 0,
    'v3_avg_thinking_length': sum(r['thinking']['v3_length'] for r in all_results) / len([r for r in all_results if r['thinking']['v3_length'] > 0]) if any(r['thinking']['v3_length'] > 0 for r in all_results) else 0,
    'visualization_stats': {
        'v1_complete_count': sum(1 for r in all_results if r['visualization_comparison']['status']['v1'] == 'complete'),
        'v2_complete_count': sum(1 for r in all_results if r['visualization_comparison']['status']['v2'] == 'complete'),
        'v3_complete_count': sum(1 for r in all_results if r['visualization_comparison']['status']['v3'] == 'complete'),
        'v1_error_count': sum(1 for r in all_results if r['visualization_comparison']['status']['v1'] == 'error'),
        'v2_error_count': sum(1 for r in all_results if r['visualization_comparison']['status']['v2'] == 'error'),
        'v3_error_count': sum(1 for r in all_results if r['visualization_comparison']['status']['v3'] == 'error'),
        'chart_type_all_match': sum(1 for r in all_results if r['visualization_comparison']['chart_type']['all_match']),
        'avg_v1_kpis': sum(r['visualization_comparison']['kpis']['v1_count'] for r in all_results) / len(all_results) if all_results else 0,
        'avg_v2_kpis': sum(r['visualization_comparison']['kpis']['v2_count'] for r in all_results) / len(all_results) if all_results else 0,
        'avg_v3_kpis': sum(r['visualization_comparison']['kpis']['v3_count'] for r in all_results) / len(all_results) if all_results else 0,
        'avg_v1_findings': sum(r['visualization_comparison']['insights']['v1_findings_count'] for r in all_results) / len(all_results) if all_results else 0,
        'avg_v2_findings': sum(r['visualization_comparison']['insights']['v2_findings_count'] for r in all_results) / len(all_results) if all_results else 0,
        'avg_v3_findings': sum(r['visualization_comparison']['insights']['v3_findings_count'] for r in all_results) / len(all_results) if all_results else 0,
        'avg_v1_recommendations': sum(r['visualization_comparison']['insights']['v1_recommendations_count'] for r in all_results) / len(all_results) if all_results else 0,
        'avg_v2_recommendations': sum(r['visualization_comparison']['insights']['v2_recommendations_count'] for r in all_results) / len(all_results) if all_results else 0,
        'avg_v3_recommendations': sum(r['visualization_comparison']['insights']['v3_recommendations_count'] for r in all_results) / len(all_results) if all_results else 0,
        'v1_enhanced_recs_total': sum(r['visualization_comparison']['insights']['v1_enhanced_recommendations'] for r in all_results),
        'v2_enhanced_recs_total': sum(r['visualization_comparison']['insights']['v2_enhanced_recommendations'] for r in all_results),
        'v3_enhanced_recs_total': sum(r['visualization_comparison']['insights']['v3_enhanced_recommendations'] for r in all_results),
        'v1_gradients_count': sum(1 for r in all_results if r['visualization_comparison']['chart_features']['v1_has_gradients']),
        'v2_gradients_count': sum(1 for r in all_results if r['visualization_comparison']['chart_features']['v2_has_gradients']),
        'v3_gradients_count': sum(1 for r in all_results if r['visualization_comparison']['chart_features']['v3_has_gradients']),
        'v1_reflines_count': sum(1 for r in all_results if r['visualization_comparison']['chart_features']['v1_has_reference_lines']),
        'v2_reflines_count': sum(1 for r in all_results if r['visualization_comparison']['chart_features']['v2_has_reference_lines']),
        'v3_reflines_count': sum(1 for r in all_results if r['visualization_comparison']['chart_features']['v3_has_reference_lines'])
    }
}

comparison_report['summary'] = summary

# Generate detailed report file
report_filename = f"v1_v2_v3_comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
report_path = Path(__file__).parent / report_filename

# Write detailed JSON report
with open(report_path, 'w', encoding='utf-8') as f:
    json.dump(comparison_report, f, indent=2, default=str, ensure_ascii=False)

print(f"\n{'='*100}")
print(f"V1/V2/V3 Comparison Report Generated: {report_path}")
print('='*100)
print(f"\nSummary Statistics:")
print(f"  Total Questions Tested: {summary['total_questions']}")
print(f"  V1 Successful: {summary['v1_successful']}/{summary['total_questions']}")
print(f"  V2 Successful: {summary['v2_successful']}/{summary['total_questions']}")
print(f"  V3 Successful: {summary['v3_successful']}/{summary['total_questions']}")
print(f"  All Successful: {summary['all_successful']}/{summary['total_questions']}")
print(f"\nPerformance:")
print(f"  V1 Average Duration: {summary['v1_avg_duration']:.2f}s")
print(f"  V2 Average Duration: {summary['v2_avg_duration']:.2f}s")
print(f"  V3 Average Duration: {summary['v3_avg_duration']:.2f}s")
print(f"  V3 vs V1: {summary['v3_avg_duration'] - summary['v1_avg_duration']:+.2f}s ({((summary['v3_avg_duration'] - summary['v1_avg_duration']) / summary['v1_avg_duration'] * 100) if summary['v1_avg_duration'] > 0 else 0:+.1f}%)")
print(f"  V3 vs V2: {summary['v3_avg_duration'] - summary['v2_avg_duration']:+.2f}s ({((summary['v3_avg_duration'] - summary['v2_avg_duration']) / summary['v2_avg_duration'] * 100) if summary['v2_avg_duration'] > 0 else 0:+.1f}%)")
print(f"\nThinking Length:")
print(f"  V1 Average: {summary['v1_avg_thinking_length']:.0f} chars" if summary['v1_avg_thinking_length'] > 0 else "  V1 Average: N/A")
print(f"  V2 Average: {summary['v2_avg_thinking_length']:.0f} chars" if summary['v2_avg_thinking_length'] > 0 else "  V2 Average: N/A")
print(f"  V3 Average: {summary['v3_avg_thinking_length']:.0f} chars" if summary['v3_avg_thinking_length'] > 0 else "  V3 Average: N/A")
print(f"\nVisualization Statistics:")
print(f"  V1 Complete: {summary['visualization_stats']['v1_complete_count']}/{summary['total_questions']}")
print(f"  V2 Complete: {summary['visualization_stats']['v2_complete_count']}/{summary['total_questions']}")
print(f"  V3 Complete: {summary['visualization_stats']['v3_complete_count']}/{summary['total_questions']}")
print(f"  V1 Errors: {summary['visualization_stats']['v1_error_count']}")
print(f"  V2 Errors: {summary['visualization_stats']['v2_error_count']}")
print(f"  V3 Errors: {summary['visualization_stats']['v3_error_count']}")
print(f"  Chart Type All Match: {summary['visualization_stats']['chart_type_all_match']}/{summary['total_questions']}")
print(f"  Avg KPIs: V1={summary['visualization_stats']['avg_v1_kpis']:.1f}, V2={summary['visualization_stats']['avg_v2_kpis']:.1f}, V3={summary['visualization_stats']['avg_v3_kpis']:.1f}")
print(f"  Avg Findings: V1={summary['visualization_stats']['avg_v1_findings']:.1f}, V2={summary['visualization_stats']['avg_v2_findings']:.1f}, V3={summary['visualization_stats']['avg_v3_findings']:.1f}")
print(f"  Avg Recommendations: V1={summary['visualization_stats']['avg_v1_recommendations']:.1f}, V2={summary['visualization_stats']['avg_v2_recommendations']:.1f}, V3={summary['visualization_stats']['avg_v3_recommendations']:.1f}")
print(f"  Enhanced Recommendations: V1={summary['visualization_stats']['v1_enhanced_recs_total']}, V2={summary['visualization_stats']['v2_enhanced_recs_total']}, V3={summary['visualization_stats']['v3_enhanced_recs_total']}")
print(f"  Gradients: V1={summary['visualization_stats']['v1_gradients_count']}, V2={summary['visualization_stats']['v2_gradients_count']}, V3={summary['visualization_stats']['v3_gradients_count']}")
print(f"  Reference Lines: V1={summary['visualization_stats']['v1_reflines_count']}, V2={summary['visualization_stats']['v2_reflines_count']}, V3={summary['visualization_stats']['v3_reflines_count']}")
print(f"\nDetailed report with full JSON responses saved to: {report_path}")

