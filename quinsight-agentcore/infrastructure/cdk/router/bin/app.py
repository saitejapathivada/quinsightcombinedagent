#!/usr/bin/env python3
"""The CDK app entrypoint — it tells CDK which stack to deploy."""
import sys
from pathlib import Path

# Add parent directory to Python path so we can import lib
sys.path.insert(0, str(Path(__file__).parent.parent))

import aws_cdk as cdk
from lib.quinsight_router_stack import QuinsightRouterStack

app = cdk.App()

QuinsightRouterStack(
    app, 'QuinsightRouterStack',
    env=cdk.Environment(region='us-west-2')  # Change to your region if needed
)

app.synth()

