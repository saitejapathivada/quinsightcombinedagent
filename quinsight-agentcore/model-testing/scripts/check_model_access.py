#!/usr/bin/env python3
"""
Check if a specific Bedrock model is accessible in your AWS account

Usage:
    python scripts/check_model_access.py [--model-id MODEL_ID] [--region REGION]
"""

import boto3
import sys
import argparse
from botocore.exceptions import ClientError


def check_model_access(model_id: str, region: str = "us-west-2") -> dict:
    """Check if a specific model is accessible."""
    result = {
        "model_id": model_id,
        "region": region,
        "available": False,
        "accessible": False,
        "error": None,
        "details": {}
    }
    
    try:
        # First, check if model is in the list of available models
        bedrock_client = boto3.client('bedrock', region_name=region)
        
        print(f"Checking access to model: {model_id}")
        print(f"Region: {region}\n")
        
        # List all foundation models
        try:
            response = bedrock_client.list_foundation_models()
            model_summaries = response.get('modelSummaries', [])
            
            # Check if model is in the list
            model_found = None
            for model in model_summaries:
                if model.get('modelId') == model_id:
                    model_found = model
                    break
            
            if model_found:
                result["available"] = True
                result["details"] = {
                    "modelName": model_found.get('modelName'),
                    "providerName": model_found.get('providerName'),
                    "inputModalities": model_found.get('inputModalities', []),
                    "outputModalities": model_found.get('outputModalities', []),
                    "inferenceTypesSupported": model_found.get('inferenceTypesSupported', []),
                }
                print(f"✓ Model found in available models list")
                print(f"  Name: {model_found.get('modelName')}")
                print(f"  Provider: {model_found.get('providerName')}")
                
                # Check inference types supported
                inference_types = model_found.get('inferenceTypesSupported', [])
                if inference_types:
                    print(f"  Inference types: {', '.join(inference_types)}")
                    if 'ON_DEMAND' not in inference_types:
                        print(f"  ⚠ On-demand not supported - requires inference profile")
                
                # Try to get detailed model information
                try:
                    model_details = bedrock_client.get_foundation_model(modelIdentifier=model_id)
                    if model_details:
                        print(f"  Model details retrieved")
                        # Check for inference profile information
                        if 'inferenceProfileSummaries' in model_details:
                            profiles = model_details['inferenceProfileSummaries']
                            if profiles:
                                print(f"  Found {len(profiles)} inference profile(s):")
                                for profile in profiles:
                                    profile_id = profile.get('inferenceProfileId', 'Unknown')
                                    print(f"    - {profile_id}")
                                    result["inference_profiles"] = [p.get('inferenceProfileId') for p in profiles]
                except Exception as e:
                    # get_foundation_model might not be available or might require different permissions
                    pass
            else:
                print(f"✗ Model NOT found in available models list")
                print(f"  This means the model is not available in your AWS account/region")
                result["error"] = "Model not found in available models"
                return result
        
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            if error_code == 'AccessDeniedException':
                print(f"⚠ Cannot list models (missing ListFoundationModels permission)")
                print(f"  Will try to check access via direct invocation test...")
            else:
                result["error"] = f"Cannot list models: {error_code}"
                print(f"✗ Error listing models: {e}")
                return result
        
        # Try to actually invoke the model to verify access
        print(f"\nTesting model invocation access...")
        try:
            bedrock_runtime = boto3.client('bedrock-runtime', region_name=region)
            
            # Try a minimal invocation based on provider
            provider = result["details"].get("providerName", "").lower()
            
            if "qwen" in provider or "qwen" in model_id.lower():
                # Qwen models use Converse API
                try:
                    response = bedrock_runtime.converse(
                        modelId=model_id,
                        messages=[
                            {
                                "role": "user",
                                "content": [{"text": "Hello"}]
                            }
                        ],
                        inferenceConfig={"maxTokens": 10}
                    )
                    result["accessible"] = True
                    print(f"✓ Model is accessible (invocation test successful)")
                except ClientError as e:
                    error_code = e.response.get('Error', {}).get('Code', 'Unknown')
                    error_message = e.response.get('Error', {}).get('Message', '')
                    result["error"] = f"{error_code}: {error_message}"
                    print(f"✗ Model invocation failed: {error_code}")
                    print(f"  {error_message}")
            elif "meta" in provider or "llama" in model_id.lower():
                # Meta/Llama models use invoke_model with specific payload format
                import json
                payload = {
                    "prompt": "Hello",
                    "max_tokens": 10,
                    "temperature": 0.7
                }
                
                # Try direct model ID first
                try:
                    response = bedrock_runtime.invoke_model(
                        modelId=model_id,
                        contentType="application/json",
                        accept="application/json",
                        body=json.dumps(payload)
                    )
                    result["accessible"] = True
                    print(f"✓ Model is accessible (invocation test successful)")
                except ClientError as e:
                    error_code = e.response.get('Error', {}).get('Code', 'Unknown')
                    error_message = e.response.get('Error', {}).get('Message', '')
                    result["requires_inference_profile"] = "inference profile" in error_message.lower() or "ValidationException" == error_code
                    
                    if result.get("requires_inference_profile"):
                        print(f"✗ Direct model invocation failed: {error_code}")
                        print(f"  {error_message}")
                        print(f"  ⚠ This model requires an inference profile (not on-demand)")
                        print(f"\n  Trying inference profile formats...")
                        
                        # Try inference profile formats
                        # Based on AWS docs: global cross-region inference uses format: global.<MODEL_ID>
                        inference_profile_variants = [
                            f"global.{model_id}",  # Global cross-region inference format (per AWS docs)
                            f"us/global/{model_id}",
                            f"us-east-1/{model_id}",
                            f"us-west-2/{model_id}",
                            f"global/{model_id}",
                        ]
                        
                        profile_found = False
                        for profile_id in inference_profile_variants:
                            try:
                                print(f"    Trying: {profile_id}")
                                response = bedrock_runtime.invoke_model(
                                    modelId=profile_id,
                                    contentType="application/json",
                                    accept="application/json",
                                    body=json.dumps(payload)
                                )
                                result["accessible"] = True
                                result["inference_profile_id"] = profile_id
                                result["error"] = None
                                print(f"  ✓ Success with inference profile: {profile_id}")
                                profile_found = True
                                break
                            except ClientError as profile_e:
                                # Continue to next variant
                                pass
                        
                        # Try with us-global region endpoint
                        if not profile_found:
                            print(f"    Trying us-global region endpoint...")
                            try:
                                bedrock_runtime_global = boto3.client('bedrock-runtime', region_name='us-global')
                                response = bedrock_runtime_global.invoke_model(
                                    modelId=model_id,
                                    contentType="application/json",
                                    accept="application/json",
                                    body=json.dumps(payload)
                                )
                                result["accessible"] = True
                                result["inference_profile_id"] = f"{model_id} (us-global region)"
                                result["error"] = None
                                print(f"  ✓ Success with us-global region endpoint")
                                profile_found = True
                            except Exception as global_e:
                                # Try with us/global prefix on us-global endpoint
                                try:
                                    print(f"    Trying us/global prefix with us-global endpoint...")
                                    response = bedrock_runtime_global.invoke_model(
                                        modelId=f"us/global/{model_id}",
                                        contentType="application/json",
                                        accept="application/json",
                                        body=json.dumps(payload)
                                    )
                                    result["accessible"] = True
                                    result["inference_profile_id"] = f"us/global/{model_id} (us-global region)"
                                    result["error"] = None
                                    print(f"  ✓ Success with us/global/{model_id} on us-global endpoint")
                                    profile_found = True
                                except Exception:
                                    pass
                        
                        if not profile_found:
                            result["error"] = f"{error_code}: {error_message}"
                            print(f"  ✗ No working inference profile found")
                    else:
                        result["error"] = f"{error_code}: {error_message}"
                        print(f"✗ Model invocation failed: {error_code}")
                        print(f"  {error_message}")
            else:
                # For other providers, try standard invoke_model
                # This is a simplified check - you may need provider-specific payloads
                print(f"  (Skipping invocation test for {provider} - may need provider-specific payload)")
                result["accessible"] = None  # Unknown
        
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_message = e.response.get('Error', {}).get('Message', '')
            result["error"] = f"{error_code}: {error_message}"
            print(f"✗ Cannot invoke model: {error_code}")
            print(f"  {error_message}")
        except Exception as e:
            result["error"] = str(e)
            print(f"✗ Unexpected error during invocation test: {e}")
    
    except Exception as e:
        result["error"] = str(e)
        print(f"✗ Unexpected error: {e}")
    
    return result


