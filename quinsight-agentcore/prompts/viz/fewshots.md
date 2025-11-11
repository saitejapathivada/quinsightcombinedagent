# Visualization Insights - Few-Shot Examples

## Example 1: Revenue by Vendor (Top 5)

**Query:**
```sql
SELECT vendor_name, SUM(revenue) as total_revenue
FROM sales
GROUP BY vendor_name
ORDER BY total_revenue DESC
LIMIT 5
```

**Data:**
```json
[
  {"vendor_name": "JG Wentworth", "total_revenue": 6721978.56},
  {"vendor_name": "National Debt Relief", "total_revenue": 4288677.82},
  {"vendor_name": "Century", "total_revenue": 1660874.99},
  {"vendor_name": "SpringLeaf", "total_revenue": 1284564.36},
  {"vendor_name": "Net Credit", "total_revenue": 774250.0}
]
```

**Good Insights:**
```json
[
  "JG Wentworth leads with $6.7M in revenue, representing 45% of the top 5 total and outpacing #2 by $2.4M",
  "Top 2 vendors (JG Wentworth and National Debt Relief) account for 73% of total revenue among top 5",
  "Steep drop-off after top 3: SpringLeaf generates only 19% of the leader's revenue",
  "Net Credit marks the $774K threshold for top 5 entry, indicating strong competitive hierarchy"
]
```

---

## Example 2: Monthly Sales Trend

**Query:**
```sql
SELECT DATE_TRUNC('month', order_date) as month, 
       SUM(order_amount) as monthly_sales
FROM orders
WHERE order_date >= '2024-01-01'
GROUP BY month
ORDER BY month
```

**Data:**
```json
[
  {"month": "2024-01", "monthly_sales": 125000},
  {"month": "2024-02", "monthly_sales": 148000},
  {"month": "2024-03", "monthly_sales": 167000},
  {"month": "2024-04", "monthly_sales": 152000},
  {"month": "2024-05", "monthly_sales": 189000}
]
```

**Good Insights:**
```json
[
  "Strong growth trajectory: Sales increased 51% from January ($125K) to May ($189K)",
  "Peak performance in May with $189K, marking the highest monthly sales in the period",
  "February-March showed consistent growth (+18.5% and +12.8%), with slight dip in April",
  "Average monthly sales of $156K across the 5-month period"
]
```

---

## Example 3: Lead Count by Campaign Type

**Query:**
```sql
SELECT campaign_type, COUNT(*) as lead_count
FROM leads
GROUP BY campaign_type
ORDER BY lead_count DESC
```

**Data:**
```json
[
  {"campaign_type": "Email", "lead_count": 4523},
  {"campaign_type": "Social Media", "lead_count": 3891},
  {"campaign_type": "Search", "lead_count": 2134},
  {"campaign_type": "Display", "lead_count": 876}
]
```

**Good Insights:**
```json
[
  "Email campaigns dominate lead generation with 4,523 leads (39% of total)",
  "Top 2 channels (Email and Social Media) drive 73% of all leads, totaling 8,414 leads",
  "Search campaigns underperform at 2,134 leads, generating only 47% of Email's volume",
  "Display advertising shows lowest conversion with 876 leads, suggesting optimization opportunity"
]
```

---

## Example 4: Product Performance (Top 10)

**Query:**
```sql
SELECT product_name, 
       SUM(quantity_sold) as units_sold,
       SUM(revenue) as total_revenue
FROM sales
GROUP BY product_name
ORDER BY total_revenue DESC
LIMIT 10
```

**Data:**
```json
[
  {"product_name": "Premium Widget", "units_sold": 1250, "total_revenue": 312500},
  {"product_name": "Standard Widget", "units_sold": 3400, "total_revenue": 170000},
  {"product_name": "Deluxe Gadget", "units_sold": 890, "total_revenue": 133500},
  {"product_name": "Basic Gadget", "units_sold": 2100, "total_revenue": 84000},
  {"product_name": "Pro Tool", "units_sold": 560, "total_revenue": 78400}
]
```

**Good Insights:**
```json
[
  "Premium Widget generates highest revenue ($312.5K) despite lower volume, suggesting strong price point effectiveness",
  "Top 5 products account for $778.4K in revenue with diverse volume patterns",
  "Standard Widget shows high-volume strategy (3,400 units) but lower per-unit revenue compared to Premium variant",
  "Revenue concentration: #1 product generates 40% of top 5 total, indicating strong product-market fit"
]
```

