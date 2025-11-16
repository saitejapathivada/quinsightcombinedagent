#!/usr/bin/env python3
"""
CDK App - Quinstreet Supervisor with FAQ

Deploys two stacks:
1. AgentCoreInfra - CodeBuild pipeline for Docker image (ECR)
2. AgentCoreRuntime - Supervisor Agent + FAQ Lambda + DynamoDB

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

# Environment
env = cdk.Environment(region='us-west-2')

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

app.synth()
