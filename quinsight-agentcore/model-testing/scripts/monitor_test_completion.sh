#!/bin/bash
# Monitor for comprehensive_model_test_results.json completion

RESULTS_FILE="comprehensive_model_test_results.json"
LOG_FILE="comprehensive_test.log"
CHECK_INTERVAL=30  # Check every 30 seconds
MAX_CHECKS=120     # Check for up to 1 hour (120 * 30s)

echo "Monitoring for $RESULTS_FILE..."
echo "Checking every $CHECK_INTERVAL seconds..."
echo ""

for i in $(seq 1 $MAX_CHECKS); do
    if [ -f "$RESULTS_FILE" ]; then
        FILE_SIZE=$(ls -lh "$RESULTS_FILE" | awk '{print $5}')
        echo ""
        echo "✅ FILE FOUND: $RESULTS_FILE"
        echo "   Size: $FILE_SIZE"
        echo "   Location: $(pwd)/$RESULTS_FILE"
        echo ""
        
        # Check if file is still being written (check if process is running)
        if ps aux | grep -E "test_all_available_models.*comprehensive" | grep -v grep > /dev/null; then
            echo "⚠️  Test is still running - file may be incomplete"
        else
            echo "✅ Test appears to be complete"
        fi
        
        # Show last few lines of log
        if [ -f "$LOG_FILE" ]; then
            echo ""
            echo "Last 10 lines of log:"
            tail -10 "$LOG_FILE"
        fi
        
        exit 0
    fi
    
    # Show progress
    if [ $((i % 4)) -eq 0 ]; then
        ELAPSED=$((i * CHECK_INTERVAL))
        echo "[$(date +%H:%M:%S)] Still waiting... (${ELAPSED}s elapsed)"
        
        # Check if process is still running
        if ! ps aux | grep -E "test_all_available_models.*comprehensive" | grep -v grep > /dev/null; then
            echo "⚠️  Test process not found - may have completed or failed"
            if [ -f "$LOG_FILE" ]; then
                echo "Last 20 lines of log:"
                tail -20 "$LOG_FILE"
            fi
            exit 1
        fi
    fi
    
    sleep $CHECK_INTERVAL
done

echo ""
echo "⏱️  Timeout reached - file not found after $((MAX_CHECKS * CHECK_INTERVAL)) seconds"
echo "Check the log file for details: $LOG_FILE"
exit 1
