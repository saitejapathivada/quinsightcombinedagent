# Few-Shot Examples for Visualization Agent

**CRITICAL - JSON Format**: All examples below show **valid, parseable JSON**. Your output MUST follow the same format:
- Valid JSON syntax (no trailing quotes, missing/extra commas, unescaped quotes)
- No markdown code blocks (```json ... ```) - output raw JSON only
- All strings properly quoted and escaped
- All brackets and braces balanced
- Can be parsed by `JSON.parse()` without errors

See the **JSON FORMAT REQUIREMENTS** section in `system_v4.md` for syntax rules.

**Rule**: Do not output a tabular visualization (including in `alternative_views`). If data is large, summarize/limit and choose a chart.

**Note**: All examples use the standard config structure shown in Example 1. Use the same config format for all charts.

---

## Example 1: Line Chart (Time Series)

**Input:**
```
SQL Query:
SELECT month, revenue FROM sales WHERE month >= '2025-01-01' ORDER BY month

Query Results (5 rows):
[{"month": "2025-01-01 00:00:00", "revenue": 1200000}, {"month": "2025-02-01 00:00:00", "revenue": 1350000}, {"month": "2025-03-01 00:00:00", "revenue": 1420000}, {"month": "2025-04-01 00:00:00", "revenue": 1580000}, {"month": "2025-05-01 00:00:00", "revenue": 1650000}]

Generate the visualization JSON following the structure and guidelines in your system prompt.
```

**Output:**
```json
{"query": "SELECT month, revenue FROM sales WHERE month >= '2025-01-01' ORDER BY month", "result": [{"month": "2025-01-01 00:00:00", "revenue": 1200000}, {"month": "2025-02-01 00:00:00", "revenue": 1350000}, {"month": "2025-03-01 00:00:00", "revenue": 1420000}, {"month": "2025-04-01 00:00:00", "revenue": 1580000}, {"month": "2025-05-01 00:00:00", "revenue": 1650000}], "visualization": {"status": "complete", "kpis": [{"label": "Total Revenue", "value": "$7.2M", "icon": "dollar-sign", "trend": "+37.5%"}, {"label": "Avg Monthly", "value": "$1.4M", "icon": "chart-bar", "trend": null}, {"label": "Growth Rate", "value": "7.5%", "icon": "trending-up", "trend": null}], "data": {"columns": ["month", "revenue"], "rows": [{"month": "2025-01-01 00:00:00", "revenue": 1200000}, {"month": "2025-02-01 00:00:00", "revenue": 1350000}, {"month": "2025-03-01 00:00:00", "revenue": 1420000}, {"month": "2025-04-01 00:00:00", "revenue": 1580000}, {"month": "2025-05-01 00:00:00", "revenue": 1650000}]}, "visualization": {"type": "line_chart", "title": "Monthly Revenue Trend", "chart_data": {"data": [{"name": "Jan", "revenue": 1200000}, {"name": "Feb", "revenue": 1350000}, {"name": "Mar", "revenue": 1420000}, {"name": "Apr", "revenue": 1580000}, {"name": "May", "revenue": 1650000}], "dataKeys": [{"key": "revenue", "name": "Revenue", "stroke": "#3b82f6", "fill": "rgba(59, 130, 246, 0.2)"}], "xAxisKey": "name", "xAxisLabel": "Month", "yAxisLabel": "Revenue ($)"}, "config":{"width":"100%","height":400,"margin":{"top":20,"right":30,"left":20,"bottom":5},"cartesianGrid":{"strokeDasharray":"3 3","stroke":"rgba(75,85,99,0.3)","vertical":false},"xAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"}},"yAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"},"domain":[0,"auto"]},"tooltip":{"contentStyle":{"backgroundColor":"rgba(17,24,39,0.95)","border":"1px solid rgba(59,130,246,0.3)","borderRadius":"8px","padding":"12px","color":"#fff"}},"legend":{"wrapperStyle":{"paddingTop":"20px"}},"responsive":true}, "alternative_views": [{"type": "area_chart", "description": "Area chart to emphasize volume"}, {"type": "bar_chart", "description": "Bar chart for month comparison"}]}, "insights": {"key_findings": ["Revenue shows consistent upward trend, increasing from $1.2M to $1.65M", "Month-over-month growth averages 12.5% with strongest in April (11.3%)", "Total 5-month revenue of $7.2M indicates strong performance trajectory"], "recommendations": [{"category": "Trend Analysis", "text": "Maintain momentum by analyzing factors driving April's peak growth and replicate strategies.", "color": "blue"}, {"category": "Growth Opportunity", "text": "With consistent growth pattern, consider expanding capacity to capture market opportunities.", "color": "green"}]}, "metadata": {"row_count": 5, "column_count": 2, "columns": ["month", "revenue"], "chart_reasoning": "Time series data - line chart best shows trend over time", "question_id": null, "source": null}}}
```

---

## Example 2: Area Chart (Anomaly Detection)

**Input:**
```
SQL Query:
SELECT week, revenue FROM sales WHERE month='Nov 2025' ORDER BY week

Query Results (3 rows):
[{"week": "2025-10-27T00:00:00", "revenue": 168345.96}, {"week": "2025-11-03T00:00:00", "revenue": 1595098.97}, {"week": "2025-11-10T00:00:00", "revenue": 0.0}]

Generate the visualization JSON following the structure and guidelines in your system prompt.
```

