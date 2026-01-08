#!/usr/bin/env python3
"""
CloudWatch Logs Verification for Supervisor Agent Orchestration

This script verifies the agent orchestration flow by analyzing CloudWatch logs:
1. Fetches logs from Supervisor Agent Runtime log group
2. Analyzes logs for agent invocation patterns
3. Validates sequential orchestration flow
4. Extracts timing information for each agent

Usage:
    python supervisor-testing/verify_cloudwatch_logs.py
    python supervisor-testing/verify_cloudwatch_logs.py --minutes 10
    python supervisor-testing/verify_cloudwatch_logs.py --trace-id <trace_id>
"""

import boto3
import json
import sys
import re
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from urllib.parse import quote

# Color codes
class Colors:
    OKGREEN = '\033[92m'
    FAIL = '\033[91m'
    OKCYAN = '\033[96m'
    WARNING = '\033[93m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    HEADER = '\033[95m'

def print_success(text):
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_error(text):
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")

def print_info(text):
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")

def print_warning(text):
    print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")

def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.HEADER}{'='*80}")
    print(f"{text}")
    print(f"{'='*80}{Colors.ENDC}\n")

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
            print_error(f"Could not find AgentCoreRuntimeArn in stack outputs")
            return None
        
        # Extract runtime name from ARN (format: arn:aws:bedrock-agentcore:region:account:runtime/runtime-name)
        runtime_name = runtime_arn.split('/')[-1]
        
        # Log group format: /aws/bedrock-agentcore/runtimes/{runtime-name}-DEFAULT
        log_group = f"/aws/bedrock-agentcore/runtimes/{runtime_name}-DEFAULT"
        
        # Verify log group exists
        try:
            logs_client.describe_log_groups(logGroupNamePrefix=log_group, limit=1)
            print_success(f"Found log group: {log_group}")
            return log_group
        except:
            # Try to find it by prefix
            prefix = f"/aws/bedrock-agentcore/runtimes/{runtime_name.split('-')[0]}"
            response = logs_client.describe_log_groups(logGroupNamePrefix=prefix)
            for lg in response.get('logGroups', []):
                if runtime_name in lg['logGroupName']:
                    print_success(f"Found log group: {lg['logGroupName']}")
                    return lg['logGroupName']
            
            # Try exact match
            try:
                logs_client.describe_log_groups(logGroupNamePrefix=log_group)
                return log_group
            except:
                print_warning(f"Could not find log group, trying alternative formats...")
                # Try without DEFAULT suffix
                alt_log_group = f"/aws/bedrock-agentcore/runtimes/{runtime_name}"
                try:
                    logs_client.describe_log_groups(logGroupNamePrefix=alt_log_group, limit=1)
                    print_success(f"Found log group: {alt_log_group}")
                    return alt_log_group
                except:
                    print_error(f"Could not find log group for runtime: {runtime_name}")
                    return None
    except Exception as e:
        print_error(f"Failed to get log group: {e}")
        import traceback
        traceback.print_exc()
        return None

def fetch_recent_logs(log_group: str, minutes: int = 30, trace_id: Optional[str] = None, region: str = "us-west-2") -> List[Dict[str, Any]]:
    """Fetch recent logs from CloudWatch."""
    logs_client = boto3.client('logs', region_name=region)
    
    # Calculate time range
    end_time = datetime.now()
    start_time = end_time - timedelta(minutes=minutes)
    
    print_info(f"Fetching logs from {start_time} to {end_time} ({minutes} minutes)")
    
    try:
        # Get log streams (sorted by last event time, descending)
        streams_response = logs_client.describe_log_streams(
            logGroupName=log_group,
            orderBy='LastEventTime',
            descending=True,
            limit=10
        )
        
        if not streams_response.get('logStreams'):
            print_warning(f"No log streams found in {log_group}")
            return []
        
        print_info(f"Found {len(streams_response['logStreams'])} log streams")
        
        # Collect all log events from recent streams
        all_events = []
        stream_names = [s['logStreamName'] for s in streams_response['logStreams']]
        
        for stream_name in stream_names:
            try:
                events_response = logs_client.get_log_events(
                    logGroupName=log_group,
                    logStreamName=stream_name,
                    startTime=int(start_time.timestamp() * 1000),
                    endTime=int(end_time.timestamp() * 1000),
                    limit=1000
                )
                
                events = events_response.get('events', [])
                all_events.extend(events)
                
                if events:
                    print_info(f"  Stream {stream_name}: {len(events)} events")
            except Exception as e:
                print_warning(f"  Failed to get events from {stream_name}: {e}")
        
        # Sort events by timestamp
        all_events.sort(key=lambda x: x['timestamp'])
        
        # Filter by trace_id if provided
        if trace_id:
            filtered_events = []
            for event in all_events:
                message = event.get('message', '')
                if trace_id.lower() in message.lower():
                    filtered_events.append(event)
            all_events = filtered_events
            print_info(f"Filtered to {len(all_events)} events matching trace_id: {trace_id}")
        
        print_success(f"Total events retrieved: {len(all_events)}")
        return all_events
        
    except Exception as e:
        print_error(f"Failed to fetch logs: {e}")
        import traceback
        traceback.print_exc()
        return []