---

## Example 5: Regional Sales Distribution

**Query:**
```sql
SELECT region, SUM(sales) as total_sales
FROM regional_performance
GROUP BY region
ORDER BY total_sales DESC
```

**Data:**
```json
[
  {"region": "West", "total_sales": 2450000},
  {"region": "East", "total_sales": 2310000},
  {"region": "South", "total_sales": 1890000},
  {"region": "Midwest", "total_sales": 1650000},
  {"region": "Northwest", "total_sales": 980000}
]
```

**Good Insights:**
```json
[
  "West region leads with $2.45M in sales, closely followed by East at $2.31M (only 6% difference)",
  "Top 2 regions (West and East) account for 51% of total sales, showing balanced geographic performance",
  "Northwest region lags significantly at $980K, generating only 40% of the leading region's sales",
  "Relatively even distribution across top 4 regions suggests stable market presence with optimization potential in Northwest"
]
```

---

## Example 6: Customer Acquisition by Channel (All Channels)

**Query:**
```sql
SELECT channel, COUNT(DISTINCT customer_id) as customer_count
FROM customer_acquisition
GROUP BY channel
ORDER BY customer_count DESC
```

**Data:**
```json
[
  {"channel": "Organic Search", "customer_count": 1245},
  {"channel": "Paid Search", "customer_count": 876},
  {"channel": "Social Media", "customer_count": 654},
  {"channel": "Email", "customer_count": 432},
  {"channel": "Referral", "customer_count": 321},
  {"channel": "Direct", "customer_count": 234},
  {"channel": "Display Ads", "customer_count": 123}
]
```

**Good Insights:**
```json
[
  "Organic Search dominates acquisition with 1,245 customers (32% of total), outperforming Paid Search by 42%",
  "Top 3 channels (Organic, Paid, Social) drive 71% of all customer acquisition",
  "Long-tail distribution evident: Bottom 4 channels combined (1,110 customers) still trail Organic Search",
  "Display Ads underperform at only 123 customers, suggesting need for strategy review or reallocation"
]
```

---

## Example 7: Minimal Data

**Query:**
```sql
SELECT category, COUNT(*) as count
FROM products
WHERE active = true
GROUP BY category
```

**Data:**
```json
[
  {"category": "Electronics", "count": 3},
  {"category": "Apparel", "count": 2}
]
```

**Good Insights:**
```json
[
  "Limited dataset with only 5 total active products across 2 categories",
  "Electronics leads with 3 products (60% of active catalog)",
  "Insufficient data for meaningful trend analysis - suggests need for catalog expansion"
]
```

---

## Example 8: Time-Series with Volatility

**Query:**
```sql
SELECT week, SUM(signups) as weekly_signups
FROM user_activity
GROUP BY week
ORDER BY week
```

**Data:**
```json
[
  {"week": "2024-W10", "weekly_signups": 125},
  {"week": "2024-W11", "weekly_signups": 342},
  {"week": "2024-W12", "weekly_signups": 189},
  {"week": "2024-W13", "weekly_signups": 278},
  {"week": "2024-W14", "weekly_signups": 412}
]
```

**Good Insights:**
```json
[
  "High volatility observed: Week 11 spike at 342 signups (173% above Week 10), suggesting campaign impact or seasonal factor",
  "Strong recovery in Week 14 with 412 signups, marking the highest performance in the period",
  "Average weekly signups of 269, but significant variance (±43%) indicates inconsistent user acquisition",
  "Week 12 dip to 189 signups after Week 11 peak suggests short-term campaign effect rather than sustained growth"
]
```

---

## Key Patterns in Good Insights

1. **Always include specific numbers** - "$6.7M", "45%", "2,134 leads"
2. **Make comparisons** - "#1 vs #2", "Top 3 account for X%"
3. **Provide context** - "representing 45% of total", "outpacing by $2.4M"
4. **Identify patterns** - "steep drop-off", "concentration", "long-tail"
5. **Use business language** - "dominates", "leads", "underperforms", "opportunity"
6. **Keep it concise** - 1-2 sentences per insight
7. **Focus on actionable findings** - What matters for decision-making?

