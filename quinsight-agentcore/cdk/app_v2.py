#!/usr/bin/env python3
"""
CDK App V2 - Quinstreet Supervisor with FAQ (V2)

Deploys three stacks with V2 naming:
1. AgentCoreInfraV2 - CodeBuild pipeline for Docker image (ECR)
2. AgentCoreRuntimeV2 - Supervisor Agent + FAQ Lambda + DynamoDB
3. APIV2 - Standalone REST APIs for frontend (API Gateway)

Based on: https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp
"""

import sys
from pathlib import Path

# Ensure cdk directory is on sys.path
sys.path.insert(0, str(Path(__file__).parent))

import aws_cdk as cdk
from stacks.infra_stack_v2 import AgentCoreInfraStackV2
from stacks.runtime_stack_v2 import AgentCoreRuntimeStackV2
from stacks.api_stack_v2 import QuinstreetAPIStackV2

# Environment
# Get account ID from AWS credentials
import subprocess
account_id = subprocess.check_output(['aws', 'sts', 'get-caller-identity', '--query', 'Account', '--output', 'text']).decode('utf-8').strip()
env = cdk.Environment(account=account_id, region='us-west-2')

app = cdk.App()

# Stack 1: Infrastructure (CodeBuild pipeline for Docker image) - V2
infra_stack = AgentCoreInfraStackV2(
    app,
    "QuinstreetAgentCoreInfraV2",
    env=env,
    description="Quinstreet Supervisor - Infrastructure Stack V2 (CodeBuild, ECR)"
)

# Stack 2: Runtime (Supervisor Agent + FAQ Lambda + DynamoDB) - V2
runtime_stack = AgentCoreRuntimeStackV2(
    app,
    "QuinstreetAgentCoreRuntimeV2",
    ecr_repository=infra_stack.ecr_repository,
    env=env,
    description="Quinstreet Supervisor - Runtime Stack V2 (AgentCore, Lambda, DynamoDB)"
)

# Add dependency
runtime_stack.add_dependency(infra_stack)

# Stack 3: API Gateway for standalone REST APIs - V2
api_stack = QuinstreetAPIStackV2(
    app,
    "QuinstreetAPIV2",
    faq_table_name=runtime_stack.faq_table.table_name,  # Get table name from Runtime stack
    env=env,
    description="Quinstreet Analytics - API Gateway V2 for standalone REST APIs"
)

# Add dependency on Runtime stack (to ensure DynamoDB table exists)
api_stack.add_dependency(runtime_stack)

app.synth()

