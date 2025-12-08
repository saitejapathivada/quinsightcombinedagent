#!/bin/bash

# Script to check agent_thinking logs from CloudWatch
# Usage: ./check_agent_thinking_logs.sh [options]

set -e

# Default values
REGION="${AWS_REGION:-us-west-2}"
LOG_GROUP_PATTERN="${LOG_GROUP_PATTERN:-quinstreet_supervisor}"
LOG_GROUP_NAME="${LOG_GROUP_NAME:-}"
HOURS_AGO="${HOURS_AGO:-1}"
MAX_ITEMS="${MAX_ITEMS:-50}"
SEARCH_ALL_GROUPS="${SEARCH_ALL_GROUPS:-false}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print usage
usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Options:"
    echo "  -r, --region REGION              AWS region (default: us-west-2)"
    echo "  -g, --log-group LOG_GROUP         CloudWatch log group name (exact)"
    echo "  -p, --pattern PATTERN             Log group name pattern to search (default: quinstreet_supervisor)"
    echo "  -a, --all                         Search all matching log groups"
    echo "  -h, --hours HOURS                 Hours ago to search (default: 1)"
    echo "  -m, --max-items MAX               Maximum items to return (default: 50)"
    echo "  -i, --request-id REQUEST_ID      Filter by specific request ID"
    echo "  -q, --query-id QUERY_ID           Get results from a CloudWatch Insights query"
    echo "  -l, --list-groups                 List available log groups"
    echo "  --help                            Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                                    # Search all quinstreet_supervisor log groups"
    echo "  $0 -a                                 # Search all matching log groups (same as default)"
    echo "  $0 -g '/aws/bedrock-agentcore/runtimes/quinstreet_supervisor_v4-7ar5hp4BUs-DEFAULT'  # Specific log group"
    echo "  $0 -h 24                              # Get last 24 hours"
    echo "  $0 -i req-1234567890                 # Filter by request ID"
    echo "  $0 -l                                 # List available log groups"
    echo ""
}

# Function to calculate start time (macOS and Linux compatible)
get_start_time() {
    local hours=$1
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        date -u -v-${hours}H +%s
    else
        # Linux
        date -u -d "${hours} hours ago" +%s
    fi
}

# Function to list log groups
list_log_groups() {
    echo -e "${BLUE}Searching for log groups containing 'bedrock-agentcore' or 'supervisor'...${NC}"
    aws logs describe-log-groups \
        --region "$REGION" \
        --query 'logGroups[?contains(logGroupName, `bedrock-agentcore`) || contains(logGroupName, `supervisor`)].logGroupName' \
        --output table
}

# Function to find matching log groups
find_log_groups() {
    local pattern="$1"
    aws logs describe-log-groups \
        --region "$REGION" \
        --query "logGroups[?contains(logGroupName, \`$pattern\`)].logGroupName" \
        --output text
}

# Function to search across multiple log groups
search_all_groups() {
    local pattern="$1"
    local request_id="$2"
    local start_time=$(get_start_time "$HOURS_AGO")
    local start_time_ms="${start_time}000"
    
    echo -e "${BLUE}Searching across all log groups matching pattern: ${LOG_GROUP_PATTERN}${NC}"
    echo -e "${BLUE}Time range: Last ${HOURS_AGO} hour(s)${NC}"
    if [ -n "$request_id" ]; then
        echo -e "${BLUE}Filtering by request_id: ${request_id}${NC}"
    fi
    echo ""
    
    local log_groups=$(find_log_groups "$LOG_GROUP_PATTERN")
    local found_any=false
    
    for log_group in $log_groups; do
        echo -e "${YELLOW}Searching in: ${log_group}${NC}"
        local results=""
        
        if [ -n "$request_id" ]; then
            results=$(aws logs filter-log-events \
                --region "$REGION" \
                --log-group-name "$log_group" \
                --filter-pattern "$request_id" \
                --start-time "$start_time_ms" \
                --max-items "$MAX_ITEMS" \
                --query 'events[?contains(message, `SUPERVISOR_RECEIVED_THINKING`)].message' \
                --output text 2>/dev/null)
        else
            results=$(aws logs filter-log-events \
                --region "$REGION" \
                --log-group-name "$log_group" \
                --filter-pattern "$pattern" \
                --start-time "$start_time_ms" \
                --max-items "$MAX_ITEMS" \
                --query 'events[*].message' \
                --output text 2>/dev/null)
        fi
        
        if [ -n "$results" ]; then
            found_any=true
            echo -e "${GREEN}Found results in ${log_group}:${NC}"
            echo "$results" | while IFS= read -r line; do
                if command -v jq &> /dev/null; then
                    echo "$line" | jq -r '.' 2>/dev/null || echo "$line"
                else
                    echo "$line"
                fi
            done
            echo ""
        fi
    done
    
    if [ "$found_any" = false ]; then
        echo -e "${YELLOW}No results found in any matching log groups.${NC}"
    fi
}

