#!/usr/bin/env python3
"""
Test script for 5 models that previously didn't have access
Tests if these models are now accessible and working.
"""

import boto3
import json
import time
import sys
from botocore.exceptions import ClientError

# Test prompt
TEST_PROMPT = "Hello! This is a test. Please respond with a brief greeting and confirm you are working correctly."

# 5 models that previously failed or didn't have access
MODELS_TO_TEST = [
    {
        "name": "Claude Sonnet 4",
        "model_id": "anthropic.claude-sonnet-4-20250514-v1:0",
        "provider": "anthropic",
        "previous_error": "Required inference profile (on-demand throughput not supported)"
    },
    {
        "name": "Claude Haiku 4.5",
        "model_id": "anthropic.claude-haiku-4-5-20251001-v1:0",
        "provider": "anthropic",
        "previous_error": "Required inference profile (on-demand throughput not supported)"
    },
    {
        "name": "Claude Opus 4.1",
        "model_id": "anthropic.claude-opus-4-1-20250805-v1:0",
        "provider": "anthropic",
        "previous_error": "Required inference profile (on-demand throughput not supported)"
    },
    {
        "name": "Amazon Nova Pro",
        "model_id": "amazon.nova-pro-v1:0",
        "provider": "amazon",
        "previous_error": "Required inference profile (on-demand throughput not supported)"
    },
    {
        "name": "Claude 3 Opus",
        "model_id": "anthropic.claude-3-opus-20240229-v1:0",
        "provider": "anthropic",
        "previous_error": "AccessDeniedException - IAM permissions"
    }
]


def create_anthropic_payload(prompt: str) -> dict:
    """Create payload for Anthropic models (Claude)."""
    return {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 200,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }


def create_amazon_payload(prompt: str) -> dict:
    """Create payload for Amazon models (Nova)."""
    return {
        "inputText": prompt,
        "textGenerationConfig": {
            "maxTokenCount": 200,
            "temperature": 0.7,
            "topP": 0.9
        }
    }


