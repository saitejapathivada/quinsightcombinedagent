# Personal Loan Questions Model Performance Evaluation Report

**Analysis Date:** December 15, 2025  
**Total Questions Tested:** 69  
**Models Evaluated:** 4

## Executive Summary

This document presents a comprehensive evaluation of model performance across all Personal Loan (PL) non-FAQ questions. The analysis covers 10 question categories with 69 total questions, assessing each model's capability to handle revenue insights, publisher performance, inquiry metrics, loan purpose analysis, geographic analytics, profitability analysis, client-level performance, data dictionary queries, filtering logic, and CPI/conversion metrics.

### Overall Performance Ranking

| Rank | Model | Success Rate | Average Duration | Recommendation |
|------|-------|--------------|-------------------|----------------|
| 1 | nova_micro | 98.6% (68/69) | 18.861s | Primary Recommendation |
| 2 | llama4-scout-17b-instruct-v1 | 97.1% (67/69) | 25.253s | Secondary Recommendation |
| 3 | qwen3-32b-v1 | 95.7% (66/69) | 24.271s | Tertiary Recommendation |
| 4 | nova_lite | 91.3% (63/69) | 36.015s | Acceptable Alternative |

## Detailed Model Analysis

### 1. Nova Micro (us.amazon.nova-micro-v1:0)

**Overall Performance:**
- Success Rate: 68/69 (98.6%)
- Average Duration: 18.861s
- Minimum Duration: 1.740s
- Maximum Duration: 148.360s
- CloudWatch Timings Extracted: 68/69 (98.6%)

**Component Timings (Average):**
- Total Time: 13.868s
- Metadata Time: 1.214s (8.8%)
- Query Execution Time: 10.529s (75.9%)
- Visualization Time: 2.120s (15.3%)
- Overhead: 0.005s (0.0%)

**Strengths:**
- Highest success rate across all evaluated models
- Fastest average response time
- Excellent performance across all question categories
- Consistent CloudWatch timing extraction
- Handles complex queries efficiently
- Good visualization generation capability

**Weaknesses:**
- One failure: "What dimensions are available in this data source?" (No data received)
- One slow query: "Show the affiliate key when publisher name is missing" (148.360s)

**Category Performance:**
- Revenue Insights: 12/12 (100%)
- Publisher Performance: 14/14 (100%)
- Inquiry/Click/Lead Metrics: 13/13 (100%)
- Loan Purpose Insights: 4/4 (100%)
- Profitability/Margin Analysis: 3/3 (100%)
- Client-Level Performance: 5/5 (100%)
- CPI/Conversion Metrics: 3/3 (100%)
- Filtering/Data Logic: 4/4 (100%)
- State/Geography Analytics: 8/8 (100%)
- Data Dictionary/Metadata: 2/3 (66.7%)

**Recommendation:** Primary recommendation based on best overall performance with highest success rate and fastest response times.

---

### 2. Llama4-Scout-17B-Instruct-v1 (us.meta.llama4-scout-17b-instruct-v1:0)

**Overall Performance:**
- Success Rate: 67/69 (97.1%)
- Average Duration: 25.253s
- Minimum Duration: 3.403s
- Maximum Duration: 135.514s
- CloudWatch Timings Extracted: 62/69 (89.9%)

**Component Timings (Average):**
- Total Time: 21.745s
- Metadata Time: 1.517s (7.0%)
- Query Execution Time: 11.002s (50.6%)
- Visualization Time: 9.224s (42.4%)
- Overhead: 0.003s (0.0%)

**Strengths:**
- Very high success rate (97.1%)
- Good visualization generation (42.4% of time)
- Handles complex queries well
- Consistent performance across categories
- Perfect performance in Data Dictionary category

**Weaknesses:**
- Two failures:
  - "Show top 10 publishers by commission for a specific month" (No data received)
  - "Show revenue month wise breakdown for all publisher categories for the entire dataset" (No data received)