# Function to filter logs by pattern
filter_logs() {
    local pattern="$1"
    local request_id="$2"
    local start_time=$(get_start_time "$HOURS_AGO")
    local start_time_ms="${start_time}000"
    
    # If no specific log group name provided, search all matching groups
    if [ -z "$LOG_GROUP_NAME" ] || [ "$SEARCH_ALL_GROUPS" = true ]; then
        search_all_groups "$pattern" "$request_id"
        return
    fi
    
    echo -e "${BLUE}Searching for logs in log group: ${LOG_GROUP_NAME}${NC}"
    echo -e "${BLUE}Time range: Last ${HOURS_AGO} hour(s)${NC}"
    if [ -n "$request_id" ]; then
        echo -e "${BLUE}Filtering by request_id: ${request_id}${NC}"
    fi
    echo ""
    
    if [ -n "$request_id" ]; then
        # Filter by both pattern and request_id
        aws logs filter-log-events \
            --region "$REGION" \
            --log-group-name "$LOG_GROUP_NAME" \
            --filter-pattern "$request_id" \
            --start-time "$start_time_ms" \
            --max-items "$MAX_ITEMS" \
            --query 'events[?contains(message, `SUPERVISOR_RECEIVED_THINKING`)].message' \
            --output text
    else
        # Filter by pattern only
        aws logs filter-log-events \
            --region "$REGION" \
            --log-group-name "$LOG_GROUP_NAME" \
            --filter-pattern "$pattern" \
            --start-time "$start_time_ms" \
            --max-items "$MAX_ITEMS" \
            --query 'events[*].message' \
            --output text
    fi
}

# Function to use CloudWatch Logs Insights for more powerful queries
query_insights() {
    local start_time=$(get_start_time "$HOURS_AGO")
    local end_time=$(date -u +%s)
    local request_id_filter=""
    
    if [ -n "$REQUEST_ID" ]; then
        request_id_filter="| filter @message like /$REQUEST_ID/"
    fi
    
    echo -e "${BLUE}Starting CloudWatch Logs Insights query...${NC}"
    echo -e "${BLUE}Time range: Last ${HOURS_AGO} hour(s)${NC}"
    echo ""
    
    local query_string="fields @timestamp, @message | filter @message like /SUPERVISOR_RECEIVED_THINKING/ $request_id_filter | sort @timestamp desc | limit $MAX_ITEMS"
    
    local query_id=$(aws logs start-query \
        --region "$REGION" \
        --log-group-name "$LOG_GROUP_NAME" \
        --start-time "$start_time" \
        --end-time "$end_time" \
        --query-string "$query_string" \
        --query 'queryId' \
        --output text)
    
    if [ -z "$query_id" ]; then
        echo -e "${RED}Failed to start query${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}Query started with ID: ${query_id}${NC}"
    echo -e "${YELLOW}Waiting for query to complete...${NC}"
    
    # Wait for query to complete
    local status="Running"
    while [ "$status" = "Running" ]; do
        sleep 2
        status=$(aws logs get-query-results \
            --region "$REGION" \
            --query-id "$query_id" \
            --query 'status' \
            --output text)
    done
    
    if [ "$status" != "Complete" ]; then
        echo -e "${RED}Query failed with status: ${status}${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}Query completed!${NC}"
    echo ""
    
    # Get and display results
    aws logs get-query-results \
        --region "$REGION" \
        --query-id "$query_id" \
        --query 'results[*].[field,value]' \
        --output table
}

# Function to get query results
get_query_results() {
    echo -e "${BLUE}Getting results for query ID: ${QUERY_ID}${NC}"
    aws logs get-query-results \
        --region "$REGION" \
        --query-id "$QUERY_ID" \
        --output json | jq -r '.results[] | "\(.[0].value) | \(.[1].value)"'
}

# Parse command line arguments
LIST_GROUPS=false
USE_INSIGHTS=false
REQUEST_ID=""
QUERY_ID=""

while [[ $# -gt 0 ]]; do
    case $1 in
        -r|--region)
            REGION="$2"
            shift 2
            ;;
        -g|--log-group)
            LOG_GROUP_NAME="$2"
            shift 2
            ;;
        -p|--pattern)
            LOG_GROUP_PATTERN="$2"
            shift 2
            ;;
        -a|--all)
            SEARCH_ALL_GROUPS=true
            shift
            ;;
        -h|--hours)
            HOURS_AGO="$2"
            shift 2
            ;;
        -m|--max-items)
            MAX_ITEMS="$2"
            shift 2
            ;;
        -i|--request-id)
            REQUEST_ID="$2"
            shift 2
            ;;
        -q|--query-id)
            QUERY_ID="$2"
            shift 2
            ;;
        -l|--list-groups)
            LIST_GROUPS=true
            shift
            ;;
        --insights)
            USE_INSIGHTS=true
            shift
            ;;
        --help)
            usage
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            usage
            exit 1
            ;;
    esac
done

# If no log group name specified, search all matching groups by default
if [ -z "$LOG_GROUP_NAME" ]; then
    SEARCH_ALL_GROUPS=true
fi

# Main execution
if [ "$LIST_GROUPS" = true ]; then
    list_log_groups
elif [ -n "$QUERY_ID" ]; then
    get_query_results
elif [ "$USE_INSIGHTS" = true ]; then
    query_insights
else
    # Default: filter logs
    filter_logs "SUPERVISOR_RECEIVED_THINKING" "$REQUEST_ID" | while IFS= read -r line; do
        # Try to parse and pretty-print JSON if possible
        if command -v jq &> /dev/null; then
            echo "$line" | jq -r '.' 2>/dev/null || echo "$line"
        else
            echo "$line"
        fi
    done
fi

