# Personal Loan (PL) Questions Testing

This directory contains test results for all Personal Loan (PL) non-FAQ questions.

## Overview

The PL questions testing script (`test_pl_questions.py`) tests all Personal Loan questions across 10 categories:

1. **Revenue Insights** (12 questions)
2. **Publisher Performance** (14 questions)
3. **Inquiry / Click / Lead Metrics** (13 questions)
4. **Loan Purpose Insights** (4 questions)
5. **State / Geography Analytics** (8 questions)
6. **Profitability / Margin Analysis** (3 questions)
7. **Client-Level Performance** (5 questions)
8. **Data Dictionary / Metadata Questions** (3 questions)
9. **Filtering / Data Logic Questions** (4 questions)
10. **CPI, Conversion, and Cost Metrics** (3 questions)

**Total: 69 questions**

## Usage

```bash
# Test with a specific priority model combination
python model-optimization/test_pl_questions.py priority1

# Test with manual Azure AD token
python model-optimization/test_pl_questions.py priority1 --token <your_token>
```

## What Gets Tracked

For each question, the script tracks:

1. **Component Timings** (from CloudWatch logs):
   - Total Time
   - Metadata Time
   - Query Execution Time
   - Visualization Time
   - Overhead

2. **Response Data**:
   - SQL Query generated
   - Data rows returned
   - Visualization JSON (if present)
   - Error messages (if any)

3. **Metadata**:
   - Success/failure status
   - Response size
   - Row count
   - Whether visualization was generated

## Output Files

After running the script, you'll get:

1. **`pl_questions_log_<timestamp>.json`**: Detailed JSON log with all test results, including full response data for each question
2. **`pl_questions_report_<timestamp>.md`**: Comprehensive markdown report with:
   - Summary statistics
   - Average component timings
   - Results grouped by category
   - Detailed per-question results

## Example Report Structure

```
# Personal Loan (PL) Questions Test Report

## Summary Statistics
- Success Rate: 65/69 (94.2%)
- Average Duration: 8.234s
- CloudWatch Timings Extracted: 63/69

## Average Component Timings (ACTUAL from CloudWatch)
- Total Time: 7.891s
- Metadata Time: 1.234s (15.6%)
- Query Execution Time: 4.567s (57.9%)
- Visualization Time: 1.890s (24.0%)
- Overhead: 0.200s (2.5%)

## Results by Category
[Tables showing per-question results]

## Detailed Results
[Full details for each question]
```

## Notes

- The script waits 60 seconds after all tests complete before extracting CloudWatch timings to ensure logs are available
- Component timings are extracted from CloudWatch Logs Insights queries
- All response data (query, data, visualization) is stored in the JSON log file for verification
- Questions are tested sequentially with a 1-second delay between requests
