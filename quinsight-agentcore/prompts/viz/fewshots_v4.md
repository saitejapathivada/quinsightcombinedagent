# Few-Shot Examples for Optimized Visualization Agent

This document contains examples demonstrating how to transform SQL query results into Recharts-compatible visualization JSON following the optimized prompt guidelines.

## Example 1: Time Series Line Chart (Normal Trend)

**Input:**
```json
{
  "sql_query": "SELECT month, revenue FROM sales WHERE month >= '2025-01-01' ORDER BY month",
  "results": [
    { "month": "2025-01-01 00:00:00", "revenue": 1200000 },
    { "month": "2025-02-01 00:00:00", "revenue": 1350000 },
    { "month": "2025-03-01 00:00:00", "revenue": 1420000 },
    { "month": "2025-04-01 00:00:00", "revenue": 1580000 },
    { "month": "2025-05-01 00:00:00", "revenue": 1650000 }
  ]
}
```

**Output:**
```json
{
  "query": "SELECT month, revenue FROM sales WHERE month >= '2025-01-01' ORDER BY month",
  "result": [
    { "month": "2025-01-01 00:00:00", "revenue": 1200000 },
    { "month": "2025-02-01 00:00:00", "revenue": 1350000 },
    { "month": "2025-03-01 00:00:00", "revenue": 1420000 },
    { "month": "2025-04-01 00:00:00", "revenue": 1580000 },
    { "month": "2025-05-01 00:00:00", "revenue": 1650000 }
  ],
  "visualization": {
    "status": "complete",
    "kpis": [
      { "label": "Total Revenue", "value": "$7.2M", "icon": "dollar-sign", "trend": "+37.5%" },
      { "label": "Avg Monthly", "value": "$1.4M", "icon": "chart-bar", "trend": null },
      { "label": "Growth Rate", "value": "7.5%", "icon": "trending-up", "trend": null }
    ],
    "data": {
      "columns": ["month", "revenue"],
      "rows": [
        { "month": "2025-01-01 00:00:00", "revenue": 1200000 },
        { "month": "2025-02-01 00:00:00", "revenue": 1350000 },
        { "month": "2025-03-01 00:00:00", "revenue": 1420000 },
        { "month": "2025-04-01 00:00:00", "revenue": 1580000 },
        { "month": "2025-05-01 00:00:00", "revenue": 1650000 }
      ]
    },
    "visualization": {
      "type": "line_chart",
      "title": "Monthly Revenue Trend",
      "chart_data": {
        "data": [
          { "name": "Jan", "revenue": 1200000 },
          { "name": "Feb", "revenue": 1350000 },
          { "name": "Mar", "revenue": 1420000 },
          { "name": "Apr", "revenue": 1580000 },
          { "name": "May", "revenue": 1650000 }
        ],
        "dataKeys": [
          {
            "key": "revenue",
            "name": "Revenue",
            "stroke": "#3b82f6",
            "fill": "rgba(59, 130, 246, 0.2)"
          }
        ],
        "xAxisKey": "name",
        "xAxisLabel": "Month",
        "yAxisLabel": "Revenue ($)"
      },
      "config": {
        "width": "100%",
        "height": 400,
        "margin": { "top": 20, "right": 30, "left": 20, "bottom": 5 },
        "cartesianGrid": {
          "strokeDasharray": "3 3",
          "stroke": "rgba(75, 85, 99, 0.3)",
          "vertical": false
        },
        "xAxis": {
          "tick": { "fill": "#9CA3AF", "fontSize": 12 },
          "axisLine": { "stroke": "#9CA3AF" }
        },
        "yAxis": {
          "tick": { "fill": "#9CA3AF", "fontSize": 12 },
          "axisLine": { "stroke": "#9CA3AF" },
          "domain": [0, "auto"]
        },
        "tooltip": {
          "contentStyle": {
            "backgroundColor": "rgba(17, 24, 39, 0.95)",
            "border": "1px solid rgba(59, 130, 246, 0.3)",
            "borderRadius": "8px",
            "padding": "12px",
            "color": "#fff"
          }
        },
        "legend": { "wrapperStyle": { "paddingTop": "20px" } },
        "responsive": true
      },
      "alternative_views": [
        { "type": "table", "description": "View as detailed data table" },
        { "type": "area_chart", "description": "Area chart to emphasize volume" },
        { "type": "bar_chart", "description": "Bar chart for month comparison" }
      ]
    },
    "insights": {
      "key_findings": [
        "Revenue shows consistent upward trend, increasing from $1.2M to $1.65M",
        "Month-over-month growth averages 12.5% with strongest in April (11.3%)",
        "Total 5-month revenue of $7.2M indicates strong performance trajectory"
      ],
      "recommendations": [
        {
          "category": "Trend Analysis",
          "text": "Maintain momentum by analyzing factors driving April's peak growth and replicate strategies.",
          "color": "blue"
        },
        {
          "category": "Growth Opportunity",
          "text": "With consistent growth pattern, consider expanding capacity to capture market opportunities.",
          "color": "green"
        }
      ]
    },
    "metadata": {
      "row_count": 5,
      "column_count": 2,
      "columns": ["month", "revenue"],
      "chart_reasoning": "Time series data - line chart best shows trend over time",
      "question_id": null,
      "source": null
    }
  }
}
```

