#!/usr/bin/env python3
"""
Comprehensive test script for ALL available Bedrock models with application-specific use cases

This script:
1. Lists all available Bedrock models in the account
2. Filters to text-based models (excludes image/video/embedding)
3. Tests each model with application-specific prompts:
   - Supervisor: Routing decision
   - Metadata: NL to grounding payload
   - SQL Generation: Generate SQL query
   - SQL Authorization: Security validation
   - Visualization: Generate chart JSON
4. Generates detailed report with API endpoints, inputs, outputs, and status

Usage:
    python scripts/test_all_available_models.py [--region us-west-2] [--output results.json]
"""

import boto3
import json
import time
import sys
import argparse
from typing import Dict, Any, List, Optional
from botocore.exceptions import ClientError, BotoCoreError
from datetime import datetime
from collections import defaultdict


# Application-specific test prompts
TEST_PROMPTS = {
    "supervisor": {
        "name": "Supervisor Routing",
        "prompt": """You are a supervisor agent. Given this input, determine if it's an FAQ request (has question_id) or a natural language question (has question).

Input: {"question": "Show me top 10 vendors by revenue for May 2025"}

Respond with JSON: {"type": "nl_question", "reason": "brief explanation"}""",
        "expected_format": "json"
    },
    "metadata": {
        "name": "Metadata Grounding",
        "prompt": """Convert this natural language question into a structured grounding payload.

Question: "Show me top 10 vendors by revenue for May 2025"

Respond with JSON containing: tables, columns, filters, aggregations, order_by, limit.""",
        "expected_format": "json"
    },
    "sql_generation": {
        "name": "SQL Generation",
        "prompt": """Generate a SQL query for Redshift based on this grounding payload:

{
  "tables": ["vendor_table"],
  "columns": ["vendor_name", "revenue"],
  "filters": [{"column": "date", "operator": "=", "value": "2025-05"}],
  "aggregations": [{"function": "SUM", "column": "revenue"}],
  "order_by": [{"column": "revenue", "direction": "DESC"}],
  "limit": 10
}

Generate a valid Redshift SQL SELECT query.""",
        "expected_format": "sql"
    },
    "sql_authorization": {
        "name": "SQL Authorization",
        "prompt": """Validate this SQL query for security. Check for:
1. SQL injection attempts
2. Unauthorized table access
3. Dangerous operations (DROP, DELETE, UPDATE, etc.)

SQL: SELECT vendor_name, SUM(revenue) FROM vendor_table WHERE date = '2025-05' GROUP BY vendor_name ORDER BY SUM(revenue) DESC LIMIT 10

Respond with JSON: {"authorized": true/false, "reason": "explanation"}""",
        "expected_format": "json"
    },
    "visualization": {
        "name": "Visualization Generation",
        "prompt": """Generate a visualization JSON for this data:

Data: [{"vendor": "Vendor A", "revenue": 100000}, {"vendor": "Vendor B", "revenue": 80000}]

Respond with JSON containing chart type, data, and visualization config.""",
        "expected_format": "json"
    }
}


def load_available_models(region: str) -> List[Dict[str, Any]]:
    """Load all available Bedrock models."""
    try:
        bedrock_client = boto3.client('bedrock', region_name=region)
        response = bedrock_client.list_foundation_models()
        
        models = []
        for model in response.get('modelSummaries', []):
            # Filter to text-based models only
            input_modalities = model.get('inputModalities', [])
            output_modalities = model.get('outputModalities', [])
            
            # Skip image, video, embedding, and speech-only models
            if 'TEXT' in input_modalities and 'TEXT' in output_modalities:
                models.append({
                    'modelId': model.get('modelId', ''),
                    'modelName': model.get('modelName', ''),
                    'provider': model.get('providerName', 'Unknown'),
                    'inputModalities': input_modalities,
                    'outputModalities': output_modalities,
                })
        
        return models
    except Exception as e:
        print(f"Error loading models: {e}")
        return []


def create_anthropic_payload(prompt: str, max_tokens: int = 500) -> Dict[str, Any]:
    """Create payload for Anthropic models."""
    return {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": max_tokens,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ]
    }


def create_mistral_payload(prompt: str, model_id: str, max_tokens: int = 500) -> Dict[str, Any]:
    """Create payload for Mistral models."""
    # Mistral Large uses chat format
    if "mistral-large" in model_id or "magistral" in model_id or "ministral" in model_id:
        return {
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7,
        }
    else:
        return {
            "prompt": prompt,
            "max_tokens": max_tokens,
            "temperature": 0.7,
        }


