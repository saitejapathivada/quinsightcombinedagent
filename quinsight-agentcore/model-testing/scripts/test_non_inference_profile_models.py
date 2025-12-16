#!/usr/bin/env python3
"""
Test script for 5 models that don't require inference profiles
but previously had access/permission issues.
"""

import boto3
import json
import time
import sys
from botocore.exceptions import ClientError

# Test prompt
TEST_PROMPT = "Hello! This is a test. Please respond with a brief greeting and confirm you are working correctly."

# 5 models that don't require inference profiles but previously failed
MODELS_TO_TEST = [
    {
        "name": "Claude 3 Opus",
        "model_id": "anthropic.claude-3-opus-20240229-v1:0",
        "provider": "anthropic",
        "previous_error": "AccessDeniedException - AWS Marketplace subscription required"
    },
    {
        "name": "Cohere Command R",
        "model_id": "cohere.command-r-v1:0",
        "provider": "cohere",
        "previous_error": "AccessDeniedException - AWS Marketplace subscription required"
    },
    {
        "name": "Cohere Command R Plus",
        "model_id": "cohere.command-r-plus-v1:0",
        "provider": "cohere",
        "previous_error": "AccessDeniedException - AWS Marketplace subscription required"
    },
    {
        "name": "Cohere Rerank v3.5",
        "model_id": "cohere.rerank-v3-5:0",
        "provider": "cohere",
        "previous_error": "AccessDeniedException - AWS Marketplace subscription required"
    },
    {
        "name": "Amazon Titan Text Lite",
        "model_id": "amazon.titan-text-lite-v1",
        "provider": "amazon",
        "previous_error": "ResourceNotFoundException or format issues"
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


def create_cohere_payload(prompt: str, model_id: str) -> dict:
    """Create payload for Cohere models."""
    # Cohere Command models use messages format
    if "command" in model_id.lower():
        return {
            "message": prompt,
            "max_tokens": 200,
            "temperature": 0.7
        }
    elif "rerank" in model_id.lower():
        # Rerank models use a different format - they rerank documents based on a query
        # For testing, we'll use the prompt as both query and document
        return {
            "api_version": 2,  # Required, must be >= 2
            "query": prompt,
            "documents": [prompt],  # For testing, use prompt as document
            "top_n": 1
        }
    else:
        # Default format
        return {
            "message": prompt,
            "max_tokens": 200,
            "temperature": 0.7
        }


def create_amazon_payload(prompt: str) -> dict:
    """Create payload for Amazon models."""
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
        elif provider == "cohere":
            payload = create_cohere_payload(TEST_PROMPT, model_id)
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
        elif provider == "cohere":
            # Cohere models can return in different formats
            if "rerank" in model_id.lower():
                # Rerank models return results with rankings
                if 'results' in response_body and len(response_body['results']) > 0:
                    result = response_body['results'][0]
                    text = f"Rerank result: document_index={result.get('index', 'N/A')}, relevance_score={result.get('relevance_score', 'N/A')}"
                elif 'message' in response_body:
                    text = response_body['message'].get('text', '')
            elif 'text' in response_body:
                text = response_body['text']
            elif 'generations' in response_body and len(response_body['generations']) > 0:
                text = response_body['generations'][0].get('text', '')
            elif 'message' in response_body:
                text = response_body['message'].get('text', '')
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
            if 'marketplace' in error_message.lower():
                print("⚠ This model requires AWS Marketplace subscription.")
                print("   You need to subscribe to this model in AWS Marketplace.")
            else:
                print("⚠ This is a permissions issue.")
        elif 'ValidationException' in error_code:
            if 'inference profile' in error_message.lower() or 'on-demand throughput' in error_message.lower():
                print("⚠ This model requires an inference profile.")
            else:
                print("⚠ This is a validation/format issue.")
                print("   The payload format might be incorrect for this model.")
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
    print("TESTING 5 MODELS (NO INFERENCE PROFILE REQUIRED)")
    print("="*80)
    print(f"Region: {region}")
    print(f"Total models to test: {len(MODELS_TO_TEST)}")
    print()
    
    results = []
    for model_info in MODELS_TO_TEST:
        result = test_model(model_info, region)
        results.append(result)
        time.sleep(2)  # Longer delay to avoid throttling
    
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


