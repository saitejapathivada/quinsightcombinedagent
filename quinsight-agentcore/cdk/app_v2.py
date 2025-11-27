#!/usr/bin/env python3
"""
CDK App V2 - Quinstreet Supervisor with FAQ (Enhanced Prompts)

Deploys three stacks:
1. AgentCoreInfra - CodeBuild pipeline for Docker image (ECR) - shared with v1
2. AgentCoreRuntimeV2 - Supervisor Agent V2 + FAQ Lambda + DynamoDB (with PROMPT_VERSION=v2)
3. API - Standalone REST APIs for frontend (API Gateway) - shared with v1

This version uses enhanced prompts (system_v2.md and thinking_instructions_v2.md).
Auth will be added later.
Based on: https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp
"""

import sys
from pathlib import Path

# Ensure cdk directory is on sys.path
sys.path.insert(0, str(Path(__file__).parent))

import aws_cdk as cdk
from stacks.infra_stack import AgentCoreInfraStack
from stacks.runtime_stack_v2 import AgentCoreRuntimeStackV2
from stacks.api_stack import QuinstreetAPIStack

# Environment
# Get account ID from AWS credentials
import subprocess
account_id = subprocess.check_output(['aws', 'sts', 'get-caller-identity', '--query', 'Account', '--output', 'text']).decode('utf-8').strip()
env = cdk.Environment(account=account_id, region='us-west-2')

app = cdk.App()

# Stack 1: Infrastructure (CodeBuild pipeline for Docker image) - shared with v1
# Note: This uses the same infra stack as v1, so if v1 is already deployed, 
# you can comment this out and import the existing stack
infra_stack = AgentCoreInfraStack(
    app,
    "QuinstreetAgentCoreInfra",
    env=env,
    description="Quinstreet Supervisor - Infrastructure Stack (CodeBuild, ECR) - Shared with V1"
)

# Stack 2: Runtime V2 (Supervisor Agent V2 + FAQ Lambda + DynamoDB)
# This uses PROMPT_VERSION=v2 environment variable to load enhanced prompts
runtime_stack_v2 = AgentCoreRuntimeStackV2(
    app,
    "QuinstreetAgentCoreRuntimeV2",
    ecr_repository=infra_stack.ecr_repository,
    env=env,
    description="Quinstreet Supervisor - Runtime Stack V2 (AgentCore with Enhanced Prompts, Lambda, DynamoDB)"
)

# Add dependency
runtime_stack_v2.add_dependency(infra_stack)

# Stack 3: API Gateway for standalone REST APIs - shared with v1
# Note: This uses the same FAQ table, so it can be shared
# If v1 API stack is already deployed, you can comment this out
api_stack = QuinstreetAPIStack(
    app,
    "QuinstreetAPI",
    faq_table_name="quinstreet_FAQ",  # Use the shared table name
    env=env,
    description="Quinstreet Analytics - API Gateway for standalone REST APIs - Shared with V1"
)

# Add dependency on Runtime stack (to ensure DynamoDB table exists)
# Note: The table is created by v1 stack, so this dependency ensures v1 is deployed first
# If v1 is already deployed, you can remove this dependency
# api_stack.add_dependency(runtime_stack_v2)

app.synth()

