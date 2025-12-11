#!/usr/bin/env python3
"""
Comprehensive test script for all models recommended in MODEL_OPTIMIZATION_README.md

This script tests all models mentioned in the optimization recommendations:
- Claude Haiku
- Claude 3.5 Sonnet
- Claude 3 Opus
- Mistral Large
- Mixtral 8x7B

It uses boto3 bedrock-runtime client to directly invoke each model and verify:
1. Model accessibility
2. Response generation
3. Response time
4. Error handling

Usage:
    python scripts/test_all_models.py [--region us-west-2]
"""

import boto3
import json
import time
import sys
import argparse
from typing import Dict, Any, Optional
from botocore.exceptions import ClientError, BotoCoreError


# Test prompt - simple and universal
TEST_PROMPT = "Hello! Please respond with a brief greeting and confirm you are working correctly."

# Models to test from MODEL_OPTIMIZATION_README.md
MODELS_TO_TEST = {
    "Claude Haiku": {
        "model_id": "anthropic.claude-3-haiku-20240307-v1:0",
        "provider": "anthropic",
        "recommended_for": "Supervisor, Metadata (3.4x faster)",
    },
    "Claude 3.5 Sonnet": {
        "model_id": "anthropic.claude-3-5-sonnet-20241022-v2:0",
        "provider": "anthropic",
        "recommended_for": "Current default (all agents)",
    },
    "Claude 3 Opus": {
        "model_id": "anthropic.claude-3-opus-20240229-v1:0",
        "provider": "anthropic",
        "recommended_for": "SQL Generation, SQL Authorization (best quality)",
    },
    "Mistral Large": {
        "model_id": "mistral.mistral-large-2407-v1:0",
        "provider": "mistral",
        "recommended_for": "Current Visualization (bottleneck)",
    },
    "Mixtral 8x7B": {
        "model_id": "mistral.mixtral-8x7b-instruct-v0:1",
        "provider": "mistral",
        "recommended_for": "Visualization (1.8x faster replacement)",
    },
}


def create_anthropic_payload(prompt: str) -> Dict[str, Any]:
    """Create payload for Anthropic models (Claude)."""
    return {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 100,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }


def create_mistral_payload(prompt: str, model_id: str = None) -> Dict[str, Any]:
    """Create payload for Mistral models."""
    # Mistral Large uses chat format, others use prompt format
    if model_id and "mistral-large" in model_id:
        return {
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 100,
            "temperature": 0.7,
        }
    else:
        return {
            "prompt": prompt,
            "max_tokens": 100,
            "temperature": 0.7,
        }


def invoke_anthropic_model(client, model_id: str, prompt: str) -> Dict[str, Any]:
    """Invoke an Anthropic model."""
    payload = create_anthropic_payload(prompt)
    
    response = client.invoke_model(
        modelId=model_id,
        body=json.dumps(payload),
        contentType="application/json",
        accept="application/json"
    )
    
    response_body = json.loads(response['body'].read())
    
    # Extract text from Anthropic response
    if 'content' in response_body and len(response_body['content']) > 0:
        text = response_body['content'][0].get('text', '')
        return {
            "success": True,
            "text": text,
            "usage": response_body.get('usage', {}),
        }
    else:
        return {
            "success": False,
            "error": "No content in response",
            "response": response_body
        }


def invoke_mistral_model(client, model_id: str, prompt: str) -> Dict[str, Any]:
    """Invoke a Mistral model."""
    payload = create_mistral_payload(prompt, model_id)
    
    response = client.invoke_model(
        modelId=model_id,
        body=json.dumps(payload),
        contentType="application/json",
        accept="application/json"
    )
    
    response_body = json.loads(response['body'].read())
    
    # Extract text from Mistral response
    # Mistral models can return in different formats:
    # 1. Old format: {'outputs': [{'text': '...'}]}
    # 2. New format: {'text': '...'}
    # 3. Chat completion format: {'choices': [{'message': {'content': '...'}}]}
    
    text = None
    usage = None
    
    # Try chat completion format (Mistral Large)
    if 'choices' in response_body and len(response_body['choices']) > 0:
        choice = response_body['choices'][0]
        if 'message' in choice and 'content' in choice['message']:
            text = choice['message']['content']
        if 'usage' in response_body:
            usage = response_body['usage']
    
    # Try outputs format (older Mistral models)
    elif 'outputs' in response_body and len(response_body['outputs']) > 0:
        text = response_body['outputs'][0].get('text', '')
    
    # Try direct text format
    elif 'text' in response_body:
        text = response_body['text']
    
    if text:
        result = {
            "success": True,
            "text": text,
        }
        if usage:
            result["usage"] = usage
        return result
    else:
        return {
            "success": False,
            "error": "No text in response",
            "response": response_body
        }


