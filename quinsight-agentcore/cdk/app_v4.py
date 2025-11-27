#!/usr/bin/env python3
"""
CDK App V4 - Quinstreet Supervisor with FAQ (QueryExec + Grounding Payload Support)

Deploys three stacks with V4 suffix (completely separate from existing stacks):
1. QuinstreetAgentCoreInfraV4 - CodeBuild pipeline for Docker image (ECR)
2. QuinstreetAgentCoreRuntimeV4 - Supervisor Agent V4 + FAQ Lambda + DynamoDB (with QueryExec + Grounding Payload)
3. QuinstreetAPIV4 - Standalone REST APIs for frontend (API Gateway)

This version includes:
- QueryExec agent with grounding payload support
- Redshift environment variables configured
- Complete Non-FAQ path flow: Supervisor → QueryExec → Visualization
- Backward compatible with existing metadata_context/execution_context

Fresh V4 deployment - all stacks with V4 suffix for complete isolation
Based on: https://github.com/aws-samples/sample-amazon-bedrock-agentcore-fullstack-webapp
"""

import sys
from pathlib import Path

# Ensure cdk directory is on sys.path
sys.path.insert(0, str(Path(__file__).parent))

import aws_cdk as cdk
from stacks.infra_stack import AgentCoreInfraStack
from stacks.runtime_stack_v4 import AgentCoreRuntimeStackV4
from stacks.api_stack import QuinstreetAPIStack

# Environment
# Get account ID from AWS credentials
import subprocess
account_id = subprocess.check_output(['aws', 'sts', 'get-caller-identity', '--query', 'Account', '--output', 'text']).decode('utf-8').strip()
env = cdk.Environment(account=account_id, region='us-west-2')

app = cdk.App()

# Stack 1: Infrastructure V4 (CodeBuild pipeline for Docker image)
infra_stack_v4 = AgentCoreInfraStack(
    app,
    "QuinstreetAgentCoreInfraV4",
    env=env,
    description="Quinstreet Supervisor - Infrastructure Stack V4 (CodeBuild, ECR) - Fresh V4 Deployment"
)

# Stack 2: Runtime V4 (Supervisor Agent V4 + FAQ Lambda + DynamoDB)
# Fresh V4 deployment with QueryExec + Grounding Payload support
runtime_stack_v4 = AgentCoreRuntimeStackV4(
    app,
    "QuinstreetAgentCoreRuntimeV4",
    ecr_repository=infra_stack_v4.ecr_repository,
    env=env,
    description="Quinstreet Supervisor - Runtime Stack V4 (AgentCore, Lambda, DynamoDB, QueryExec + Grounding Payload)"
)

# Add dependency
runtime_stack_v4.add_dependency(infra_stack_v4)

# Stack 3: API Gateway V4 for standalone REST APIs
api_stack_v4 = QuinstreetAPIStack(
    app,
    "QuinstreetAPIV4",
    faq_table_name=runtime_stack_v4.faq_table.table_name,  # Get table name from Runtime stack
    env=env,
    description="Quinstreet Analytics - API Gateway V4 for standalone REST APIs - Fresh V4 Deployment"
)

# Add dependency on Runtime stack (to ensure DynamoDB table exists)
api_stack_v4.add_dependency(runtime_stack_v4)

app.synth()
