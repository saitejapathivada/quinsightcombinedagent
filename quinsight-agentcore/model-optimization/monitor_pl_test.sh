#!/bin/bash
# Simple script to monitor PL test progress

REPORT_DIR="model-optimization/reports/pl-test"

echo "Monitoring PL Questions Test Progress..."
echo "========================================"
echo ""

# Check if test is running
if pgrep -f "test_pl_questions.py" > /dev/null; then
    echo "✓ Test is running"
    echo ""
    
    # Show latest log file
    LATEST_LOG=$(ls -t ${REPORT_DIR}/*.json 2>/dev/null | head -1)
    if [ -n "$LATEST_LOG" ]; then
        echo "Latest log file: $(basename $LATEST_LOG)"
        echo ""
        
        # Count questions tested so far
        if command -v python3 &> /dev/null; then
            TESTED=$(python3 -c "import json; f=open('$LATEST_LOG'); d=json.load(f); print(len(d.get('test_results', [])))" 2>/dev/null || echo "0")
            echo "Questions tested so far: $TESTED / 45"
        fi
    fi
else
    echo "✗ Test is not running"
    echo ""
    
    # Check for completed reports
    LATEST_REPORT=$(ls -t ${REPORT_DIR}/*.md 2>/dev/null | head -1)
    if [ -n "$LATEST_REPORT" ]; then
        echo "Latest report: $(basename $LATEST_REPORT)"
        echo "Report created: $(stat -f "%Sm" -t "%Y-%m-%d %H:%M:%S" "$LATEST_REPORT" 2>/dev/null || stat -c "%y" "$LATEST_REPORT" 2>/dev/null | cut -d'.' -f1)"
    fi
fi

echo ""
echo "To watch progress in real-time, run:"
echo "  watch -n 5 'tail -20 model-optimization/reports/pl-test/*.log 2>/dev/null || echo \"No log file yet\"'"
echo ""
echo "Or check the latest report:"
echo "  ls -lth model-optimization/reports/pl-test/*.md | head -1"