- Slower than nova_micro (25.253s vs 18.861s)
- Some queries take very long (max 135.514s)

**Category Performance:**
- Revenue Insights: 11/12 (91.7%)
- Publisher Performance: 13/14 (92.9%)
- Inquiry/Click/Lead Metrics: 13/13 (100%)
- Loan Purpose Insights: 4/4 (100%)
- Profitability/Margin Analysis: 3/3 (100%)
- Client-Level Performance: 5/5 (100%)
- CPI/Conversion Metrics: 3/3 (100%)
- Filtering/Data Logic: 4/4 (100%)
- State/Geography Analytics: 8/8 (100%)
- Data Dictionary/Metadata: 3/3 (100%)

**Recommendation:** Secondary recommendation. Excellent performance with only minor issues. Suitable as backup or fallback option.

---

### 3. Qwen3-32B-v1 (qwen.qwen3-32b-v1:0)

**Overall Performance:**
- Success Rate: 66/69 (95.7%)
- Average Duration: 24.271s
- Minimum Duration: 2.930s
- Maximum Duration: 86.653s
- CloudWatch Timings Extracted: 65/69 (94.2%)

**Component Timings (Average):**
- Total Time: 20.463s
- Metadata Time: 1.399s (6.8%)
- Query Execution Time: 12.185s (59.5%)
- Visualization Time: 6.877s (33.6%)
- Overhead: 0.002s (0.0%)

**Strengths:**
- High success rate (95.7%)
- Good average response time
- Excellent CloudWatch timing extraction
- Balanced component timings
- Handles large result sets well (e.g., 11,985 rows for sub-account queries)
- Perfect performance in Publisher Performance category

**Weaknesses:**
- Three failures:
  - "What is the CPI for Turndown for 2024 and 2025?" (No data received)
  - "Show month-over-month revenue for all data" (No data received)
  - "Show revenue for Credible publishers in April 2025" (No data received)
- Some queries have very long execution times (e.g., 72.243s for publisher breakdown)

**Category Performance:**
- Revenue Insights: 10/12 (83.3%)
- Publisher Performance: 14/14 (100%)
- Inquiry/Click/Lead Metrics: 13/13 (100%)
- Loan Purpose Insights: 4/4 (100%)
- Profitability/Margin Analysis: 3/3 (100%)
- Client-Level Performance: 5/5 (100%)
- CPI/Conversion Metrics: 2/3 (66.7%)
- Filtering/Data Logic: 4/4 (100%)
- State/Geography Analytics: 8/8 (100%)
- Data Dictionary/Metadata: 3/3 (100%)

**Recommendation:** Tertiary recommendation. Strong performance with minor issues in revenue insights and CPI metrics.

---

### 4. Nova Lite (us.amazon.nova-lite-v1:0)

**Overall Performance:**
- Success Rate: 63/69 (91.3%)
- Average Duration: 36.015s
- Minimum Duration: 5.079s
- Maximum Duration: 222.695s
- CloudWatch Timings Extracted: 61/69 (88.4%)

**Component Timings (Average):**
- Total Time: 24.482s
- Metadata Time: 3.222s (13.2%)
- Query Execution Time: 13.494s (55.1%)
- Visualization Time: 7.760s (31.7%)
- Overhead: 0.007s (0.0%)

**Strengths:**
- Good success rate (91.3%)
- Handles most question types well
- Good visualization generation

**Weaknesses:**
- Slower than other models (36.015s average)
- Six failures across multiple categories
- Some very slow queries (max 222.695s)
- Issues with:
  - "What dimensions are available in this data source?" (No data received)
  - "Why is the RPI or revenue inconsistent between two similar queries?" (No data received)
  - "Why do some states have unusually high margin per inquiry?" (No data received)
  - "Show month-over-month revenue for the last 13 months" (No data received)
  - "For Apr '25, show inquiries, revenue, and RPI for top 10 publishers by revenue share" (No data received)
  - "How many metadata records exist for a given publisher?" (No data received)

