#!/usr/bin/env python3
"""
Thorough test script for ALL Bedrock models with improved response parsing

This script:
1. Tests all available models with all application use cases
2. Uses improved response parsing that handles all known formats
3. Provides detailed analysis of what works and what doesn't
4. Identifies parsing gaps and fixes them

Usage:
    python scripts/test_all_models_thorough.py [--region us-west-2] [--output results.json]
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
import re


# Import test prompts - need to define or import
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import from the other test script
try:
    from scripts.test_all_available_models import TEST_PROMPTS, load_available_models
except ImportError:
    # Fallback: define locally
    import boto3
    from typing import List, Dict, Any
    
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
                input_modalities = model.get('inputModalities', [])
                output_modalities = model.get('outputModalities', [])
                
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


def extract_text_comprehensive(response_body: Dict[str, Any], provider: str, model_id: str) -> Optional[str]:
    """
    Comprehensive text extraction that handles ALL known response formats.
    
    This function tries multiple extraction strategies to handle different
    model response formats, including edge cases.
    """
    provider_lower = provider.lower().replace(' ', '').replace('_', '')
    model_id_lower = model_id.lower()
    
    # Strategy 1: Chat completion format (most common for newer models)
    # Format: {"choices": [{"message": {"content": "text"}}]}
    if 'choices' in response_body and isinstance(response_body['choices'], list) and len(response_body['choices']) > 0:
        choice = response_body['choices'][0]
        
        # Try message.content
        if isinstance(choice, dict) and 'message' in choice:
            message = choice['message']
            if isinstance(message, dict) and 'content' in message:
                content = message['content']
                if isinstance(content, str) and content.strip():
                    return content
                elif isinstance(content, list):
                    # Handle list of content items
                    text_parts = []
                    for item in content:
                        if isinstance(item, str):
                            text_parts.append(item)
                        elif isinstance(item, dict):
                            if 'text' in item:
                                text_parts.append(item['text'])
                            elif 'content' in item:
                                text_parts.append(item['content'])
                    if text_parts:
                        return '\n'.join(text_parts)
        
        # Try direct text in choice
        if isinstance(choice, dict) and 'text' in choice:
            text = choice['text']
            if isinstance(text, str) and text.strip():
                return text
    
    # Strategy 2: Anthropic format
    # Format: {"content": [{"text": "..."}]} or {"content": "..."}
    if 'content' in response_body:
        content = response_body['content']
        if isinstance(content, list) and len(content) > 0:
            for item in content:
                if isinstance(item, dict) and 'text' in item:
                    text = item['text']
                    if isinstance(text, str) and text.strip():
                        return text
                elif isinstance(item, str) and item.strip():
                    return item
        elif isinstance(content, str) and content.strip():
            return content
    
    # Strategy 3: Mistral old format
    # Format: {"outputs": [{"text": "..."}]}
    if 'outputs' in response_body and isinstance(response_body['outputs'], list) and len(response_body['outputs']) > 0:
        output = response_body['outputs'][0]
        if isinstance(output, dict) and 'text' in output:
            text = output['text']
            if isinstance(text, str) and text.strip():
                return text
    
    # Strategy 4: Amazon Titan format
    # Format: {"results": [{"outputText": "..."}]} or {"outputText": "..."}
    if 'results' in response_body and isinstance(response_body['results'], list) and len(response_body['results']) > 0:
        result = response_body['results'][0]
        if isinstance(result, dict) and 'outputText' in result:
            text = result['outputText']
            if isinstance(text, str) and text.strip():
                return text
    
    if 'outputText' in response_body:
        text = response_body['outputText']
        if isinstance(text, str) and text.strip():
            return text
    
    # Strategy 5: Direct text fields
    for field in ['text', 'output', 'generation', 'response']:
        if field in response_body:
            value = response_body[field]
            if isinstance(value, str) and value.strip():
                return value
            elif isinstance(value, dict) and 'text' in value:
                text = value['text']
                if isinstance(text, str) and text.strip():
                    return text
    
    # Strategy 6: Cohere format
    # Format: {"generations": [{"text": "..."}]}
    if 'generations' in response_body and isinstance(response_body['generations'], list) and len(response_body['generations']) > 0:
        gen = response_body['generations'][0]
        if isinstance(gen, dict) and 'text' in gen:
            text = gen['text']
            if isinstance(text, str) and text.strip():
                return text
    
    # Strategy 7: AI21 format
    # Format: {"completions": [{"data": {"text": "..."}}]}
    if 'completions' in response_body and isinstance(response_body['completions'], list) and len(response_body['completions']) > 0:
        completion = response_body['completions'][0]
        if isinstance(completion, dict):
            data = completion.get('data', {})
            if isinstance(data, dict) and 'text' in data:
                text = data['text']
                if isinstance(text, str) and text.strip():
                    return text
    
    # Strategy 8: Meta Llama format
    # Format: {"generation": "..."}
    if 'generation' in response_body:
        text = response_body['generation']
        if isinstance(text, str) and text.strip():
            return text
    
    # Strategy 9: Deep recursive search (last resort)
    def find_text_recursive(obj, depth=0, max_depth=5):
        if depth > max_depth:
            return None
        if isinstance(obj, str) and len(obj.strip()) > 10:  # Only return substantial strings
            return obj
        elif isinstance(obj, dict):
            # Check common text fields first
            for key in ['text', 'content', 'outputText', 'output', 'generation', 'message']:
                if key in obj:
                    result = find_text_recursive(obj[key], depth + 1, max_depth)
                    if result:
                        return result
            # Then check all values
            for value in obj.values():
                result = find_text_recursive(value, depth + 1, max_depth)
                if result:
                    return result
        elif isinstance(obj, list):
            for item in obj:
                result = find_text_recursive(item, depth + 1, max_depth)
                if result:
                    return result
        return None
    
    found_text = find_text_recursive(response_body)
    if found_text:
        return found_text
    
    return None


def create_generic_payload(prompt: str, model_id: str, max_tokens: int = 500) -> Dict[str, Any]:
    """Create payload based on provider and model."""
    provider = model_id.split('.')[0] if '.' in model_id else 'unknown'
    
    if provider == 'anthropic':
        if 'claude-sonnet-4' in model_id or 'claude-haiku-4' in model_id or 'claude-opus-4' in model_id:
            return {
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
                "temperature": 0.7,
            }
        else:
            return {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}]
            }
    elif provider == 'mistral':
        if "mistral-large" in model_id or "magistral" in model_id or "ministral" in model_id:
            return {
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
                "temperature": 0.7,
            }
        else:
            return {
                "prompt": prompt,
                "max_tokens": max_tokens,
                "temperature": 0.7,
            }
    elif provider == 'amazon':
        return {
            "inputText": prompt,
            "textGenerationConfig": {
                "maxTokenCount": max_tokens,
                "temperature": 0.7,
                "topP": 0.9,
            }
        }
    else:
        return {
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": 0.7,
        }


def test_model_thorough(
    client,
    model_id: str,
    provider: str,
    use_case: str,
    prompt_info: Dict[str, Any],
    region: str
) -> Dict[str, Any]:
    """Test a model with improved parsing."""
    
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
        
        # Extract text with comprehensive parser
        text = extract_text_comprehensive(response_body, provider, model_id)
        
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
                "parsing_method": "comprehensive",
            }
        else:
            # Even if we can't extract text, save the response for analysis
            return {
                "success": False,
                "model_id": model_id,
                "provider": provider,
                "use_case": use_case,
                "use_case_name": use_case_name,
                "elapsed_time": elapsed_time,
                "input_prompt": prompt,
                "error": "No text extracted from response - response structure unknown",
                "full_response": response_body,
                "api_endpoint": f"bedrock-runtime.invoke_model",
                "request_payload": payload,
                "parsing_method": "comprehensive",
                "response_keys": list(response_body.keys()) if isinstance(response_body, dict) else str(type(response_body)),
            }
            
    except ClientError as e:
        elapsed_time = time.time() - start_time
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        error_message = e.response.get('Error', {}).get('Message', str(e))
        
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
            "requires_inference_profile": 'inference profile' in error_message.lower() or 'on-demand throughput' in error_message.lower(),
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
    parser = argparse.ArgumentParser(description='Thorough test of all Bedrock models with improved parsing')
    parser.add_argument('--region', default='us-west-2', help='AWS region')
    parser.add_argument('--output', default='thorough_model_test_results.json', help='Output JSON file')
    parser.add_argument('--use-case', choices=['all', 'supervisor', 'metadata', 'sql_generation', 'sql_authorization', 'visualization'],
                       default='all', help='Which use case to test')
    parser.add_argument('--limit', type=int, help='Limit number of models')
    parser.add_argument('--retest-failed', action='store_true', help='Retest only models that failed in previous test')
    args = parser.parse_args()
    
    region = args.region
    
    print("="*80)
    print("THOROUGH BEDROCK MODEL TESTING")
    print("="*80)
    print(f"Region: {region}")
    print(f"Use Case: {args.use_case}")
    print(f"Improved parsing: YES")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print()
    
    # Load models
    print("Loading available models...")
    models = load_available_models(region)
    print(f"Found {len(models)} text-based models")
    
    # Filter to failed models if requested
    if args.retest_failed:
        print("Loading previous test results to identify failed models...")
        try:
            with open('comprehensive_model_test_results.json', 'r') as f:
                prev_data = json.load(f)
            failed_models = set()
            for result in prev_data.get('results', []):
                if not result.get('success'):
                    failed_models.add(result['model_id'])
            models = [m for m in models if m['modelId'] in failed_models]
            print(f"Filtered to {len(models)} previously failed models")
        except FileNotFoundError:
            print("Previous test results not found, testing all models")
    
    if args.limit:
        models = models[:args.limit]
        print(f"Limited to {len(models)} models")
    
    if not models:
        print("No models to test!")
        sys.exit(1)
    
    # Initialize client
    try:
        bedrock_runtime = boto3.client('bedrock-runtime', region_name=region)
        print("✓ Bedrock Runtime client initialized\n")
    except Exception as e:
        print(f"✗ Failed to initialize client: {e}")
        sys.exit(1)
    
    # Determine use cases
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
            result = test_model_thorough(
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
            
            time.sleep(0.2)
        
        print()
    
    # Summary
    print("="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"Total tests: {len(all_results)}")
    print(f"✓ Successful: {successful_tests}")
    print(f"✗ Failed: {failed_tests}")
    print(f"Success rate: {successful_tests/len(all_results)*100:.1f}%")
    
    # Save results
    output_data = {
        "timestamp": datetime.now().isoformat(),
        "region": region,
        "use_cases_tested": use_cases_to_test,
        "total_tests": len(all_results),
        "successful_tests": successful_tests,
        "failed_tests": failed_tests,
        "parsing_method": "comprehensive",
        "results": all_results,
    }
    
    with open(args.output, 'w') as f:
        json.dump(output_data, f, indent=2)
    print(f"\n✓ Results saved to: {args.output}")
    
    # Compare with previous results if available
    try:
        with open('comprehensive_model_test_results.json', 'r') as f:
            prev_data = json.load(f)
        prev_success = prev_data.get('successful_tests', 0)
        improvement = successful_tests - prev_success
        if improvement > 0:
            print(f"\n🎉 Improvement: +{improvement} successful tests (was {prev_success}, now {successful_tests})")
        elif improvement < 0:
            print(f"\n⚠️  Regression: {improvement} tests (was {prev_success}, now {successful_tests})")
    except FileNotFoundError:
        pass
    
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
