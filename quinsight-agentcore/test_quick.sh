#!/bin/bash
# Quick test script for Non-FAQ path

export AWS_PROFILE=client_quinstreet

if [ -z "$1" ]; then
    echo "Usage: ./test_quick.sh 'your question here'"
    echo "Example: ./test_quick.sh 'Show me top 10 publishers by revenue'"
    exit 1
fi

python scripts/test_non_faq_path.py "$1"
