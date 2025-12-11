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

The script tests **69 questions** organized into 10 categories:

| Category | Count | Questions |
|----------|-------|-----------|
| Revenue Insights | 12 | Month-over-month revenue, revenue by publisher category, etc. |
| Publisher Performance | 14 | Top publishers, revenue breakdowns, metadata questions |
| Inquiry / Click / Lead Metrics | 13 | True inquiries, clicks, CTR, shipped leads |
| Loan Purpose Insights | 4 | Most profitable loan purposes, top clients/publishers |
| State / Geography Analytics | 8 | Revenue by state, profitable states, Q2 analysis |
| Profitability / Margin Analysis | 3 | Margin metrics, high margin states |
| Client-Level Performance | 5 | Lender revenue, client types, groupings |
| Data Dictionary / Metadata | 3 | Dimensions, measures, date ranges |
| Filtering / Data Logic | 4 | True inquiry filters, publisher grouping logic |
| CPI, Conversion, and Cost Metrics | 3 | CPI, form submit rates, conversion analysis |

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
3. **Testing**: Runs all 69 questions sequentially (1-second delay between requests)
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
**Total Questions:** 69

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
