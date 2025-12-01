#!/usr/bin/env python3
"""
Simple Python Proxy Server for Bedrock AgentCore
Uses the same working requests_aws4auth approach as the test script
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from requests_aws4auth import AWS4Auth
import boto3
import json

app = Flask(__name__)
CORS(app, origins=['http://localhost:3000', 'http://localhost:5173', 'http://localhost:5174'])

# AWS Configuration
REGION = 'us-west-2'
BEDROCK_AGENTCORE_ENDPOINT = 'https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-EyOPBl4nMu/invocations?qualifier=DEFAULT'

# Get AWS credentials
session = boto3.Session()
credentials = session.get_credentials()

if not credentials:
    print("ERROR: No AWS credentials found. Please configure AWS credentials.")
    exit(1)

# Create AWS4Auth signer (same as working Python script)
auth = AWS4Auth(
    credentials.access_key,
    credentials.secret_key,
    REGION,
    'bedrock-agentcore',
    session_token=credentials.token
)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'service': 'bedrock-proxy-python'})

@app.route('/api/bedrock/invoke', methods=['POST'])
def invoke():
    try:
        data = request.get_json()
        question_id = data.get('question_id')
        question = data.get('question')
        session_id = data.get('session_id')
        
        if not session_id:
            return jsonify({'error': 'session_id is required'}), 400
        
        if not question_id and not question:
            return jsonify({'error': 'Either question_id or question is required'}), 400
        
        # Prepare payload (same as working Python script)
        payload = {
            'question_id': question_id or None,
            'question': question or None
        }
        
        # Prepare headers (same as working Python script)
        headers = {
            'Content-Type': 'application/json',
            'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id': session_id,
        }
        
        print(f"\n[INFO] Proxying request: {question_id or question}")
        print(f"[INFO] Session ID: {session_id}")
        
        # Make request (same as working Python script)
        response = requests.post(
            BEDROCK_AGENTCORE_ENDPOINT,
            auth=auth,
            headers=headers,
            json=payload,
            timeout=120,
            stream=True
        )
        
        print(f"[INFO] Response status: {response.status_code}")
        
        if response.status_code >= 400:
            error_text = response.text
            print(f"[ERROR] Bedrock error: {error_text[:500]}")
            return jsonify({
                'error': 'Bedrock AgentCore error',
                'status': response.status_code,
                'message': error_text
            }), response.status_code
        
        # Read streaming response - EXACTLY like working Python script
        full_response_text = ""
        
        print("\n" + "-" * 80)
        print("Response (SSE format):")
        print("-" * 80)
        
        # Read streaming response line by line - EXACTLY like working script
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                print(line_str)
                
                # Extract data from SSE format (data: {...})
                if line_str.startswith('data: '):
                    full_response_text = line_str[6:]
        
        print("-" * 80)
        
        # Check if we found response data
        if not full_response_text:
            print(f"[ERROR] No 'data:' line found in response")
            return jsonify({
                'error': 'Invalid response format from Bedrock',
                'message': 'No "data:" line found in SSE response'
            }), 500
        
        # Parse JSON response (might be double-encoded) - EXACTLY like working script
        try:
            parsed_response = json.loads(full_response_text)
            
            # Check if it's still a string (double-encoded) - match working script
            if isinstance(parsed_response, str):
                parsed_response = json.loads(parsed_response)
            
            print("\n" + "=" * 80)
            print("Parsed Response:")
            print("=" * 80)
            print(json.dumps(parsed_response, indent=2))
            print("=" * 80)
            
            # Return JSON response to frontend
            return jsonify(parsed_response), 200
            
        except json.JSONDecodeError as e:
            print(f"\n[ERROR] Could not parse JSON: {e}")
            print(f"Raw response (first 500 chars): {full_response_text[:500]}...")
            return jsonify({
                'error': 'Failed to parse Bedrock response',
                'message': str(e),
                'raw_response': full_response_text[:1000]
            }), 500
        
    except Exception as e:
        print(f"[ERROR] Proxy error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': 'Proxy error',
            'message': str(e)
        }), 500

if __name__ == '__main__':
    print("\n" + "=" * 80)
    print("🚀 Bedrock Proxy Server (Python) running on http://localhost:3001")
    print(f"📡 Forwarding to: {BEDROCK_AGENTCORE_ENDPOINT}")
    print(f"🌍 Region: {REGION}")
    print("\nEndpoints:")
    print("  - Health: GET http://localhost:3001/health")
    print("  - Bedrock: POST http://localhost:3001/api/bedrock/invoke")
    print("=" * 80 + "\n")
    app.run(port=3001, debug=True)