def test_model(client, model_name: str, model_info: Dict[str, Any], region: str) -> Dict[str, Any]:
    """Test a single model and return results."""
    model_id = model_info["model_id"]
    provider = model_info["provider"]
    
    print(f"\n{'='*80}")
    print(f"Testing: {model_name}")
    print(f"{'='*80}")
    print(f"Model ID: {model_id}")
    print(f"Provider: {provider}")
    print(f"Recommended for: {model_info['recommended_for']}")
    print(f"Region: {region}")
    print(f"Prompt: {TEST_PROMPT}")
    print()
    
    start_time = time.time()
    
    try:
        if provider == "anthropic":
            result = invoke_anthropic_model(client, model_id, TEST_PROMPT)
        elif provider == "mistral":
            result = invoke_mistral_model(client, model_id, TEST_PROMPT)
        else:
            result = {
                "success": False,
                "error": f"Unknown provider: {provider}"
            }
        
        elapsed_time = time.time() - start_time
        
        result["model_name"] = model_name
        result["model_id"] = model_id
        result["elapsed_time"] = elapsed_time
        
        if result.get("success"):
            print(f"✓ SUCCESS - Model responded in {elapsed_time:.2f}s")
            print(f"Response preview: {result['text'][:200]}...")
            if 'usage' in result:
                usage = result['usage']
                print(f"Token usage: {usage}")
        else:
            print(f"✗ FAILED - {result.get('error', 'Unknown error')}")
            if 'response' in result:
                print(f"Response: {json.dumps(result['response'], indent=2)}")
        
        return result
        
    except ClientError as e:
        elapsed_time = time.time() - start_time
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        error_message = e.response.get('Error', {}).get('Message', str(e))
        
        print(f"✗ FAILED - AWS Client Error ({elapsed_time:.2f}s)")
        print(f"Error Code: {error_code}")
        print(f"Error Message: {error_message}")
        
        return {
            "model_name": model_name,
            "model_id": model_id,
            "success": False,
            "error": error_message,
            "error_code": error_code,
            "elapsed_time": elapsed_time,
        }
        
    except Exception as e:
        elapsed_time = time.time() - start_time
        print(f"✗ FAILED - Unexpected Error ({elapsed_time:.2f}s)")
        print(f"Error: {str(e)}")
        print(f"Type: {type(e).__name__}")
        
        return {
            "model_name": model_name,
            "model_id": model_id,
            "success": False,
            "error": str(e),
            "error_type": type(e).__name__,
            "elapsed_time": elapsed_time,
        }


