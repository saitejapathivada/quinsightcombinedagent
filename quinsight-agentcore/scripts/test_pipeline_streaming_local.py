"""
Test Supervisor Agent Streaming Pipeline Locally

This script tests the streaming pipeline implementation locally by:
1. Calling the Supervisor agent handler directly
2. Collecting all yielded pipeline progress events
3. Displaying the event flow and final response

Usage:
    python scripts/test_pipeline_streaming_local.py "Top 5 clients by revenue"
    python scripts/test_pipeline_streaming_local.py --faq-id faq_001
    python scripts/test_pipeline_streaming_local.py "Show month-wise revenue" --verbose
"""

import asyncio
import json
import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import boto3

def get_lambda_arns_from_cloudformation():
    """Fetch Lambda ARNs from CloudFormation stack outputs."""
    try:
        cf_client = boto3.client('cloudformation')
        response = cf_client.describe_stacks(StackName='QuinstreetAgentCoreRuntime')
        
        outputs = {item['OutputKey']: item['OutputValue'] 
                  for item in response['Stacks'][0]['Outputs']}
        
        faq_arn = outputs.get('FAQLambdaArn', '')
        query_exec_arn = outputs.get('QueryExecLambdaArn', '')
        
        print(f"[INFO] FAQ Lambda ARN: {faq_arn}")
        print(f"[INFO] QueryExec Lambda ARN: {query_exec_arn}")
        
        # Set environment variables for the agent
        os.environ['FAQ_LAMBDA_ARN'] = faq_arn
        os.environ['QUERY_EXEC_LAMBDA_ARN'] = query_exec_arn
        
        return faq_arn, query_exec_arn
    except Exception as e:
        print(f"[WARNING] Failed to fetch Lambda ARNs from CloudFormation: {e}")
        print("[INFO] Will use environment variables if set")
        return None, None

def print_section(title: str):
    """Print a section header."""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)

def print_event(event: dict, index: int):
    """Print a pipeline event in a formatted way."""
    event_type = event.get("type", "unknown")
    
    if event_type == "pipeline_progress":
        stage = event.get("stage", "unknown")
        status = event.get("status", "unknown")
        message = event.get("message", "")
        
        # Color coding based on status
        status_symbol = {
            "completed": "[OK]",
            "in_progress": "[...]",
            "error": "[!]",
            "pending": "[ ]"
        }.get(status, "[?]")
        
        print(f"\n{index}. {status_symbol} {stage.upper()} - {status}")
        if message:
            print(f"   Message: {message}")
        if "query" in event:
            query = event["query"]
            print(f"   Query: {query[:100]}..." if len(query) > 100 else f"   Query: {query}")
        if "rows" in event:
            print(f"   Rows: {event['rows']}")
        if "error" in event:
            print(f"   Error: {event['error']}")
    
    elif event_type == "final_response":
        print(f"\n{index}. [FINAL] Final Response")
        if "error" in event:
            print(f"   Error: {event['error']}")
        if "query" in event:
            query = event["query"]
            print(f"   Query: {query[:200]}..." if query and len(query) > 200 else f"   Query: {query}")
        if "data" in event:
            data = event["data"]
            print(f"   Data: {len(data)} rows")
            if data and len(data) > 0:
                print(f"   Sample row: {json.dumps(data[0], default=str)[:200]}...")
        if "visualization" in event:
            viz = event["visualization"]
            print(f"   Visualization: {json.dumps(viz, default=str)[:200]}...")
    else:
        print(f"\n{index}. [UNKNOWN] {json.dumps(event, default=str)[:200]}...")

