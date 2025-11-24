# Few-Shot Examples for Visualization Agent

This document contains examples demonstrating how to transform SQL query results into Recharts-compatible visualization JSON.

## Example 1: Time Series Line Chart (Multiple Data Points)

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
          "stroke": "rgba(75, 85, 99, 0.3)"
        },
        "xAxis": {
          "label": {
            "value": "Month",
            "position": "insideBottom"
          },
          "tick": {
            "fill": "#9CA3AF"
          },
          "axisLine": {
            "stroke": "#9CA3AF"
          }
        },
        "yAxis": {
          "label": {
            "value": "Revenue ($)",
            "angle": -90,
            "position": "insideLeft"
          },
          "tick": {
            "fill": "#9CA3AF"
          },
          "axisLine": {
            "stroke": "#9CA3AF"
          },
          "domain": [0, "auto"]
        },
        "tooltip": {
          "contentStyle": {
            "backgroundColor": "rgba(17, 24, 39, 0.9)",
            "border": "1px solid rgba(75, 85, 99, 0.5)",
            "color": "#fff"
          },
          "cursor": {
            "fill": "rgba(75, 85, 99, 0.2)"
          }
        },
        "legend": {
          "wrapperStyle": {
            "paddingTop": "20px"
          }
        },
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
        "Revenue shows consistent upward trend, increasing from $1.2M in January to $1.65M in May",
        "Month-over-month growth averages 12.5% with strongest growth in April (11.3%)",
        "Total 5-month revenue of $7.2M indicates strong performance trajectory"
      ],
      "recommendations": [
        {
          "category": "Trend Analysis",
          "text": "Maintain momentum by analyzing factors driving April's peak growth (11.3%) and replicate successful strategies in upcoming months.",
          "color": "blue"
        },
        {
          "category": "Growth Opportunity",
          "text": "With consistent growth pattern, consider expanding capacity or resources to capture additional market opportunities.",
          "color": "green"
        }
      ]
    },
    "metadata": {
      "row_count": 5,
      "column_count": 2,
      "columns": ["month", "revenue"],
      "chart_reasoning": "Time series data detected (month column) - line chart best shows trend over time",
      "question_id": null,
      "source": null
    }
  }
}
```

## Example 2: Bar Chart (Categorical Comparison)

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
          "stroke": "rgba(75, 85, 99, 0.3)"
        },
        "xAxis": {
          "label": {
            "value": "Region",
            "position": "insideBottom"
          },
          "tick": {
            "fill": "#9CA3AF"
          },
          "axisLine": {
            "stroke": "#9CA3AF"
          }
        },
        "yAxis": {
          "label": {
            "value": "Sales ($)",
            "angle": -90,
            "position": "insideLeft"
          },
          "tick": {
            "fill": "#9CA3AF"
          },
          "axisLine": {
            "stroke": "#9CA3AF"
          },
          "domain": [0, "auto"]
        },
        "tooltip": {
          "contentStyle": {
            "backgroundColor": "rgba(17, 24, 39, 0.9)",
            "border": "1px solid rgba(75, 85, 99, 0.5)",
            "color": "#fff"
          },
          "cursor": {
            "fill": "rgba(75, 85, 99, 0.2)"
          }
        },
        "legend": {
          "wrapperStyle": {
            "paddingTop": "20px"
          }
        },
        "responsive": true
      },
      "alternative_views": [
        { "type": "table", "description": "View as detailed data table" },
        { "type": "horizontal_bar_chart", "description": "Horizontal bars for better label readability" },
        { "type": "pie_chart", "description": "Pie chart showing regional share" }
      ]
    },
    "insights": {
      "key_findings": [
        "West region leads with $4.5M sales (27% of total), 18.4% ahead of second-place East region",
        "Top 3 regions (West, East, South) account for 70% of total sales ($11.5M out of $16.5M)",
        "Central region trails significantly at $2.1M, representing only 12.7% of total sales"
      ],
      "recommendations": [
        {
          "category": "Growth Opportunity",
          "text": "Focus expansion efforts on Central region which shows significant growth potential relative to top performers.",
          "color": "green"
        },
        {
          "category": "Performance Analysis",
          "text": "Analyze successful strategies in West and East regions to replicate in underperforming regions.",
          "color": "blue"
        }
      ]
    },
    "metadata": {
      "row_count": 5,
      "column_count": 2,
      "columns": ["region", "total_sales"],
      "chart_reasoning": "Categorical comparison data - bar chart effectively compares values across regions",
      "question_id": null,
      "source": null
    }
  }
}
```

