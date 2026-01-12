#!/usr/bin/env python3
"""
CDK App V2 - Quinstreet Supervisor with FAQ (Model Optimization Testing)

Deploys three stacks with V2 suffix for testing model optimization:
1. AgentCoreInfraV2 - CodeBuild pipeline for Docker image (ECR) (V2)
2. AgentCoreRuntimeV2 - Supervisor Agent + FAQ Lambda + DynamoDB (V2)
3. APIV2 - Standalone REST APIs for frontend (V2)

This app is for testing model optimization without affecting production stacks.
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
from stacks.vpc_endpoints_stack_v2 import VpcEndpointsStackV2

# Environment
# Get account ID from AWS credentials
import subprocess
account_id = subprocess.check_output(['aws', 'sts', 'get-caller-identity', '--query', 'Account', '--output', 'text']).decode('utf-8').strip()
env = cdk.Environment(account=account_id, region='us-west-2')

app = cdk.App()

# Stack 0: VPC Endpoints V2 (AWS PrivateLink interface endpoints for AgentCore)
# NOTE: In shared VPCs, consumer accounts cannot create VPC endpoints without proper permissions.
# If this is a shared VPC, the VPC owner must create the endpoints, or skip this stack.
# Uncomment the following lines if you have permissions to create VPC endpoints:
#
# vpc_endpoints_stack_v2 = VpcEndpointsStackV2(
#     app,
#     "QuinstreetAgentCoreVPCEndpointsV2",
#     env=env,
#     description="VPC Endpoints for AgentCore Runtime V2 - AWS PrivateLink Interface Endpoints"
# )
vpc_endpoints_stack_v2 = None  # Disabled for shared VPC - endpoints must be created by VPC owner

# Stack 1: Infrastructure V2 (CodeBuild pipeline for Docker image)
infra_stack_v2 = AgentCoreInfraStackV2(
    app,
    "QuinstreetAgentCoreInfraV2",
    env=env,
    description="Quinstreet Supervisor - Infrastructure Stack V2 (CodeBuild, ECR) - Model Optimization Testing"
)

# Stack 2: Runtime V2 (Supervisor Agent + FAQ Lambda + DynamoDB)
# Depends on both VPC endpoints and Infrastructure stacks
runtime_stack_v2 = AgentCoreRuntimeStackV2(
    app,
    "QuinstreetAgentCoreRuntimeV2",
    ecr_repository=infra_stack_v2.ecr_repository,
    env=env,
    description="Quinstreet Supervisor - Runtime Stack V2 (AgentCore, Lambda, DynamoDB) - Model Optimization Testing"
)

# Add dependencies
if vpc_endpoints_stack_v2:
    runtime_stack_v2.add_dependency(vpc_endpoints_stack_v2)  # VPC endpoints must exist first
runtime_stack_v2.add_dependency(infra_stack_v2)

# Stack 3: API Gateway V2 for standalone REST APIs
api_stack_v2 = QuinstreetAPIStackV2(
    app,
    "QuinstreetAPIV2",
    faq_table_name=runtime_stack_v2.faq_table.table_name,  # Get table name from Runtime stack V2
    saved_queries_table_name=runtime_stack_v2.saved_queries_table.table_name,  # Get table name from Runtime stack V2
    recent_queries_table_name=runtime_stack_v2.recent_queries_table.table_name,  # Get table name from Runtime stack V2
    feedback_table_name=runtime_stack_v2.feedback_table.table_name,  # Get table name from Runtime stack V2
    env=env,
    description="Quinstreet Analytics - API Gateway V2 for standalone REST APIs - Model Optimization Testing"
)

# Add dependency on Runtime stack V2
api_stack_v2.add_dependency(runtime_stack_v2)

app.synth()