**Category Performance:**
- Revenue Insights: 10/12 (83.3%)
- Publisher Performance: 13/14 (92.9%)
- Inquiry/Click/Lead Metrics: 13/13 (100%)
- Loan Purpose Insights: 4/4 (100%)
- Profitability/Margin Analysis: 2/3 (66.7%)
- Client-Level Performance: 5/5 (100%)
- CPI/Conversion Metrics: 3/3 (100%)
- Filtering/Data Logic: 3/4 (75.0%)
- State/Geography Analytics: 8/8 (100%)
- Data Dictionary/Metadata: 2/3 (66.7%)

**Recommendation:** Acceptable alternative. Good performance but slower and with more failures than top three models. Consider if cost is a primary factor.

---

## Category-by-Category Analysis

### 1. Revenue Insights (12 questions)

| Model | Success Rate | Average Duration | Notes |
|-------|--------------|-------------------|-------|
| nova_micro | 12/12 (100%) | 9.8s | Perfect performance |
| llama4-scout | 11/12 (91.7%) | 8.2s | Good performance |
| qwen3-32b | 10/12 (83.3%) | 4.8s | Good performance, fast |
| nova_lite | 10/12 (83.3%) | 19.1s | Slower execution |

**Best Performer:** nova_micro with perfect success rate and good speed.

---

### 2. Publisher Performance (14 questions)

| Model | Success Rate | Average Duration | Notes |
|-------|--------------|-------------------|-------|
| nova_micro | 14/14 (100%) | 19.1s | Perfect performance |
| qwen3-32b | 14/14 (100%) | 25.8s | Perfect performance, slower |
| llama4-scout | 13/14 (92.9%) | 30.2s | Good performance |
| nova_lite | 13/14 (92.9%) | 30.5s | Good performance |

**Best Performer:** nova_micro and qwen3-32b both achieve perfect success rates, with nova_micro being faster.

---

### 3. Inquiry / Click / Lead Metrics (13 questions)

| Model | Success Rate | Average Duration | Notes |
|-------|--------------|-------------------|-------|
| nova_micro | 13/13 (100%) | 8.9s | Perfect performance |
| llama4-scout | 13/13 (100%) | 19.3s | Perfect performance, slower |
| qwen3-32b | 13/13 (100%) | 15.2s | Perfect performance |
| nova_lite | 13/13 (100%) | 20.7s | Perfect performance |

**Best Performer:** All models achieve perfect success rates, with nova_micro being fastest.

---

### 4. Loan Purpose Insights (4 questions)

| Model | Success Rate | Average Duration | Notes |
|-------|--------------|-------------------|-------|
| nova_micro | 4/4 (100%) | 18.7s | Perfect performance |
| llama4-scout | 4/4 (100%) | 28.5s | Perfect performance |
| qwen3-32b | 4/4 (100%) | 27.4s | Perfect performance |
| nova_lite | 4/4 (100%) | 27.0s | Perfect performance |

**Best Performer:** All models achieve perfect success rates, with nova_micro being fastest.

---

### 5. Profitability / Margin Analysis (3 questions)

| Model | Success Rate | Average Duration | Notes |
|-------|--------------|-------------------|-------|
| nova_micro | 3/3 (100%) | 9.5s | Perfect performance |
| llama4-scout | 3/3 (100%) | 28.3s | Perfect performance |
| qwen3-32b | 3/3 (100%) | 24.6s | Perfect performance |
| nova_lite | 2/3 (66.7%) | 27.4s | One failure |

**Best Performer:** nova_micro, llama4-scout, and qwen3-32b achieve perfect success rates, with nova_micro being fastest.

---

### 6. Client-Level Performance (5 questions)