**Output:**
```json
{"query": "SELECT week, revenue FROM sales WHERE month='Nov 2025' ORDER BY week", "result": [{"week": "2025-10-27T00:00:00", "revenue": 168345.96}, {"week": "2025-11-03T00:00:00", "revenue": 1595098.97}, {"week": "2025-11-10T00:00:00", "revenue": 0.0}], "visualization": {"status": "complete", "kpis": [{"label": "Total Revenue", "value": "$1.8M", "icon": "dollar-sign", "trend": "-100.0%", "status": "critical", "subtitle": "3-week total"}, {"label": "Weekly Average", "value": "$587.8K", "icon": "calculator", "trend": null}, {"label": "Peak Week", "value": "$1.6M", "icon": "trending-up", "trend": "+847%"}], "data": {"columns": ["week", "revenue"], "rows": [{"week": "2025-10-27T00:00:00", "revenue": 168345.96}, {"week": "2025-11-03T00:00:00", "revenue": 1595098.97}, {"week": "2025-11-10T00:00:00", "revenue": 0.0}]}, "visualization": {"type": "area_chart", "title": "Weekly Revenue Trend - Critical Anomaly", "chart_data": {"data": [{"name": "Oct 27", "revenue": 168345.96}, {"name": "Nov 3", "revenue": 1595098.97}, {"name": "Nov 10", "revenue": 0.0}], "dataKeys": [{"key": "revenue", "name": "Revenue", "stroke": "#3b82f6", "strokeWidth": 3, "fill": "url(#colorRevenue)"}], "xAxisKey": "name", "xAxisLabel": "Week", "yAxisLabel": "Revenue ($)"}, "gradients": [{"id": "colorRevenue", "type": "linear", "x1": "0", "y1": "0", "x2": "0", "y2": "1", "stops": [{"offset": "0%", "stopColor": "#3b82f6", "stopOpacity": 0.8}, {"offset": "95%", "stopColor": "#3b82f6", "stopOpacity": 0.05}]}], "referenceLines": [{"type": "horizontal", "value": 587814, "label": "Avg: $587K", "stroke": "#f59e0b", "strokeDasharray": "5 5", "strokeWidth": 2}, {"type": "horizontal", "value": 0, "label": "Zero Revenue", "stroke": "#ef4444", "strokeDasharray": "3 3", "strokeWidth": 2}], "config":{"width":"100%","height":400,"margin":{"top":20,"right":30,"left":20,"bottom":5},"cartesianGrid":{"strokeDasharray":"3 3","stroke":"rgba(75,85,99,0.3)","vertical":false},"xAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"}},"yAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"},"domain":[0,"auto"]},"tooltip":{"contentStyle":{"backgroundColor":"rgba(17,24,39,0.95)","border":"1px solid rgba(59,130,246,0.3)","borderRadius":"8px","padding":"12px","color":"#fff"}},"legend":{"wrapperStyle":{"paddingTop":"20px"}},"responsive":true}, "alternative_views": [{"type": "line_chart", "description": "Line chart without fill"}, {"type": "bar_chart", "description": "Bar chart for comparison"}]}, "insights": {"key_findings": ["Revenue dropped 100% from $1.6M to $0 (Nov 10)", "Previous week spiked 847% ($168K→$1.6M)", "High volatility: CV=140%, avg=$587K"], "recommendations": [{"category": "Data Quality", "text": "URGENT: Verify Nov 10 data. Check ETL logs and source systems.", "color": "orange", "priority": "high", "metrics": {"impact": "$1.6M/week", "deviation": "100%"}, "actions": ["Check ETL pipeline logs", "Verify source connectivity", "Contact data engineering"]}, {"category": "Revenue Analysis", "text": "Investigate Nov 3 spike (847%). Check for one-time deals or data errors.", "color": "blue", "priority": "medium"}]}, "metadata": {"row_count": 3, "column_count": 2, "columns": ["week", "revenue"], "chart_reasoning": "Time-series with critical anomaly. Area chart emphasizes drop magnitude.", "question_id": null, "source": null}}}
```

---

## Example 3: Bar Chart (Categorical)

**Input:**
```
SQL Query:
SELECT region, total_sales FROM regional_sales ORDER BY total_sales DESC LIMIT 5

Query Results (5 rows):
[{"region": "West", "total_sales": 4500000}, {"region": "East", "total_sales": 3800000}, {"region": "South", "total_sales": 3200000}, {"region": "North", "total_sales": 2900000}, {"region": "Central", "total_sales": 2100000}]

Generate the visualization JSON following the structure and guidelines in your system prompt.
```

**Output:**
```json
{"query": "SELECT region, total_sales FROM regional_sales ORDER BY total_sales DESC LIMIT 5", "result": [{"region": "West", "total_sales": 4500000}, {"region": "East", "total_sales": 3800000}, {"region": "South", "total_sales": 3200000}, {"region": "North", "total_sales": 2900000}, {"region": "Central", "total_sales": 2100000}], "visualization": {"status": "complete", "kpis": [{"label": "Total Sales", "value": "$16.5M", "icon": "dollar-sign", "trend": null}, {"label": "Top Region", "value": "West", "icon": "chart-bar", "trend": "+21.2%"}, {"label": "Regions", "value": "5", "icon": "hash", "trend": null}], "data": {"columns": ["region", "total_sales"], "rows": [{"region": "West", "total_sales": 4500000}, {"region": "East", "total_sales": 3800000}, {"region": "South", "total_sales": 3200000}, {"region": "North", "total_sales": 2900000}, {"region": "Central", "total_sales": 2100000}]}, "visualization": {"type": "bar_chart", "title": "Sales by Region", "chart_data": {"data": [{"name": "West", "sales": 4500000}, {"name": "East", "sales": 3800000}, {"name": "South", "sales": 3200000}, {"name": "North", "sales": 2900000}, {"name": "Central", "sales": 2100000}], "dataKeys": [{"key": "sales", "name": "Total Sales", "stroke": "#3b82f6", "fill": "#3b82f6"}], "xAxisKey": "name", "xAxisLabel": "Region", "yAxisLabel": "Sales ($)"}, "config":{"width":"100%","height":400,"margin":{"top":20,"right":30,"left":20,"bottom":5},"cartesianGrid":{"strokeDasharray":"3 3","stroke":"rgba(75,85,99,0.3)","vertical":false},"xAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"}},"yAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"},"domain":[0,"auto"]},"tooltip":{"contentStyle":{"backgroundColor":"rgba(17,24,39,0.95)","border":"1px solid rgba(59,130,246,0.3)","borderRadius":"8px","padding":"12px","color":"#fff"}},"legend":{"wrapperStyle":{"paddingTop":"20px"}},"responsive":true}, "alternative_views": [{"type": "horizontal_bar_chart", "description": "Horizontal bars for better readability"}, {"type": "pie_chart", "description": "Pie chart showing regional share"}]}, "insights": {"key_findings": ["West region leads with $4.5M (27% of total), 18.4% ahead of East", "Top 3 regions account for 70% of total sales ($11.5M out of $16.5M)", "Central region trails at $2.1M, representing only 12.7% of total"], "recommendations": [{"category": "Growth Opportunity", "text": "Focus expansion efforts on Central region which shows growth potential.", "color": "green"}, {"category": "Performance Analysis", "text": "Analyze successful strategies in West and East to replicate elsewhere.", "color": "blue"}]}, "metadata": {"row_count": 5, "column_count": 2, "columns": ["region", "total_sales"], "chart_reasoning": "Categorical comparison - bar chart effectively compares values across regions", "question_id": null, "source": null}}
```

