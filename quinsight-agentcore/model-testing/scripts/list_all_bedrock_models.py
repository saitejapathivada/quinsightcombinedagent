#!/usr/bin/env python3
"""
List all available Bedrock foundation models in the AWS account

Usage:
    python scripts/list_all_bedrock_models.py [--region us-west-2]
"""

import boto3
import json
import sys
import argparse
from botocore.exceptions import ClientError
from collections import defaultdict


def list_all_models(region: str) -> dict:
    """List all available Bedrock foundation models."""
    try:
        bedrock_client = boto3.client('bedrock', region_name=region)
        
        # List all foundation models
        response = bedrock_client.list_foundation_models()
        
        models_by_provider = defaultdict(list)
        all_models = []
        
        for model in response.get('modelSummaries', []):
            provider = model.get('providerName', 'Unknown')
            model_id = model.get('modelId', '')
            model_name = model.get('modelName', '')
            
            models_by_provider[provider].append({
                'modelId': model_id,
                'modelName': model_name,
                'inputModalities': model.get('inputModalities', []),
                'outputModalities': model.get('outputModalities', []),
                'inferenceTypesSupported': model.get('inferenceTypesSupported', []),
            })
            
            all_models.append({
                'provider': provider,
                'modelId': model_id,
                'modelName': model_name,
            })
        
        return {
            'by_provider': dict(models_by_provider),
            'all_models': all_models,
            'total': len(all_models)
        }
        
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        error_message = e.response.get('Error', {}).get('Message', str(e))
        print(f"Error listing models: [{error_code}] {error_message}")
        return None
    except Exception as e:
        print(f"Unexpected error: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(description='List all available Bedrock foundation models')
    parser.add_argument('--region', default='us-west-2', help='AWS region (default: us-west-2)')
    parser.add_argument('--output', help='Output file to save JSON results')
    args = parser.parse_args()
    
    region = args.region
    
    print("="*80)
    print("LISTING ALL AVAILABLE BEDROCK FOUNDATION MODELS")
    print("="*80)
    print(f"Region: {region}\n")
    
    models_data = list_all_models(region)
    
    if models_data is None:
        sys.exit(1)
    
    print(f"Total models found: {models_data['total']}\n")
    
    # Print by provider
    for provider, models in sorted(models_data['by_provider'].items()):
        print(f"\n{provider} ({len(models)} models):")
        print("-" * 80)
        for model in models:
            print(f"  • {model['modelId']}")
            print(f"    Name: {model['modelName']}")
            if model.get('inputModalities'):
                print(f"    Input: {', '.join(model['inputModalities'])}")
            if model.get('outputModalities'):
                print(f"    Output: {', '.join(model['outputModalities'])}")
            print()
    
    # Save to file if requested
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(models_data, f, indent=2)
        print(f"\n✓ Results saved to: {args.output}")
    
    # Print summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)
    for provider, models in sorted(models_data['by_provider'].items()):
        print(f"{provider}: {len(models)} models")
    
    return models_data


if __name__ == "__main__":
    result = main()
    if result:
        sys.exit(0)
    else:
        sys.exit(1)
