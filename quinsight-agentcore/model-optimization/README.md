# Model Optimization Testing

Test model combinations one at a time with actual component timings from CloudWatch logs.

## Quick Start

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
export AWS_REGION=us-west-2
python3 scripts/seed_metadata_instructions.py
```

### 3. Test with Azure AD Token

```bash
python3 model-optimization/test_model_combination.py priority1 --token YOUR_AZURE_AD_TOKEN
```

## What It Does

1. **Tests all 16 questions** (8 FAQ + 8 non-FAQ) one by one
2. **Records request timestamps** for each test
3. **Waits 60 seconds** after all tests complete
4. **Extracts CloudWatch timings** in batch (more reliable than querying after each test)
5. **Matches logs to tests** using timestamps
6. **Generates report** with per-question component timings

## Output Files

- **Report**: `reports/priority_{priority}_report_{timestamp}.md`
  - Per-question component timings table
  - Detailed breakdown for each question
  - Summary statistics
  
- **Log File**: `reports/priority_{priority}_log_{timestamp}.json`
  - Raw test results
  - All component timings
  - Request/response data

## Component Timings Tracked

### FAQ Path (per question)
- `total_time` - Total request processing time
- `faq_lambda_time` - FAQ Lambda execution (includes DynamoDB lookup + query execution)
- `viz_time` - Visualization generation time
- `overhead` - Network and other overhead

### Non-FAQ Path (per question)
- `total_time` - Total request processing time
- `metadata_time` - Metadata agent execution time
- `queryexec_time` - QueryExec agent execution (includes SQL generation + authorization + query execution)
- `viz_time` - Visualization generation time
- `overhead` - Network and other overhead

## Testing One Model at a Time

After testing one combination:

1. Review the report in `reports/`
2. Deploy next model combination:
   ```bash
   cdk deploy --app "python app_v2.py" --all --context env=priority2 --require-approval never
   ```
3. Test the next combination:
   ```bash
   python3 model-optimization/test_model_combination.py priority2 --token YOUR_TOKEN
   ```

## Notes

- All timings are **ACTUAL** values from CloudWatch logs (no estimates)
- Azure AD token is required (use `--token` flag)
- CloudWatch timings are extracted **after all tests complete** (more reliable)
- Each question gets its own component timing breakdown in the report

---

**See `TESTING_APPROACH.md` for detailed testing strategy.**