---

## Example 4: Grouped Bar Chart (Multiple Metrics)

**Input:**
```
SQL Query:
SELECT quarter, revenue, profit FROM quarterly_financials ORDER BY quarter

Query Results (4 rows):
[{"quarter": "Q1", "revenue": 5000000, "profit": 1200000}, {"quarter": "Q2", "revenue": 5500000, "profit": 1350000}, {"quarter": "Q3", "revenue": 5800000, "profit": 1450000}, {"quarter": "Q4", "revenue": 6200000, "profit": 1550000}]

Generate the visualization JSON following the structure and guidelines in your system prompt.
```

**Output:**
```json
{"query": "SELECT quarter, revenue, profit FROM quarterly_financials ORDER BY quarter", "result": [{"quarter": "Q1", "revenue": 5000000, "profit": 1200000}, {"quarter": "Q2", "revenue": 5500000, "profit": 1350000}, {"quarter": "Q3", "revenue": 5800000, "profit": 1450000}, {"quarter": "Q4", "revenue": 6200000, "profit": 1550000}], "visualization": {"status": "complete", "kpis": [{"label": "Total Revenue", "value": "$22.5M", "icon": "dollar-sign", "trend": "+24.0%"}, {"label": "Total Profit", "value": "$5.55M", "icon": "calculator", "trend": "+14.8%"}, {"label": "Profit Margin", "value": "24.7%", "icon": "percent", "trend": null}], "data": {"columns": ["quarter", "revenue", "profit"], "rows": [{"quarter": "Q1", "revenue": 5000000, "profit": 1200000}, {"quarter": "Q2", "revenue": 5500000, "profit": 1350000}, {"quarter": "Q3", "revenue": 5800000, "profit": 1450000}, {"quarter": "Q4", "revenue": 6200000, "profit": 1550000}]}, "visualization": {"type": "grouped_bar_chart", "title": "Quarterly Revenue and Profit", "chart_data": {"data": [{"name": "Q1", "revenue": 5000000, "profit": 1200000}, {"name": "Q2", "revenue": 5500000, "profit": 1350000}, {"name": "Q3", "revenue": 5800000, "profit": 1450000}, {"name": "Q4", "revenue": 6200000, "profit": 1550000}], "dataKeys": [{"key": "revenue", "name": "Revenue", "stroke": "#3b82f6", "fill": "#3b82f6"}, {"key": "profit", "name": "Profit", "stroke": "#22c55e", "fill": "#22c55e"}], "xAxisKey": "name", "xAxisLabel": "Quarter", "yAxisLabel": "Amount ($)"}, "config":{"width":"100%","height":400,"margin":{"top":20,"right":30,"left":20,"bottom":5},"cartesianGrid":{"strokeDasharray":"3 3","stroke":"rgba(75,85,99,0.3)","vertical":false},"xAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"}},"yAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"},"domain":[0,"auto"]},"tooltip":{"contentStyle":{"backgroundColor":"rgba(17,24,39,0.95)","border":"1px solid rgba(59,130,246,0.3)","borderRadius":"8px","padding":"12px","color":"#fff"}},"legend":{"wrapperStyle":{"paddingTop":"20px"}},"responsive":true}, "alternative_views": [{"type": "line_chart", "description": "Line chart showing trends"}, {"type": "area_chart", "description": "Stacked area chart"}]}, "insights": {"key_findings": ["Both revenue and profit show steady growth, Q4 strongest at $6.2M revenue", "Profit margin consistent around 24-25% across all quarters", "Q4 performance is 24% higher in revenue compared to Q1"], "recommendations": [{"category": "Trend Analysis", "text": "Strong Q4 finish suggests seasonal patterns - analyze success factors.", "color": "blue"}, {"category": "Strategic Planning", "text": "Consistent profit margins indicate efficiency - focus on scaling revenue.", "color": "green"}]}, "metadata": {"row_count": 4, "column_count": 3, "columns": ["quarter", "revenue", "profit"], "chart_reasoning": "Multiple metrics per category - grouped bar chart allows side-by-side comparison", "question_id": null, "source": null}}
```

---

## Example 5: Pie Chart (Percentage Breakdown)

**Input:**
```
SQL Query:
SELECT product_category, sales_amount FROM category_sales ORDER BY sales_amount DESC

Query Results (5 rows):
[{"product_category": "Electronics", "sales_amount": 8500000}, {"product_category": "Clothing", "sales_amount": 5200000}, {"product_category": "Home & Garden", "sales_amount": 3800000}, {"product_category": "Sports", "sales_amount": 2100000}, {"product_category": "Books", "sales_amount": 1400000}]

Generate the visualization JSON following the structure and guidelines in your system prompt.
```