def create_amazon_payload(prompt: str, max_tokens: int = 500) -> Dict[str, Any]:
    """Create payload for Amazon models."""
    return {
        "inputText": prompt,
        "textGenerationConfig": {
            "maxTokenCount": max_tokens,
            "temperature": 0.7,
            "topP": 0.9,
        }
    }


def create_meta_payload(prompt: str, max_tokens: int = 500) -> Dict[str, Any]:
    """Create payload for Meta Llama models."""
    return {
        "prompt": prompt,
        "max_gen_len": max_tokens,
        "temperature": 0.7,
        "top_p": 0.9,
    }


def create_cohere_payload(prompt: str, max_tokens: int = 500) -> Dict[str, Any]:
    """Create payload for Cohere models."""
    return {
        "prompt": prompt,
        "max_tokens": max_tokens,
        "temperature": 0.7,
    }


def create_ai21_payload(prompt: str, max_tokens: int = 500) -> Dict[str, Any]:
    """Create payload for AI21 models."""
    return {
        "prompt": prompt,
        "maxTokens": max_tokens,
        "temperature": 0.7,
    }


def create_generic_payload(prompt: str, model_id: str, max_tokens: int = 500) -> Dict[str, Any]:
    """Create payload based on provider and model."""
    provider = model_id.split('.')[0] if '.' in model_id else 'unknown'
    
    # Check for newer Claude models (Claude 4+) - they use messages format without anthropic_version
    if provider == 'anthropic':
        # Claude 4+ models use messages format without anthropic_version
        if 'claude-sonnet-4' in model_id or 'claude-haiku-4' in model_id or 'claude-opus-4' in model_id:
            return {
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "max_tokens": max_tokens,
                "temperature": 0.7,
            }
        else:
            return create_anthropic_payload(prompt, max_tokens)
    elif provider == 'mistral':
        return create_mistral_payload(prompt, model_id, max_tokens)
    elif provider == 'amazon':
        return create_amazon_payload(prompt, max_tokens)
    elif provider == 'meta':
        return create_meta_payload(prompt, max_tokens)
    elif provider == 'cohere':
        return create_cohere_payload(prompt, max_tokens)
    elif provider == 'ai21':
        return create_ai21_payload(prompt, max_tokens)
    elif provider == 'nvidia':
        # NVIDIA models use messages format
        return {
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7,
        }
    elif provider == 'qwen':
        # Qwen models use messages format
        return {
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7,
        }
    elif provider == 'openai':
        # OpenAI models use messages format
        return {
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7,
        }
    elif provider == 'minimax':
        # MiniMax models use messages format
        return {
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7,
        }
    else:
        # Default to messages format (most common for newer models)
        return {
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": max_tokens,
            "temperature": 0.7,
        }


def extract_response_text(response_body: Dict[str, Any], provider: str, model_id: str) -> Optional[str]:
    """Extract text from response based on provider."""
    provider_lower = provider.lower()
    model_id_lower = model_id.lower()
    
    # Anthropic (including Claude 4+)
    if provider_lower == 'anthropic' or 'claude' in model_id_lower:
        # Claude 4+ format
        if 'content' in response_body:
            if isinstance(response_body['content'], list) and len(response_body['content']) > 0:
                content_item = response_body['content'][0]
                if isinstance(content_item, dict):
                    return content_item.get('text', '')
                elif isinstance(content_item, str):
                    return content_item
            elif isinstance(response_body['content'], str):
                return response_body['content']
        # Legacy format
        if 'text' in response_body:
            return response_body['text']
    
    # Mistral (chat format)
    elif provider_lower == 'mistral':
        if 'choices' in response_body and len(response_body['choices']) > 0:
            choice = response_body['choices'][0]
            if 'message' in choice and 'content' in choice['message']:
                return choice['message']['content']
        elif 'outputs' in response_body and len(response_body['outputs']) > 0:
            return response_body['outputs'][0].get('text', '')
        elif 'text' in response_body:
            return response_body['text']
    
    # Amazon
    elif provider_lower == 'amazon':
        if 'results' in response_body and len(response_body['results']) > 0:
            return response_body['results'][0].get('outputText', '')
        elif 'outputText' in response_body:
            return response_body['outputText']
        elif 'output' in response_body:
            return response_body['output']
    
    # Meta
    elif provider_lower == 'meta':
        if 'generation' in response_body:
            return response_body['generation']
    
    # Cohere
    elif provider_lower == 'cohere':
        if 'generations' in response_body and len(response_body['generations']) > 0:
            return response_body['generations'][0].get('text', '')
    
    # AI21
    elif provider_lower == 'ai21':
        if 'completions' in response_body and len(response_body['completions']) > 0:
            return response_body['completions'][0].get('data', {}).get('text', '')
    
    # NVIDIA, Qwen, OpenAI, MiniMax, DeepSeek, Google, Moonshot - typically use chat completion format
    elif provider_lower in ['nvidia', 'qwen', 'openai', 'minimax', 'deepseek', 'google', 'moonshot ai']:
        if 'choices' in response_body and len(response_body['choices']) > 0:
            choice = response_body['choices'][0]
            if 'message' in choice:
                if 'content' in choice['message']:
                    content = choice['message']['content']
                    # Handle both string and list content
                    if isinstance(content, str):
                        return content
                    elif isinstance(content, list) and len(content) > 0:
                        # Extract text from content array
                        text_parts = []
                        for item in content:
                            if isinstance(item, dict):
                                if 'text' in item:
                                    text_parts.append(item['text'])
                                elif 'content' in item:
                                    text_parts.append(item['content'])
                            elif isinstance(item, str):
                                text_parts.append(item)
                        return '\n'.join(text_parts) if text_parts else None
            elif 'text' in choice:
                return choice['text']
        elif 'content' in response_body:
            if isinstance(response_body['content'], list) and len(response_body['content']) > 0:
                return response_body['content'][0].get('text', '')
            elif isinstance(response_body['content'], str):
                return response_body['content']
    
    # Generic fallback
    if 'text' in response_body:
        return response_body['text']
    if 'output' in response_body:
        return str(response_body['output'])
    if 'content' in response_body:
        return str(response_body['content'])
    
    return None


