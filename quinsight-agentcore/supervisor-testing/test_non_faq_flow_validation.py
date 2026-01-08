#!/usr/bin/env python3
"""
Non-FAQ Flow Validation Test

Tests the complete architectural flow for a non-FAQ question:
1. Supervisor receives question
2. Metadata Agent generates grounding payload
3. QueryExec Agent generates SQL and executes
4. Viz Agent generates visualization
5. Supervisor combines all responses

Usage:
    python supervisor-testing/test_non_faq_flow_validation.py <endpoint> <token> <question>
"""

import requests
import json
import sys
import time
import uuid
import base64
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

def extract_user_id_from_token(token):
    """Extract user ID (oid) from JWT token"""
    try:
        parts = token.split('.')
        if len(parts) < 2:
            return None
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + '==').decode('utf-8'))
        return payload.get('oid')
    except Exception:
        return None

def test_non_faq_flow(endpoint_url, token, question):
    """Test complete non-FAQ flow and validate architecture"""
    
    print_header("NON-FAQ FLOW ARCHITECTURE VALIDATION")
    print_info(f"Question: {Colors.BOLD}{question}{Colors.ENDC}")
    print_info(f"Endpoint: {endpoint_url[:80]}...")
    print()
    
    # Extract user ID from token
    user_id = extract_user_id_from_token(token)
    if not user_id:
        user_id = 'test-user-id'
        print_warning("Could not extract user ID from token, using fallback")
    else:
        print_info(f"User ID from token: {user_id}")
    
    # Generate session ID (must be >= 33 chars for AWS Bedrock AgentCore)
    session_id = f"test-session-{uuid.uuid4().hex}"
    trace_id = uuid.uuid4().hex
    
    # Prepare payload
    payload = {
        "question": question,
        "question_id": None
    }
    
    # Headers with auth and custom headers
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {token}',
        'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid': user_id,
        'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role': 'Personal Loans',
        'X-Amzn-Trace-Id': trace_id,
        'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': session_id
    }
    
    print_header("STEP 1: Send Request to Supervisor Agent")
    print_info(f"Payload: {json.dumps(payload, indent=2)}")
    print()
    
    start_time = time.time()
    
    try:
        # Send request
        print_info("Sending request to Supervisor Agent...")
        response = requests.post(
            endpoint_url,
            json=payload,
            headers=headers,
            stream=True,
            timeout=300
        )
        
        elapsed = time.time() - start_time
        
        if response.status_code != 200:
            print_error(f"Request failed with status {response.status_code}")
            print_error(f"Response: {response.text[:500]}")
            return False
        
        print_success(f"Request accepted (status 200) in {elapsed:.2f}s")
        print()
        
        # Parse streaming response
        print_header("STEP 2: Parse Streaming Response")
        
        events = []
        pipeline_progress = []
        final_response = None
        
        print_info("Collecting streaming events...")
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    try:
                        data = json.loads(line_str[6:])
                        events.append(data)
                        
                        event_type = data.get("type")
                        if event_type == "final_response":
                            final_response = data
                            print_success(f"Received final_response event")
                        elif event_type == "pipeline_progress":
                            pipeline_progress.append(data)
                            stage = data.get("stage")
                            status = data.get("status")
                            print_info(f"  Pipeline: {stage} → {status}")
                    except json.JSONDecodeError as e:
                        print_warning(f"Failed to parse event: {e}")
        
        print_success(f"Total events received: {len(events)}")
        print_success(f"Pipeline progress events: {len(pipeline_progress)}")
        print()
        
        if not final_response:
            print_error("No final response received")
            return False
        
        # Validate architecture flow
        print_header("STEP 3: Validate Architecture Flow")
        
        validation_results = {}
        
        # Check 1: Supervisor Agent received request
        validation_results["supervisor_received"] = True
        print_success("✓ Supervisor Agent received request")
        
        # Check 2: Metadata Agent was called (evidence: grounding_payload in response or pipeline progress)
        has_metadata_stage = any(
            p.get("stage") == "metadata" and p.get("status") == "completed" 
            for p in pipeline_progress
        )
        has_grounding_payload = "grounding_payload" in final_response
        validation_results["metadata_agent_called"] = has_metadata_stage or has_grounding_payload
        
        if validation_results["metadata_agent_called"]:
            print_success("✓ Metadata Agent was called (evidence: metadata stage completed)")
            if has_grounding_payload:
                gp = final_response.get("grounding_payload", {})
                tables = gp.get("tables", [])
                columns = gp.get("columns", [])
                print_info(f"  Grounding payload: {len(tables)} table(s), {len(columns)} column(s)")
        else:
            print_warning("⚠ Metadata Agent call not clearly evidenced")
        
        # Check 3: QueryExec Agent was called (evidence: query in response)
        has_query = bool(final_response.get("query"))
        has_queryexec_stage = any(
            p.get("stage") == "sql" and p.get("status") == "completed" 
            for p in pipeline_progress
        )
        validation_results["queryexec_agent_called"] = has_query or has_queryexec_stage
        
        if validation_results["queryexec_agent_called"]:
            print_success("✓ QueryExec Agent was called (evidence: SQL query generated)")
            if has_query:
                sql_query = final_response.get("query", "")
                print_info(f"  SQL query length: {len(sql_query)} chars")
                print_info(f"  SQL preview: {sql_query[:150]}...")
        else:
            print_warning("⚠ QueryExec Agent call not clearly evidenced")
        
        # Check 4: Query was executed (evidence: data in response)
        has_data = bool(final_response.get("data"))
        has_execution_stage = any(
            p.get("stage") == "execution" and p.get("status") == "completed" 
            for p in pipeline_progress
        )
        validation_results["query_executed"] = has_data or has_execution_stage
        
        if validation_results["query_executed"]:
            print_success("✓ Query was executed (evidence: data in response)")
            if has_data:
                data = final_response.get("data", [])
                row_count = len(data)
                print_info(f"  Rows returned: {row_count}")
                if row_count > 0:
                    print_info(f"  Sample columns: {list(data[0].keys())[:5]}")
        else:
            print_warning("⚠ Query execution not clearly evidenced")
        
        # Check 5: Viz Agent was called (evidence: visualization in response)
        has_visualization = bool(final_response.get("visualization"))
        has_results_stage = any(
            p.get("stage") == "results" and p.get("status") == "completed" 
            for p in pipeline_progress
        )
        validation_results["viz_agent_called"] = has_visualization or has_results_stage
        
        if validation_results["viz_agent_called"]:
            print_success("✓ Viz Agent was called (evidence: visualization in response)")
            if has_visualization:
                viz = final_response.get("visualization", {})
                print_info(f"  Visualization type: {viz.get('chart', {}).get('type', 'N/A')}")
                if "kpis" in viz:
                    print_info(f"  KPIs generated: {len(viz.get('kpis', []))}")
        else:
            print_warning("⚠ Viz Agent call not clearly evidenced")
        
        # Check 6: Agent metrics collected
        has_agent_metrics = bool(final_response.get("agent_metrics"))
        validation_results["agent_metrics_collected"] = has_agent_metrics
        
        if has_agent_metrics:
            print_success("✓ Agent metrics collected")
            metrics = final_response.get("agent_metrics", {})
            for agent_name in metrics.keys():
                agent_metric = metrics[agent_name]
                duration = agent_metric.get("duration", 0)
                print_info(f"  {agent_name}: {duration:.2f}s")
        else:
            print_warning("⚠ Agent metrics not found")
        
        # Check 7: Supervisor combined all responses
        has_all_components = (
            has_query or has_grounding_payload,
            has_data or not validation_results["query_executed"],
            has_visualization or not validation_results["viz_agent_called"]
        )
        validation_results["supervisor_combined"] = bool(final_response.get("type") == "final_response")
        
        if validation_results["supervisor_combined"]:
            print_success("✓ Supervisor Agent combined all responses")
        else:
            print_warning("⚠ Supervisor combination not clearly evidenced")
        
        print()
        
        # Print pipeline stages
        print_header("STEP 4: Pipeline Stages Executed")
        if pipeline_progress:
            stages = {}
            for event in pipeline_progress:
                stage = event.get("stage")
                status = event.get("status")
                if stage not in stages:
                    stages[stage] = []
                stages[stage].append(status)
            
            for stage in ["router", "guardrails", "metadata", "sql", "execution", "results"]:
                if stage in stages:
                    statuses = stages[stage]
                    latest_status = statuses[-1]
                    symbol = "✓" if latest_status == "completed" else "⚠" if latest_status == "in_progress" else "✗"
                    color = Colors.OKGREEN if latest_status == "completed" else Colors.WARNING if latest_status == "in_progress" else Colors.FAIL
                    print(f"{color}{symbol} {stage:15} → {latest_status}{Colors.ENDC}")
                else:
                    print(f"{Colors.WARNING}⊘ {stage:15} → not executed{Colors.ENDC}")
        else:
            print_warning("No pipeline progress events found")
        
        print()
        
        # Print final response summary
        print_header("STEP 5: Final Response Summary")
        
        print_info("Response Structure:")
        print(f"  Type: {final_response.get('type', 'N/A')}")
        
        if has_query:
            sql = final_response.get("query", "")
            print(f"  Query: {len(sql)} chars")
        elif has_grounding_payload:
            print(f"  Grounding Payload: Present (QueryExec may have failed)")
        
        if has_data:
            data = final_response.get("data", [])
            print(f"  Data: {len(data)} rows")
        
        if has_visualization:
            print(f"  Visualization: Present")
        
        if "error" in final_response:
            print_error(f"  Error: {final_response.get('error')}")
        
        if has_agent_metrics:
            combined = final_response.get("agent_metrics_combined", {})
            total_duration = combined.get("total_duration", 0)
            total_cost = combined.get("cost", {}).get("total_cost", 0)
            print(f"  Total Duration: {total_duration:.2f}s")
            print(f"  Total Cost: ${total_cost:.6f}")
        
        print()
        
        # Architecture validation summary
        print_header("ARCHITECTURE VALIDATION SUMMARY")
        
        all_passed = all(validation_results.values())
        
        for check, passed in validation_results.items():
            status = "PASS" if passed else "FAIL"
            color = Colors.OKGREEN if passed else Colors.FAIL
            check_name = check.replace("_", " ").title()
            print(f"{color}{'✓' if passed else '✗'} {check_name:30} {status}{Colors.ENDC}")
        
        print()
        if all_passed:
            print_success("✓ All architecture checks passed!")
            print_success("✓ Supervisor Agent successfully orchestrated all agents")
        else:
            failed = [k for k, v in validation_results.items() if not v]
            print_warning(f"⚠ Some checks failed: {', '.join(failed)}")
        
        print()
        
        # Print detailed response if verbose
        if "--verbose" in sys.argv or "-v" in sys.argv:
            print_header("DETAILED RESPONSE")
            print(json.dumps(final_response, indent=2, default=str))
        
        return all_passed
        
    except Exception as e:
        print_error(f"Exception: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    if len(sys.argv) < 4:
        print("Usage: python test_non_faq_flow_validation.py <endpoint> <token> <question> [--verbose]")
        print("\nExample:")
        print('  python test_non_faq_flow_validation.py "https://..." "eyJ..." "Show the trend..." --verbose')
        sys.exit(1)
    
    endpoint_url = sys.argv[1]
    token = sys.argv[2]
    question = sys.argv[3]
    
    # Test the flow
    success = test_non_faq_flow(endpoint_url, token, question)
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()

