# Testing Approach: One Model Combination at a Time

## Overview

This document describes the approach for testing model combinations one at a time, tracking component timings, and creating detailed reports.

## Process Flow

### 1. Deploy V2 Stacks with Model Combination
```bash
cd quinsight-agentcore/cdk
cdk deploy --app "python app_v2.py" --all --context env=priority1 --require-approval never
```

### 2. Seed DynamoDB Tables
```bash
cd quinsight-agentcore
python3 scripts/seed_dynamodb.py --table-name quinstreet_FAQ_V2
export METADATA_TABLE_NAME=quinstreet_metadata_instructions_V2
python3 scripts/seed_metadata_instructions.py
```

### 3. Test with Azure AD Token
```bash
python3 model-optimization/test_model_combination.py priority1 --token YOUR_AZURE_AD_TOKEN
```

## Testing Strategy

### CloudWatch Timing Extraction: **After All Tests Complete**

**Why this approach?**
- ✅ CloudWatch logs have a 5-60 second delay before being queryable
- ✅ More reliable - logs are guaranteed to be available
- ✅ More efficient - single batch query instead of 16 individual queries
- ✅ Faster overall - no retries needed

**Process:**
1. **During Testing**: 
   - Run all 8 FAQ questions
   - Run all 8 non-FAQ questions
   - Record request timestamps and client-side duration for each
   - Store results with timestamps

2. **After All Tests Complete**:
   - Wait 60 seconds for CloudWatch logs to be available
   - Query CloudWatch Logs Insights once for all FAQ tests
   - Query CloudWatch Logs Insights once for all Non-FAQ tests
   - Match logs to tests using timestamps
   - Update results with actual component timings

3. **Generate Report**:
   - Create detailed Markdown report
   - Create log file with all test details
   - Show both client-side and CloudWatch timings

## Output Files

### Report File
- Location: `model-optimization/reports/priority_{priority}_report_{timestamp}.md`
- Contains:
  - Model configuration
  - Test summary (success rates, average durations)
  - Component timing analysis (ACTUAL from CloudWatch)
  - Detailed results for each question
  - Performance insights

### Log File
- Location: `model-optimization/reports/priority_{priority}_log_{timestamp}.json`
- Contains:
  - Raw test results
  - Request/response data
  - Component timings
  - Timestamps
  - Full test metadata

## Component Timings Tracked

### FAQ Path
- `total_time` - Total request processing time
- `faq_lambda_time` - FAQ Lambda execution (includes DynamoDB lookup + query execution)
- `viz_time` - Visualization generation time
- `overhead` - Network and other overhead

### Non-FAQ Path
- `total_time` - Total request processing time
- `metadata_time` - Metadata agent execution time
- `queryexec_time` - QueryExec agent execution (includes SQL generation + authorization + query execution)
- `viz_time` - Visualization generation time
- `overhead` - Network and other overhead

## Next Steps After Testing

After completing tests for one model combination:

1. **Review the report** in `model-optimization/reports/`
2. **Deploy next model combination**:
   ```bash
   cdk deploy --app "python app_v2.py" --all --context env=priority2 --require-approval never
   ```
3. **Test the next combination**:
   ```bash
   python3 model-optimization/test_model_combination.py priority2 --token YOUR_TOKEN
   ```

## Notes

- All timings are **ACTUAL** values from CloudWatch logs
- No estimated breakdowns are included
- If CloudWatch extraction fails, client-side duration is shown but component timings are marked as unavailable
- Azure AD token is required for all API requests

---

**Ready to test?** Run the test script with your Azure AD token!