def test_model_with_prompt(
    client,
    model_id: str,
    provider: str,
    use_case: str,
    prompt_info: Dict[str, Any],
    region: str
) -> Dict[str, Any]:
    """Test a model with a specific use case prompt."""
    prompt = prompt_info['prompt']
    use_case_name = prompt_info['name']
    
    start_time = time.time()
    
    try:
        # Create payload
        payload = create_generic_payload(prompt, model_id, max_tokens=500)
        
        # Invoke model
        response = client.invoke_model(
            modelId=model_id,
            body=json.dumps(payload),
            contentType="application/json",
            accept="application/json"
        )
        
        # Parse response
        response_body = json.loads(response['body'].read())
        elapsed_time = time.time() - start_time
        
        # Extract text
        text = extract_response_text(response_body, provider, model_id)
        
        if text:
            return {
                "success": True,
                "model_id": model_id,
                "provider": provider,
                "use_case": use_case,
                "use_case_name": use_case_name,
                "elapsed_time": elapsed_time,
                "input_prompt": prompt,
                "output_text": text,
                "output_preview": text[:500] + "..." if len(text) > 500 else text,
                "full_response": response_body,
                "api_endpoint": f"bedrock-runtime.invoke_model",
                "request_payload": payload,
            }
        else:
            return {
                "success": False,
                "model_id": model_id,
                "provider": provider,
                "use_case": use_case,
                "use_case_name": use_case_name,
                "elapsed_time": elapsed_time,
                "input_prompt": prompt,
                "error": "No text extracted from response",
                "full_response": response_body,
                "api_endpoint": f"bedrock-runtime.invoke_model",
                "request_payload": payload,
            }
            
    except ClientError as e:
        elapsed_time = time.time() - start_time
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        error_message = e.response.get('Error', {}).get('Message', str(e))
        
        # Check if model requires inference profile
        if 'inference profile' in error_message.lower() or 'on-demand throughput' in error_message.lower():
            return {
                "success": False,
                "model_id": model_id,
                "provider": provider,
                "use_case": use_case,
                "use_case_name": use_case_name,
                "elapsed_time": elapsed_time,
                "input_prompt": prompt,
                "error": error_message,
                "error_code": error_code,
                "requires_inference_profile": True,
                "api_endpoint": f"bedrock-runtime.invoke_model",
            }
        
        return {
            "success": False,
            "model_id": model_id,
            "provider": provider,
            "use_case": use_case,
            "use_case_name": use_case_name,
            "elapsed_time": elapsed_time,
            "input_prompt": prompt,
            "error": error_message,
            "error_code": error_code,
            "api_endpoint": f"bedrock-runtime.invoke_model",
        }
        
    except Exception as e:
        elapsed_time = time.time() - start_time
        return {
            "success": False,
            "model_id": model_id,
            "provider": provider,
            "use_case": use_case,
            "use_case_name": use_case_name,
            "elapsed_time": elapsed_time,
            "input_prompt": prompt,
            "error": str(e),
            "error_type": type(e).__name__,
            "api_endpoint": f"bedrock-runtime.invoke_model",
        }


