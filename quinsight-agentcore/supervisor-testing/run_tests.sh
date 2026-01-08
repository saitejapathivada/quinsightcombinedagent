#!/bin/bash
# Quick test runner script for Supervisor Agent tests

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "=========================================="
echo "Supervisor Agent Test Suite"
echo "=========================================="
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 not found"
    exit 1
fi

# Check if dependencies are installed
echo "Checking dependencies..."
python3 -c "import requests; import boto3" 2>/dev/null || {
    echo "Error: Missing dependencies. Install with:"
    echo "  pip install requests boto3 msal"
    exit 1
}

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    echo "Warning: AWS credentials not configured"
    echo "Tests may fail if endpoint discovery is needed"
fi

# Parse arguments
VERBOSE=""
TEST_TYPE="all"

while [[ $# -gt 0 ]]; do
    case $1 in
        -v|--verbose)
            VERBOSE="--verbose"
            shift
            ;;
        --test)
            TEST_TYPE="$2"
            shift 2
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: $0 [--verbose] [--test faq|non-faq|auth|streaming|all]"
            exit 1
            ;;
    esac
done

# Run tests
cd "$PROJECT_ROOT"
python3 "$SCRIPT_DIR/test_supervisor_routing.py" $VERBOSE --test "$TEST_TYPE"