def analyze_agent_orchestration(log_events: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Analyze log events to verify agent orchestration flow."""
    
    print_header("STEP 1: Analyzing Log Events for Agent Orchestration")
    
    # Patterns to look for
    patterns = {
        "supervisor_handler": [
            r"Request received.*id=",
            r"Routing decision:",
            r"Non-FAQ path selected",
            r"FAQ path selected"
        ],
        "metadata_agent": [
            r"Calling metadata agent",
            r"Invoking metadata agent tool",
            r"Metadata agent complete",
            r"grounding_payload",
            r"Grounding payload generated"
        ],
        "queryexec_agent": [
            r"Calling QueryExec agent",
            r"QueryExec agent complete",
            r"SQL generated",
            r"query_exec_agent_tool",
            r"QueryExec succeeded"
        ],
        "viz_agent": [
            r"Generating visualization",
            r"visualization_agent_tool",
            r"Visualization generated",
            r"Viz Agent"
        ],
        "lambda_invocations": [
            r"Invoking FAQ Lambda",
            r"Invoking.*Lambda",
            r"Lambda.*complete",
            r"FAQ Lambda responded"
        ],
        "responses": [
            r"Response received",
            r"yield result",
            r"Final response",
            r"Combining.*responses"
        ]
    }
    
    # Collect matches
    matches = {key: [] for key in patterns.keys()}
    
    for event in log_events:
        message = event.get('message', '')
        timestamp = datetime.fromtimestamp(event['timestamp'] / 1000)
        
        for category, pattern_list in patterns.items():
            for pattern in pattern_list:
                if re.search(pattern, message, re.IGNORECASE):
                    matches[category].append({
                        'timestamp': timestamp,
                        'message': message.strip(),
                        'log_stream': event.get('logStreamName', 'unknown')
                    })
                    break
    
    # Print summary
    print_info("Log Analysis Summary:")
    for category, events in matches.items():
        count = len(events)
        status = "✓" if count > 0 else "✗"
        color = Colors.OKGREEN if count > 0 else Colors.FAIL
        print(f"{color}{status} {category:25} {count:3} matches{Colors.ENDC}")
    
    return matches

def verify_sequential_flow(matches: Dict[str, List[Dict[str, Any]]]) -> Dict[str, bool]:
    """Verify that agents were called in the correct sequence."""
    
    print_header("STEP 2: Verifying Sequential Orchestration Flow")
    
    # Sort all events by timestamp
    all_events = []
    for category, events in matches.items():
        for event in events:
            all_events.append((event['timestamp'], category, event['message']))
    
    all_events.sort(key=lambda x: x[0])
    
    # Expected sequence for Non-FAQ path
    expected_sequence = [
        "supervisor_handler",
        "metadata_agent",
        "queryexec_agent",
        "lambda_invocations",  # Can occur with QueryExec
        "viz_agent",
        "responses"
    ]
    
    # Find actual sequence
    actual_sequence = []
    seen_categories = set()
    
    for timestamp, category, message in all_events:
        if category not in seen_categories:
            actual_sequence.append(category)
            seen_categories.add(category)
    
    # Verify sequence
    verification = {
        "supervisor_first": actual_sequence[0] == "supervisor_handler" if actual_sequence else False,
        "metadata_before_queryexec": actual_sequence.index("metadata_agent") < actual_sequence.index("queryexec_agent") 
                                   if "metadata_agent" in actual_sequence and "queryexec_agent" in actual_sequence else False,
        "queryexec_before_viz": actual_sequence.index("queryexec_agent") < actual_sequence.index("viz_agent")
                              if "queryexec_agent" in actual_sequence and "viz_agent" in actual_sequence else False,
        "all_agents_called": all(cat in actual_sequence for cat in ["supervisor_handler", "metadata_agent", "queryexec_agent", "viz_agent"]),
    }
    
    # Print verification results
    print_info("Sequence Verification:")
    print(f"  Expected sequence: {' → '.join(expected_sequence)}")
    print(f"  Actual sequence:   {' → '.join(actual_sequence) if actual_sequence else 'NONE'}")
    print()
    
    for check, passed in verification.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        color = Colors.OKGREEN if passed else Colors.FAIL
        check_name = check.replace("_", " ").title()
        print(f"{color}{status}: {check_name}{Colors.ENDC}")
    
    return verification

def extract_agent_timings(matches: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    """Extract timing information for each agent."""
    
    print_header("STEP 3: Extracting Agent Timing Information")
    
    timings = {}
    
    # Find start and end times for each agent
    for category, events in matches.items():
        if not events:
            continue
        
        events_sorted = sorted(events, key=lambda x: x['timestamp'])
        start_time = events_sorted[0]['timestamp']
        end_time = events_sorted[-1]['timestamp']
        duration = (end_time - start_time).total_seconds()
        
        timings[category] = {
            'start': start_time,
            'end': end_time,
            'duration': duration,
            'event_count': len(events)
        }
        
        print_info(f"{category}:")
        print(f"  Start: {start_time}")
        print(f"  End: {end_time}")
        print(f"  Duration: {duration:.2f}s")
        print(f"  Events: {len(events)}")
    
    return timings

def print_detailed_logs(matches: Dict[str, List[Dict[str, Any]]], limit: int = 10):
    """Print detailed log messages for each category."""
    
    print_header("STEP 4: Detailed Log Messages")
    
    for category, events in matches.items():
        if not events:
            continue
        
        print(f"\n{Colors.BOLD}{category.upper()}:{Colors.ENDC}")
        print(f"{'─'*80}")
        
        # Show most recent events
        events_sorted = sorted(events, key=lambda x: x['timestamp'], reverse=True)
        for event in events_sorted[:limit]:
            timestamp = event['timestamp'].strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            message = event['message'][:200]  # Truncate long messages
            print(f"[{timestamp}] {message}")
        
        if len(events) > limit:
            print(f"... and {len(events) - limit} more events")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Verify Supervisor Agent orchestration from CloudWatch logs")
    parser.add_argument("--minutes", type=int, default=30, help="Minutes of logs to fetch (default: 30)")
    parser.add_argument("--trace-id", type=str, help="Filter logs by trace ID")
    parser.add_argument("--stack-name", type=str, default="QuinstreetAgentCoreRuntimeV2", help="CloudFormation stack name")
    parser.add_argument("--region", type=str, default="us-west-2", help="AWS region")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--detail", type=int, default=5, help="Number of detailed log messages per category (default: 5)")
    args = parser.parse_args()
    
    print_header("CLOUDWATCH LOGS VERIFICATION")
    print_info(f"Stack: {args.stack_name}")
    print_info(f"Region: {args.region}")
    print_info(f"Time range: Last {args.minutes} minutes")
    if args.trace_id:
        print_info(f"Trace ID filter: {args.trace_id}")
    print()
    
    # Step 1: Get log group
    print_header("STEP 1: Locating Log Group")
    log_group = get_runtime_log_group(args.stack_name, args.region)
    
    if not log_group:
        print_error("Could not determine log group name")
        sys.exit(1)
    
    # Step 2: Fetch logs
    print_header("STEP 2: Fetching CloudWatch Logs")
    log_events = fetch_recent_logs(log_group, args.minutes, args.trace_id, args.region)
    
    if not log_events:
        print_warning("No log events found")
        print_info("This could mean:")
        print("  1. No requests were made in the specified time range")
        print("  2. Logs haven't been written yet (may take a few seconds)")
        print("  3. Log group name is incorrect")
        sys.exit(0)
    
    # Step 3: Analyze orchestration
    matches = analyze_agent_orchestration(log_events)
    
    # Step 4: Verify sequential flow
    verification = verify_sequential_flow(matches)
    
    # Step 5: Extract timings
    timings = extract_agent_timings(matches)
    
    # Step 6: Print detailed logs if verbose
    if args.verbose:
        print_detailed_logs(matches, limit=args.detail)
    
    # Summary
    print_header("VERIFICATION SUMMARY")
    
    all_passed = all(verification.values())
    
    if all_passed:
        print_success("✓ All orchestration checks PASSED")
        print_success("✓ Sequential agent invocation verified")
    else:
        failed = [k for k, v in verification.items() if not v]
        print_warning(f"⚠ Some checks failed: {', '.join(failed)}")
    
    # Print timing summary
    if timings:
        print()
        print_info("Timing Summary:")
        total_duration = 0
        for category, timing in timings.items():
            duration = timing['duration']
            total_duration += duration
            print(f"  {category:25} {duration:6.2f}s ({timing['event_count']} events)")
        print(f"  {'Total':25} {total_duration:6.2f}s")
    
    sys.exit(0 if all_passed else 1)

if __name__ == "__main__":
    main()