def main():
    parser = argparse.ArgumentParser(description='Test all available Bedrock models with application use cases')
    parser.add_argument('--region', default='us-west-2', help='AWS region (default: us-west-2)')
    parser.add_argument('--output', help='Output JSON file for results')
    parser.add_argument('--use-case', choices=['all', 'supervisor', 'metadata', 'sql_generation', 'sql_authorization', 'visualization'],
                       default='all', help='Which use case to test (default: all)')
    parser.add_argument('--limit', type=int, help='Limit number of models to test (for quick testing)')
    args = parser.parse_args()
    
    region = args.region
    
    print("="*80)
    print("COMPREHENSIVE BEDROCK MODEL TESTING")
    print("="*80)
    print(f"Region: {region}")
    print(f"Use Case: {args.use_case}")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print()
    
    # Load available models
    print("Loading available models...")
    models = load_available_models(region)
    print(f"Found {len(models)} text-based models")
    
    if args.limit:
        models = models[:args.limit]
        print(f"Limited to {len(models)} models for testing")
    
    if not models:
        print("No models found!")
        sys.exit(1)
    
    # Initialize Bedrock Runtime client
    try:
        bedrock_runtime = boto3.client('bedrock-runtime', region_name=region)
        print("✓ Bedrock Runtime client initialized\n")
    except Exception as e:
        print(f"✗ Failed to initialize Bedrock Runtime client: {e}")
        sys.exit(1)
    
    # Determine which use cases to test
    use_cases_to_test = []
    if args.use_case == 'all':
        use_cases_to_test = list(TEST_PROMPTS.keys())
    else:
        use_cases_to_test = [args.use_case]
    
    print(f"Testing {len(models)} models with {len(use_cases_to_test)} use case(s)")
    print("="*80)
    print()
    
    # Test all models
    all_results = []
    successful_tests = 0
    failed_tests = 0
    
    for i, model in enumerate(models, 1):
        model_id = model['modelId']
        provider = model['provider']
        model_name = model['modelName']
        
        print(f"[{i}/{len(models)}] Testing: {model_id}")
        print(f"  Provider: {provider}, Name: {model_name}")
        
        for use_case in use_cases_to_test:
            prompt_info = TEST_PROMPTS[use_case]
            result = test_model_with_prompt(
                bedrock_runtime,
                model_id,
                provider,
                use_case,
                prompt_info,
                region
            )
            
            all_results.append(result)
            
            if result['success']:
                successful_tests += 1
                print(f"    ✓ {prompt_info['name']}: {result['elapsed_time']:.2f}s")
            else:
                failed_tests += 1
                error = result.get('error', 'Unknown error')
                error_code = result.get('error_code', '')
                if error_code:
                    print(f"    ✗ {prompt_info['name']}: [{error_code}] {error[:60]}")
                else:
                    print(f"    ✗ {prompt_info['name']}: {error[:60]}")
            
            time.sleep(0.2)  # Small delay between requests
        
        print()
    
    # Generate summary
    print("="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"Total tests: {len(all_results)}")
    print(f"✓ Successful: {successful_tests}")
    print(f"✗ Failed: {failed_tests}")
    print(f"Success rate: {successful_tests/len(all_results)*100:.1f}%")
    
    # Group results by provider
    by_provider = defaultdict(lambda: {'success': 0, 'failed': 0})
    for result in all_results:
        provider = result['provider']
        if result['success']:
            by_provider[provider]['success'] += 1
        else:
            by_provider[provider]['failed'] += 1
    
    print("\nResults by Provider:")
    for provider, counts in sorted(by_provider.items()):
        total = counts['success'] + counts['failed']
        print(f"  {provider}: {counts['success']}/{total} successful")
    
    # Save results
    output_data = {
        "timestamp": datetime.now().isoformat(),
        "region": region,
        "use_cases_tested": use_cases_to_test,
        "total_tests": len(all_results),
        "successful_tests": successful_tests,
        "failed_tests": failed_tests,
        "results": all_results,
        "summary_by_provider": dict(by_provider),
    }
    
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(output_data, f, indent=2)
        print(f"\n✓ Results saved to: {args.output}")
    else:
        output_file = f"bedrock_model_test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w') as f:
            json.dump(output_data, f, indent=2)
        print(f"\n✓ Results saved to: {output_file}")
    
    return output_data


if __name__ == "__main__":
    try:
        result = main()
        sys.exit(0)
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
