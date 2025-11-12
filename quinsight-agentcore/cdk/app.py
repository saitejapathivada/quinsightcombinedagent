#!/usr/bin/env python3
"""CDK app entrypoint for the Quinsight router stacks."""
import sys
from pathlib import Path

# Ensure the current directory is on sys.path so we can import the stack module.
sys.path.insert(0, str(Path(__file__).parent))

import aws_cdk as cdk
from quinsight_router_stack import QuinsightRouterStack
from questions_list_stack import QuestionsListStack
from viz_agent_stack import VizAgentStack


app = cdk.App()

# Define environment
env = cdk.Environment(region='us-west-2')

# Deploy Viz Agent Stack FIRST (other stacks depend on it)
viz_agent_stack = VizAgentStack(
    app, 'VizAgentStack',
    env=env
)

# Original FAQ Router Stack - with viz agent integration
router_stack = QuinsightRouterStack(
    app, 'QuinsightRouterStack',
    viz_agent_endpoint_id=viz_agent_stack.runtime_id,  # Pass viz agent runtime ID
    env=env
)
router_stack.add_dependency(viz_agent_stack)  # Ensure viz agent deploys first

# New separate stack for questions list endpoint
# This stack is independent and does not modify the existing deployed stack
QuestionsListStack(
    app, 'QuestionsListStack',
    env=env
)

app.synth()

