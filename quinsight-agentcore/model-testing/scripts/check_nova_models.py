#!/usr/bin/env python3
"""
Check access to all Amazon Nova models

Usage:
    python scripts/check_nova_models.py [--region us-west-2]
"""

import boto3
import json
import sys
import argparse
from botocore.exceptions import ClientError


def check_model_access(model_id: str, region: str, use_inference_profile: bool = False):
    """Check if a model is accessible."""
    try:
        bedrock_runtime = boto3.client('bedrock-runtime', region_name=region)
        
        # Try Converse API first (works for most modern models)
        try:
            response = bedrock_runtime.converse(
                modelId=model_id,
                messages=[{
                    "role": "user",
                    "content": [{"text": "Hello"}]
                }],
                inferenceConfig={"maxTokens": 10}
            )
            return {"accessible": True, "method": "converse", "error": None}
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_message = e.response.get('Error', {}).get('Message', '')
            
            # If Converse fails, try invoke_model with Amazon format
            if error_code in ['ValidationException', 'AccessDeniedException']:
                try:
                    payload = {
                        "messages": [
                            {
                                "role": "user",
                                "content": [{"text": "Hello"}]
                            }
                        ],
                        "inferenceConfig": {
                            "maxTokens": 10
                        }
                    }
                    response = bedrock_runtime.invoke_model(
                        modelId=model_id,
                        contentType="application/json",
                        accept="application/json",
                        body=json.dumps(payload)
                    )
                    return {"accessible": True, "method": "invoke_model", "error": None}
                except ClientError as e2:
                    return {
                        "accessible": False,
                        "method": None,
                        "error": f"{e2.response.get('Error', {}).get('Code', 'Unknown')}: {e2.response.get('Error', {}).get('Message', '')}"
                    }
            else:
                return {
                    "accessible": False,
                    "method": None,
                    "error": f"{error_code}: {error_message}"
                }
    except Exception as e:
        return {"accessible": False, "method": None, "error": str(e)}


def get_all_nova_models(region: str):
    """Get all Nova models from foundation models list."""
    try:
        bedrock_client = boto3.client('bedrock', region_name=region)
        response = bedrock_client.list_foundation_models()
        
        nova_models = []
        for model in response.get('modelSummaries', []):
            model_id = model.get('modelId', '')
            if 'nova' in model_id.lower():
                nova_models.append({
                    'modelId': model_id,
                    'modelName': model.get('modelName', ''),
                    'providerName': model.get('providerName', ''),
                    'inferenceTypesSupported': model.get('inferenceTypesSupported', []),
                })
        return nova_models
    except Exception as e:
        print(f"Error listing models: {e}")
        return []


def get_nova_inference_profiles(region: str):
    """Get all Nova inference profiles."""
    try:
        bedrock_client = boto3.client('bedrock', region_name=region)
        response = bedrock_client.list_inference_profiles()
        
        nova_profiles = []
        for profile in response.get('inferenceProfileSummaries', []):
            profile_id = profile.get('inferenceProfileId', '')
            if 'nova' in profile_id.lower():
                nova_profiles.append({
                    'inferenceProfileId': profile_id,
                    'inferenceProfileName': profile.get('inferenceProfileName', ''),
                    'status': profile.get('status', 'Unknown'),
                })
        return nova_profiles
    except Exception as e:
        print(f"Error listing inference profiles: {e}")
        return []


def main():
    parser = argparse.ArgumentParser(description='Check access to all Amazon Nova models')
    parser.add_argument('--region', default='us-west-2', help='AWS region (default: us-west-2)')
    args = parser.parse_args()
    
    print("="*80)
    print("AMAZON NOVA MODELS - COMPREHENSIVE ACCESS CHECK")
    print("="*80)
    print(f"Region: {args.region}\n")
    
    # Get all Nova models
    print("Fetching Nova foundation models...")
    nova_models = get_all_nova_models(args.region)
    print(f"Found {len(nova_models)} Nova foundation model(s)\n")
    
    # Get all Nova inference profiles
    print("Fetching Nova inference profiles...")
    nova_profiles = get_nova_inference_profiles(args.region)
    print(f"Found {len(nova_profiles)} Nova inference profile(s)\n")
    
    print("="*80)
    print("NOVA FOUNDATION MODELS")
    print("="*80)
    
    results = []
    for model in nova_models:
        model_id = model['modelId']
        model_name = model['modelName']
        inference_types = model.get('inferenceTypesSupported', [])
        
        print(f"\n📦 {model_name}")
        print(f"   Model ID: {model_id}")
        print(f"   Inference Types: {', '.join(inference_types) if inference_types else 'Unknown'}")
        
        # Check if on-demand is supported
        if 'ON_DEMAND' in inference_types:
            print(f"   ✓ On-demand supported")
            result = check_model_access(model_id, args.region)
            if result['accessible']:
                print(f"   ✓ Accessible via {result['method']}")
            else:
                print(f"   ✗ Not accessible: {result['error']}")
        else:
            print(f"   ⚠ On-demand NOT supported (requires inference profile)")
        
        # Check for matching inference profile
        matching_profile = None
        for profile in nova_profiles:
            # Extract base model ID from profile ID (remove us./global. prefix)
            profile_base = profile['inferenceProfileId'].replace('us.', '').replace('global.', '')
            if model_id == profile_base or model_id.startswith(profile_base.split(':')[0]):
                matching_profile = profile
                break
        
        if matching_profile:
            print(f"   ✓ Inference Profile: {matching_profile['inferenceProfileId']} ({matching_profile['status']})")
            # Test inference profile access
            profile_result = check_model_access(matching_profile['inferenceProfileId'], args.region, use_inference_profile=True)
            if profile_result['accessible']:
                print(f"   ✓ Inference profile accessible via {profile_result['method']}")
            else:
                print(f"   ✗ Inference profile not accessible: {profile_result['error']}")
        else:
            print(f"   ⚠ No inference profile found")
        
        results.append({
            'model': model,
            'matching_profile': matching_profile,
            'direct_access': result if 'ON_DEMAND' in inference_types else None,
            'profile_access': profile_result if matching_profile else None
        })
    
    print("\n" + "="*80)
    print("NOVA INFERENCE PROFILES")
    print("="*80)
    
    for profile in nova_profiles:
        print(f"\n🔧 {profile['inferenceProfileName']}")
        print(f"   Profile ID: {profile['inferenceProfileId']}")
        print(f"   Status: {profile['status']}")
        
        # Test access
        profile_result = check_model_access(profile['inferenceProfileId'], args.region, use_inference_profile=True)
        if profile_result['accessible']:
            print(f"   ✓ Accessible via {profile_result['method']}")
        else:
            print(f"   ✗ Not accessible: {profile_result['error']}")
    
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    print(f"Total Nova foundation models: {len(nova_models)}")
    print(f"Total Nova inference profiles: {len(nova_profiles)}")
    
    accessible_models = sum(1 for r in results if (r['direct_access'] and r['direct_access']['accessible']) or (r['profile_access'] and r['profile_access']['accessible']))
    print(f"Accessible Nova models: {accessible_models}/{len(nova_models)}")
    
    print("\n" + "="*80)
    print("RECOMMENDATIONS")
    print("="*80)
    print("\nFor models requiring inference profiles, use the inference profile ID in your code:")
    for profile in nova_profiles:
        if profile['status'] == 'ACTIVE':
            print(f"  • {profile['inferenceProfileId']} - {profile['inferenceProfileName']}")


if __name__ == "__main__":
    main()



