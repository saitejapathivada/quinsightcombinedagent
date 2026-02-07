"""
AgentCore Proxy Lambda Handler

Proxies requests from the frontend to the Bedrock AgentCore Runtime,
signing them with SigV4. This removes the need for browser-side AWS auth.

Returns the full response (buffered) since Lambda Function URLs
with Python don't natively support response streaming.
"""

import json
import os
import re
import urllib.parse
import urllib.request
import urllib.error
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
import boto3


session = boto3.Session()


def _encode_endpoint(url):
    """URL-encode the ARN in the endpoint path (AgentCore requires it)."""
    # Match the ARN in the /runtimes/{ARN}/invocations path
    match = re.search(r'/runtimes/(arn:[^/]+)/invocations', url)
    if match:
        raw_arn = match.group(1)
        encoded_arn = urllib.parse.quote(raw_arn, safe='')
        return url.replace(f'/runtimes/{raw_arn}/invocations', f'/runtimes/{encoded_arn}/invocations')
    return url


AGENTCORE_URL = _encode_endpoint(os.environ.get('AGENTCORE_ENDPOINT', ''))

HEADER_CASE_MAP = {
    'x-amzn-bedrock-agentcore-runtime-session-id': 'X-Amzn-Bedrock-AgentCore-Runtime-Session-Id',
    'x-amzn-bedrock-agentcore-runtime-custom-session-id': 'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Session-Id',
    'x-amzn-bedrock-agentcore-runtime-custom-trace-id': 'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Trace-Id',
    'x-amzn-bedrock-agentcore-runtime-custom-role': 'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Role',
    'x-amzn-bedrock-agentcore-runtime-custom-userid': 'X-Amzn-Bedrock-AgentCore-Runtime-Custom-Userid',
    'x-amzn-trace-id': 'X-Amzn-Trace-Id',
}


def lambda_handler(event, context):
    """Proxy handler for AgentCore requests."""
    body = event.get('body', '{}')
    event_headers = event.get('headers', {})

    # Collect headers to forward to AgentCore
    # Lambda Function URL lowercases all header keys, so restore proper casing
    forward_headers = {'Content-Type': 'application/json'}
    for key, value in event_headers.items():
        k = key.lower()
        if k.startswith('x-amzn-bedrock') or k.startswith('x-amzn-trace'):
            proper_key = HEADER_CASE_MAP.get(k, key)
            forward_headers[proper_key] = value

    print(f'Forwarding headers: {json.dumps({k: v for k, v in forward_headers.items()})}')
    print(f'Body: {body[:200]}')

    # Build the AgentCore request
    url = AGENTCORE_URL
    body_bytes = body.encode('utf-8') if isinstance(body, str) else body

    # Sign request with SigV4
    credentials = session.get_credentials().get_frozen_credentials()
    aws_request = AWSRequest(
        method='POST',
        url=url,
        data=body_bytes,
        headers=forward_headers,
    )
    SigV4Auth(credentials, 'bedrock-agentcore', os.environ.get('AWS_REGION', 'us-west-2')).add_auth(aws_request)

    # Forward to AgentCore using urllib.request (preserves URL encoding)
    try:
        req = urllib.request.Request(url, data=body_bytes, method='POST')
        for header_name, header_value in aws_request.headers.items():
            req.add_header(header_name, header_value)

        print(f'Sending request to: {url}')

        with urllib.request.urlopen(req, timeout=300) as resp:
            response_body = resp.read().decode('utf-8')
            return {
                'statusCode': resp.status,
                'headers': {
                    'Content-Type': 'text/event-stream',
                },
                'body': response_body,
            }
    except urllib.error.HTTPError as e:
        error_body = e.read().decode('utf-8') if e.fp else str(e)
        print(f'AgentCore HTTP error: status={e.code}, body={error_body[:500]}')
        return {
            'statusCode': e.code,
            'headers': {
                'Content-Type': 'application/json',
            },
            'body': error_body,
        }
    except Exception as e:
        print(f'Error proxying to AgentCore: {e}')
        return {
            'statusCode': 502,
            'headers': {
                'Content-Type': 'application/json',
            },
            'body': json.dumps({'error': f'Proxy error: {str(e)}'}),
        }