**Output:**
```json
{"query": "SELECT product_category, sales_amount FROM category_sales ORDER BY sales_amount DESC", "result": [{"product_category": "Electronics", "sales_amount": 8500000}, {"product_category": "Clothing", "sales_amount": 5200000}, {"product_category": "Home & Garden", "sales_amount": 3800000}, {"product_category": "Sports", "sales_amount": 2100000}, {"product_category": "Books", "sales_amount": 1400000}], "visualization": {"status": "complete", "kpis": [{"label": "Total Sales", "value": "$21M", "icon": "dollar-sign", "trend": null}, {"label": "Top Category", "value": "Electronics", "icon": "chart-bar", "trend": "40.5%"}, {"label": "Categories", "value": "5", "icon": "hash", "trend": null}], "data": {"columns": ["product_category", "sales_amount"], "rows": [{"product_category": "Electronics", "sales_amount": 8500000}, {"product_category": "Clothing", "sales_amount": 5200000}, {"product_category": "Home & Garden", "sales_amount": 3800000}, {"product_category": "Sports", "sales_amount": 2100000}, {"product_category": "Books", "sales_amount": 1400000}]}, "visualization": {"type": "pie_chart", "title": "Sales by Product Category", "chart_data": {"data": [{"name": "Electronics", "value": 8500000}, {"name": "Clothing", "value": 5200000}, {"name": "Home & Garden", "value": 3800000}, {"name": "Sports", "value": 2100000}, {"name": "Books", "value": 1400000}], "dataKeys": [{"key": "value", "name": "Sales Amount", "stroke": "#fff", "fill": "#3b82f6"}], "nameKey": "name", "valueKey": "value"}, "config": {"width": "100%", "height": 400, "margin": {"top": 20, "right": 30, "left": 20, "bottom": 5}, "colors": ["#3b82f6", "#22c55e", "#f59e0b", "#ef4444", "#8b5cf6"], "tooltip": {"contentStyle": {"backgroundColor": "rgba(17, 24, 39, 0.95)", "border": "1px solid rgba(59, 130, 246, 0.3)", "borderRadius": "8px", "padding": "12px", "color": "#fff"}}, "legend": {"wrapperStyle": {"paddingTop": "20px"}}, "responsive": true}, "alternative_views": [{"type": "bar_chart", "description": "Bar chart for absolute values"}, {"type": "horizontal_bar_chart", "description": "Horizontal bars"}]}, "insights": {"key_findings": ["Electronics dominates with $8.5M (40.5% share), nearly double Clothing", "Top 3 categories account for 83% of total sales ($17.5M)", "Books category smallest at $1.4M (6.7% share), growth opportunity"], "recommendations": [{"category": "Growth Opportunity", "text": "Books category shows expansion potential - consider marketing campaigns.", "color": "green"}, {"category": "Strategic Planning", "text": "Leverage Electronics strength while diversifying portfolio.", "color": "blue"}]}, "metadata": {"row_count": 5, "column_count": 2, "columns": ["product_category", "sales_amount"], "chart_reasoning": "Percentage breakdown - pie chart shows proportional distribution", "question_id": null, "source": null}}
```

---

---

## Example 6: Multi-Line Chart (Multiple Metrics)

**Input:**
```
SQL Query:
SELECT month, revenue, profit, cost FROM financials ORDER BY month

Query Results (2 rows):
[{"month": "2025-01-01 00:00:00", "revenue": 1200000, "profit": 300000, "cost": 900000}, {"month": "2025-02-01 00:00:00", "revenue": 1350000, "profit": 350000, "cost": 1000000}]

Generate the visualization JSON following the structure and guidelines in your system prompt.
```

**Output:**
```json
{"query": "SELECT month, revenue, profit, cost FROM financials ORDER BY month", "result": [{"month": "2025-01-01 00:00:00", "revenue": 1200000, "profit": 300000, "cost": 900000}, {"month": "2025-02-01 00:00:00", "revenue": 1350000, "profit": 350000, "cost": 1000000}], "visualization": {"status": "complete", "kpis": [{"label": "Total Revenue", "value": "$2.55M", "icon": "dollar-sign", "trend": "+12.5%"}, {"label": "Total Profit", "value": "$650K", "icon": "calculator", "trend": "+16.7%"}, {"label": "Avg Margin", "value": "25.5%", "icon": "percent", "trend": null}], "data": {"columns": ["month", "revenue", "profit", "cost"], "rows": [{"month": "2025-01-01 00:00:00", "revenue": 1200000, "profit": 300000, "cost": 900000}, {"month": "2025-02-01 00:00:00", "revenue": 1350000, "profit": 350000, "cost": 1000000}]}, "visualization": {"type": "multi_line_chart", "title": "Revenue, Profit, and Cost Trends", "chart_data": {"data": [{"name": "Jan", "revenue": 1200000, "profit": 300000, "cost": 900000}, {"name": "Feb", "revenue": 1350000, "profit": 350000, "cost": 1000000}], "dataKeys": [{"key": "revenue", "name": "Revenue", "stroke": "#3b82f6", "fill": "rgba(59, 130, 246, 0.2)"}, {"key": "profit", "name": "Profit", "stroke": "#22c55e", "fill": "rgba(34, 197, 94, 0.2)"}, {"key": "cost", "name": "Cost", "stroke": "#ef4444", "fill": "rgba(239, 68, 68, 0.2)"}], "xAxisKey": "name", "xAxisLabel": "Month", "yAxisLabel": "Amount ($)"}, "config":{"width":"100%","height":400,"margin":{"top":20,"right":30,"left":20,"bottom":5},"cartesianGrid":{"strokeDasharray":"3 3","stroke":"rgba(75,85,99,0.3)","vertical":false},"xAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"}},"yAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"},"domain":[0,"auto"]},"tooltip":{"contentStyle":{"backgroundColor":"rgba(17,24,39,0.95)","border":"1px solid rgba(59,130,246,0.3)","borderRadius":"8px","padding":"12px","color":"#fff"}},"legend":{"wrapperStyle":{"paddingTop":"20px"}},"responsive":true}, "alternative_views": [{"type": "grouped_bar_chart", "description": "Grouped bars for comparison"}, {"type": "area_chart", "description": "Area chart view"}]}, "insights": {"key_findings": ["Revenue and profit show parallel growth (12.5% and 16.7%)", "Cost increases at slower rate (11.1%) than revenue, improving margins", "Profit margin improved from 25% to 25.9% month-over-month"], "recommendations": [{"category": "Performance Analysis", "text": "Maintain cost control while scaling revenue to improve profitability.", "color": "green"}, {"category": "Trend Analysis", "text": "Positive trend in all metrics suggests strong operational efficiency.", "color": "blue"}]}, "metadata": {"row_count": 2, "column_count": 4, "columns": ["month", "revenue", "profit", "cost"], "chart_reasoning": "Multiple metrics over time - multi-line chart shows parallel trends", "question_id": null, "source": null}}
```

---

## Example 7: Stacked Area Chart (Cumulative Metrics)

**Input:**
```
SQL Query:
SELECT month, online_sales, retail_sales, wholesale_sales FROM sales_by_channel ORDER BY month

Query Results (2 rows):
[{"month": "2025-01-01 00:00:00", "online_sales": 2000000, "retail_sales": 1500000, "wholesale_sales": 1000000}, {"month": "2025-02-01 00:00:00", "online_sales": 2200000, "retail_sales": 1600000, "wholesale_sales": 1100000}]

Generate the visualization JSON following the structure and guidelines in your system prompt.
```