---

## Example 2: Area Chart with Anomaly (Critical Issue)

**Input:**
```json
{
  "sql_query": "SELECT week, revenue FROM sales WHERE month='Nov 2025' ORDER BY week",
  "results": [
    { "week": "2025-10-27T00:00:00", "revenue": 168345.96 },
    { "week": "2025-11-03T00:00:00", "revenue": 1595098.97 },
    { "week": "2025-11-10T00:00:00", "revenue": 0.0 }
  ]
}
```

**Output:**
```json
{
  "query": "SELECT week, revenue FROM sales WHERE month='Nov 2025' ORDER BY week",
  "result": [
    { "week": "2025-10-27T00:00:00", "revenue": 168345.96 },
    { "week": "2025-11-03T00:00:00", "revenue": 1595098.97 },
    { "week": "2025-11-10T00:00:00", "revenue": 0.0 }
  ],
  "visualization": {
    "status": "complete",
    "kpis": [
      {
        "label": "Total Revenue",
        "value": "$1.8M",
        "icon": "dollar-sign",
        "trend": "-100.0%",
        "status": "critical",
        "subtitle": "3-week total"
      },
      {
        "label": "Weekly Average",
        "value": "$587.8K",
        "icon": "calculator",
        "trend": null
      },
      {
        "label": "Peak Week",
        "value": "$1.6M",
        "icon": "trending-up",
        "trend": "+847%"
      }
    ],
    "data": {
      "columns": ["week", "revenue"],
      "rows": [
        { "week": "2025-10-27T00:00:00", "revenue": 168345.96 },
        { "week": "2025-11-03T00:00:00", "revenue": 1595098.97 },
        { "week": "2025-11-10T00:00:00", "revenue": 0.0 }
      ]
    },
    "visualization": {
      "type": "area_chart",
      "title": "Weekly Revenue Trend - Critical Anomaly",
      "chart_data": {
        "data": [
          { "name": "Oct 27", "revenue": 168345.96 },
          { "name": "Nov 3", "revenue": 1595098.97 },
          { "name": "Nov 10", "revenue": 0.0 }
        ],
        "dataKeys": [
          {
            "key": "revenue",
            "name": "Revenue",
            "stroke": "#3b82f6",
            "strokeWidth": 3,
            "fill": "url(#colorRevenue)"
          }
        ],
        "xAxisKey": "name",
        "xAxisLabel": "Week",
        "yAxisLabel": "Revenue ($)"
      },
      "gradients": [
        {
          "id": "colorRevenue",
          "type": "linear",
          "x1": "0", "y1": "0", "x2": "0", "y2": "1",
          "stops": [
            { "offset": "0%", "stopColor": "#3b82f6", "stopOpacity": 0.8 },
            { "offset": "95%", "stopColor": "#3b82f6", "stopOpacity": 0.05 }
          ]
        }
      ],
      "referenceLines": [
        {
          "type": "horizontal",
          "value": 587814,
          "label": "Avg: $587K",
          "stroke": "#f59e0b",
          "strokeDasharray": "5 5",
          "strokeWidth": 2
        },
        {
          "type": "horizontal",
          "value": 0,
          "label": "Zero Revenue",
          "stroke": "#ef4444",
          "strokeDasharray": "3 3",
          "strokeWidth": 2
        }
      ],
      "config": {
        "width": "100%",
        "height": 400,
        "margin": { "top": 20, "right": 30, "left": 20, "bottom": 5 },
        "cartesianGrid": {
          "strokeDasharray": "3 3",
          "stroke": "rgba(75, 85, 99, 0.3)",
          "vertical": false
        },
        "xAxis": {
          "tick": { "fill": "#9CA3AF", "fontSize": 12 },
          "axisLine": { "stroke": "#9CA3AF" }
        },
        "yAxis": {
          "tick": { "fill": "#9CA3AF", "fontSize": 12 },
          "axisLine": { "stroke": "#9CA3AF" },
          "domain": [0, "auto"]
        },
        "tooltip": {
          "contentStyle": {
            "backgroundColor": "rgba(17, 24, 39, 0.95)",
            "border": "1px solid rgba(59, 130, 246, 0.3)",
            "borderRadius": "8px",
            "padding": "12px",
            "color": "#fff"
          }
        },
        "legend": { "wrapperStyle": { "paddingTop": "20px" } },
        "responsive": true
      },
      "alternative_views": [
        { "type": "table", "description": "View as data table" },
        { "type": "line_chart", "description": "Line chart without fill" },
        { "type": "bar_chart", "description": "Bar chart for comparison" }
      ]
    },
    "insights": {
      "key_findings": [
        "Revenue dropped 100% from $1.6M to $0 (Nov 10)",
        "Previous week spiked 847% ($168K→$1.6M)",
        "High volatility: CV=140%, avg=$587K"
      ],
      "recommendations": [
        {
          "category": "Data Quality",
          "text": "URGENT: Verify Nov 10 data. Check ETL logs and source systems.",
          "color": "orange",
          "priority": "high",
          "metrics": {
            "impact": "$1.6M/week",
            "deviation": "100%"
          },
          "actions": [
            "Check ETL pipeline logs",
            "Verify source connectivity",
            "Contact data engineering"
          ]
        },
        {
          "category": "Revenue Analysis",
          "text": "Investigate Nov 3 spike (847%). Check for one-time deals or data errors.",
          "color": "blue",
          "priority": "medium"
        }
      ]
    },
    "metadata": {
      "row_count": 3,
      "column_count": 2,
      "columns": ["week", "revenue"],
      "chart_reasoning": "Time-series with critical anomaly. Area chart emphasizes drop magnitude.",
      "question_id": null,
      "source": null
    }
  }
}
```

