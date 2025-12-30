#!/usr/bin/env python3
"""
CDK App V12 - Quinstreet Supervisor with FAQ (Testing)

Deploys three stacks with V12 suffix for testing:
1. AgentCoreInfraV12 - CodeBuild pipeline for Docker image (ECR) (V12)
2. AgentCoreRuntimeV12 - Supervisor Agent + FAQ Lambda + DynamoDB (V12)
3. APIV12 - Standalone REST APIs for frontend (V12)

This app is for testing without affecting production stacks.
Based on: https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp
"""

import sys
from pathlib import Path

# Ensure cdk directory is on sys.path
sys.path.insert(0, str(Path(__file__).parent))

import aws_cdk as cdk
from stacks.infra_stack_v12 import AgentCoreInfraStackV12
from stacks.runtime_stack_v12 import AgentCoreRuntimeStackV12
from stacks.api_stack_v12 import QuinstreetAPIStackV12

# Environment
# Get account ID from AWS credentials
import subprocess
account_id = subprocess.check_output(['aws', 'sts', 'get-caller-identity', '--query', 'Account', '--output', 'text']).decode('utf-8').strip()
env = cdk.Environment(account=account_id, region='us-west-2')

app = cdk.App()

# Stack 1: Infrastructure V12 (CodeBuild pipeline for Docker image)
infra_stack_v12 = AgentCoreInfraStackV12(
    app,
    "QuinstreetAgentCoreInfraV12",
    env=env,
    description="Quinstreet Supervisor - Infrastructure Stack V12 (CodeBuild, ECR) - Testing"
)

# Stack 2: Runtime V12 (Supervisor Agent + FAQ Lambda + DynamoDB)
runtime_stack_v12 = AgentCoreRuntimeStackV12(
    app,
    "QuinstreetAgentCoreRuntimeV12",
    ecr_repository=infra_stack_v12.ecr_repository,
    env=env,
    description="Quinstreet Supervisor - Runtime Stack V12 (AgentCore, Lambda, DynamoDB) - Testing"
)

# Add dependency
runtime_stack_v12.add_dependency(infra_stack_v12)

# Stack 3: API Gateway V12 for standalone REST APIs
api_stack_v12 = QuinstreetAPIStackV12(
    app,
    "QuinstreetAPIV12",
    faq_table_name=runtime_stack_v12.faq_table.table_name,  # Get table name from Runtime stack V12
    saved_queries_table_name=runtime_stack_v12.saved_queries_table.table_name,  # Get table name from Runtime stack V12
    recent_queries_table_name=runtime_stack_v12.recent_queries_table.table_name,  # Get table name from Runtime stack V12
    env=env,
    description="Quinstreet Analytics - API Gateway V12 for standalone REST APIs - Testing"
)

# Add dependency on Runtime stack V12
api_stack_v12.add_dependency(runtime_stack_v12)

app.synth()