## Example 3: Grouped Bar Chart (Multiple Metrics)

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
    { "quarter": "Q1", "revenue": 5000000, "profit": 1350000 },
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
          "stroke": "rgba(75, 85, 99, 0.3)"
        },
        "xAxis": {
          "label": {
            "value": "Quarter",
            "position": "insideBottom"
          },
          "tick": {
            "fill": "#9CA3AF"
          },
          "axisLine": {
            "stroke": "#9CA3AF"
          }
        },
        "yAxis": {
          "label": {
            "value": "Amount ($)",
            "angle": -90,
            "position": "insideLeft"
          },
          "tick": {
            "fill": "#9CA3AF"
          },
          "axisLine": {
            "stroke": "#9CA3AF"
          },
          "domain": [0, "auto"]
        },
        "tooltip": {
          "contentStyle": {
            "backgroundColor": "rgba(17, 24, 39, 0.9)",
            "border": "1px solid rgba(75, 85, 99, 0.5)",
            "color": "#fff"
          },
          "cursor": {
            "fill": "rgba(75, 85, 99, 0.2)"
          }
        },
        "legend": {
          "wrapperStyle": {
            "paddingTop": "20px"
          }
        },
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
        "Both revenue and profit show steady growth throughout the year, with Q4 strongest at $6.2M revenue and $1.55M profit",
        "Profit margin remains consistent around 24-25% across all quarters, indicating stable operations",
        "Q4 performance is 24% higher in revenue and 29% higher in profit compared to Q1"
      ],
      "recommendations": [
        {
          "category": "Trend Analysis",
          "text": "Strong Q4 finish suggests seasonal patterns - analyze Q4 success factors to boost earlier quarters in upcoming year.",
          "color": "blue"
        },
        {
          "category": "Strategic Planning",
          "text": "Consistent profit margins indicate operational efficiency - focus on scaling revenue while maintaining margin discipline.",
          "color": "green"
        }
      ]
    },
    "metadata": {
      "row_count": 4,
      "column_count": 3,
      "columns": ["quarter", "revenue", "profit"],
      "chart_reasoning": "Multiple metrics per category - grouped bar chart allows side-by-side comparison of revenue and profit",
      "question_id": null,
      "source": null
    }
  }
}
```

## Example 4: Pie Chart (Percentage Breakdown)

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
            "backgroundColor": "rgba(17, 24, 39, 0.9)",
            "border": "1px solid rgba(75, 85, 99, 0.5)",
            "color": "#fff"
          }
        },
        "legend": {
          "wrapperStyle": {
            "paddingTop": "20px"
          }
        },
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
        "Electronics dominates with $8.5M (40.5% share), nearly double the second-place Clothing category",
        "Top 3 categories (Electronics, Clothing, Home & Garden) account for 83% of total sales ($17.5M)",
        "Books category represents smallest segment at $1.4M (6.7% share), indicating potential growth opportunity"
      ],
      "recommendations": [
        {
          "category": "Growth Opportunity",
          "text": "Books category shows room for expansion - consider marketing campaigns or inventory expansion to capture more market share.",
          "color": "green"
        },
        {
          "category": "Strategic Planning",
          "text": "Leverage Electronics category strength while diversifying portfolio to reduce dependence on single category.",
          "color": "blue"
        }
      ]
    },
    "metadata": {
      "row_count": 5,
      "column_count": 2,
      "columns": ["product_category", "sales_amount"],
      "chart_reasoning": "Percentage breakdown data - pie chart effectively shows proportional distribution across categories",
      "question_id": null,
      "source": null
    }
  }
}
```

## Example 5: Area Chart (Time Series with Fill)

**Input:**
```json
{
  "sql_query": "SELECT date, visitors FROM website_traffic WHERE date >= '2025-01-01' ORDER BY date",
  "results": [
    { "date": "2025-01-01", "visitors": 12500 },
    { "date": "2025-01-08", "visitors": 13800 },
    { "date": "2025-01-15", "visitors": 15200 },
    { "date": "2025-01-22", "visitors": 16800 },
    { "date": "2025-01-29", "visitors": 17500 }
  ]
}
```

