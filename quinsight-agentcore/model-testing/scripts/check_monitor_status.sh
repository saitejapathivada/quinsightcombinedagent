#!/bin/bash
# Quick status check for test monitoring

cd "$(dirname "$0")/.."

echo "="*80
echo "TEST MONITORING STATUS"
echo "="*80
echo

# Check if monitor is running
if [ -f .test_monitor.pid ]; then
    PID=$(cat .test_monitor.pid)
    if ps -p $PID > /dev/null 2>&1; then
        echo "✅ Monitor is RUNNING (PID: $PID)"
    else
        echo "⚠️  Monitor PID file exists but process is not running"
    fi
else
    echo "⚠️  Monitor PID file not found - monitor may not be running"
fi

echo

# Check monitor log
if [ -f .test_monitor.log ]; then
    echo "📝 Monitor Log (last 10 lines):"
    echo "---"
    tail -10 .test_monitor.log
    echo "---"
else
    echo "📝 Monitor log not found"
fi

echo

# Check for completion notification
if [ -f TEST_COMPLETE_NOTIFICATION.txt ]; then
    echo "🎉 TEST COMPLETE NOTIFICATION FOUND!"
    echo "---"
    cat TEST_COMPLETE_NOTIFICATION.txt
    echo "---"
elif [ -f comprehensive_model_test_results.json ]; then
    echo "✅ Results file exists: comprehensive_model_test_results.json"
    echo "   Run: python scripts/check_test_status.py"
else
    echo "⏳ Test still in progress..."
fi

echo
echo "="*80
