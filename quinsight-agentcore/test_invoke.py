#!/usr/bin/env python3
"""
Test script to invoke AgentCore runtime using boto3
"""
import boto3
import json
import uuid

# Initialize client
client = boto3.client('bedrock-agentcore', region_name='us-west-2')

# Runtime ARN
runtime_arn = 'arn:aws:bedrock-agentcore:us-west-2:651706758254:runtime/quinstreet_supervisor-xDJN4M3k6R'

# Generate session ID
session_id = f'test-session-{uuid.uuid4().hex}'

# Payload
payload = {
    'question_id': 'faq_001',
    'question': None
}

print(f"Invoking runtime with session: {session_id}")
print(f"Payload: {json.dumps(payload)}\n")

try:
    response = client.invoke_agent_runtime(
        agentRuntimeArn=runtime_arn,
        runtimeSessionId=session_id,
        payload=json.dumps(payload)
    )
    
    print(f"Status Code: {response['ResponseMetadata']['HTTPStatusCode']}")
    print(f"Session ID: {response['runtimeSessionId']}")
    
    # Read the streaming response
    if 'response' in response:
        stream_body = response['response']
        result = stream_body.read().decode('utf-8')
        print(f"\n** Response Payload **\n{result}")
        
        # Parse JSON if possible
        try:
            parsed = json.loads(result)
            print(f"\nParsed JSON:\n{json.dumps(parsed, indent=2)}")
        except:
            pass
        
except Exception as e:
    print(f"Error: {type(e).__name__}: {str(e)}")

