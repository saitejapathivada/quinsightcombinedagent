# Sample Test Payloads - Viz Agent Testing

This directory contains 20 test payloads for comprehensive testing of the Visualization Agent integration.

## 📁 Directory Structure

```
sample_test_payloads/
├── faq_lambda/           # 10 payloads for testing FAQ Lambda (API Gateway)
└── viz_agent_console/    # 10 payloads for testing Viz Agent (AWS Console)
```

---

## 🧪 Part 1: FAQ Lambda Tests (End-to-End)

### Location: `faq_lambda/`

These test the complete flow: **API Gateway → FAQ Lambda → DynamoDB → Redshift → Viz Agent → Response**

### How to Run:

```bash
cd sample_test_payloads/faq_lambda

# Run each test by copying the command from the JSON file
# Example:
cat 01_single_month_revenue.json | jq '.command' | xargs -I {} sh -c "{}"
```

### Test Cases:

| File | Test Case | Expected Result |
|------|-----------|----------------|
| `01_single_month_revenue.json` | Single data point | Line/bar chart with 2+ KPIs |
| `02_last_month_revenue.json` | Last month revenue | Complete visualization |
| `03_past_3_months.json` | 3-month time series | Line chart with trend |
| `04_13_months_metrics.json` | Multi-metric 13 months | Multiple datasets |
| `05_top_5_publishers.json` | Top 5 ranking | Bar chart with ranking |
| `06_with_jq_filter.json` | Extract specific fields | Filtered JSON output |
| `07_save_to_file.json` | Save to file | test_output.json created |
| `08_verbose_headers.json` | Check CORS headers | 200 OK with CORS |
| `09_timing_test.json` | Response time test | < 10 seconds |
| `10_invalid_question_id.json` | Error handling | Graceful error message |

### Quick Test Script:

```bash
#!/bin/bash
# Run all FAQ Lambda tests

echo "Testing FAQ Lambda Integration..."

for file in faq_lambda/*.json; do
    echo "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "Test: $(basename $file)"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    
    # Extract and run the command
    CMD=$(cat $file | jq -r '.command')
    echo "Running: $CMD"
    eval $CMD | jq '.visualization.status // .error' 2>/dev/null || echo "Failed"
    
    sleep 2  # Rate limiting
done
```

---

## 🧪 Part 2: Viz Agent Console Tests (Direct Agent Testing)

### Location: `viz_agent_console/`

These test the Viz Agent directly in the **AWS Bedrock Agent Sandbox**.

### How to Test in AWS Console:

1. **Navigate to Agent Sandbox:**
   - AWS Console → Bedrock → Agent Runtime
   - Select: `viz_runtime`
   - Click: **"Test in sandbox"**

2. **Configure:**
   - **Runtime agent:** `viz_runtime`
   - **Endpoint:** `viz_runtime_prod_endpoint` (NOT DEFAULT!)

3. **Copy Test Payload:**
   ```bash
   cat viz_agent_console/01_single_revenue_point.json
   ```

4. **Paste into Input section** (exclude metadata field if desired)

5. **Click "Run"**

6. **Expected Output:**
   ```json
   {
     "status": "complete",
     "kpis": [...],
     "data": {...},
     "visualization": {...},
     "insights": {...}
   }
   ```

### Test Cases:

| File | Test Case | Expected Chart Type |
|------|-----------|---------------------|
| `01_single_revenue_point.json` | 1 data point | Line or bar chart |
| `02_top_5_vendors.json` | Top 5 categorical | Bar chart |
| `03_time_series_3_months.json` | 3-month trend | Line/area chart |
| `04_percentage_distribution.json` | Distribution % | Pie/donut chart |
| `05_multi_metric_time_series.json` | 3 metrics over time | Multi-dataset line |
| `06_large_dataset_10_items.json` | 10 categorical items | Bar chart |
| `07_two_column_comparison.json` | Actual vs Target | Grouped bar chart |
| `08_empty_result_set.json` | Empty data | Error handling |
| `09_scatter_plot_data.json` | Two numeric cols | Scatter/bar |
| `10_yearly_trend_12_months.json` | Full year | Line/area chart |