**Output:**
```json
{"query": "SELECT month, online_sales, retail_sales, wholesale_sales FROM sales_by_channel ORDER BY month", "result": [{"month": "2025-01-01 00:00:00", "online_sales": 2000000, "retail_sales": 1500000, "wholesale_sales": 1000000}, {"month": "2025-02-01 00:00:00", "online_sales": 2200000, "retail_sales": 1600000, "wholesale_sales": 1100000}], "visualization": {"status": "complete", "kpis": [{"label": "Total Sales", "value": "$9.4M", "icon": "dollar-sign", "trend": "+8.9%"}, {"label": "Online Share", "value": "46.8%", "icon": "percent", "trend": null}, {"label": "Channels", "value": "3", "icon": "hash", "trend": null}], "data": {"columns": ["month", "online_sales", "retail_sales", "wholesale_sales"], "rows": [{"month": "2025-01-01 00:00:00", "online_sales": 2000000, "retail_sales": 1500000, "wholesale_sales": 1000000}, {"month": "2025-02-01 00:00:00", "online_sales": 2200000, "retail_sales": 1600000, "wholesale_sales": 1100000}]}, "visualization": {"type": "stacked_area_chart", "title": "Sales by Channel (Stacked)", "chart_data": {"data": [{"name": "Jan", "online_sales": 2000000, "retail_sales": 1500000, "wholesale_sales": 1000000}, {"name": "Feb", "online_sales": 2200000, "retail_sales": 1600000, "wholesale_sales": 1100000}], "dataKeys": [{"key": "online_sales", "name": "Online", "stroke": "#3b82f6", "fill": "url(#colorOnline)", "stackId": "1"}, {"key": "retail_sales", "name": "Retail", "stroke": "#22c55e", "fill": "url(#colorRetail)", "stackId": "1"}, {"key": "wholesale_sales", "name": "Wholesale", "stroke": "#f97316", "fill": "url(#colorWholesale)", "stackId": "1"}], "xAxisKey": "name", "xAxisLabel": "Month", "yAxisLabel": "Sales ($)"}, "gradients": [{"id": "colorOnline", "type": "linear", "x1": "0", "y1": "0", "x2": "0", "y2": "1", "stops": [{"offset": "0%", "stopColor": "#3b82f6", "stopOpacity": 0.8}, {"offset": "95%", "stopColor": "#3b82f6", "stopOpacity": 0.05}]}, {"id": "colorRetail", "type": "linear", "x1": "0", "y1": "0", "x2": "0", "y2": "1", "stops": [{"offset": "0%", "stopColor": "#22c55e", "stopOpacity": 0.8}, {"offset": "95%", "stopColor": "#22c55e", "stopOpacity": 0.05}]}, {"id": "colorWholesale", "type": "linear", "x1": "0", "y1": "0", "x2": "0", "y2": "1", "stops": [{"offset": "0%", "stopColor": "#f97316", "stopOpacity": 0.8}, {"offset": "95%", "stopColor": "#f97316", "stopOpacity": 0.05}]}], "config":{"width":"100%","height":400,"margin":{"top":20,"right":30,"left":20,"bottom":5},"cartesianGrid":{"strokeDasharray":"3 3","stroke":"rgba(75,85,99,0.3)","vertical":false},"xAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"}},"yAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"},"domain":[0,"auto"]},"tooltip":{"contentStyle":{"backgroundColor":"rgba(17,24,39,0.95)","border":"1px solid rgba(59,130,246,0.3)","borderRadius":"8px","padding":"12px","color":"#fff"}},"legend":{"wrapperStyle":{"paddingTop":"20px"}},"responsive":true}, "alternative_views": [{"type": "grouped_bar_chart", "description": "Grouped bars for side-by-side comparison"}, {"type": "area_chart", "description": "Single area chart"}]}, "insights": {"key_findings": ["Online sales lead at $4.2M (46.8% of total), growing 10% MoM", "All channels show growth with online fastest at 10% vs 6.7% retail", "Total sales increased 8.9% to $4.9M in February"], "recommendations": [{"category": "Growth Opportunity", "text": "Leverage online channel strength while maintaining retail presence.", "color": "green"}, {"category": "Strategic Planning", "text": "Balanced growth across channels indicates healthy diversification.", "color": "blue"}]}, "metadata": {"row_count": 2, "column_count": 4, "columns": ["month", "online_sales", "retail_sales", "wholesale_sales"], "chart_reasoning": "Cumulative metrics over time - stacked area shows total and composition", "question_id": null, "source": null}}
```

---

## Example 8: Step Line Chart (Discrete Changes)

**Input:**
```
SQL Query:
SELECT day, inventory_level FROM inventory WHERE day >= '2025-01-01' ORDER BY day

Query Results (4 rows):
[{"day": "2025-01-01 00:00:00", "inventory_level": 1000}, {"day": "2025-01-02 00:00:00", "inventory_level": 1000}, {"day": "2025-01-03 00:00:00", "inventory_level": 1500}, {"day": "2025-01-04 00:00:00", "inventory_level": 1500}]

Generate the visualization JSON following the structure and guidelines in your system prompt.
```

