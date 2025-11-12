#!/bin/bash

###############################################################################
# Viz Agent - Comprehensive Test Runner
# 
# This script runs all FAQ Lambda tests and provides a summary
###############################################################################

set -e

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "VIZ AGENT - COMPREHENSIVE TEST SUITE"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Counters
TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# Test results array
declare -a RESULTS

# Function to run a single test
run_test() {
    local test_file=$1
    local test_name=$(basename "$test_file" .json)
    
    TOTAL_TESTS=$((TOTAL_TESTS + 1))
    
    echo ""
    echo "┌─────────────────────────────────────────────────────────────────┐"
    echo "│ Test $TOTAL_TESTS: $test_name"
    echo "└─────────────────────────────────────────────────────────────────┘"
    
    # Extract command and description
    local description=$(cat "$test_file" | jq -r '.description')
    local command=$(cat "$test_file" | jq -r '.command')
    
    echo "Description: $description"
    echo "Command: $command"
    echo ""
    
    # Run the command and capture output
    if OUTPUT=$(eval "$command" 2>&1); then
        # Check if visualization status is "complete"
        VIZ_STATUS=$(echo "$OUTPUT" | jq -r '.visualization.status // .error // "unknown"' 2>/dev/null)
        
        if [[ "$VIZ_STATUS" == "complete" ]]; then
            echo "✅ PASSED - Status: $VIZ_STATUS"
            PASSED_TESTS=$((PASSED_TESTS + 1))
            RESULTS+=("✅ $test_name")
        elif [[ "$VIZ_STATUS" == "error" ]] && [[ "$test_name" == *"invalid"* ]]; then
            # Expected error for invalid test case
            echo "✅ PASSED - Expected error handled correctly"
            PASSED_TESTS=$((PASSED_TESTS + 1))
            RESULTS+=("✅ $test_name (expected error)")
        else
            echo "❌ FAILED - Status: $VIZ_STATUS"
            FAILED_TESTS=$((FAILED_TESTS + 1))
            RESULTS+=("❌ $test_name")
            echo "Output: $(echo "$OUTPUT" | jq -r '.visualization.error // .error // "unknown error"' 2>/dev/null)"
        fi
    else
        echo "❌ FAILED - Command execution error"
        FAILED_TESTS=$((FAILED_TESTS + 1))
        RESULTS+=("❌ $test_name (execution error)")
    fi
    
    # Rate limiting
    sleep 2
}

# Run all FAQ Lambda tests
echo "Starting FAQ Lambda Tests..."
echo "═══════════════════════════════════════════════════════════════════════"

for test_file in faq_lambda/*.json; do
    if [ -f "$test_file" ]; then
        run_test "$test_file"
    fi
done

# Summary
echo ""
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "TEST SUMMARY"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "Total Tests:   $TOTAL_TESTS"
echo "Passed:        $PASSED_TESTS ✅"
echo "Failed:        $FAILED_TESTS ❌"
echo ""

if [ $FAILED_TESTS -eq 0 ]; then
    echo "🎉 ALL TESTS PASSED! 🎉"
    echo ""
    echo "Your Viz Agent is working perfectly!"
else
    echo "⚠️  Some tests failed. Review the output above for details."
    echo ""
    echo "Failed tests:"
    for result in "${RESULTS[@]}"; do
        if [[ $result == ❌* ]]; then
            echo "  $result"
        fi
    done
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Exit with appropriate code
if [ $FAILED_TESTS -eq 0 ]; then
    exit 0
else
    exit 1
fi