---

## Example 3: Bar Chart (Categorical Comparison)

**Input:**
```json
{
  "sql_query": "SELECT region, total_sales FROM regional_sales ORDER BY total_sales DESC LIMIT 5",
  "results": [
    { "region": "West", "total_sales": 4500000 },
    { "region": "East", "total_sales": 3800000 },
    { "region": "South", "total_sales": 3200000 },
    { "region": "North", "total_sales": 2900000 },
    { "region": "Central", "total_sales": 2100000 }
  ]
}
```

**Output:**
```json
{
  "query": "SELECT region, total_sales FROM regional_sales ORDER BY total_sales DESC LIMIT 5",
  "result": [
    { "region": "West", "total_sales": 4500000 },
    { "region": "East", "total_sales": 3800000 },
    { "region": "South", "total_sales": 3200000 },
    { "region": "North", "total_sales": 2900000 },
    { "region": "Central", "total_sales": 2100000 }
  ],
  "visualization": {
    "status": "complete",
    "kpis": [
      { "label": "Total Sales", "value": "$16.5M", "icon": "dollar-sign", "trend": null },
      { "label": "Top Region", "value": "West", "icon": "chart-bar", "trend": "+21.2%" },
      { "label": "Regions", "value": "5", "icon": "hash", "trend": null }
    ],
    "data": {
      "columns": ["region", "total_sales"],
      "rows": [
        { "region": "West", "total_sales": 4500000 },
        { "region": "East", "total_sales": 3800000 },
        { "region": "South", "total_sales": 3200000 },
        { "region": "North", "total_sales": 2900000 },
        { "region": "Central", "total_sales": 2100000 }
      ]
    },
    "visualization": {
      "type": "bar_chart",
      "title": "Sales by Region",
      "chart_data": {
        "data": [
          { "name": "West", "sales": 4500000 },
          { "name": "East", "sales": 3800000 },
          { "name": "South", "sales": 3200000 },
          { "name": "North", "sales": 2900000 },
          { "name": "Central", "sales": 2100000 }
        ],
        "dataKeys": [
          {
            "key": "sales",
            "name": "Total Sales",
            "stroke": "#3b82f6",
            "fill": "#3b82f6"
          }
        ],
        "xAxisKey": "name",
        "xAxisLabel": "Region",
        "yAxisLabel": "Sales ($)"
      },
      "config": {
        "width": "100%",
        "height": 400,
        "margin": { "top": 20, "right": 30, "left": 20, "bottom": 5 },
        "cartesianGrid": {
          "strokeDasharray": "3 3",
          "stroke": "rgba(75, 85, 99, 0.3)",
          "vertical": false
        },
        "xAxis": {
          "tick": { "fill": "#9CA3AF", "fontSize": 12 },
          "axisLine": { "stroke": "#9CA3AF" }
        },
        "yAxis": {
          "tick": { "fill": "#9CA3AF", "fontSize": 12 },
          "axisLine": { "stroke": "#9CA3AF" },
          "domain": [0, "auto"]
        },
        "tooltip": {
          "contentStyle": {
            "backgroundColor": "rgba(17, 24, 39, 0.95)",
            "border": "1px solid rgba(59, 130, 246, 0.3)",
            "borderRadius": "8px",
            "padding": "12px",
            "color": "#fff"
          }
        },
        "legend": { "wrapperStyle": { "paddingTop": "20px" } },
        "responsive": true
      },
      "alternative_views": [
        { "type": "table", "description": "View as detailed data table" },
        { "type": "horizontal_bar_chart", "description": "Horizontal bars for better readability" },
        { "type": "pie_chart", "description": "Pie chart showing regional share" }
      ]
    },
    "insights": {
      "key_findings": [
        "West region leads with $4.5M (27% of total), 18.4% ahead of East",
        "Top 3 regions account for 70% of total sales ($11.5M out of $16.5M)",
        "Central region trails at $2.1M, representing only 12.7% of total"
      ],
      "recommendations": [
        {
          "category": "Growth Opportunity",
          "text": "Focus expansion efforts on Central region which shows growth potential.",
          "color": "green"
        },
        {
          "category": "Performance Analysis",
          "text": "Analyze successful strategies in West and East to replicate elsewhere.",
          "color": "blue"
        }
      ]
    },
    "metadata": {
      "row_count": 5,
      "column_count": 2,
      "columns": ["region", "total_sales"],
      "chart_reasoning": "Categorical comparison - bar chart effectively compares values across regions",
      "question_id": null,
      "source": null
    }
  }
}
```