**Output:**
```json
{"query": "SELECT day, inventory_level FROM inventory WHERE day >= '2025-01-01' ORDER BY day", "result": [{"day": "2025-01-01 00:00:00", "inventory_level": 1000}, {"day": "2025-01-02 00:00:00", "inventory_level": 1000}, {"day": "2025-01-03 00:00:00", "inventory_level": 1500}, {"day": "2025-01-04 00:00:00", "inventory_level": 1500}], "visualization": {"status": "complete", "kpis": [{"label": "Current Inventory", "value": "1,500", "icon": "hash", "trend": "+50%"}, {"label": "Avg Level", "value": "1,250", "icon": "calculator", "trend": null}, {"label": "Days Tracked", "value": "4", "icon": "activity", "trend": null}], "data": {"columns": ["day", "inventory_level"], "rows": [{"day": "2025-01-01 00:00:00", "inventory_level": 1000}, {"day": "2025-01-02 00:00:00", "inventory_level": 1000}, {"day": "2025-01-03 00:00:00", "inventory_level": 1500}, {"day": "2025-01-04 00:00:00", "inventory_level": 1500}]}, "visualization": {"type": "step_line", "title": "Inventory Levels (Step)", "chart_data": {"data": [{"name": "Jan 1", "inventory": 1000}, {"name": "Jan 2", "inventory": 1000}, {"name": "Jan 3", "inventory": 1500}, {"name": "Jan 4", "inventory": 1500}], "dataKeys": [{"key": "inventory", "name": "Inventory Level", "stroke": "#3b82f6", "strokeWidth": 2, "dot": true}], "xAxisKey": "name", "xAxisLabel": "Day", "yAxisLabel": "Units"}, "config":{"width":"100%","height":400,"margin":{"top":20,"right":30,"left":20,"bottom":5},"cartesianGrid":{"strokeDasharray":"3 3","stroke":"rgba(75,85,99,0.3)","vertical":false},"xAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"}},"yAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"},"domain":[0,"auto"]},"tooltip":{"contentStyle":{"backgroundColor":"rgba(17,24,39,0.95)","border":"1px solid rgba(59,130,246,0.3)","borderRadius":"8px","padding":"12px","color":"#fff"}},"legend":{"wrapperStyle":{"paddingTop":"20px"}},"responsive":true}, "alternative_views": [{"type": "line_chart", "description": "Continuous line chart"}, {"type": "bar_chart", "description": "Bar chart view"}]}, "insights": {"key_findings": ["Inventory increased 50% from 1,000 to 1,500 units on Jan 3", "Level remained stable at 1,500 units for 2 consecutive days", "Step pattern indicates discrete restocking events"], "recommendations": [{"category": "Inventory Management", "text": "Monitor restocking frequency to optimize inventory levels.", "color": "blue"}, {"category": "Performance Analysis", "text": "Stable levels suggest effective inventory control.", "color": "green"}]}, "metadata": {"row_count": 4, "column_count": 2, "columns": ["day", "inventory_level"], "chart_reasoning": "Discrete changes - step line shows level transitions clearly", "question_id": null, "source": null}}
```

---

## Example 9: Stacked Bar Chart (Cumulative Totals)

**Input:**
```
SQL Query:
SELECT quarter, online, retail, wholesale FROM sales_by_channel ORDER BY quarter

Query Results (2 rows):
[{"quarter": "Q1", "online": 2000000, "retail": 1500000, "wholesale": 1000000}, {"quarter": "Q2", "online": 2200000, "retail": 1600000, "wholesale": 1100000}]

Generate the visualization JSON following the structure and guidelines in your system prompt.
```

**Output:**
```json
{"query": "SELECT quarter, online, retail, wholesale FROM sales_by_channel ORDER BY quarter", "result": [{"quarter": "Q1", "online": 2000000, "retail": 1500000, "wholesale": 1000000}, {"quarter": "Q2", "online": 2200000, "retail": 1600000, "wholesale": 1100000}], "visualization": {"status": "complete", "kpis": [{"label": "Total Sales", "value": "$9.4M", "icon": "dollar-sign", "trend": "+8.9%"}, {"label": "Online Share", "value": "46.8%", "icon": "percent", "trend": null}, {"label": "Top Channel", "value": "Online", "icon": "chart-bar", "trend": "+10%"}], "data": {"columns": ["quarter", "online", "retail", "wholesale"], "rows": [{"quarter": "Q1", "online": 2000000, "retail": 1500000, "wholesale": 1000000}, {"quarter": "Q2", "online": 2200000, "retail": 1600000, "wholesale": 1100000}]}, "visualization": {"type": "stacked_bar_chart", "title": "Sales by Channel (Stacked)", "chart_data": {"data": [{"name": "Q1", "online": 2000000, "retail": 1500000, "wholesale": 1000000}, {"name": "Q2", "online": 2200000, "retail": 1600000, "wholesale": 1100000}], "dataKeys": [{"key": "online", "name": "Online", "fill": "#3b82f6", "stackId": "1"}, {"key": "retail", "name": "Retail", "fill": "#22c55e", "stackId": "1"}, {"key": "wholesale", "name": "Wholesale", "fill": "#f97316", "stackId": "1"}], "xAxisKey": "name", "xAxisLabel": "Quarter", "yAxisLabel": "Sales ($)"}, "config":{"width":"100%","height":400,"margin":{"top":20,"right":30,"left":20,"bottom":5},"cartesianGrid":{"strokeDasharray":"3 3","stroke":"rgba(75,85,99,0.3)","vertical":false},"xAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"}},"yAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"},"domain":[0,"auto"]},"tooltip":{"contentStyle":{"backgroundColor":"rgba(17,24,39,0.95)","border":"1px solid rgba(59,130,246,0.3)","borderRadius":"8px","padding":"12px","color":"#fff"}},"legend":{"wrapperStyle":{"paddingTop":"20px"}},"responsive":true}, "alternative_views": [{"type": "grouped_bar_chart", "description": "Grouped bars for side-by-side comparison"}, {"type": "pie_chart", "description": "Pie chart showing channel share"}]}, "insights": {"key_findings": ["Online channel dominates at $4.2M (46.8% of total sales)", "All channels show growth with online fastest at 10% increase", "Total sales increased 8.9% to $4.9M in Q2"], "recommendations": [{"category": "Growth Opportunity", "text": "Leverage online channel strength while maintaining retail presence.", "color": "green"}, {"category": "Strategic Planning", "text": "Balanced growth across channels indicates healthy diversification.", "color": "blue"}]}, "metadata": {"row_count": 2, "column_count": 4, "columns": ["quarter", "online", "retail", "wholesale"], "chart_reasoning": "Cumulative totals - stacked bars show total and composition per quarter", "question_id": null, "source": null}}
```

---

## Example 10: Donut Chart (Multi-Layer)

**Input:**
```
SQL Query:
SELECT category, total_sales, core_sales FROM category_sales ORDER BY total_sales DESC

Query Results (3 rows):
[{"category": "Electronics", "total_sales": 8500000, "core_sales": 5000000}, {"category": "Clothing", "total_sales": 5200000, "core_sales": 3000000}, {"category": "Home & Garden", "total_sales": 3800000, "core_sales": 2000000}]

Generate the visualization JSON following the structure and guidelines in your system prompt.
```