---

## 📊 Test Coverage

### Chart Types Tested:
- ✅ Line Chart (time series)
- ✅ Bar Chart (categorical)
- ✅ Area Chart (trends)
- ✅ Pie/Donut Chart (distributions)
- ✅ Grouped Bar Chart (comparisons)
- ✅ Horizontal Bar Chart (rankings)
- ✅ Scatter Plot (correlations)

### Edge Cases:
- ✅ Single data point
- ✅ Empty result set
- ✅ Large datasets (10+ items)
- ✅ Multi-metric datasets
- ✅ Invalid inputs
- ✅ Error handling

### Response Validation:
- ✅ Status code (complete/error)
- ✅ KPIs presence and format
- ✅ Chart type appropriateness
- ✅ Data formatting (Chart.js compatible)
- ✅ Insights quality
- ✅ Metadata completeness

---

## 🚀 Quick Start

### Test FAQ Lambda (Fastest):
```bash
curl "https://486shrrn02.execute-api.us-west-2.amazonaws.com/dev/faq/1" | jq '.visualization.status'
```

### Test Viz Agent Console:
1. Copy payload from `viz_agent_console/02_top_5_vendors.json`
2. Paste in AWS Console Agent Sandbox
3. Click "Run"

---

## 📝 Notes

- **Rate Limiting:** Wait 2-3 seconds between API calls
- **Timeouts:** Each test should complete in < 10 seconds
- **Errors:** Check CloudWatch logs if tests fail:
  ```bash
  aws logs tail /aws/lambda/QuinsightRouterStack-FAQHandler44839645-MbWqp5l6jJlt --follow
  ```

---

## 🎯 Success Criteria

All tests should return:
- ✅ `status: "complete"` (or appropriate error message)
- ✅ 2-4 dynamic KPIs
- ✅ Chart type matches data pattern
- ✅ Chart.js compatible data format
- ✅ 3+ insights (key findings + recommendations)
- ✅ Complete metadata

---

## 🐛 Troubleshooting

### FAQ Lambda Returns Error:
```bash
# Check Lambda logs
aws logs tail /aws/lambda/QuinsightRouterStack-FAQHandler44839645-MbWqp5l6jJlt --since 5m

# Test specific question
curl "https://486shrrn02.execute-api.us-west-2.amazonaws.com/dev/faq/1" | jq '.'
```

### Viz Agent Sandbox Returns 404:
- ✅ Verify endpoint is `viz_runtime_prod_endpoint` (not DEFAULT)
- ✅ Check runtime status: `aws bedrock-agent-runtime describe-agent-runtime --agent-runtime-id viz_runtime-8zM1ns8v0c`
- ✅ Verify you're in `us-west-2` region

### Empty Insights:
- Claude may be unavailable (check SSO login)
- Fallback insights should still generate
- Run: `aws sso login` to refresh credentials

---

## 📈 Performance Benchmarks

| Component | Target Time |
|-----------|-------------|
| DynamoDB read | < 100ms |
| Redshift query | 1-3 sec |
| Viz Agent processing | 2-4 sec |
| Claude insights | 1-3 sec |
| **Total (FAQ Lambda)** | **5-10 sec** |
| **Viz Agent Direct** | **2-5 sec** |

---

## ✅ Testing Checklist

- [ ] All 10 FAQ Lambda tests pass
- [ ] All 10 Viz Agent console tests pass
- [ ] Chart types are appropriate for data
- [ ] KPIs are calculated correctly
- [ ] Insights are relevant and actionable
- [ ] Error handling works (test 08, 10)
- [ ] Response times are acceptable
- [ ] Frontend can render responses

---

**Happy Testing! 🚀**

