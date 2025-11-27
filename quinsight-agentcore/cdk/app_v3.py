#!/usr/bin/env python3
"""
CDK App V3 - Quinstreet Supervisor with FAQ (Fast Enterprise Prompts)

Deploys three stacks:
1. AgentCoreInfra - CodeBuild pipeline for Docker image (ECR) - shared with v1/v2
2. AgentCoreRuntimeV3 - Supervisor Agent V3 + FAQ Lambda + DynamoDB (with PROMPT_VERSION=v3)
3. API - Standalone REST APIs for frontend (API Gateway) - shared with v1/v2

This version uses fast enterprise prompts (system_v3.md and thinking_instructions_v3.md).
Optimized for speed while maintaining quality - best of both worlds.
Based on: https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp
"""

import sys
from pathlib import Path

# Ensure cdk directory is on sys.path
sys.path.insert(0, str(Path(__file__).parent))

import aws_cdk as cdk
from stacks.infra_stack import AgentCoreInfraStack
from stacks.runtime_stack_v3 import AgentCoreRuntimeStackV3
from stacks.api_stack import QuinstreetAPIStack

# Environment
# Get account ID from AWS credentials
import subprocess
account_id = subprocess.check_output(['aws', 'sts', 'get-caller-identity', '--query', 'Account', '--output', 'text']).decode('utf-8').strip()
env = cdk.Environment(account=account_id, region='us-west-2')

app = cdk.App()

# Stack 1: Infrastructure (CodeBuild pipeline for Docker image) - shared with v1/v2
# Note: This uses the same infra stack as v1/v2, so if already deployed, 
# you can comment this out and import the existing stack
infra_stack = AgentCoreInfraStack(
    app,
    "QuinstreetAgentCoreInfra",
    env=env,
    description="Quinstreet Supervisor - Infrastructure Stack (CodeBuild, ECR) - Shared with V1/V2/V3"
)

# Stack 2: Runtime V3 (Supervisor Agent V3 + FAQ Lambda + DynamoDB)
# This uses PROMPT_VERSION=v3 environment variable to load fast enterprise prompts
runtime_stack_v3 = AgentCoreRuntimeStackV3(
    app,
    "QuinstreetAgentCoreRuntimeV3",
    ecr_repository=infra_stack.ecr_repository,
    env=env,
    description="Quinstreet Supervisor - Runtime Stack V3 (AgentCore with Fast Enterprise Prompts - Speed + Quality, Lambda, DynamoDB)"
)

# Add dependency
runtime_stack_v3.add_dependency(infra_stack)

# Stack 3: API Gateway for standalone REST APIs - shared with v1/v2
# Note: This uses the same FAQ table, so it can be shared
# If v1/v2 API stack is already deployed, you can comment this out
api_stack = QuinstreetAPIStack(
    app,
    "QuinstreetAPI",
    faq_table_name="quinstreet_FAQ",  # Use the shared table name
    env=env,
    description="Quinstreet Analytics - API Gateway for standalone REST APIs - Shared with V1/V2/V3"
)

app.synth()

