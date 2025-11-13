#!/usr/bin/env python3
"""CDK app entrypoint for the Quinsight router stacks."""
import sys
from pathlib import Path

# Ensure the current directory is on sys.path so we can import the stack module.
sys.path.insert(0, str(Path(__file__).parent))

import aws_cdk as cdk
from quinsight_router_stack import QuinsightRouterStackV2
from questions_list_stack import QuestionsListStack
from viz_agent_stack import VizAgentStackV2


app = cdk.App()

# Define environment
env = cdk.Environment(region='us-west-2')

# Deploy Viz Agent Stack V2 FIRST (test AgentCore HTTP architecture)
viz_agent_stack_v2 = VizAgentStackV2(
    app, 'VizAgentStackV2',
    env=env
)

# FAQ Router Stack V2 - with AgentCore HTTP invocation
router_stack_v2 = QuinsightRouterStackV2(
    app, 'QuinsightRouterStackV2',
    viz_agent_endpoint_id=viz_agent_stack_v2.runtime_id,  # Pass V2 runtime ID
    env=env
)
router_stack_v2.add_dependency(viz_agent_stack_v2)  # Ensure viz agent V2 deploys first

# New separate stack for questions list endpoint
# This stack is independent and does not modify the existing deployed stack
QuestionsListStack(
    app, 'QuestionsListStack',
    env=env
)

app.synth()