---

## Example 4: Grouped Bar Chart (Multiple Metrics)

**Input:**
```json
{
  "sql_query": "SELECT quarter, revenue, profit FROM quarterly_financials ORDER BY quarter",
  "results": [
    { "quarter": "Q1", "revenue": 5000000, "profit": 1200000 },
    { "quarter": "Q2", "revenue": 5500000, "profit": 1350000 },
    { "quarter": "Q3", "revenue": 5800000, "profit": 1450000 },
    { "quarter": "Q4", "revenue": 6200000, "profit": 1550000 }
  ]
}
```

**Output:**
```json
{
  "query": "SELECT quarter, revenue, profit FROM quarterly_financials ORDER BY quarter",
  "result": [
    { "quarter": "Q1", "revenue": 5000000, "profit": 1200000 },
    { "quarter": "Q2", "revenue": 5500000, "profit": 1350000 },
    { "quarter": "Q3", "revenue": 5800000, "profit": 1450000 },
    { "quarter": "Q4", "revenue": 6200000, "profit": 1550000 }
  ],
  "visualization": {
    "status": "complete",
    "kpis": [
      { "label": "Total Revenue", "value": "$22.5M", "icon": "dollar-sign", "trend": "+24.0%" },
      { "label": "Total Profit", "value": "$5.55M", "icon": "calculator", "trend": "+14.8%" },
      { "label": "Profit Margin", "value": "24.7%", "icon": "percent", "trend": null }
    ],
    "data": {
      "columns": ["quarter", "revenue", "profit"],
      "rows": [
        { "quarter": "Q1", "revenue": 5000000, "profit": 1200000 },
        { "quarter": "Q2", "revenue": 5500000, "profit": 1350000 },
        { "quarter": "Q3", "revenue": 5800000, "profit": 1450000 },
        { "quarter": "Q4", "revenue": 6200000, "profit": 1550000 }
      ]
    },
    "visualization": {
      "type": "grouped_bar_chart",
      "title": "Quarterly Revenue and Profit",
      "chart_data": {
        "data": [
          { "name": "Q1", "revenue": 5000000, "profit": 1200000 },
          { "name": "Q2", "revenue": 5500000, "profit": 1350000 },
          { "name": "Q3", "revenue": 5800000, "profit": 1450000 },
          { "name": "Q4", "revenue": 6200000, "profit": 1550000 }
        ],
        "dataKeys": [
          {
            "key": "revenue",
            "name": "Revenue",
            "stroke": "#3b82f6",
            "fill": "#3b82f6"
          },
          {
            "key": "profit",
            "name": "Profit",
            "stroke": "#22c55e",
            "fill": "#22c55e"
          }
        ],
        "xAxisKey": "name",
        "xAxisLabel": "Quarter",
        "yAxisLabel": "Amount ($)"
      },
      "config": {
        "width": "100%",
        "height": 400,
        "margin": { "top": 20, "right": 30, "left": 20, "bottom": 5 },
        "cartesianGrid": {
          "strokeDasharray": "3 3",
          "stroke": "rgba(75, 85, 99, 0.3)",
          "vertical": false
        },
        "xAxis": {
          "tick": { "fill": "#9CA3AF", "fontSize": 12 },
          "axisLine": { "stroke": "#9CA3AF" }
        },
        "yAxis": {
          "tick": { "fill": "#9CA3AF", "fontSize": 12 },
          "axisLine": { "stroke": "#9CA3AF" },
          "domain": [0, "auto"]
        },
        "tooltip": {
          "contentStyle": {
            "backgroundColor": "rgba(17, 24, 39, 0.95)",
            "border": "1px solid rgba(59, 130, 246, 0.3)",
            "borderRadius": "8px",
            "padding": "12px",
            "color": "#fff"
          }
        },
        "legend": { "wrapperStyle": { "paddingTop": "20px" } },
        "responsive": true
      },
      "alternative_views": [
        { "type": "table", "description": "View as detailed data table" },
        { "type": "line_chart", "description": "Line chart showing trends" },
        { "type": "area_chart", "description": "Stacked area chart" }
      ]
    },
    "insights": {
      "key_findings": [
        "Both revenue and profit show steady growth, Q4 strongest at $6.2M revenue",
        "Profit margin consistent around 24-25% across all quarters",
        "Q4 performance is 24% higher in revenue compared to Q1"
      ],
      "recommendations": [
        {
          "category": "Trend Analysis",
          "text": "Strong Q4 finish suggests seasonal patterns - analyze success factors.",
          "color": "blue"
        },
        {
          "category": "Strategic Planning",
          "text": "Consistent profit margins indicate efficiency - focus on scaling revenue.",
          "color": "green"
        }
      ]
    },
    "metadata": {
      "row_count": 4,
      "column_count": 3,
      "columns": ["quarter", "revenue", "profit"],
      "chart_reasoning": "Multiple metrics per category - grouped bar chart allows side-by-side comparison",
      "question_id": null,
      "source": null
    }
  }
}
```