| Model | Success Rate | Average Duration | Notes |
|-------|--------------|-------------------|-------|
| nova_micro | 5/5 (100%) | 18.6s | Perfect performance |
| llama4-scout | 5/5 (100%) | 32.1s | Perfect performance |
| qwen3-32b | 5/5 (100%) | 34.2s | Perfect performance |
| nova_lite | 5/5 (100%) | 29.5s | Perfect performance |

**Best Performer:** All models achieve perfect success rates, with nova_micro being fastest.

---

### 7. CPI, Conversion, and Cost Metrics (3 questions)

| Model | Success Rate | Average Duration | Notes |
|-------|--------------|-------------------|-------|
| nova_micro | 3/3 (100%) | 14.4s | Perfect performance |
| llama4-scout | 3/3 (100%) | 14.7s | Perfect performance |
| nova_lite | 3/3 (100%) | 12.5s | Perfect performance |
| qwen3-32b | 2/3 (66.7%) | 50.3s | One failure |

**Best Performer:** nova_micro, llama4-scout, and nova_lite achieve perfect success rates.

---

### 8. Filtering / Data Logic Questions (4 questions)

| Model | Success Rate | Average Duration | Notes |
|-------|--------------|-------------------|-------|
| nova_micro | 4/4 (100%) | 21.4s | Perfect performance |
| llama4-scout | 4/4 (100%) | 60.3s | Perfect performance, slower |
| qwen3-32b | 4/4 (100%) | 19.6s | Perfect performance |
| nova_lite | 3/4 (75.0%) | 30.5s | One failure |

**Best Performer:** nova_micro, llama4-scout, and qwen3-32b achieve perfect success rates, with nova_micro and qwen3-32b being faster.

---

### 9. State / Geography Analytics (8 questions)

| Model | Success Rate | Average Duration | Notes |
|-------|--------------|-------------------|-------|
| nova_micro | 8/8 (100%) | 17.0s | Perfect performance |
| llama4-scout | 8/8 (100%) | 24.1s | Perfect performance |
| qwen3-32b | 8/8 (100%) | 30.0s | Perfect performance |
| nova_lite | 8/8 (100%) | 20.0s | Perfect performance |

**Best Performer:** All models achieve perfect success rates, with nova_micro being fastest.

---

### 10. Data Dictionary / Metadata Questions (3 questions)

| Model | Success Rate | Average Duration | Notes |
|-------|--------------|-------------------|-------|
| llama4-scout | 3/3 (100%) | 14.9s | Perfect performance |
| qwen3-32b | 3/3 (100%) | 20.0s | Perfect performance |
| nova_micro | 2/3 (66.7%) | 14.1s | One failure |
| nova_lite | 2/3 (66.7%) | 20.9s | One failure |

**Best Performer:** llama4-scout and qwen3-32b achieve perfect success rates, with llama4-scout being faster.

---

## Performance Metrics Summary

### Speed Comparison (Average Duration)

1. nova_micro: 18.861s (Fastest)
2. qwen3-32b: 24.271s
3. llama4-scout: 25.253s
4. nova_lite: 36.015s

### Success Rate Comparison

1. nova_micro: 98.6% (68/69) (Highest)
2. llama4-scout: 97.1% (67/69)
3. qwen3-32b: 95.7% (66/69)
4. nova_lite: 91.3% (63/69)

### Reliability (CloudWatch Timing Extraction)

1. nova_micro: 98.6% (68/69) (Highest)
2. qwen3-32b: 94.2% (65/69)
3. llama4-scout: 89.9% (62/69)
4. nova_lite: 88.4% (61/69)

---

## Key Findings

### 1. Nova Micro Demonstrates Superior Performance

Nova Micro achieved the highest success rate at 98.6%, with the fastest average response time of 18.861s. The model demonstrates excellent performance across all question categories with only one failure out of 69 questions. It also has the best CloudWatch timing extraction rate at 98.6%, indicating high reliability and observability.

