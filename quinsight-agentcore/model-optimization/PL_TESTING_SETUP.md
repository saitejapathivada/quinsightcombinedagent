# Personal Loan (PL) Questions Testing Setup

## What Was Created

1. **Test Script**: `model-optimization/test_pl_questions.py`
   - Tests all 69 Personal Loan questions across 10 categories
   - Tracks component timings from CloudWatch logs
   - Captures full response data (query, data, visualization) for each question
   - Generates comprehensive reports

2. **Output Directory**: `model-optimization/reports/pl-test/`
   - Stores all test results and reports
   - Contains README with documentation

## Question Categories

The script tests **45 questions** organized into 10 categories:

| Category | Count | Questions |
|----------|-------|-----------|
| Month-over-month / time-series revenue & KPIs | 4 | MoM inquiries, revenue, margin %, RPI with highlights |
| Publisher performance, rollups, and "top N" questions | 6 | Top publishers by revenue/commission/cost, rollups, sub-accounts |
| Turndown, marketing & internal categories | 4 | Revenue, CPI, form submit rates by category |
| Client / lender performance and RPL / RPI | 5 | Top lenders, RPC, RPL, conversion rates |
| Geo / state and loan-purpose profitability | 5 | State profitability, loan purpose analysis |
| Demographics, conversion, and "stop buying" optimization | 5 | Demographic segments, conversion rates, optimization |
| Funnel metrics: clicks, CTR, form submit, pass rate | 4 | Clicks, CTR, form submits, pass rates |
| Negative margin and payout-model analysis | 4 | Negative margin publishers, payout models, margin degradation |
| Publisher metadata & data-quality questions | 4 | Duplicate metadata, dimensions/measures, data quality |
| "Tell me about the data / capabilities" style prompts | 4 | Data structure, tables, KPIs, capabilities |

## How to Run

### Prerequisites

1. AWS SSO login: `aws sso login`
2. Azure AD token (or let script handle OAuth)

### Basic Usage

```bash
# Test with priority1 model combination
python model-optimization/test_pl_questions.py priority1

# Test with manual token
python model-optimization/test_pl_questions.py priority1 --token <your_azure_ad_token>
```

### What Happens

1. **Authentication**: Gets Azure AD token (OAuth or manual)
2. **API Endpoint**: Retrieves API Gateway endpoint from CloudFormation stack `QuinstreetAPIV2`
3. **Testing**: Runs all 45 questions sequentially (1-second delay between requests)
4. **CloudWatch Extraction**: Waits 60 seconds, then extracts component timings from CloudWatch logs
5. **Report Generation**: Creates JSON log file and markdown report

## Output Files

After running, you'll find in `model-optimization/reports/pl-test/`:

1. **`pl_questions_log_<timestamp>.json`**
   - Complete test results with full response data
   - Includes: question, category, timings, response_data (query, data, visualization)
   - Useful for verifying outputs

2. **`pl_questions_report_<timestamp>.md`**
   - Summary statistics
   - Average component timings
   - Results tables by category
   - Detailed per-question breakdown

## Component Timings Tracked

For each question, the script extracts **actual** timings from CloudWatch logs:

- **Total Time**: End-to-end request time
- **Metadata Time**: Time spent in metadata agent
- **Query Execution Time**: Time to execute SQL query
- **Visualization Time**: Time to generate visualization
- **Overhead**: Network, serialization, etc.

## Example Report Output

```markdown
# Personal Loan (PL) Questions Test Report

**Priority:** priority1
**Test Date:** 2025-12-11 14:30:00
**Total Questions:** 45

## Summary Statistics
- Success Rate: 65/69 (94.2%)
- Average Duration: 8.234s
- Min Duration: 3.456s
- Max Duration: 15.789s
- CloudWatch Timings Extracted: 63/69

## Average Component Timings (ACTUAL from CloudWatch)
- Total Time: 7.891s
- Metadata Time: 1.234s (15.6%)
- Query Execution Time: 4.567s (57.9%)
- Visualization Time: 1.890s (24.0%)
- Overhead: 0.200s (2.5%)

## Results by Category
[Tables with per-question results]

## Detailed Results
[Full breakdown for each question]
```

## Notes

- **Timing Extraction**: Script waits 60 seconds after all tests complete before querying CloudWatch to ensure logs are available
- **Request Matching**: Uses request IDs with 2-second tolerance to match CloudWatch logs to test results
- **Error Handling**: Failed questions are tracked with error messages
- **Response Storage**: Full response data (including SQL queries and visualization JSON) is stored for verification

## Next Steps

1. Run the script with your desired priority model combination
2. Review the generated report for performance insights
3. Check the JSON log file to verify actual outputs
4. Compare results across different model combinations if needed