---

## Example 5: Pie Chart (Percentage Breakdown)

**Input:**
```json
{
  "sql_query": "SELECT product_category, sales_amount FROM category_sales ORDER BY sales_amount DESC",
  "results": [
    { "product_category": "Electronics", "sales_amount": 8500000 },
    { "product_category": "Clothing", "sales_amount": 5200000 },
    { "product_category": "Home & Garden", "sales_amount": 3800000 },
    { "product_category": "Sports", "sales_amount": 2100000 },
    { "product_category": "Books", "sales_amount": 1400000 }
  ]
}
```

**Output:**
```json
{
  "query": "SELECT product_category, sales_amount FROM category_sales ORDER BY sales_amount DESC",
  "result": [
    { "product_category": "Electronics", "sales_amount": 8500000 },
    { "product_category": "Clothing", "sales_amount": 5200000 },
    { "product_category": "Home & Garden", "sales_amount": 3800000 },
    { "product_category": "Sports", "sales_amount": 2100000 },
    { "product_category": "Books", "sales_amount": 1400000 }
  ],
  "visualization": {
    "status": "complete",
    "kpis": [
      { "label": "Total Sales", "value": "$21M", "icon": "dollar-sign", "trend": null },
      { "label": "Top Category", "value": "Electronics", "icon": "chart-bar", "trend": "40.5%" },
      { "label": "Categories", "value": "5", "icon": "hash", "trend": null }
    ],
    "data": {
      "columns": ["product_category", "sales_amount"],
      "rows": [
        { "product_category": "Electronics", "sales_amount": 8500000 },
        { "product_category": "Clothing", "sales_amount": 5200000 },
        { "product_category": "Home & Garden", "sales_amount": 3800000 },
        { "product_category": "Sports", "sales_amount": 2100000 },
        { "product_category": "Books", "sales_amount": 1400000 }
      ]
    },
    "visualization": {
      "type": "pie_chart",
      "title": "Sales by Product Category",
      "chart_data": {
        "data": [
          { "name": "Electronics", "value": 8500000 },
          { "name": "Clothing", "value": 5200000 },
          { "name": "Home & Garden", "value": 3800000 },
          { "name": "Sports", "value": 2100000 },
          { "name": "Books", "value": 1400000 }
        ],
        "dataKeys": [
          {
            "key": "value",
            "name": "Sales Amount",
            "stroke": "#fff",
            "fill": "#3b82f6"
          }
        ],
        "nameKey": "name",
        "valueKey": "value"
      },
      "config": {
        "width": "100%",
        "height": 400,
        "margin": { "top": 20, "right": 30, "left": 20, "bottom": 5 },
        "colors": ["#3b82f6", "#22c55e", "#f59e0b", "#ef4444", "#8b5cf6"],
        "tooltip": {
          "contentStyle": {
            "backgroundColor": "rgba(17, 24, 39, 0.95)",
            "border": "1px solid rgba(59, 130, 246, 0.3)",
            "borderRadius": "8px",
            "padding": "12px",
            "color": "#fff"
          }
        },
        "legend": { "wrapperStyle": { "paddingTop": "20px" } },
        "responsive": true
      },
      "alternative_views": [
        { "type": "table", "description": "View as detailed data table" },
        { "type": "bar_chart", "description": "Bar chart for absolute values" },
        { "type": "horizontal_bar_chart", "description": "Horizontal bars" }
      ]
    },
    "insights": {
      "key_findings": [
        "Electronics dominates with $8.5M (40.5% share), nearly double Clothing",
        "Top 3 categories account for 83% of total sales ($17.5M)",
        "Books category smallest at $1.4M (6.7% share), growth opportunity"
      ],
      "recommendations": [
        {
          "category": "Growth Opportunity",
          "text": "Books category shows expansion potential - consider marketing campaigns.",
          "color": "green"
        },
        {
          "category": "Strategic Planning",
          "text": "Leverage Electronics strength while diversifying portfolio.",
          "color": "blue"
        }
      ]
    },
    "metadata": {
      "row_count": 5,
      "column_count": 2,
      "columns": ["product_category", "sales_amount"],
      "chart_reasoning": "Percentage breakdown - pie chart shows proportional distribution",
      "question_id": null,
      "source": null
    }
  }
}
```

---

## Key Patterns to Follow

1. **Data Transformation**: Always transform SQL results into Recharts format where each row becomes an object in the `data` array with named properties
2. **DataKeys**: For each series, create a dataKey with `key` (property name), `name` (display label), `stroke` (line/border color), and `fill` (fill color)
3. **KPIs**: Extract meaningful metrics, format with units (K, M, %, $), add enhancements only for anomalies
4. **Insights**: 2-3 key findings (max 80 chars each), 2 recommendations (enhanced only for critical issues)
5. **Chart Selection**: Use fast decision tree - time series → line/area, categorical → bar, multiple metrics → grouped bar, part-to-whole → pie
6. **Enhancements**: Add gradients (area charts), reference lines (time series 3+ points or zero values), enhanced recommendations (critical issues only)
7. **Speed**: Keep findings/recommendations concise, skip optional fields unless high-impact, chart reasoning ≤100 chars
