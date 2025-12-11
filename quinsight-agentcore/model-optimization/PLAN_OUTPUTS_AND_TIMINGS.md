# Plan: Capture All Outputs and Module-Level Timings

## Objective
Generate a comprehensive README that shows:
1. **Actual outputs** (query, data, visualization) for all FAQ and non-FAQ questions
2. **Module-level timing details** (faq_lambda_time, metadata_time, queryexec_time, viz_time, overhead) for all priority combinations

## Current Status
- ✅ Test script updated to store `response_data` in log files
- ✅ Script updated to include module-level timings in README
- ❌ Existing log files don't have `response_data` (generated before update)
- ✅ Module-level timings are already captured in log files

## Plan

### Step 1: Verify Test Script ✅
- [x] Confirm `response_data` is stored in test results
- [x] Confirm module timings are captured
- [x] Update README generator to include module timings

### Step 2: Re-run All Tests
Re-run tests for all 5 priorities to capture actual response data:
- Priority 1: All Qwen Models
- Priority 2: Qwen + Mistral
- Priority 3: Google Gemma + Qwen
- Priority 4: Claude Haiku + Mistral
- Priority 5: Claude Haiku + Mistral (Full)

**Estimated Time**: ~15-20 minutes total  
**Requires**: Azure AD token

### Step 3: Generate Comprehensive README
Script (`generate_outputs_readme.py`) will extract:
- Full response data (query, data, visualization) for each question
- Module-level timings (component breakdown with percentages)
- Summary tables for quick comparison

### Step 4: Format and Structure
The README will include:
- For each priority:
  - Model configuration
  - FAQ questions (8):
    - Question description
    - Status and duration
    - **Module timings breakdown** (FAQ Lambda, Visualization, Overhead)
    - Full SQL query
    - Sample data rows
    - Visualization JSON (truncated if too long)
  - Non-FAQ questions (8):
    - Question text
    - Status and duration
    - **Module timings breakdown** (Metadata, Query Execution, Visualization, Overhead)
    - Full SQL query
    - Sample data rows
    - Visualization JSON (truncated if too long)

## Execution Steps
1. ✅ Update test script to store response_data
2. ✅ Update README generator to include module timings
3. ⏳ Re-run all 5 priority tests (requires Azure AD token)
4. ⏳ Run `generate_outputs_readme.py` to generate final README
5. ⏳ Verify README contains all outputs and timings

## Testing Approach
- Test one priority first to verify the flow
- Then run all 5 priorities sequentially
- Each test takes ~3-4 minutes (8 FAQ + 8 Non-FAQ questions)