def main():
    parser = argparse.ArgumentParser(description='Check if a Bedrock model is accessible')
    parser.add_argument('--model-id', default='qwen.qwen3-32b-v1:0', 
                       help='Model ID to check (default: qwen.qwen3-32b-v1:0)')
    parser.add_argument('--region', default='us-west-2', 
                       help='AWS region (default: us-west-2)')
    args = parser.parse_args()
    
    print("="*80)
    print("BEDROCK MODEL ACCESS CHECK")
    print("="*80)
    print()
    
    result = check_model_access(args.model_id, args.region)
    
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    print(f"Model ID: {result['model_id']}")
    print(f"Region: {result['region']}")
    print(f"Available in list: {'✓ Yes' if result['available'] else '✗ No'}")
    if result['accessible'] is not None:
        print(f"Invocation access: {'✓ Yes' if result['accessible'] else '✗ No'}")
    if result.get('inference_profile_id'):
        print(f"✓ Working inference profile: {result['inference_profile_id']}")
    if result.get('requires_inference_profile') and not result.get('inference_profile_id'):
        print(f"⚠ Requires inference profile: Yes (cannot use on-demand)")
    if result['error']:
        print(f"Error: {result['error']}")
    
    if result['available'] and (result['accessible'] or result['accessible'] is None):
        if result.get('inference_profile_id'):
            print(f"\n✓ Model is accessible via inference profile: {result['inference_profile_id']}")
            sys.exit(0)
        elif result.get('requires_inference_profile'):
            print("\n⚠ Model is available but requires an inference profile (not on-demand)")
            sys.exit(0)
        else:
            print("\n✓ Model appears to be accessible")
            sys.exit(0)
    else:
        print("\n✗ Model is NOT accessible")
        sys.exit(1)


if __name__ == "__main__":
    main()

