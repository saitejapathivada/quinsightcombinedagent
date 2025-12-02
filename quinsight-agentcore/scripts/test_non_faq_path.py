#!/usr/bin/env python3
"""
Test script for Non-FAQ path flow
Tests: Supervisor → Metadata → QueryExec (Lambda) → Viz

Usage:
    python scripts/test_non_faq_path.py "Show me revenue by publisher for last month"
    python scripts/test_non_faq_path.py  # Uses default question
"""

import requests
from requests_aws4auth import AWS4Auth
import boto3
import json
import uuid
import sys
import time
from urllib.parse import quote
from datetime import datetime, timedelta

def test_non_faq_path(question: str = None):
    """Test the complete Non-FAQ path flow."""
    
    if question is None:
        question = "Show me revenue by publisher for last month"
    
    print("=" * 80)
    print("Testing Non-FAQ Path Flow")
    print("=" * 80)
    print(f"Question: {question}")
    print()
    
    # Get AWS credentials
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
    
    # Get runtime endpoint from CloudFormation
    cf_client = boto3.client('cloudformation', region_name=region)
    try:
        response = cf_client.describe_stacks(StackName='QuinstreetAgentCoreRuntimeV2')  # Updated for V2
        outputs = response['Stacks'][0]['Outputs']
        runtime_arn = None
        for output in outputs:
            if output['OutputKey'] == 'AgentCoreRuntimeArn':
                runtime_arn = output['OutputValue']
                break
        
        if not runtime_arn:
            print("❌ Error: Could not find AgentCoreRuntimeArn in stack outputs")
            return
        
    except Exception as e:
        print(f"❌ Error getting runtime ARN: {e}")
        return
    
    # Build endpoint URL
    encoded_arn = quote(runtime_arn, safe='')
    url = f'https://bedrock-agentcore.{region}.amazonaws.com/runtimes/{encoded_arn}/invocations?qualifier=DEFAULT'
    
    # Prepare payload
    payload = {
        'question': question,
        'question_id': None
    }
    
    headers = {
        'Content-Type': 'application/json',
        'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': f'test-{uuid.uuid4().hex}',
    }
    
    print(f"Endpoint: {url}")
    print("\n" + "=" * 80)
    print("Input Payload")
    print("=" * 80)
    print(json.dumps(payload, indent=2))
    print("\n" + "=" * 80)
    print("Sending request...")
    print("=" * 80)
    
    try:
        response = requests.post(
            url,
            auth=auth,
            headers=headers,
            json=payload,
            timeout=300,
            stream=True
        )
        
        print(f"Status Code: {response.status_code}")
        print()
        
        if response.status_code != 200:
            print(f"❌ HTTP Error {response.status_code}")
            print(response.text)
            return
        
        # Parse SSE response
        print("\n" + "=" * 80)
        print("Raw Response Analysis")
        print("=" * 80)
        
        # Check response headers
        print(f"Content-Type: {response.headers.get('Content-Type', 'N/A')}")
        print(f"Content-Length: {response.headers.get('Content-Length', 'N/A')}")
        print(f"Transfer-Encoding: {response.headers.get('Transfer-Encoding', 'N/A')}")
        
        # Try to read response as text first (non-streaming)
        response_text = response.text
        print(f"\nResponse text length: {len(response_text)}")
        print(f"Response text preview (first 500 chars): {response_text[:500]}")
        
        # Also try SSE parsing
        full_response = ''
        all_lines = []
        
        # Reset response for streaming
        response = requests.post(
            url,
            auth=auth,
            headers=headers,
            json=payload,
            timeout=300,
            stream=True
        )
        
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                all_lines.append(line_str)
                if line_str.startswith('data: '):
                    full_response = line_str[6:]
                elif line_str.startswith('event: '):
                    print(f"\nSSE Event: {line_str[7:]}")
                elif line_str.startswith('id: '):
                    print(f"SSE ID: {line_str[4:]}")
                elif line_str.strip() and not line_str.startswith(':'):
                    # Other SSE lines
                    print(f"SSE Line: {line_str[:200]}")
        
        print(f"\nTotal SSE lines received: {len(all_lines)}")
        
        # If no SSE data, try parsing response_text directly
        if not full_response:
            if response_text:
                print("\n⚠️  No SSE 'data:' line found, trying to parse response text directly...")
                full_response = response_text
            else:
                print("\n⚠️  No data in response")
                print("\nAll SSE lines received:")
                for i, line in enumerate(all_lines, 1):
                    print(f"  {i}: {line[:200]}")
                print("\nResponse headers:")
                for key, value in response.headers.items():
                    print(f"  {key}: {value}")
                return
        
        print(f"\n✅ Found data payload (length: {len(full_response)} chars)")
        print(f"First 500 chars: {full_response[:500]}")
        
        # Parse JSON response
        print("\n" + "=" * 80)
        print("Parsing JSON Response")
        print("=" * 80)
        
        try:
            parsed = json.loads(full_response)
            if isinstance(parsed, str):
                print("⚠️  Response is a JSON string, parsing again...")
                parsed = json.loads(parsed)
            
            print("✅ JSON parsed successfully")
            print(f"Response type: {type(parsed)}")
            print(f"Response keys: {list(parsed.keys()) if isinstance(parsed, dict) else 'N/A'}")
            
        except json.JSONDecodeError as e:
            print(f"❌ Failed to parse JSON: {e}")
            print(f"Raw response (first 1000 chars): {full_response[:1000]}")
            print(f"Raw response (last 500 chars): {full_response[-500:]}")
            return
        
        # Analyze response
        print("=" * 80)
        print("Response Analysis")
        print("=" * 80)
        
        has_query = 'query' in parsed and parsed.get('query')
        has_data = 'data' in parsed and isinstance(parsed.get('data'), list) and len(parsed.get('data', [])) > 0
        has_viz = 'visualization' in parsed and parsed.get('visualization')
        status = parsed.get('status', 'UNKNOWN')
        error = parsed.get('error', '')
        
        print(f"\n✅ Query Generated: {has_query}")
        if has_query:
            query = parsed.get('query', '')
            print(f"   SQL: {query[:100]}..." if len(query) > 100 else f"   SQL: {query}")
        
        print(f"\n✅ Status: {status}")
        if error:
            print(f"   Error: {error[:200]}...")
        
        print(f"\n✅ Has Data: {has_data}")
        if has_data:
            data = parsed.get('data', [])
            print(f"   Rows: {len(data)}")
            if len(data) > 0:
                print(f"   Sample row: {json.dumps(data[0], default=str)[:150]}...")
        
        print(f"\n✅ Has Visualization: {has_viz}")
        if has_viz:
            viz = parsed.get('visualization', {})
            if isinstance(viz, dict):
                print(f"   KPIs: {len(viz.get('kpis', []))}")
                print(f"   Charts: {len(viz.get('charts', []))}")
        
        # Success check
        print("\n" + "=" * 80)
        print("Flow Status")
        print("=" * 80)
        
        # Check if all components are present (regardless of status field)
        if has_query and has_data and has_viz:
            print("🎉 SUCCESS! Complete flow executed successfully!")
            print("✅ Metadata agent called → Grounding payload generated")
            print("✅ QueryExec agent called → SQL generated and authorized")
            print("✅ Lambda invoked → Query executed on Redshift")
            print("✅ Visualization agent called → KPIs and insights generated")
            print("✅ Complete response with query, data, and visualization")
            success = True
        elif has_query and has_data:
            print("✅ PARTIAL SUCCESS: Query executed but visualization missing")
            print("   - Metadata agent: ✅")
            print("   - QueryExec agent: ✅")
            print("   - Lambda execution: ✅")
            print("   - Visualization agent: ❌")
            success = False
        elif has_query:
            print("⚠️  PARTIAL: Query generated but execution may have issues")
            print("   - Metadata agent: ✅")
            print("   - QueryExec agent: ⚠️ (query generated but may not have executed)")
            print("   - Lambda execution: ❓")
            print("   - Visualization agent: ❌")
            success = False
        elif status == 'FAILED' or error:
            print(f"❌ FAILED: {error[:200] if error else 'Unknown error'}")
            success = False
        else:
            print("⚠️  UNKNOWN: Unable to determine flow status")
            print(f"   Status field: {status}")
            print(f"   Has query: {has_query}")
            print(f"   Has data: {has_data}")
            print(f"   Has visualization: {has_viz}")
            success = False
        
        print("=" * 80)
        
        # Print full response (formatted)
        print("\n" + "=" * 80)
        print("Full Response (JSON)")
        print("=" * 80)
        print(json.dumps(parsed, indent=2, default=str))
        
        # Fetch and display intermediate payloads from CloudWatch logs
        print("\n" + "=" * 80)
        print("Intermediate Payloads (from CloudWatch Logs)")
        print("=" * 80)
        
        try:
            # Wait a moment for logs to be written
            time.sleep(2)
            
            logs_client = boto3.client('logs', region_name=region)
            log_group = '/aws/bedrock-agentcore/runtimes/quinstreet_supervisor_v4-pIc8eo8YrL-DEFAULT'
            
            # Get logs from last 3 minutes
            start_time = int((datetime.utcnow() - timedelta(minutes=3)).timestamp() * 1000)
            
            print("\n1️⃣  Metadata Agent Tool:")
            print("   " + "-" * 76)
            try:
                # Get recent log events
                response = logs_client.filter_log_events(
                    logGroupName=log_group,
                    startTime=start_time,
                    limit=100
                )
                
                metadata_found = False
                for event in reversed(response.get('events', [])):
                    message = event.get('message', '')
                    timestamp = datetime.fromtimestamp(event.get('timestamp', 0) / 1000)
                    
                    # Look for metadata agent tool invocation
                    if 'metadata_agent_tool' in message and 'question' in message.lower():
                        if not metadata_found:
                            print(f"   📥 Input:")
                            metadata_found = True
                        # Try to extract JSON
                        if '{' in message and 'question' in message:
                            try:
                                # Find the JSON part
                                json_match = json.loads(message[message.find('{'):message.rfind('}')+1]) if '{' in message else None
                                if json_match and 'question' in str(json_match):
                                    print(f"      {json.dumps({'question': json_match.get('question', json_match.get('input', {}).get('question', 'N/A'))}, indent=8)}")
                            except:
                                if 'question' in message:
                                    q_start = message.find('question') + 9
                                    q_end = message.find('"', q_start + 1) if '"' in message[q_start:] else len(message)
                                    print(f"      Question: {message[q_start:q_start+100]}...")
                    
                    # Look for metadata agent output (grounding payload)
                    if 'metadata_agent_tool' in message and ('tables' in message or 'columns' in message or 'grounding' in message.lower()):
                        if '{"' in message or "'tables'" in message:
                            print(f"   📤 Output (Grounding Payload):")
                            # Try to extract JSON
                            if '{"' in message:
                                json_start = message.find('{"')
                                json_end = message.rfind('}') + 1
                                if json_end > json_start:
                                    try:
                                        json_str = message[json_start:json_end]
                                        grounding = json.loads(json_str)
                                        print(f"      {json.dumps(grounding, indent=8, default=str)}")
                                        break
                                    except:
                                        print(f"      {message[json_start:json_start+200]}...")
                
                if not metadata_found:
                    print("   ⚠️  Metadata agent logs not found in recent events")
                    
            except Exception as e:
                print(f"   ⚠️  Error fetching metadata logs: {e}")
            
            print("\n2️⃣  QueryExec Agent Tool:")
            print("   " + "-" * 76)
            try:
                queryexec_found = False
                for event in reversed(response.get('events', [])):
                    message = event.get('message', '')
                    
                    # Look for query_exec input
                    if 'query_exec_agent_tool' in message and ('user_question' in message or 'grounding' in message.lower()):
                        if not queryexec_found:
                            print(f"   📥 Input:")
                            queryexec_found = True
                        # Extract user_question and grounding
                        if '{' in message:
                            try:
                                json_start = message.find('{')
                                json_end = message.rfind('}') + 1
                                if json_end > json_start:
                                    json_str = message[json_start:json_end]
                                    parsed = json.loads(json_str)
                                    input_data = {
                                        'user_question': parsed.get('user_question', parsed.get('arguments', {}).get('user_question', 'N/A')),
                                        'grounding': parsed.get('grounding', parsed.get('arguments', {}).get('grounding', {}))
                                    }
                                    print(f"      {json.dumps(input_data, indent=8, default=str)}")
                                    break
                            except:
                                pass
                
                # Look for query_exec output
                queryexec_output_found = False
                for event in reversed(response.get('events', [])):
                    message = event.get('message', '')
                    if 'query_exec' in message.lower() and ('query' in message.lower() or 'status' in message.lower() or 'data' in message.lower()):
                        if '{"' in message and ('query' in message or 'status' in message):
                            print(f"   📤 Output:")
                            json_start = message.find('{"')
                            json_end = message.rfind('}') + 1
                            if json_end > json_start:
                                try:
                                    json_str = message[json_start:json_end]
                                    output = json.loads(json_str)
                                    # Show key fields
                                    summary = {
                                        'query': output.get('query', 'N/A')[:100] + '...' if output.get('query') and len(output.get('query', '')) > 100 else output.get('query', 'N/A'),
                                        'status': output.get('status', 'N/A'),
                                        'rows_returned': output.get('rows_returned', output.get('row_count', 'N/A')),
                                        'has_visualization_data': 'visualization_data' in output
                                    }
                                    print(f"      {json.dumps(summary, indent=8, default=str)}")
                                    queryexec_output_found = True
                                    break
                                except:
                                    pass
                
                if not queryexec_found and not queryexec_output_found:
                    print("   ⚠️  QueryExec agent logs not found in recent events")
                    
            except Exception as e:
                print(f"   ⚠️  Error fetching query_exec logs: {e}")
            
            print("\n3️⃣  Visualization Agent Tool:")
            print("   " + "-" * 76)
            try:
                viz_found = False
                for event in reversed(response.get('events', [])):
                    message = event.get('message', '')
                    if 'visualization_agent_tool' in message.lower() and ('sql_query' in message.lower() or 'results' in message.lower()):
                        if not viz_found:
                            print(f"   📥 Input:")
                            viz_found = True
                        if '{' in message:
                            try:
                                json_start = message.find('{')
                                json_end = message.rfind('}') + 1
                                if json_end > json_start:
                                    json_str = message[json_start:json_end]
                                    parsed = json.loads(json_str)
                                    input_summary = {
                                        'sql_query': parsed.get('sql_query', parsed.get('arguments', {}).get('sql_query', 'N/A'))[:80] + '...' if parsed.get('sql_query') else 'N/A',
                                        'results_type': type(parsed.get('results', parsed.get('arguments', {}).get('results', None))).__name__,
                                        'results_length': len(parsed.get('results', parsed.get('arguments', {}).get('results', []))) if isinstance(parsed.get('results', []), list) else 'N/A'
                                    }
                                    print(f"      {json.dumps(input_summary, indent=8, default=str)}")
                                    break
                            except:
                                pass
                
                if not viz_found:
                    print("   ⚠️  Visualization agent logs not found in recent events")
                    
            except Exception as e:
                print(f"   ⚠️  Error fetching visualization logs: {e}")
            
            print("\n   💡 Tip: For detailed logs, run:")
            print(f"   aws logs tail {log_group} --since 3m --follow")
            
        except Exception as e:
            print(f"   ⚠️  Could not fetch CloudWatch logs: {e}")
            print("   Make sure you have CloudWatch Logs read permissions")
        
        # Extract and display individual components
        print("\n" + "=" * 80)
        print("Final Response Components")
        print("=" * 80)
        
        if 'query' in parsed:
            print(f"\n📝 SQL Query:")
            print(f"   {parsed['query']}")
        
        if 'data' in parsed:
            data = parsed['data']
            print(f"\n📊 Data:")
            print(f"   Type: {type(data)}")
            if isinstance(data, list):
                print(f"   Rows: {len(data)}")
                if len(data) > 0:
                    print(f"   Columns: {list(data[0].keys()) if isinstance(data[0], dict) else 'N/A'}")
                    print(f"   First row: {json.dumps(data[0], default=str)[:200]}")
            else:
                print(f"   Value: {str(data)[:200]}")
        
        if 'visualization' in parsed:
            viz = parsed['visualization']
            print(f"\n📈 Visualization:")
            print(f"   Type: {type(viz)}")
            if isinstance(viz, dict):
                print(f"   Keys: {list(viz.keys())}")
                if 'kpis' in viz:
                    print(f"   KPIs: {len(viz['kpis'])}")
                if 'visualization' in viz:
                    viz_obj = viz['visualization']
                    if isinstance(viz_obj, dict):
                        print(f"   Chart type: {viz_obj.get('type', 'N/A')}")
                        print(f"   Chart title: {viz_obj.get('title', 'N/A')}")
        
        if 'message' in parsed:
            print(f"\n💬 Message:")
            print(f"   {parsed['message'][:500]}")
        
        if 'error' in parsed:
            print(f"\n❌ Error:")
            print(f"   {parsed['error']}")
        
        if 'status' in parsed:
            print(f"\n📋 Status:")
            print(f"   {parsed['status']}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    question = sys.argv[1] if len(sys.argv) > 1 else None
    test_non_faq_path(question)

