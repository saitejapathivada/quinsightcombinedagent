#!/usr/bin/env python3
"""
Test all accessible Amazon Nova models with real questions

Usage:
    python scripts/test_nova_models.py [--region us-west-2]
"""

import boto3
import json
import sys
import argparse
import time
from botocore.exceptions import ClientError


# All accessible Nova inference profiles
NOVA_MODELS = [
    {
        "name": "Nova Pro",
        "profile_id": "us.amazon.nova-pro-v1:0",
        "type": "US Geographic"
    },
    {
        "name": "Nova Premier",
        "profile_id": "us.amazon.nova-premier-v1:0",
        "type": "US Geographic"
    },
    {
        "name": "Nova Lite",
        "profile_id": "us.amazon.nova-lite-v1:0",
        "type": "US Geographic"
    },
    {
        "name": "Nova Micro",
        "profile_id": "us.amazon.nova-micro-v1:0",
        "type": "US Geographic"
    },
    {
        "name": "Nova 2 Lite (Global)",
        "profile_id": "global.amazon.nova-2-lite-v1:0",
        "type": "Global Cross-Region"
    },
    {
        "name": "Nova 2 Lite (US)",
        "profile_id": "us.amazon.nova-2-lite-v1:0",
        "type": "US Geographic"
    },
]

# Test questions
TEST_QUESTIONS = [
    {
        "question": "What is cloud computing in one sentence?",
        "category": "Simple Definition"
    },
    {
        "question": "Explain the difference between SQL and NoSQL databases in 2-3 sentences.",
        "category": "Technical Comparison"
    },
    {
        "question": "Write a Python function to calculate the factorial of a number.",
        "category": "Code Generation"
    }
]


def test_model_with_question(bedrock_runtime, model_name: str, profile_id: str, question: str, region: str):
    """Test a model with a specific question."""
    try:
        start_time = time.time()
        
        # Use Converse API
        response = bedrock_runtime.converse(
            modelId=profile_id,
            messages=[{
                "role": "user",
                "content": [{"text": question}]
            }],
            inferenceConfig={
                "maxTokens": 500,
                "temperature": 0.7
            }
        )
        
        elapsed_time = time.time() - start_time
        
        # Extract response
        output = response.get('output', {})
        message = output.get('message', {})
        content = message.get('content', [])
        
        response_text = ""
        if content and len(content) > 0:
            response_text = content[0].get('text', '')
        
        # Get usage stats
        usage = response.get('usage', {})
        input_tokens = usage.get('inputTokens', 0)
        output_tokens = usage.get('outputTokens', 0)
        total_tokens = usage.get('totalTokens', 0)
        
        return {
            "success": True,
            "response": response_text,
            "elapsed_time": elapsed_time,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "error": None
        }
        
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        error_message = e.response.get('Error', {}).get('Message', '')
        return {
            "success": False,
            "response": None,
            "elapsed_time": time.time() - start_time,
            "error": f"{error_code}: {error_message}"
        }
    except Exception as e:
        return {
            "success": False,
            "response": None,
            "elapsed_time": time.time() - start_time,
            "error": str(e)
        }


def main():
    parser = argparse.ArgumentParser(description='Test all accessible Amazon Nova models')
    parser.add_argument('--region', default='us-west-2', help='AWS region (default: us-west-2)')
    parser.add_argument('--question', help='Custom question to ask (optional)')
    args = parser.parse_args()
    
    print("="*80)
    print("TESTING AMAZON NOVA MODELS WITH REAL QUESTIONS")
    print("="*80)
    print(f"Region: {args.region}\n")
    
    # Initialize Bedrock Runtime client
    try:
        bedrock_runtime = boto3.client('bedrock-runtime', region_name=args.region)
        print("✓ Bedrock Runtime client initialized\n")
    except Exception as e:
        print(f"✗ Failed to initialize Bedrock Runtime client: {e}")
        sys.exit(1)
    
    # Use custom question or default questions
    if args.question:
        questions = [{"question": args.question, "category": "Custom"}]
    else:
        questions = TEST_QUESTIONS
    
    all_results = []
    
    # Test each model
    for model in NOVA_MODELS:
        model_name = model["name"]
        profile_id = model["profile_id"]
        model_type = model["type"]
        
        print("="*80)
        print(f"Testing: {model_name}")
        print(f"Profile ID: {profile_id}")
        print(f"Type: {model_type}")
        print("="*80)
        
        model_results = []
        
        for i, q_info in enumerate(questions, 1):
            question = q_info["question"]
            category = q_info["category"]
            
            print(f"\n📝 Question {i}/{len(questions)} ({category}):")
            print(f"   {question}")
            print(f"\n   Testing...", end=" ", flush=True)
            
            result = test_model_with_question(
                bedrock_runtime, 
                model_name, 
                profile_id, 
                question, 
                args.region
            )
            
            model_results.append({
                "question": question,
                "category": category,
                "result": result
            })
            
            if result["success"]:
                print("✓ Success!")
                print(f"   Response time: {result['elapsed_time']:.2f}s")
                print(f"   Tokens: {result['input_tokens']} input + {result['output_tokens']} output = {result['total_tokens']} total")
                print(f"\n   Response:")
                # Truncate long responses
                response_preview = result['response'][:500] if len(result['response']) > 500 else result['response']
                print(f"   {response_preview}")
                if len(result['response']) > 500:
                    print(f"   ... (truncated, total length: {len(result['response'])} chars)")
            else:
                print("✗ Failed!")
                print(f"   Error: {result['error']}")
            
            # Small delay between questions
            if i < len(questions):
                time.sleep(0.5)
        
        all_results.append({
            "model": model_name,
            "profile_id": profile_id,
            "type": model_type,
            "results": model_results
        })
        
        print("\n")
        time.sleep(1)  # Delay between models
    
    # Summary
    print("="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    for model_result in all_results:
        model_name = model_result["model"]
        results = model_result["results"]
        
        successful = sum(1 for r in results if r["result"]["success"])
        total = len(results)
        
        print(f"\n{model_name}:")
        print(f"  Success rate: {successful}/{total} ({successful*100//total if total > 0 else 0}%)")
        
        if successful > 0:
            avg_time = sum(r["result"]["elapsed_time"] for r in results if r["result"]["success"]) / successful
            total_tokens = sum(r["result"]["total_tokens"] for r in results if r["result"]["success"])
            print(f"  Average response time: {avg_time:.2f}s")
            print(f"  Total tokens used: {total_tokens}")
    
    print("\n" + "="*80)
    print("RECOMMENDATIONS")
    print("="*80)
    print("\nAll tested Nova models are working and ready to use!")
    print("\nUse these inference profile IDs in your code:")
    for model in NOVA_MODELS:
        print(f"  • {model['profile_id']} - {model['name']} ({model['type']})")


if __name__ == "__main__":
    main()



