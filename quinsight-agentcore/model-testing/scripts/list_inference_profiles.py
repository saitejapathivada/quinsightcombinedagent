#!/usr/bin/env python3
"""
List all inference profiles in your AWS Bedrock account

Usage:
    python scripts/list_inference_profiles.py [--region us-west-2]
"""

import boto3
import json
import sys
import argparse
from botocore.exceptions import ClientError


def list_inference_profiles(region: str = "us-west-2") -> dict:
    """List all inference profiles in the account."""
    try:
        bedrock_client = boto3.client('bedrock', region_name=region)
        
        print(f"Checking for inference profiles in region: {region}\n")
        
        # Try to list inference profiles
        try:
            response = bedrock_client.list_inference_profiles()
            profiles = response.get('inferenceProfileSummaries', [])
            
            if not profiles:
                print("No inference profiles found in this region.")
                return {"profiles": [], "total": 0}
            
            print(f"Found {len(profiles)} inference profile(s):\n")
            
            profile_list = []
            for profile in profiles:
                profile_info = {
                    "inferenceProfileId": profile.get('inferenceProfileId', 'Unknown'),
                    "inferenceProfileName": profile.get('inferenceProfileName', 'Unknown'),
                    "inferenceProfileArn": profile.get('inferenceProfileArn', 'Unknown'),
                    "modelId": profile.get('modelId', 'Unknown'),
                    "status": profile.get('status', 'Unknown'),
                }
                profile_list.append(profile_info)
                
                print(f"  Profile ID: {profile_info['inferenceProfileId']}")
                print(f"  Name: {profile_info['inferenceProfileName']}")
                print(f"  Model ID: {profile_info['modelId']}")
                print(f"  Status: {profile_info['status']}")
                print(f"  ARN: {profile_info['inferenceProfileArn']}")
                print()
            
            return {
                "profiles": profile_list,
                "total": len(profiles)
            }
            
        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', 'Unknown')
            error_message = e.response.get('Error', {}).get('Message', '')
            
            if error_code == 'AccessDeniedException':
                print(f"✗ Access denied: Missing permission to list inference profiles")
                print(f"  Required permission: bedrock:ListInferenceProfiles")
                print(f"\n  You need to ask your AWS admin to:")
                print(f"  1. Grant you bedrock:ListInferenceProfiles permission, OR")
                print(f"  2. List inference profiles for you")
            elif error_code == 'ValidationException':
                print(f"✗ Validation error: {error_message}")
            else:
                print(f"✗ Error listing inference profiles: [{error_code}] {error_message}")
            
            return None
            
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return None


def check_model_inference_profile(model_id: str, region: str = "us-west-2"):
    """Check if there's an inference profile for a specific model."""
    print(f"\n{'='*80}")
    print(f"Checking for inference profiles for model: {model_id}")
    print(f"{'='*80}\n")
    
    profiles_data = list_inference_profiles(region)
    
    if profiles_data is None:
        return
    
    if profiles_data["total"] == 0:
        print(f"\n⚠ No inference profiles found for any model.")
        print(f"\nTo use {model_id}, you need to:")
        print(f"  1. Ask your AWS admin to create an inference profile")
        print(f"  2. The admin can create it via:")
        print(f"     - AWS Console: https://console.aws.amazon.com/bedrock/")
        print(f"     - AWS CLI: aws bedrock create-inference-profile ...")
        print(f"     - AWS SDK/API")
        print(f"\n  Once created, you can use the inference profile ID in your code")
        return
    
    # Check if any profile matches the model
    matching_profiles = [
        p for p in profiles_data["profiles"] 
        if model_id in p.get("modelId", "")
    ]
    
    if matching_profiles:
        print(f"\n✓ Found {len(matching_profiles)} inference profile(s) for {model_id}:")
        for profile in matching_profiles:
            print(f"\n  Profile ID: {profile['inferenceProfileId']}")
            print(f"  Name: {profile['inferenceProfileName']}")
            print(f"  Status: {profile['status']}")
            print(f"\n  You can use this in your code:")
            print(f"    model_id = \"{profile['inferenceProfileId']}\"")
    else:
        print(f"\n⚠ No inference profiles found specifically for {model_id}")
        print(f"\n  Available profiles are for other models:")
        for profile in profiles_data["profiles"]:
            print(f"    - {profile['inferenceProfileId']} (Model: {profile['modelId']})")
        print(f"\n  You need to ask your AWS admin to create an inference profile for {model_id}")


def main():
    parser = argparse.ArgumentParser(description='List inference profiles in AWS Bedrock')
    parser.add_argument('--region', default='us-west-2', 
                       help='AWS region (default: us-west-2)')
    parser.add_argument('--model-id', 
                       help='Check for inference profiles for a specific model ID')
    parser.add_argument('--output', 
                       help='Output file to save JSON results')
    args = parser.parse_args()
    
    print("="*80)
    print("LISTING AWS BEDROCK INFERENCE PROFILES")
    print("="*80)
    print()
    
    if args.model_id:
        check_model_inference_profile(args.model_id, args.region)
    else:
        profiles_data = list_inference_profiles(args.region)
        
        if profiles_data and args.output:
            with open(args.output, 'w') as f:
                json.dump(profiles_data, f, indent=2)
            print(f"\n✓ Results saved to: {args.output}")
    
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    print("\nInference profiles are AWS infrastructure resources that must be created")
    print("by an AWS administrator before your code can use them.")
    print("\nThis is NOT a code-level change - it requires AWS admin action.")
    print("\nOnce an inference profile exists, you simply use its ID in your code")
    print("instead of the model ID.")


if __name__ == "__main__":
    main()



