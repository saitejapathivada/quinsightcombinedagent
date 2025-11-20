#!/usr/bin/env python3
"""
Verification Script for AgentCore Runtime Deployment

This script verifies that the runtime is using the correct Docker image
and model configuration.

Usage:
    python scripts/verify_runtime.py
"""
import boto3
import json
import sys
from datetime import datetime

print("=" * 80)
print("AgentCore Runtime Verification")
print("=" * 80)

# Get AWS credentials
session = boto3.Session()
credentials = session.get_credentials()

if not credentials:
    print("ERROR: No AWS credentials found. Please configure AWS credentials.")
    sys.exit(1)

region = 'us-west-2'
cf_client = boto3.client('cloudformation', region_name=region)
logs_client = boto3.client('logs', region_name=region)
ecr_client = boto3.client('ecr', region_name=region)

# Get runtime ARN from CloudFormation
try:
    stack_name = 'QuinstreetAgentCoreRuntime'
    response = cf_client.describe_stacks(StackName=stack_name)
    outputs = response['Stacks'][0]['Outputs']
    
    runtime_arn = None
    runtime_id = None
    image_uri = None
    
    for output in outputs:
        if output['OutputKey'] == 'AgentCoreRuntimeArn':
            runtime_arn = output['OutputValue']
            # Extract runtime ID from ARN
            runtime_id = runtime_arn.split('/')[-1]
        elif output['OutputKey'] == 'ECRImageUri':
            image_uri = output['OutputValue']
    
    if not runtime_arn:
        print("ERROR: Supervisor Agent Runtime ARN not found in stack outputs.")
        sys.exit(1)
        
    print(f"\n[INFO] Found Runtime:")
    print(f"  Runtime ID: {runtime_id}")
    print(f"  Runtime ARN: {runtime_arn}")
    if image_uri:
        print(f"  Expected Image URI: {image_uri}")
    
except Exception as e:
    print(f"ERROR: Failed to get runtime info: {e}")
    sys.exit(1)

# Extract repository name and tag from image URI
if image_uri:
    repo_and_tag = image_uri.split('/')[-1]  # e.g., "quinstreet-supervisor-agent:latest" or "repo:hash"
    if ':' in repo_and_tag:
        repo_name, image_tag = repo_and_tag.split(':', 1)
    else:
        repo_name = repo_and_tag
        image_tag = 'latest'
    
    print(f"\n[INFO] Checking ECR Image:")
    print(f"  Repository: {repo_name}")
    print(f"  Expected Tag: {image_tag}")
    
    # Check ECR image
    try:
        if image_tag and image_tag != 'latest':
            # Check specific tag
            ecr_response = ecr_client.describe_images(
                repositoryName=repo_name,
                imageIds=[{'imageTag': image_tag}]
            )
        else:
            # Check latest tag or all images
            ecr_response = ecr_client.describe_images(
                repositoryName=repo_name,
                imageIds=[{'imageTag': 'latest'}]
            )
        
        if ecr_response['imageDetails']:
            latest_image = ecr_response['imageDetails'][0]
            pushed_at = latest_image['imagePushedAt']
            image_digest = latest_image['imageDigest']
            tags = latest_image.get('imageTags', [])
            
            print(f"  Image Found: YES")
            print(f"  Pushed At: {pushed_at}")
            print(f"  Digest: {image_digest[:20]}...")
            print(f"  Tags: {', '.join(tags)}")
        else:
            print(f"  Image NOT Found: NO")
    except Exception as e:
        print(f"  Warning: Could not check ECR image: {e}")

# Check runtime logs for model ID
print(f"\n[INFO] Checking Runtime Logs for Model ID...")
log_group_name = f"/aws/bedrock-agentcore/runtimes/{runtime_id}"

try:
    # Get recent log streams
    streams_response = logs_client.describe_log_streams(
        logGroupName=log_group_name,
        orderBy='LastEventTime',
        descending=True,
        limit=5
    )
    
    if not streams_response['logStreams']:
        print(f"  [ERROR] No log streams found in {log_group_name}")
        print(f"     This might mean the runtime hasn't started yet or logs aren't being written.")
    else:
        print(f"  Found {len(streams_response['logStreams'])} recent log stream(s)")
        
        # Check latest log stream for model ID
        latest_stream = streams_response['logStreams'][0]
        stream_name = latest_stream['logStreamName']
        
        print(f"\n  Checking latest stream: {stream_name}")
        
        # Get recent log events
        events_response = logs_client.get_log_events(
            logGroupName=log_group_name,
            logStreamName=stream_name,
            limit=100,
            startFromHead=False  # Get most recent first
        )
        
        events = events_response['events']
        model_found = False
        model_id = None
        
        # Search for model ID in logs
        for event in reversed(events):  # Search from oldest to newest
            message = event['message']
            
            # Look for model ID patterns
            if 'anthropic.claude-3-sonnet' in message or 'anthropic.claude-3-5-sonnet' in message:
                model_found = True
                # Extract model ID
                if '20240229-v1:0' in message:
                    model_id = 'anthropic.claude-3-sonnet-20240229-v1:0'
                    print(f"  [SUCCESS] Found CORRECT model ID: {model_id}")
                    print(f"     Message: {message[:100]}...")
                    break
                elif '20240620-v1:0' in message:
                    model_id = 'anthropic.claude-3-5-sonnet-20240620-v1:0'
                    print(f"  [WARNING] Found old model ID (Legacy): {model_id}")
                    print(f"     Message: {message[:100]}...")
                    break
                elif '20241022-v2:0' in message:
                    model_id = 'anthropic.claude-3-5-sonnet-20241022-v2:0'
                    print(f"  [WARNING] Found old model ID: {model_id}")
                    print(f"     Message: {message[:100]}...")
                    break
        
        if not model_found:
            print(f"  [WARNING] Could not find model ID in recent logs")
            print(f"     Showing last 5 log messages:")
            for event in events[-5:]:
                timestamp = datetime.fromtimestamp(event['timestamp'] / 1000).strftime('%Y-%m-%d %H:%M:%S')
                print(f"     [{timestamp}] {event['message'][:80]}")
        
except logs_client.exceptions.ResourceNotFoundException:
    print(f"  [ERROR] Log group not found: {log_group_name}")
    print(f"     The runtime might not have started logging yet.")
except Exception as e:
    print(f"  [WARNING] Error checking logs: {e}")

# Summary
print("\n" + "=" * 80)
print("Verification Summary")
print("=" * 80)
print("\nTo fully verify, check:")
print("1. Runtime logs show correct model ID (anthropic.claude-3-sonnet-20240229-v1:0)")
print("2. ECR image was pushed recently (within last deployment)")
print("3. Runtime responds without Marketplace errors")
print("\nNext steps:")
print("- If model ID is wrong: Redeploy the runtime stack")
print("- If logs are empty: Wait for runtime to start and check again")
print("- If image is old: CodeBuild might still be running")
print("=" * 80)