**Output:**
```json
{"query": "SELECT category, total_sales, core_sales FROM category_sales ORDER BY total_sales DESC", "result": [{"category": "Electronics", "total_sales": 8500000, "core_sales": 5000000}, {"category": "Clothing", "total_sales": 5200000, "core_sales": 3000000}, {"category": "Home & Garden", "total_sales": 3800000, "core_sales": 2000000}], "visualization": {"status": "complete", "kpis": [{"label": "Total Sales", "value": "$17.5M", "icon": "dollar-sign", "trend": null}, {"label": "Core Sales", "value": "$10M", "icon": "calculator", "trend": "57.1%"}, {"label": "Categories", "value": "3", "icon": "hash", "trend": null}], "data": {"columns": ["category", "total_sales", "core_sales"], "rows": [{"category": "Electronics", "total_sales": 8500000, "core_sales": 5000000}, {"category": "Clothing", "total_sales": 5200000, "core_sales": 3000000}, {"category": "Home & Garden", "total_sales": 3800000, "core_sales": 2000000}]}, "visualization": {"type": "donut_chart", "title": "Sales by Category (Multi-Layer)", "chart_data": {"data": [{"name": "Electronics", "value": 8500000, "innerValue": 5000000}, {"name": "Clothing", "value": 5200000, "innerValue": 3000000}, {"name": "Home & Garden", "value": 3800000, "innerValue": 2000000}], "dataKeys": [{"key": "value", "name": "Total Sales", "stroke": "#fff", "fill": "#3b82f6"}, {"key": "innerValue", "name": "Core Sales", "stroke": "#fff", "fill": "#22c55e", "innerRadius": "60%"}], "nameKey": "name", "valueKey": "value", "innerRadius": "50%", "outerRadius": "80%", "layers": 2}, "config": {"width": "100%", "height": 400, "margin": {"top": 20, "right": 30, "left": 20, "bottom": 5}, "colors": ["#3b82f6", "#22c55e", "#f59e0b"], "tooltip": {"contentStyle": {"backgroundColor": "rgba(17, 24, 39, 0.95)", "border": "1px solid rgba(59, 130, 246, 0.3)", "borderRadius": "8px", "padding": "12px", "color": "#fff"}}, "legend": {"wrapperStyle": {"paddingTop": "20px"}}, "responsive": true}, "alternative_views": [{"type": "pie_chart", "description": "Single layer pie chart"}, {"type": "bar_chart", "description": "Bar chart for absolute values"}]}, "insights": {"key_findings": ["Electronics leads with $8.5M total ($5M core), 48.6% of total", "Core sales represent 57.1% of total across all categories", "Home & Garden smallest at $3.8M total ($2M core)"], "recommendations": [{"category": "Growth Opportunity", "text": "Focus on expanding core sales in Home & Garden category.", "color": "green"}, {"category": "Strategic Planning", "text": "Leverage Electronics strength while diversifying portfolio.", "color": "blue"}]}, "metadata": {"row_count": 3, "column_count": 3, "columns": ["category", "total_sales", "core_sales"], "chart_reasoning": "Multi-layer hierarchical data - donut chart shows total and core sales", "question_id": null, "source": null}}
```

---

## Example 11: Scatter Chart (Correlation Analysis)

**Input:**
```
SQL Query:
SELECT campaign_name, marketing_spend, revenue FROM campaign_performance

Query Results (4 rows):
[{"campaign_name": "Campaign A", "marketing_spend": 50000, "revenue": 200000}, {"campaign_name": "Campaign B", "marketing_spend": 75000, "revenue": 350000}, {"campaign_name": "Campaign C", "marketing_spend": 100000, "revenue": 450000}, {"campaign_name": "Campaign D", "marketing_spend": 60000, "revenue": 180000}]

Generate the visualization JSON following the structure and guidelines in your system prompt.
```

**Output:**
```json
{"query": "SELECT campaign_name, marketing_spend, revenue FROM campaign_performance", "result": [{"campaign_name": "Campaign A", "marketing_spend": 50000, "revenue": 200000}, {"campaign_name": "Campaign B", "marketing_spend": 75000, "revenue": 350000}, {"campaign_name": "Campaign C", "marketing_spend": 100000, "revenue": 450000}, {"campaign_name": "Campaign D", "marketing_spend": 60000, "revenue": 180000}], "visualization": {"status": "complete", "kpis": [{"label": "Total Revenue", "value": "$1.18M", "icon": "dollar-sign", "trend": null}, {"label": "Total Spend", "value": "$285K", "icon": "calculator", "trend": null}, {"label": "ROI", "value": "4.1x", "icon": "percent", "trend": null}], "data": {"columns": ["campaign_name", "marketing_spend", "revenue"], "rows": [{"campaign_name": "Campaign A", "marketing_spend": 50000, "revenue": 200000}, {"campaign_name": "Campaign B", "marketing_spend": 75000, "revenue": 350000}, {"campaign_name": "Campaign C", "marketing_spend": 100000, "revenue": 450000}, {"campaign_name": "Campaign D", "marketing_spend": 60000, "revenue": 180000}]}, "visualization": {"type": "scatter", "title": "Revenue vs. Marketing Spend", "chart_data": {"data": [{"name": "Campaign A", "marketing": 50000, "revenue": 200000}, {"name": "Campaign B", "marketing": 75000, "revenue": 350000}, {"name": "Campaign C", "marketing": 100000, "revenue": 450000}, {"name": "Campaign D", "marketing": 60000, "revenue": 180000}], "dataKeys": [{"key": "revenue", "name": "Revenue", "fill": "#3b82f6"}], "xAxisKey": "marketing", "xAxisLabel": "Marketing Spend ($)", "yAxisLabel": "Revenue ($)"}, "config":{"width":"100%","height":400,"margin":{"top":20,"right":30,"left":20,"bottom":5},"cartesianGrid":{"strokeDasharray":"3 3","stroke":"rgba(75,85,99,0.3)","vertical":false},"xAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"}},"yAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"},"domain":[0,"auto"]},"tooltip":{"contentStyle":{"backgroundColor":"rgba(17,24,39,0.95)","border":"1px solid rgba(59,130,246,0.3)","borderRadius":"8px","padding":"12px","color":"#fff"}},"legend":{"wrapperStyle":{"paddingTop":"20px"}},"responsive":true}, "alternative_views": [{"type": "bar_chart", "description": "Bar chart comparison"}, {"type": "line_chart", "description": "Line chart view"}]}, "insights": {"key_findings": ["Strong positive correlation: higher spend yields higher revenue", "Campaign C best performer: $100K spend → $450K revenue (4.5x ROI)", "Campaign D underperforms: $60K spend → $180K revenue (3x ROI)"], "recommendations": [{"category": "Performance Analysis", "text": "Replicate Campaign C strategy for optimal ROI across campaigns.", "color": "green"}, {"category": "Cost Optimization", "text": "Investigate Campaign D underperformance and optimize spend allocation.", "color": "orange"}]}, "metadata": {"row_count": 4, "column_count": 3, "columns": ["campaign_name", "marketing_spend", "revenue"], "chart_reasoning": "Correlation analysis - scatter chart shows relationship between spend and revenue", "question_id": null, "source": null}}
```