### 2. Llama4-Scout and Qwen3 Are Strong Alternatives

Both Llama4-Scout and Qwen3 achieve success rates above 95%, with good performance across most categories. They demonstrate reliable CloudWatch timing extraction and are suitable alternatives if nova_micro is unavailable. Llama4-Scout shows particular strength in Data Dictionary queries with perfect performance.

### 3. Nova Lite Provides Acceptable Performance

Nova Lite achieves a 91.3% success rate, which is good but slower than the top three models. It has more failures than the top performers but may be considered if cost is a primary factor.

### 4. Category-Specific Insights

- Revenue Insights: nova_micro achieves perfect performance (12/12)
- Publisher Performance: nova_micro and qwen3-32b achieve perfect performance (14/14)
- Inquiry Metrics: All four models achieve perfect performance (13/13)
- Loan Purpose: All four models achieve perfect performance (4/4)
- Data Dictionary: llama4-scout and qwen3-32b achieve perfect performance (3/3)

---

## Component Timing Analysis

### Metadata Time (Average)

1. nova_micro: 1.214s (8.8%) - Most efficient
2. qwen3-32b: 1.399s (6.8%)
3. llama4-scout: 1.517s (7.0%)
4. nova_lite: 3.222s (13.2%) - Less efficient

### Query Execution Time (Average)

1. nova_micro: 10.529s (75.9%) - Fastest
2. llama4-scout: 11.002s (50.6%)
3. qwen3-32b: 12.185s (59.5%)
4. nova_lite: 13.494s (55.1%)

### Visualization Time (Average)

1. nova_micro: 2.120s (15.3%) - Fastest
2. qwen3-32b: 6.877s (33.6%)
3. nova_lite: 7.760s (31.7%)
4. llama4-scout: 9.224s (42.4%) - Slowest

**Key Insight:** Nova Micro demonstrates the highest efficiency across all components, with particularly fast visualization generation.

---

## Error Pattern Analysis

### Error Types by Model

**Nova Lite:**
- "No data received": 6 occurrences

**Qwen3-32B:**
- "No data received": 3 occurrences

**Llama4-Scout:**
- "No data received": 2 occurrences

**Nova Micro:**
- "No data received": 1 occurrence

**Conclusion:** All models demonstrate occasional data retrieval issues, with nova_micro having the fewest occurrences. The errors are primarily related to data retrieval rather than query generation or execution failures.

---

## Detailed Question Analysis

### Questions Where All Models Succeeded

The following questions were successfully handled by all four evaluated models:

- How many true inquiries were recorded on a specific date?
- What publisher generated the truest inquiries on a specific date?
- Which client generated the most clicks on a specific date?
- Show inquiries month-over-month for a specific publisher
- What client had the most shipped leads in a month?
- Which client had the largest percentage increase in shipped leads month-to-month?
- For "Medical/Dental" loan purpose, what are the top 10 clients by revenue and shipped leads?
- Who are the top publishers for the "Medical/Dental" loan purpose?
- Show top 10 publishers by revenue for a given month
- Group publisher sub-accounts into top-level publishers, then show top 10
- Break down revenue for a publisher by different client categories
- What are the top 5 publishers under each category by revenue?
- Do you find duplicate classification in publisher metadata?
- Get revenue for Turndown for May 2024
- Revenue for June 2023
- Show revenue by state for a specific month
- Show top 10 states by revenue for a specific month
- Show revenue breakdown by client for a specific state

### Questions Where Multiple Models Failed

**What dimensions are available in this data source?**
- Failed: nova_micro, nova_lite
- Succeeded: llama4-scout, qwen3-32b

**Show month-over-month revenue for all data**
- Failed: qwen3-32b
- Succeeded: nova_micro, llama4-scout, nova_lite

**Show month-over-month revenue for the last 13 months**
- Failed: nova_lite
- Succeeded: nova_micro, llama4-scout, qwen3-32b