def test_model(model_info: dict, region: str) -> dict:
    """Test a single model."""
    model_name = model_info["name"]
    model_id = model_info["model_id"]
    provider = model_info["provider"]
    previous_error = model_info["previous_error"]
    
    print("\n" + "="*80)
    print(f"Testing: {model_name}")
    print("="*80)
    print(f"Model ID: {model_id}")
    print(f"Provider: {provider}")
    print(f"Previous Error: {previous_error}")
    print(f"Region: {region}")
    print()
    
    start_time = time.time()
    
    try:
        # Initialize Bedrock Runtime client
        bedrock_runtime = boto3.client('bedrock-runtime', region_name=region)
        
        # Create appropriate payload
        if provider == "anthropic":
            payload = create_anthropic_payload(TEST_PROMPT)
        elif provider == "amazon":
            payload = create_amazon_payload(TEST_PROMPT)
        else:
            return {
                "success": False,
                "error": f"Unknown provider: {provider}",
                "elapsed_time": 0
            }
        
        print("Invoking model...")
        
        # Invoke the model
        response = bedrock_runtime.invoke_model(
            modelId=model_id,
            body=json.dumps(payload),
            contentType="application/json",
            accept="application/json"
        )
        
        # Parse response
        response_body = json.loads(response['body'].read())
        elapsed_time = time.time() - start_time
        
        # Extract text based on provider
        text = None
        usage = None
        
        if provider == "anthropic":
            if 'content' in response_body and len(response_body['content']) > 0:
                text = response_body['content'][0].get('text', '')
                usage = response_body.get('usage', {})
        elif provider == "amazon":
            if 'results' in response_body and len(response_body['results']) > 0:
                text = response_body['results'][0].get('outputText', '')
        
        if text:
            print("="*80)
            print(f"✓ SUCCESS - {model_name} responded!")
            print("="*80)
            print(f"Response time: {elapsed_time:.2f} seconds")
            print()
            print("MODEL RESPONSE:")
            print("-" * 80)
            print(text)
            print("-" * 80)
            print()
            
            if usage:
                print("TOKEN USAGE:")
                print(f"  Input tokens: {usage.get('input_tokens', 'N/A')}")
                print(f"  Output tokens: {usage.get('output_tokens', 'N/A')}")
                print()
            
            return {
                "success": True,
                "model_name": model_name,
                "model_id": model_id,
                "elapsed_time": elapsed_time,
                "response": text,
                "usage": usage
            }
        else:
            print("="*80)
            print(f"✗ FAILED - No text in response")
            print("="*80)
            print(f"Response body: {json.dumps(response_body, indent=2)}")
            return {
                "success": False,
                "model_name": model_name,
                "model_id": model_id,
                "error": "No text in response",
                "response_body": response_body,
                "elapsed_time": elapsed_time
            }
            
    except ClientError as e:
        elapsed_time = time.time() - start_time
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        error_message = e.response.get('Error', {}).get('Message', str(e))
        
        print("="*80)
        print(f"✗ FAILED - AWS Client Error")
        print("="*80)
        print(f"Error Code: {error_code}")
        print(f"Error Message: {error_message}")
        print(f"Time elapsed: {elapsed_time:.2f} seconds")
        print()
        
        if 'AccessDenied' in error_code or 'not authorized' in error_message.lower():
            print("⚠ This is a permissions issue.")
        elif 'ValidationException' in error_code:
            if 'inference profile' in error_message.lower() or 'on-demand throughput' in error_message.lower():
                print("⚠ This model requires an inference profile.")
                print("   It cannot be invoked directly with on-demand throughput.")
            else:
                print("⚠ This is a validation/format issue.")
        elif 'ResourceNotFoundException' in error_code:
            print("⚠ Model not found in this region or account.")
        
        return {
            "success": False,
            "model_name": model_name,
            "model_id": model_id,
            "error": error_message,
            "error_code": error_code,
            "elapsed_time": elapsed_time
        }
        
    except Exception as e:
        elapsed_time = time.time() - start_time
        print("="*80)
        print(f"✗ FAILED - Unexpected Error")
        print("="*80)
        print(f"Error: {str(e)}")
        print(f"Type: {type(e).__name__}")
        print(f"Time elapsed: {elapsed_time:.2f} seconds")
        
        return {
            "success": False,
            "model_name": model_name,
            "model_id": model_id,
            "error": str(e),
            "error_type": type(e).__name__,
            "elapsed_time": elapsed_time
        }


def main():
    region = sys.argv[1] if len(sys.argv) > 1 else "us-west-2"
    
    print("="*80)
    print("TESTING 5 PREVIOUSLY INACCESSIBLE MODELS")
    print("="*80)
    print(f"Region: {region}")
    print(f"Total models to test: {len(MODELS_TO_TEST)}")
    print()
    
    results = []
    for model_info in MODELS_TO_TEST:
        result = test_model(model_info, region)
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
            print(f"    Response preview: {result.get('response', '')[:100]}...")
    
    if failed:
        print(f"\n✗ FAILED MODELS:")
        for result in failed:
            print(f"  • {result['model_name']} ({result['model_id']})")
            error = result.get('error', 'Unknown error')
            error_code = result.get('error_code', '')
            if error_code:
                print(f"    Error: [{error_code}] {error[:150]}")
            else:
                print(f"    Error: {error[:150]}")
    
    print("\n" + "="*80)
    
    # Exit code
    if len(successful) == len(MODELS_TO_TEST):
        print("✓ ALL MODELS ARE NOW ACCESSIBLE!")
        sys.exit(0)
    elif len(successful) > 0:
        print(f"⚠ PARTIAL SUCCESS: {len(successful)}/{len(MODELS_TO_TEST)} models working")
        sys.exit(0)
    else:
        print("✗ NO MODELS ARE ACCESSIBLE YET")
        sys.exit(1)


if __name__ == "__main__":
    main()