---

## Example 12: Composed Chart (Mixed Visualization)

**Input:**
```
SQL Query:
SELECT month, revenue, profit, target FROM financials ORDER BY month

Query Results (2 rows):
[{"month": "2025-01-01 00:00:00", "revenue": 1200000, "profit": 300000, "target": 1000000}, {"month": "2025-02-01 00:00:00", "revenue": 1350000, "profit": 350000, "target": 1100000}]

Generate the visualization JSON following the structure and guidelines in your system prompt.
```

**Output:**
```json
{"query": "SELECT month, revenue, profit, target FROM financials ORDER BY month", "result": [{"month": "2025-01-01 00:00:00", "revenue": 1200000, "profit": 300000, "target": 1000000}, {"month": "2025-02-01 00:00:00", "revenue": 1350000, "profit": 350000, "target": 1100000}], "visualization": {"status": "complete", "kpis": [{"label": "Total Revenue", "value": "$2.55M", "icon": "dollar-sign", "trend": "+12.5%"}, {"label": "Total Profit", "value": "$650K", "icon": "calculator", "trend": "+16.7%"}, {"label": "Target Achievement", "value": "121%", "icon": "percent", "trend": null}], "data": {"columns": ["month", "revenue", "profit", "target"], "rows": [{"month": "2025-01-01 00:00:00", "revenue": 1200000, "profit": 300000, "target": 1000000}, {"month": "2025-02-01 00:00:00", "revenue": 1350000, "profit": 350000, "target": 1100000}]}, "visualization": {"type": "composed_chart", "title": "Revenue, Profit, and Target Performance", "chart_data": {"data": [{"name": "Jan", "revenue": 1200000, "profit": 300000, "target": 1000000}, {"name": "Feb", "revenue": 1350000, "profit": 350000, "target": 1100000}], "dataKeys": [{"key": "revenue", "name": "Revenue", "type": "bar", "fill": "#3b82f6"}, {"key": "profit", "name": "Profit", "type": "line", "stroke": "#22c55e", "strokeWidth": 2}, {"key": "target", "name": "Target", "type": "area", "fill": "rgba(245, 158, 11, 0.2)", "stroke": "#f59e0b"}], "xAxisKey": "name", "xAxisLabel": "Month", "yAxisLabel": "Amount ($)"}, "config":{"width":"100%","height":400,"margin":{"top":20,"right":30,"left":20,"bottom":5},"cartesianGrid":{"strokeDasharray":"3 3","stroke":"rgba(75,85,99,0.3)","vertical":false},"xAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"}},"yAxis":{"tick":{"fill":"#9CA3AF","fontSize":12},"axisLine":{"stroke":"#9CA3AF"},"domain":[0,"auto"]},"tooltip":{"contentStyle":{"backgroundColor":"rgba(17,24,39,0.95)","border":"1px solid rgba(59,130,246,0.3)","borderRadius":"8px","padding":"12px","color":"#fff"}},"legend":{"wrapperStyle":{"paddingTop":"20px"}},"responsive":true}, "alternative_views": [{"type": "multi_line_chart", "description": "Multi-line chart view"}, {"type": "grouped_bar_chart", "description": "Grouped bars view"}]}, "insights": {"key_findings": ["Revenue exceeds target by 20% in Jan, 22.7% in Feb", "Profit trend aligns with revenue growth, both above targets", "Strong performance: revenue 12.5% growth, profit 16.7% growth"], "recommendations": [{"category": "Performance Analysis", "text": "Maintain momentum and consider raising targets given consistent over-performance.", "color": "green"}, {"category": "Strategic Planning", "text": "Leverage successful strategies to sustain growth trajectory.", "color": "blue"}]}, "metadata": {"row_count": 2, "column_count": 4, "columns": ["month", "revenue", "profit", "target"], "chart_reasoning": "Mixed visualization - composed chart shows bars, line, and area together", "question_id": null, "source": null}}
```

---

## Key Patterns

1. **Data Transformation**: Transform SQL results into Recharts format - each row becomes object in `data` array with named properties
2. **DataKeys**: For each series, create dataKey with `key` (property), `name` (label), `stroke`, `fill`
3. **Stacked Charts**: Add `"stackId": "1"` to all dataKeys for proper stacking (stacked_area_chart, stacked_bar_chart)
4. **Step Charts**: Use `step_line` or `step_area` for discrete changes, add `"dot": true` to highlight points
5. **Composed Charts**: Each dataKey must specify `"type"` (`"bar"`, `"line"`, or `"area"`)
6. **Donut Charts**: Use `"innerRadius"` (e.g., `"50%"`) for donut shape, support 2-3 layers with different `valueKey` and `innerRadius` values
7. **Scatter Charts**: Use numeric field for `xAxisKey` (not categorical), shows correlation between two metrics
8. **KPIs**: Extract metrics, format with units (K, M, %, $), add enhancements only for anomalies
9. **Insights**: 2-3 key findings (max 80 chars each), 2 recommendations (enhanced only for critical issues)
10. **Chart Selection**: Fast decision tree - time series → line/area, multiple metrics → multi-line/stacked, categorical → bar/stacked, part-to-whole → pie/donut, relationships → scatter
11. **Enhancements**: Add gradients (area charts), reference lines (time series 3+ points or zero values), enhanced recommendations (critical issues only)
12. **Speed**: Keep findings/recommendations concise, skip optional fields unless high-impact, chart reasoning ≤100 chars