**What is the CPI for Turndown for 2024 and 2025?**
- Failed: qwen3-32b
- Succeeded: nova_micro, llama4-scout, nova_lite

**Show revenue for Credible publishers in April 2025**
- Failed: qwen3-32b
- Succeeded: nova_micro, llama4-scout, nova_lite

---

## Recommendations

### Primary Recommendation: Nova Micro

**Rationale:**
1. Highest success rate at 98.6%
2. Fastest response times with average of 18.861s
3. Excellent performance across all question categories
4. Best CloudWatch timing extraction at 98.6%
5. Only one minor failure (data dictionary question)
6. Consistent and reliable performance

**Use Cases:**
- Production deployment
- High-volume query processing
- Real-time analytics
- All question categories

### Secondary Recommendation: Llama4-Scout-17B-Instruct-v1

**Rationale:**
1. Very high success rate at 97.1%
2. Good response times with average of 25.253s
3. Perfect performance in Data Dictionary category
4. Reliable CloudWatch timing extraction
5. Only 2 failures out of 69 questions

**Use Cases:**
- Backup or fallback option
- When nova_micro is unavailable
- Data dictionary queries (perfect score)
- Cost-sensitive deployments

### Tertiary Recommendation: Qwen3-32B-v1

**Rationale:**
1. High success rate at 95.7%
2. Good response times with average of 24.271s
3. Perfect Publisher Performance (14/14)
4. Handles large result sets well
5. Good CloudWatch timing extraction

**Use Cases:**
- Alternative option
- Publisher performance queries
- Large dataset queries

### Acceptable Alternative: Nova Lite

**Rationale:**
1. Good success rate at 91.3%
2. Slower than top three models (36.015s average)
3. More failures than top three models
4. May be considered if cost is a primary factor

**Use Cases:**
- Cost-sensitive deployments
- Non-critical query processing
- Backup option when other models unavailable

---

## Cost-Performance Analysis

While exact pricing information is not available in the test data, based on typical model pricing structures:

1. nova_micro: Best performance, likely lower cost (micro tier)
2. nova_lite: Good performance, likely lower cost (lite tier)
3. llama4-scout: Good performance, moderate cost
4. qwen3-32b: Good performance, moderate cost

**Recommendation:** Nova Micro provides the best value proposition with highest performance at likely lower cost.

---

## Conclusion

Based on comprehensive analysis of 69 Personal Loan questions across 10 categories:

**Primary Recommendation: Nova Micro**
- Success Rate: 98.6% (68/69)
- Average Duration: 18.861s
- Performance: Excellent across all categories
- Reliability: Best CloudWatch timing extraction
- Value: Best performance-to-cost ratio

**Secondary Recommendation: Llama4-Scout-17B-Instruct-v1**
- Success Rate: 97.1% (67/69)
- Average Duration: 25.253s
- Performance: Excellent, perfect in Data Dictionary
- Reliability: Good CloudWatch timing extraction

**Tertiary Recommendation: Qwen3-32B-v1**
- Success Rate: 95.7% (66/69)
- Average Duration: 24.271s
- Performance: Very good, perfect in Publisher Performance
- Reliability: Excellent CloudWatch timing extraction

**Acceptable Alternative: Nova Lite**
- Success Rate: 91.3% (63/69)
- Average Duration: 36.015s
- Performance: Good but slower
- Consideration: Use if cost is primary factor

---

## Next Steps

1. Deploy Nova Micro as primary model for PL questions
2. Configure Llama4-Scout as fallback option
3. Monitor performance in production environment
4. Review failed questions to identify improvement opportunities
5. Establish performance baselines and monitoring dashboards

---

**Report Generated:** December 15, 2025  
**Analysis Based On:** Test results from pl-test directory  
**Total Questions Analyzed:** 69  
**Models Evaluated:** 4
