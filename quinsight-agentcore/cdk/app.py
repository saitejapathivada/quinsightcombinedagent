#!/usr/bin/env python3
"""CDK app entrypoint for the Quinsight router stack."""
import sys
from pathlib import Path

# Ensure the current directory is on sys.path so we can import the stack module.
sys.path.insert(0, str(Path(__file__).parent))

import aws_cdk as cdk
from quinsight_faq_stack import QuinsightFAQStack


app = cdk.App()

QuinsightFAQStack(
    app, 'QuinsightFAQStack',
    env=cdk.Environment(region='us-west-2'),  # Update the region if needed.
)
# New separate stack for questions list endpoint
# This stack is independent and does not modify the existing deployed stack


app.synth()