**Output:**
```json
{
  "query": "SELECT date, visitors FROM website_traffic WHERE date >= '2025-01-01' ORDER BY date",
  "result": [
    { "date": "2025-01-01", "visitors": 12500 },
    { "date": "2025-01-08", "visitors": 13800 },
    { "date": "2025-01-15", "visitors": 15200 },
    { "date": "2025-01-22", "visitors": 16800 },
    { "date": "2025-01-29", "visitors": 17500 }
  ],
  "visualization": {
    "status": "complete",
    "kpis": [
      { "label": "Total Visitors", "value": "75.8K", "icon": "users", "trend": "+40.0%" },
      { "label": "Avg Weekly", "value": "15.2K", "icon": "chart-bar", "trend": null },
      { "label": "Growth", "value": "+4K", "icon": "trending-up", "trend": null }
    ],
    "data": {
      "columns": ["date", "visitors"],
      "rows": [
        { "date": "2025-01-01", "visitors": 12500 },
        { "date": "2025-01-08", "visitors": 13800 },
        { "date": "2025-01-15", "visitors": 15200 },
        { "date": "2025-01-22", "visitors": 16800 },
        { "date": "2025-01-29", "visitors": 17500 }
      ]
    },
    "visualization": {
      "type": "area_chart",
      "title": "Website Traffic Trend",
      "chart_data": {
        "data": [
          { "name": "Jan 1", "visitors": 12500 },
          { "name": "Jan 8", "visitors": 13800 },
          { "name": "Jan 15", "visitors": 15200 },
          { "name": "Jan 22", "visitors": 16800 },
          { "name": "Jan 29", "visitors": 17500 }
        ],
        "dataKeys": [
          {
            "key": "visitors",
            "name": "Visitors",
            "stroke": "#3b82f6",
            "fill": "rgba(59, 130, 246, 0.6)"
          }
        ],
        "xAxisKey": "name",
        "xAxisLabel": "Date",
        "yAxisLabel": "Visitors"
      },
      "config": {
        "width": "100%",
        "height": 400,
        "margin": { "top": 20, "right": 30, "left": 20, "bottom": 5 },
        "cartesianGrid": {
          "strokeDasharray": "3 3",
          "stroke": "rgba(75, 85, 99, 0.3)"
        },
        "xAxis": {
          "label": {
            "value": "Date",
            "position": "insideBottom"
          },
          "tick": {
            "fill": "#9CA3AF"
          },
          "axisLine": {
            "stroke": "#9CA3AF"
          }
        },
        "yAxis": {
          "label": {
            "value": "Visitors",
            "angle": -90,
            "position": "insideLeft"
          },
          "tick": {
            "fill": "#9CA3AF"
          },
          "axisLine": {
            "stroke": "#9CA3AF"
          },
          "domain": [0, "auto"]
        },
        "tooltip": {
          "contentStyle": {
            "backgroundColor": "rgba(17, 24, 39, 0.9)",
            "border": "1px solid rgba(75, 85, 99, 0.5)",
            "color": "#fff"
          },
          "cursor": {
            "fill": "rgba(75, 85, 99, 0.2)"
          }
        },
        "legend": {
          "wrapperStyle": {
            "paddingTop": "20px"
          }
        },
        "responsive": true
      },
      "alternative_views": [
        { "type": "table", "description": "View as detailed data table" },
        { "type": "line_chart", "description": "Line chart without fill" },
        { "type": "bar_chart", "description": "Bar chart for comparison" }
      ]
    },
    "insights": {
      "key_findings": [
        "Traffic shows consistent upward trend, growing from 12.5K to 17.5K visitors (40% increase) over 4 weeks",
        "Weekly growth rate averages 10.4% with strongest week-over-week growth of 10.4% in week of Jan 22",
        "All 5 weeks show positive growth, indicating sustainable traffic momentum"
      ],
      "recommendations": [
        {
          "category": "Trend Analysis",
          "text": "Strong traffic growth pattern suggests effective marketing or content strategy - analyze top-performing campaigns to replicate success.",
          "color": "blue"
        },
        {
          "category": "Optimization Focus",
          "text": "With 40% traffic growth, ensure infrastructure and resources can scale to handle increased visitor load without degradation.",
          "color": "orange"
        }
      ]
    },
    "metadata": {
      "row_count": 5,
      "column_count": 2,
      "columns": ["date", "visitors"],
      "chart_reasoning": "Time series data with emphasis on volume - area chart effectively shows cumulative trend with visual weight",
      "question_id": null,
      "source": null
    }
  }
}
```

## Key Patterns to Follow

1. **Data Transformation**: Always transform SQL results into Recharts format where each row becomes an object in the `data` array with named properties
2. **DataKeys**: For each series to display, create a dataKey object with `key` (property name), `name` (display label), `stroke` (line/border color), and `fill` (fill color)
3. **KPIs**: Extract meaningful metrics and format them with appropriate units (K, M, %, $)
4. **Insights**: Provide 2-5 key findings with specific numbers, and 2-3 actionable recommendations
5. **Chart Selection**: Analyze the data structure, relationships, and visualization goals to determine the best chart type. Consider data characteristics (time series, categorical, numerical), visualization goals (trends, comparisons, distributions), and user needs. The heuristics layer provides suggestions, but you should use your judgment to select the most effective visualization. Always explain your reasoning in the `chart_reasoning` metadata field.
6. **Recharts Config**: Include comprehensive configuration for ResponsiveContainer, axes, tooltips, legends, and grid styling