async def run_test(question: str = None, faq_id: str = None, verbose: bool = False):
    """Run the Supervisor agent handler and collect streaming events."""
    
    # Fetch Lambda ARNs from CloudFormation for end-to-end testing
    # IMPORTANT: Set environment variables BEFORE importing handler to ensure
    # module-level constants are initialized with correct values
    print("[INFO] Fetching Lambda ARNs from CloudFormation...")
    faq_arn, query_exec_arn = get_lambda_arns_from_cloudformation()
    
    if not faq_arn or not query_exec_arn:
        print("[WARNING] Lambda ARNs not available. Some features may not work.")
    else:
        print("[OK] Lambda ARNs configured")
    
    # Now import handler after environment is set up
    from agents.supervisor.strands_agent import handler
    
    # Build payload based on input type
    if faq_id:
        payload = {
            "question_id": faq_id,
            "headers": json.dumps({})
        }
        test_type = f"FAQ (ID: {faq_id})"
    elif question:
        payload = {
            "question": question,
            "headers": json.dumps({})
        }
        test_type = f"Non-FAQ: '{question}'"
    else:
        print("Error: Must provide either --question or --faq-id")
        return
    
    print_section(f"Testing Streaming Pipeline - {test_type}")
    
    # Collect all events
    pipeline_events = []
    final_response = None
    
    try:
        print("\n[INFO] Calling Supervisor agent handler...")
        print(f"[INFO] Payload: {json.dumps(payload, indent=2)}")
        
        # Call the handler (async generator)
        event_count = 0
        async for event in handler(payload):
            event_count += 1
            
            # Classify event
            if event.get("type") == "pipeline_progress":
                pipeline_events.append(event)
                if verbose:
                    print_event(event, event_count)
            
            elif event.get("type") == "final_response":
                final_response = event
                print_event(event, event_count)
            
            else:
                # Unknown event type
                pipeline_events.append(event)
                print_event(event, event_count)
        
        # Summary
        print_section("Pipeline Events Summary")
        print(f"Total events received: {event_count}")
        print(f"Pipeline progress events: {len(pipeline_events)}")
        print(f"Final response: {'Yes' if final_response else 'No'}")
        
        # Detailed pipeline flow
        if pipeline_events:
            print_section("Pipeline Flow")
            for i, event in enumerate(pipeline_events, 1):
                print_event(event, i)
        
        # Final response details
        if final_response:
            print_section("Final Response Details")
            print(json.dumps(final_response, indent=2, default=str))
        
        # Verify pipeline stages
        print_section("Pipeline Stage Verification")
        stages_seen = set()
        for event in pipeline_events:
            if event.get("type") == "pipeline_progress":
                stages_seen.add(event.get("stage"))
        
        expected_stages = ["router", "guardrails"]
        if faq_id:
            expected_stages.extend(["metadata", "sql", "execution", "results"])
        else:
            expected_stages.extend(["metadata", "sql", "execution", "results"])
        
        print("Expected stages:", ", ".join(expected_stages))
        print("Stages seen:", ", ".join(sorted(stages_seen)))
        
        missing_stages = set(expected_stages) - stages_seen
        if missing_stages:
            print(f"[WARNING] Missing stages: {', '.join(missing_stages)}")
        else:
            print("[OK] All expected stages present")
        
        # Check for errors
        errors = [e for e in pipeline_events if e.get("status") == "error"]
        if errors:
            print(f"\n[WARNING] Found {len(errors)} error events:")
            for error in errors:
                print(f"  - {error.get('stage')}: {error.get('error')}")
        else:
            print("\n[OK] No errors in pipeline")
        
    except Exception as e:
        print(f"\n[ERROR] Test failed: {str(e)}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return False
    
    return True

def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Test Supervisor Agent Streaming Pipeline Locally")
    parser.add_argument("question", nargs="?", help="Natural language question for Non-FAQ path")
    parser.add_argument("--faq-id", help="FAQ question ID for FAQ path")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed event output")
    
    args = parser.parse_args()
    
    if not args.question and not args.faq_id:
        parser.print_help()
        sys.exit(1)
    
    # Run the test
    success = asyncio.run(run_test(
        question=args.question,
        faq_id=args.faq_id,
        verbose=args.verbose
    ))
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()

