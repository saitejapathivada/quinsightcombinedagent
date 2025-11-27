#!/usr/bin/env python3
"""
CDK App - Quinstreet Supervisor with FAQ

Deploys three stacks:
1. AgentCoreInfra - CodeBuild pipeline for Docker image (ECR)
2. AgentCoreRuntime - Supervisor Agent + FAQ Lambda + DynamoDB
3. API - Standalone REST APIs for frontend (API Gateway)

Auth will be added later.
Based on: https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp
"""

import sys
from pathlib import Path

# Ensure cdk directory is on sys.path
sys.path.insert(0, str(Path(__file__).parent))

import aws_cdk as cdk
from stacks.infra_stack import AgentCoreInfraStack
from stacks.runtime_stack import AgentCoreRuntimeStack
from stacks.api_stack import QuinstreetAPIStack

# Environment
# Get account ID from AWS credentials
import subprocess
account_id = subprocess.check_output(['aws', 'sts', 'get-caller-identity', '--query', 'Account', '--output', 'text']).decode('utf-8').strip()
env = cdk.Environment(account=account_id, region='us-west-2')

app = cdk.App()

# Stack 1: Infrastructure (CodeBuild pipeline for Docker image)
infra_stack = AgentCoreInfraStack(
    app,
    "QuinstreetAgentCoreInfra",
    env=env,
    description="Quinstreet Supervisor - Infrastructure Stack (CodeBuild, ECR)"
)

# Stack 2: Runtime (Supervisor Agent + FAQ Lambda + DynamoDB)
runtime_stack = AgentCoreRuntimeStack(
    app,
    "QuinstreetAgentCoreRuntime",
    ecr_repository=infra_stack.ecr_repository,
    env=env,
    description="Quinstreet Supervisor - Runtime Stack (AgentCore, Lambda, DynamoDB)"
)

# Add dependency
runtime_stack.add_dependency(infra_stack)

# Note: To deploy V2, V3, or V4 as separate stacks, use:
#   cdk deploy --app app_v2.py QuinstreetAgentCoreRuntimeV2
#   cdk deploy --app app_v3.py QuinstreetAgentCoreRuntimeV3
#   cdk deploy --app app_v4.py QuinstreetAgentCoreRuntimeV4

# Stack 3: API Gateway for standalone REST APIs
api_stack = QuinstreetAPIStack(
    app,
    "QuinstreetAPI",
    faq_table_name=runtime_stack.faq_table.table_name,  # Get table name from Runtime stack
    env=env,
    description="Quinstreet Analytics - API Gateway for standalone REST APIs"
)

# Add dependency on Runtime stack (to ensure DynamoDB table exists)
api_stack.add_dependency(runtime_stack)

app.synth()