def check_bedrock_access(region: str) -> bool:
    """Check if we can access Bedrock service."""
    try:
        bedrock_client = boto3.client('bedrock', region_name=region)
        # Try to list foundation models (this requires bedrock:ListFoundationModels permission)
        try:
            response = bedrock_client.list_foundation_models()
            print(f"✓ Bedrock service accessible in region {region}")
            print(f"  Found {len(response.get('modelSummaries', []))} foundation models")
            return True
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            if error_code == 'AccessDeniedException':
                print(f"⚠ Bedrock service accessible but missing ListFoundationModels permission")
                print(f"  This is OK - we can still test model invocation")
                return True
            else:
                print(f"✗ Cannot access Bedrock service: {e}")
                return False
    except Exception as e:
        print(f"✗ Cannot connect to Bedrock service: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Test all models from MODEL_OPTIMIZATION_README.md')
    parser.add_argument('--region', default='us-west-2', help='AWS region (default: us-west-2)')
    args = parser.parse_args()
    
    region = args.region
    
    print("="*80)
    print("MODEL OPTIMIZATION - COMPREHENSIVE MODEL TEST")
    print("="*80)
    print(f"Testing all models recommended in MODEL_OPTIMIZATION_README.md")
    print(f"Region: {region}")
    print(f"Total models to test: {len(MODELS_TO_TEST)}")
    print()
    
    # Check Bedrock access
    print("Checking Bedrock service access...")
    if not check_bedrock_access(region):
        print("\n✗ Cannot access Bedrock service. Please check:")
        print("  1. AWS credentials are configured")
        print("  2. Region is correct")
        print("  3. IAM permissions include bedrock:InvokeModel")
        sys.exit(1)
    
    # Initialize Bedrock Runtime client
    try:
        bedrock_runtime = boto3.client('bedrock-runtime', region_name=region)
        print(f"✓ Bedrock Runtime client initialized")
    except Exception as e:
        print(f"✗ Failed to initialize Bedrock Runtime client: {e}")
        sys.exit(1)
    
    # Test all models
    results = []
    for model_name, model_info in MODELS_TO_TEST.items():
        result = test_model(bedrock_runtime, model_name, model_info, region)
        results.append(result)
        time.sleep(0.5)  # Small delay between tests
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    successful = [r for r in results if r.get("success")]
    failed = [r for r in results if not r.get("success")]
    
    print(f"\nTotal models tested: {len(results)}")
    print(f"✓ Successful: {len(successful)}")
    print(f"✗ Failed: {len(failed)}")
    
    if successful:
        print(f"\n✓ SUCCESSFUL MODELS:")
        for result in successful:
            print(f"  • {result['model_name']} ({result['model_id']})")
            print(f"    Time: {result['elapsed_time']:.2f}s")
    
    if failed:
        print(f"\n✗ FAILED MODELS:")
        for result in failed:
            print(f"  • {result['model_name']} ({result['model_id']})")
            error = result.get('error', 'Unknown error')
            error_code = result.get('error_code', '')
            if error_code:
                print(f"    Error: [{error_code}] {error}")
            else:
                print(f"    Error: {error}")
    
    # Detailed analysis
    print("\n" + "="*80)
    print("DETAILED ANALYSIS")
    print("="*80)
    
    # Check for permission errors
    permission_errors = [r for r in failed if 'AccessDenied' in str(r.get('error', '')) or 
                        'not authorized' in str(r.get('error', '')).lower()]
    
    if permission_errors:
        print("\n⚠ PERMISSION ERRORS DETECTED:")
        for result in permission_errors:
            print(f"  • {result['model_name']}: {result.get('error', '')}")
        print("\n  Action required: Add IAM permissions for these models:")
        for result in permission_errors:
            model_id = result['model_id']
            print(f"    - arn:aws:bedrock:{region}::foundation-model/{model_id}")
    
    # Check for model availability errors
    availability_errors = [r for r in failed if 'ValidationException' in str(r.get('error_code', '')) or
                          'not found' in str(r.get('error', '')).lower() or
                          'does not exist' in str(r.get('error', '')).lower()]
    
    if availability_errors:
        print("\n⚠ MODEL AVAILABILITY ERRORS:")
        for result in availability_errors:
            print(f"  • {result['model_name']}: {result.get('error', '')}")
        print("\n  Possible causes:")
        print("    - Model not available in this region")
        print("    - Model ID is incorrect")
        print("    - Model requires AWS Marketplace subscription")
    
    # Performance comparison
    if successful:
        print("\n⚡ PERFORMANCE COMPARISON (Response Time):")
        sorted_results = sorted(successful, key=lambda x: x.get('elapsed_time', 999))
        for i, result in enumerate(sorted_results, 1):
            print(f"  {i}. {result['model_name']}: {result['elapsed_time']:.2f}s")
    
    # Recommendations
    print("\n" + "="*80)
    print("RECOMMENDATIONS")
    print("="*80)
    
    if len(successful) == len(MODELS_TO_TEST):
        print("\n✓ ALL MODELS ARE ACCESSIBLE AND WORKING!")
        print("  You can proceed with model optimization implementation.")
    elif len(successful) > 0:
        print(f"\n⚠ PARTIAL SUCCESS: {len(successful)}/{len(MODELS_TO_TEST)} models working")
        print("  Review failed models above and fix issues before proceeding.")
    else:
        print("\n✗ NO MODELS ARE ACCESSIBLE")
        print("  Please check:")
        print("  1. AWS credentials and permissions")
        print("  2. Region configuration")
        print("  3. Model availability in your account")
    
    # Exit code
    if len(failed) > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
