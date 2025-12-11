# Test Outputs Verification - All Priority Combinations

**Generated**: 2025-12-11 13:33:19

This document contains the actual outputs/responses returned for all test questions across all 5 priority model combinations. Use this to verify the correctness of responses.

---

## Overview

This README documents the actual API responses for:
- **8 FAQ questions** (faq_001 through faq_008)
- **8 Non-FAQ questions** (natural language queries)
- **5 Priority model combinations** (Priority1 through Priority5)

**Note**: All response data shown below is extracted from test log files. If response data is missing, tests may need to be re-run with the updated test script.

---

## Response Structure

### FAQ Path Response Format
```json
{
  "query": "<SQL query>",
  "data": [<array of result rows>],
  "visualization": {
    "status": "complete",
    "kpis": [...],
    "data": {...},
    "visualization": {...},
    "insights": {...},
    "metadata": {...}
  }
}
```

### Non-FAQ Path Response Format
```json
{
  "query": "<SQL query>",
  "data": [<array of result rows>],
  "visualization": {
    "status": "complete",
    "kpis": [...],
    "data": {...},
    "visualization": {...},
    "insights": {...},
    "metadata": {...}
  }
}

---

## Priority 1: All Qwen Models

**Model Configuration:**
- Supervisor: `qwen.qwen3-32b-v1:0`
- Metadata: `qwen.qwen3-32b-v1:0`
- SQL Generation: `qwen.qwen3-coder-30b-a3b-v1:0`
- SQL Authorization: `qwen.qwen3-32b-v1:0`
- Visualization: `qwen.qwen3-32b-v1:0`

### FAQ Questions

#### FAQ_001: Revenue this month
**Status**: ✅ Success
**Duration**: 9.09s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 8.295s
- **FAQ Lambda Time**: 2.970s (35.8%)
- **Visualization Time**: 5.325s (64.2%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH recent_month AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week_start, SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = (SELECT max_month FROM recent_month) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "week_start": "2025-10-27 00:00:00",
    "revenue": 168345.9599999986
  },
  {
    "week_start": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000791
  },
  {
    "week_start": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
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
      "label": "Volatility",
      "value": "HIGH",
      "icon": "activity",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "week_start",
      "revenue"
    ],
    "rows": [
      {
        "week_start": "2025-10-27T00:00:00",
        "revenue": 168345.96
      },
      {
        "week_start": "2025-11-03T00:00:00",
        "revenue": 1595098.97
      },
      {
        "week_start": "2025-11-10T00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "area_chart",
    "title": "Weekly Revenue Trend - Critical Anomaly",
    "chart_data": {
      "data": [
        {
          "name": "Oct 27",
          "revenue": 168345.96
        },
        {
          "name": "Nov 3",
          "revenue": 1595098.97
        },
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
        "x1": "0",
        "y1": "0",
        "x2": "0",
        "y2": "1",
        "stops": [
          {
            "offset": "0%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.8
          },
          {
            "offset": "95%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.05
          }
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "line_chart",
        "description": "Line chart without fill"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped 100% from $1.6M to $0 (Nov 10)",
      "Previous week spiked 847% ($168K\u2192$1.6M)",
      "High volatility: CV=140%, avg=$587K"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Verify Nov 10 data. Check ETL logs and source connectivity.",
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
    "columns": [
      "week_start",
      "revenue"
    ],
    "chart_reasoning": "Time-series with critical anomaly. Area chart emphasizes drop magnitude.",
    "question_id": null,
    "source": null,
    "total_rows": 3,
    "visualization_rows": 3
  }
}
```

---

#### FAQ_002: Revenue last month
**Status**: ✅ Success
**Duration**: 7.59s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.669s
- **FAQ Lambda Time**: 1.687s (25.3%)
- **Visualization Time**: 4.981s (74.7%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH last_month AS (SELECT DATE_TRUNC('month', DATEADD(month, -1, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as last_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week_start, SUM(COALESCE(revenue,0)) as revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE COALESCE(be_conversion_created_date,traffic_day) >= (SELECT last_month FROM last_month) AND COALESCE(be_conversion_created_date,traffic_day) < DATEADD(month, 1, (SELECT last_month FROM last_month)) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "week_start": "2025-09-29 00:00:00",
    "revenue": 1155059.8499999903
  },
  {
    "week_start": "2025-10-06 00:00:00",
    "revenue": 1888644.4000000213
  },
  {
    "week_start": "2025-10-13 00:00:00",
    "revenue": 1710072.440000026
  },
  {
    "week_start": "2025-10-20 00:00:00",
    "revenue": 1720982.8600000339
  },
  {
    "week_start": "2025-10-27 00:00:00",
    "revenue": 1542664.4100000416
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$8.0M",
      "icon": "dollar-sign",
      "trend": "+33.6%"
    },
    {
      "label": "Avg Weekly",
      "value": "$1.6M",
      "icon": "chart-bar",
      "trend": "11.1%"
    },
    {
      "label": "Growth",
      "value": "33.6%",
      "icon": "trending-up",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "week_start",
      "revenue"
    ],
    "rows": [
      {
        "week_start": "2025-09-29T00:00:00",
        "revenue": 1155059.8499999903
      },
      {
        "week_start": "2025-10-06T00:00:00",
        "revenue": 1888644.4000000213
      },
      {
        "week_start": "2025-10-13T00:00:00",
        "revenue": 1710072.440000026
      },
      {
        "week_start": "2025-10-20T00:00:00",
        "revenue": 1720982.8600000339
      },
      {
        "week_start": "2025-10-27T00:00:00",
        "revenue": 1542664.4100000416
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Monthly Revenue Trend (Weekly Aggregation)",
    "chart_data": {
      "data": [
        {
          "name": "Oct 01",
          "revenue": 1155059.8499999903
        },
        {
          "name": "Oct 08",
          "revenue": 1888644.4000000213
        },
        {
          "name": "Oct 15",
          "revenue": 1710072.440000026
        },
        {
          "name": "Oct 22",
          "revenue": 1720982.8600000339
        },
        {
          "name": "Oct 29",
          "revenue": 1542664.4100000416
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for absolute values"
      },
      {
        "type": "area_chart",
        "description": "Area chart for volume emphasis"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Monthly revenue shows a 33.6% increase with moderate volatility",
      "Week of Oct 6 reached peak at $1.9M after a $1.1M start",
      "Average weekly growth rate of 11.1% indicates consistent performance"
    ],
    "recommendations": [
      {
        "category": "Performance Analysis",
        "text": "Analyze growth drivers of Oct 6 and apply to subsequent weeks.",
        "color": "blue"
      },
      {
        "category": "Growth Optimization",
        "text": "Leverage current momentum to target additional $1.6M in average weekly revenue.",
        "color": "green"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "week_start",
      "revenue"
    ],
    "chart_reasoning": "Time series data - line chart best shows trend over time",
    "question_id": null,
    "source": null,
    "total_rows": 5,
    "visualization_rows": 5
  }
}
```

---

#### FAQ_003: Revenue this week
**Status**: ✅ Success
**Duration**: 6.18s
**Rows Returned**: 1
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 5.417s
- **FAQ Lambda Time**: 1.600s (29.5%)
- **Visualization Time**: 3.816s (70.4%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH recent_date AS (
SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week
FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_pl_summary_13mo_ctas
WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) = (SELECT max_week FROM recent_date)
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$0",
      "icon": "dollar-sign",
      "trend": null,
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue Trend - No Activity",
    "chart_data": {
      "data": [
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for week comparison"
      },
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bar chart"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Zero revenue for the most recent week (Nov 10, 2025)",
      "Sudden drop from prior periods suggests potential data or activity issues",
      "Critical revenue disruption needs investigation to determine cause"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Verify data collection for Nov 10 - is it possible no data was recorded?",
        "color": "orange",
        "priority": "high"
      },
      {
        "category": "Revenue Analysis",
        "text": "Investigate prior week revenue to determine if this is a new trend.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 2,
    "columns": [
      "week",
      "revenue"
    ],
    "chart_reasoning": "Single time-point data with critical zero value - line chart to indicate anomaly",
    "question_id": null,
    "source": null,
    "total_rows": 1,
    "visualization_rows": 1
  }
}
```

---

#### FAQ_004: Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 9.15s
**Rows Returned**: 4
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 8.270s
- **FAQ Lambda Time**: 1.529s (18.5%)
- **Visualization Time**: 6.740s (81.5%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week, DATE_TRUNC('week', DATEADD(week, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_week FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week, SUM(COALESCE(revenue,0)) as revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_week FROM date_range) AND (SELECT max_week FROM date_range) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 4

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-10-20 00:00:00",
    "revenue": 1720982.860000033
  },
  {
    "week": "2025-10-27 00:00:00",
    "revenue": 1711010.3700000723
  },
  {
    "week": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000836
  },
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$5.0M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical"
    },
    {
      "label": "Average Weekly Revenue",
      "value": "$1.3M",
      "icon": "calculator"
    },
    {
      "label": "Last Week Revenue",
      "value": "$0.00",
      "icon": "chart-bar",
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-10-20T00:00:00",
        "revenue": 1720982.860000033
      },
      {
        "week": "2025-10-27T00:00:00",
        "revenue": 1711010.3700000723
      },
      {
        "week": "2025-11-03T00:00:00",
        "revenue": 1595098.9700000836
      },
      {
        "week": "2025-11-10T00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue Trend - Critical Drop",
    "chart_data": {
      "data": [
        {
          "name": "2025-10-20",
          "revenue": 1720982.860000033
        },
        {
          "name": "2025-10-27",
          "revenue": 1711010.3700000723
        },
        {
          "name": "2025-11-03",
          "revenue": 1595098.9700000836
        },
        {
          "name": "2025-11-10",
          "revenue": 0.0
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 1250348.215,
        "label": "Avg: $1.3M",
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "area_chart",
        "description": "Area chart to emphasize volume"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for week-by-week comparison"
      },
      {
        "type": "table",
        "description": "View as data table"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped 100% in final week (from $1.6M to $0) - critical anomaly",
      "3-week average drops to $1.3M from $1.8M in prior weeks",
      "Week-over-week decline of 35.8% average - significant downward trend"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Verify Week of Nov 10 data. Check ETL pipeline and source connectivity.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$1.6M / week",
          "deviation": "100%"
        },
        "actions": [
          "Check ETL logs",
          "Verify source system connections",
          "Contact technical support"
        ]
      },
      {
        "category": "Revenue Analysis",
        "text": "Investigate significant $126K weekly drop in pre-zero week (Week of Nov 3 vs Oct 27).",
        "color": "blue",
        "priority": "medium"
      }
    ]
  },
  "metadata": {
    "row_count": 4,
    "column_count": 2,
    "columns": [
      "week",
      "revenue"
    ],
    "chart_reasoning": "Time series data showing critical anomaly. Line chart displays the trend including the final week's zero revenue.",
    "question_id": null,
    "source": null,
    "total_rows": 4,
    "visualization_rows": 4
  }
}
```

---

#### FAQ_005: Revenue past 3 months
**Status**: ✅ Success
**Duration**: 7.09s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.313s
- **FAQ Lambda Time**: 1.585s (25.1%)
- **Visualization Time**: 4.727s (74.9%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH last_3_months AS (SELECT DATE_TRUNC('month', DATEADD(month, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as start_date FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= (SELECT start_date FROM last_3_months)
AND COALESCE(be_conversion_created_date,traffic_day) < DATEADD(month, 3, (SELECT start_date FROM last_3_months))
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "month": "2025-08-01 00:00:00",
    "revenue": 8617292.089998845
  },
  {
    "month": "2025-09-01 00:00:00",
    "revenue": 7778920.269999882
  },
  {
    "month": "2025-10-01 00:00:00",
    "revenue": 8017423.959999856
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$24.4M",
      "icon": "dollar-sign",
      "trend": "-7.0%"
    },
    {
      "label": "Average Monthly",
      "value": "$8.1M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Growth Rate",
      "value": "-3.3%",
      "icon": "activity",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "month",
      "revenue"
    ],
    "rows": [
      {
        "month": "2025-08-01 00:00:00",
        "revenue": 8617292.089998845
      },
      {
        "month": "2025-09-01 00:00:00",
        "revenue": 7778920.269999882
      },
      {
        "month": "2025-10-01 00:00:00",
        "revenue": 8017423.959999856
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Monthly Revenue Trend (Last 3 Months)",
    "chart_data": {
      "data": [
        {
          "name": "August",
          "revenue": 8617292.09
        },
        {
          "name": "September",
          "revenue": 7778920.27
        },
        {
          "name": "October",
          "revenue": 8017423.96
        }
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "area_chart",
        "description": "Area chart to emphasize total values"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for monthly comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue declined in 2 of 3 months, peaking in August ($8.6M) with subsequent drop to $7.8M",
      "October revenue recovered slightly to $8.0M but still remains below the peak by 7%",
      "Average monthly value of $8.1M shows consistent performance with modest declines"
    ],
    "recommendations": [
      {
        "category": "Trend Analysis",
        "text": "Analyze September revenue dip to identify root causes and develop corrective measures.",
        "color": "orange"
      },
      {
        "category": "Strategic Planning",
        "text": "Evaluate how to maintain October's recovery through customer retention strategies.",
        "color": "green"
      }
    ]
  },
  "metadata": {
    "row_count": 3,
    "column_count": 2,
    "columns": [
      "month",
      "revenue"
    ],
    "chart_reasoning": "Time-series data with moderate decline detected. Line chart shows trend clearly.",
    "question_id": null,
    "source": null,
    "total_rows": 3,
    "visualization_rows": 3
  }
}
```

---

#### FAQ_006: Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 26.52s
**Rows Returned**: 13
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 25.777s
- **FAQ Lambda Time**: 1.580s (6.1%)
- **Visualization Time**: 24.196s (93.9%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (
SELECT 
    DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month,
    DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month
FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month,
    SUM(COALESCE(true_inquiry,0)) as inquiries,
    SUM(COALESCE(revenue,0)) as revenue,
    SUM(COALESCE(revenue,0)) / NULLIF(SUM(COALESCE(true_inquiry,0)), 0) as rpi
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 13

**Sample Data (first few rows):**
```json
[
  {
    "month": "2024-11-01 00:00:00",
    "inquiries": 736714,
    "revenue": 6833259.91000035,
    "rpi": 9.275322458919405
  },
  {
    "month": "2024-12-01 00:00:00",
    "inquiries": 801909,
    "revenue": 8508996.32000119,
    "rpi": 10.610925080029268
  },
  {
    "month": "2025-01-01 00:00:00",
    "inquiries": 791523,
    "revenue": 8953911.220000692,
    "rpi": 11.31225652318466
  },
  {
    "month": "2025-02-01 00:00:00",
    "inquiries": 671814,
    "revenue": 7683618.009999608,
    "rpi": 11.437121003729615
  },
  {
    "month": "2025-03-01 00:00:00",
    "inquiries": 723992,
    "revenue": 8402706.140001122,
    "rpi": 11.606075951117031
  },
  {
    "month": "2025-04-01 00:00:00",
    "inquiries": 773215,
    "revenue": 8409828.560000956,
    "rpi": 10.876442593587756
  },
  {
    "month": "2025-05-01 00:00:00",
    "inquiries": 860254,
    "revenue": 8160728.000000432,
    "rpi": 9.48641680247977
  },
  {
    "month": "2025-06-01 00:00:00",
    "inquiries": 880115,
    "revenue": 8734339.680000383,
    "rpi": 9.92408910199279
  },
  {
    "month": "2025-07-01 00:00:00",
    "inquiries": 960957,
    "revenue": 9239565.41999989,
    "rpi": 9.614962396860514
  },
  {
    "month": "2025-08-01 00:00:00",
    "inquiries": 996940,
    "revenue": 8617292.089998849,
    "rpi": 8.643741940336279
  }
]
```

*... and 3 more rows*

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$101.1M",
      "icon": "dollar-sign",
      "trend": "-74.2%",
      "status": "critical"
    },
    {
      "label": "Total Inquiries",
      "value": "10.6M",
      "icon": "bar-chart-2",
      "trend": "-53.4%"
    },
    {
      "label": "Avg RPI",
      "value": "$9",
      "icon": "calculator",
      "trend": "-44.6%"
    }
  ],
  "data": {
    "columns": [
      "month",
      "inquiries",
      "revenue",
      "rpi"
    ],
    "rows": [
      {
        "month": "2024-11-01 00:00:00",
        "inquiries": 736714,
        "revenue": 6833259.91000035,
        "rpi": 9.275322458919405
      },
      {
        "month": "2024-12-01 00:00:00",
        "inquiries": 801909,
        "revenue": 8508996.32000119,
        "rpi": 10.610925080029268
      },
      {
        "month": "2025-01-01 00:00:00",
        "inquiries": 791523,
        "revenue": 8953911.220000692,
        "rpi": 11.31225652318466
      },
      {
        "month": "2025-02-01 00:00:00",
        "inquiries": 671814,
        "revenue": 7683618.009999608,
        "rpi": 11.437121003729615
      },
      {
        "month": "2025-03-01 00:00:00",
        "inquiries": 723992,
        "revenue": 8402706.140001122,
        "rpi": 11.606075951117031
      },
      {
        "month": "2025-04-01 00:00:00",
        "inquiries": 773215,
        "revenue": 8409828.560000956,
        "rpi": 10.876442593587756
      },
      {
        "month": "2025-05-01 00:00:00",
        "inquiries": 860254,
        "revenue": 8160728.000000432,
        "rpi": 9.48641680247977
      },
      {
        "month": "2025-06-01 00:00:00",
        "inquiries": 880115,
        "revenue": 8734339.680000383,
        "rpi": 9.92408910199279
      },
      {
        "month": "2025-07-01 00:00:00",
        "inquiries": 960957,
        "revenue": 9239565.41999989,
        "rpi": 9.614962396860514
      },
      {
        "month": "2025-08-01 00:00:00",
        "inquiries": 996940,
        "revenue": 8617292.089998849,
        "rpi": 8.643741940336279
      },
      {
        "month": "2025-09-01 00:00:00",
        "inquiries": 969196,
        "revenue": 7778920.269999868,
        "rpi": 8.026158042335986
      },
      {
        "month": "2025-10-01 00:00:00",
        "inquiries": 1088525,
        "revenue": 8017423.95999982,
        "rpi": 7.365401768447964
      },
      {
        "month": "2025-11-01 00:00:00",
        "inquiries": 343218,
        "revenue": 1763444.93000012,
        "rpi": 5.137973328905011
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "13-Month Revenue, Inquiries, and RPI Trends",
    "chart_data": {
      "data": [
        {
          "name": "2024-11",
          "inquiries": 736714,
          "revenue": 6833259.91000035,
          "rpi": 9.275322458919405
        },
        {
          "name": "2024-12",
          "inquiries": 801909,
          "revenue": 8508996.32000119,
          "rpi": 10.610925080029268
        },
        {
          "name": "2025-01",
          "inquiries": 791523,
          "revenue": 8953911.220000692,
          "rpi": 11.31225652318466
        },
        {
          "name": "2025-02",
          "inquiries": 671814,
          "revenue": 7683618.009999608,
          "rpi": 11.437121003729615
        },
        {
          "name": "2025-03",
          "inquiries": 723992,
          "revenue": 8402706.140001122,
          "rpi": 11.606075951117031
        },
        {
          "name": "2025-04",
          "inquiries": 773215,
          "revenue": 8409828.560000956,
          "rpi": 10.876442593587756
        },
        {
          "name": "2025-05",
          "inquiries": 860254,
          "revenue": 8160728.000000432,
          "rpi": 9.48641680247977
        },
        {
          "name": "2025-06",
          "inquiries": 880115,
          "revenue": 8734339.680000383,
          "rpi": 9.92408910199279
        },
        {
          "name": "2025-07",
          "inquiries": 960957,
          "revenue": 9239565.41999989,
          "rpi": 9.614962396860514
        },
        {
          "name": "2025-08",
          "inquiries": 996940,
          "revenue": 8617292.089998849,
          "rpi": 8.643741940336279
        },
        {
          "name": "2025-09",
          "inquiries": 969196,
          "revenue": 7778920.269999868,
          "rpi": 8.026158042335986
        },
        {
          "name": "2025-10",
          "inquiries": 1088525,
          "revenue": 8017423.95999982,
          "rpi": 7.365401768447964
        },
        {
          "name": "2025-11",
          "inquiries": 343218,
          "revenue": 1763444.93000012,
          "rpi": 5.137973328905011
        }
      ],
      "dataKeys": [
        {
          "key": "inquiries",
          "name": "Inquiries",
          "stroke": "#3b82f6",
          "fill": "url(#colorInquiries)"
        },
        {
          "key": "revenue",
          "name": "
... (truncated)
```

---

#### FAQ_007: Top 5 clients by Revenue (last 3 months)
**Status**: ✅ Success
**Duration**: 8.47s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.750s
- **FAQ Lambda Time**: 1.607s (20.7%)
- **Visualization Time**: 6.142s (79.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS ( SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month, DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month FROM quinsight.bt_pl_summary_13mo_ctas ) SELECT CASE WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name ELSE ld_vendor_name END AS vendor_derived, SUM(COALESCE(revenue,0)) as revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range) GROUP BY 1 HAVING SUM(COALESCE(revenue,0)) > 0 ORDER BY 2 DESC LIMIT 5;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "vendor_derived": "JG Wentworth",
    "revenue": 4232569.410000001
  },
  {
    "vendor_derived": "National Debt Relief",
    "revenue": 3546250.1499999976
  },
  {
    "vendor_derived": "Century",
    "revenue": 1160465.6100000003
  },
  {
    "vendor_derived": "SpringLeaf",
    "revenue": 904785.979999999
  },
  {
    "vendor_derived": "Search ROI_PL2",
    "revenue": 726790.1100000994
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$10.6M",
      "icon": "dollar-sign",
      "trend": "-82.8%",
      "status": "critical"
    },
    {
      "label": "Top Vendor",
      "value": "JG Wentworth",
      "icon": "chart-bar"
    },
    {
      "label": "Period Change",
      "value": "-82.8%",
      "icon": "trending-down"
    }
  ],
  "data": {
    "columns": [
      "vendor_derived",
      "revenue"
    ],
    "rows": [
      {
        "vendor_derived": "JG Wentworth",
        "revenue": 4232569.410000001
      },
      {
        "vendor_derived": "National Debt Relief",
        "revenue": 3546250.1499999976
      },
      {
        "vendor_derived": "Century",
        "revenue": 1160465.6100000003
      },
      {
        "vendor_derived": "SpringLeaf",
        "revenue": 904785.979999999
      },
      {
        "vendor_derived": "Search ROI_PL2",
        "revenue": 726790.1100000994
      }
    ]
  },
  "visualization": {
    "type": "bar_chart",
    "title": "Top Vendors by Revenue",
    "chart_data": {
      "data": [
        {
          "name": "JG Wentworth",
          "revenue": 4232569.410000001
        },
        {
          "name": "National Debt Relief",
          "revenue": 3546250.1499999976
        },
        {
          "name": "Century",
          "revenue": 1160465.6100000003
        },
        {
          "name": "SpringLeaf",
          "revenue": 904785.979999999
        },
        {
          "name": "Search ROI_PL2",
          "revenue": 726790.1100000994
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Vendor",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bars for better category readability"
      },
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "pie_chart",
        "description": "Pie chart for proportional revenue distribution"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "JG Wentworth leads with $4.2M (40% of total), $686K ahead of #2",
      "Top 2 vendors account for 73.2% of total revenue ($7.8M)",
      "Period over period revenue dropped 82.8% despite JG Wentworth's strong performance"
    ],
    "recommendations": [
      {
        "category": "Risk Assessment",
        "text": "URGENT: Investigate 82.8% period-over-period revenue drop. Check external data sources and conversion trends.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$10.6M",
          "deviation": "82.8%"
        },
        "actions": [
          "Review lead volume trends",
          "Check conversion rates",
          "Audit commission structures"
        ]
      },
      {
        "category": "Vendor Strategy",
        "text": "Focus on strengthening partnerships with JG Wentworth and National Debt Relief given 73% revenue contribution.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "vendor_derived",
      "revenue"
    ],
    "chart_reasoning": "Top 5 vendors by revenue - bar chart best shows relative performance",
    "question_id": null,
    "source": null,
    "total_rows": 5,
    "visualization_rows": 5
  }
}
```

---

#### FAQ_008: Top 5 publishers by Media Margin$
**Status**: ✅ Success
**Duration**: 10.27s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.548s
- **FAQ Lambda Time**: 1.479s (15.5%)
- **Visualization Time**: 8.068s (84.5%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month, DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT 
    ld_publisher,
    SUM(COALESCE(revenue,0)) as revenue,
    SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_cost,
    SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_margin
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY 1
HAVING SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) > 0
ORDER BY 4 DESC
LIMIT 5;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "ld_publisher": "prosper_post_AM1_PL",
    "revenue": 2250860.3899999997,
    "media_cost": 1343832.5,
    "media_margin": 907027.8899999997
  },
  {
    "ld_publisher": "Upgrade_AM1_PL",
    "revenue": 901463.4000000046,
    "media_cost": 447023.31,
    "media_margin": 454440.09000000457
  },
  {
    "ld_publisher": "Upstart_AM1_PL",
    "revenue": 1038004.7900000012,
    "media_cost": 715694.9300000491,
    "media_margin": 322309.85999995214
  },
  {
    "ld_publisher": "Leadgroup_PLDP",
    "revenue": 1863313.0100000007,
    "media_cost": 1575444.1,
    "media_margin": 287868.9100000006
  },
  {
    "ld_publisher": "qsppc",
    "revenue": 283235.5799999982,
    "media_cost": 0.0,
    "media_margin": 283235.5799999982
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$6.3M",
      "icon": "dollar-sign",
      "trend": "-87.4%",
      "status": "critical"
    },
    {
      "label": "Total Media Cost",
      "value": "$4.1M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical"
    },
    {
      "label": "Total Media Margin",
      "value": "$2.3M",
      "icon": "chart-bar",
      "trend": "-68.8%",
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "ld_publisher",
      "revenue",
      "media_cost",
      "media_margin"
    ],
    "rows": [
      {
        "ld_publisher": "prosper_post_AM1_PL",
        "revenue": 2250860.3899999997,
        "media_cost": 1343832.5,
        "media_margin": 907027.8899999997
      },
      {
        "ld_publisher": "Upgrade_AM1_PL",
        "revenue": 901463.4000000046,
        "media_cost": 447023.31,
        "media_margin": 454440.09000000457
      },
      {
        "ld_publisher": "Upstart_AM1_PL",
        "revenue": 1038004.7900000012,
        "media_cost": 715694.9300000491,
        "media_margin": 322309.85999995214
      },
      {
        "ld_publisher": "Leadgroup_PLDP",
        "revenue": 1863313.0100000007,
        "media_cost": 1575444.1,
        "media_margin": 287868.9100000006
      },
      {
        "ld_publisher": "qsppc",
        "revenue": 283235.5799999982,
        "media_cost": 0.0,
        "media_margin": 283235.5799999982
      }
    ]
  },
  "visualization": {
    "type": "grouped_bar_chart",
    "title": "Publisher Financials (Revenue, Media Cost, Media Margin)",
    "chart_data": {
      "data": [
        {
          "name": "prosper_post_AM1_PL",
          "revenue": 2250860.3899999997,
          "media_cost": 1343832.5,
          "media_margin": 907027.8899999997
        },
        {
          "name": "Upgrade_AM1_PL",
          "revenue": 901463.4000000046,
          "media_cost": 447023.31,
          "media_margin": 454440.09000000457
        },
        {
          "name": "Upstart_AM1_PL",
          "revenue": 1038004.7900000012,
          "media_cost": 715694.9300000491,
          "media_margin": 322309.85999995214
        },
        {
          "name": "Leadgroup_PLDP",
          "revenue": 1863313.0100000007,
          "media_cost": 1575444.1,
          "media_margin": 287868.9100000006
        },
        {
          "name": "qsppc",
          "revenue": 283235.5799999982,
          "media_cost": 0.0,
          "media_margin": 283235.5799999982
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        },
        {
          "key": "media_cost",
          "name": "Media Cost",
          "stroke": "#ef4444",
          "fill": "#ef4444"
        },
        {
          "key": "media_margin",
          "name": "Media Margin",
          "stroke": "#22c55e",
          "fill": "#22c55e"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Publisher",
      "yAxisLabel": "Amount ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal grouped bar for readability"
      },
      {
        "type": "line_chart",
        "description": "Line chart to emphasize trends"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "prosper_post_AM1_PL generates highest revenue with $2.3M, margin of $907K",
      "qsppc has $283K in margin with zero media cost - high margin efficiency",
      "Leadgroup_PLDP shows $288K margin after 85% cost coverage, moderate return"
    ],
    "recommendations": [
      {
        "category": "Cost Optimization",
        "text": "Review media cost allocation for Leadgroup_PLDP and Upstart_AM1
... (truncated)
```

---

### Non-FAQ Questions

#### 1. Revenue this month
**Status**: ✅ Success
**Duration**: 8.17s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.387s
- **Metadata Time**: 1.194s (16.2%)
- **Query Execution Time**: 4.419s (59.8%)
- **Visualization Time**: 1.774s (24.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH current_month AS (
    SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = (SELECT max_month FROM current_month)
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 1763444.9300001217
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Monthly Revenue",
      "value": "$1.8M",
      "icon": "dollar-sign",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 1763444.9300001217
      }
    ]
  },
  "visualization": {
    "type": "kpi",
    "title": "Current Month Revenue",
    "config": {
      "value_color": "#3b82f6",
      "icon_position": "leading"
    }
  },
  "insights": {
    "key_findings": [
      "Revenue for current month is $1.8M."
    ],
    "recommendations": [
      {
        "category": "Revenue Monitoring",
        "text": "Track month-end performance to evaluate whether this level is maintained.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "Single metric with one data point detected. KPI display is appropriate.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 2. Revenue last month
**Status**: ✅ Success
**Duration**: 6.45s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 5.667s
- **Metadata Time**: 0.883s (15.6%)
- **Query Execution Time**: 2.952s (52.1%)
- **Visualization Time**: 1.831s (32.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (    SELECT         DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,         DATE_TRUNC('month', DATEADD(month, -1, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT     SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN     (SELECT min_month FROM date_range) AND     (SELECT max_month FROM date_range)
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 9780868.889998363
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$9.8M",
      "icon": "dollar-sign"
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 9780868.889998363
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Summary - Revenue",
    "chart_data": {
      "data": {
        "revenue": "$9.8M"
      }
    },
    "config": {
      "width": "100%",
      "height": 100,
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "kpi",
        "description": "KPI view"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Total revenue is $9.8M for the previous month"
    ],
    "recommendations": []
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "Single metric with one data point detected. Displaying as table for clarity.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 3. Revenue this week
**Status**: ✅ Success
**Duration**: 7.54s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.785s
- **Metadata Time**: 1.156s (17.0%)
- **Query Execution Time**: 2.863s (42.2%)
- **Visualization Time**: 2.764s (40.7%)
- **Overhead**: 0.002s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH current_week AS (    SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_week    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT     SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) = (SELECT max_week FROM current_week)
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Revenue",
      "value": "$0.00",
      "icon": "dollar-sign",
      "trend": null,
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Weekly Revenue Summary",
    "chart_data": {
      "columns": [
        {
          "key": "revenue",
          "label": "Revenue ($)",
          "textAlign": "center"
        }
      ],
      "rows": [
        {
          "revenue": "$0.00"
        }
      ]
    },
    "config": {
      "striped": true,
      "hover": true,
      "bordered": true,
      "pagination": false
    },
    "alternative_views": [
      {
        "type": "kpis",
        "description": "View as KPI card"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Zero revenue reported for the most recent full week",
      "No revenue-generating activity detected in the most recent week"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Verify data completeness for the most recent week. Check for data collection or processing issues.",
        "color": "orange",
        "priority": "high"
      },
      {
        "category": "Operational Review",
        "text": "Investigate business operations to understand cause of zero revenue for the week.",
        "color": "orange",
        "priority": "high"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "Single data point with zero value - table provides clear numerical presentation with option for KPI view",
    "question_id": null,
    "source": null
  }
}
```

---

#### 4. Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 11.07s
**Rows Returned**: 4
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.261s
- **Metadata Time**: 0.884s (8.6%)
- **Query Execution Time**: 3.049s (29.7%)
- **Visualization Time**: 6.327s (61.7%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_week,
        DATE_TRUNC('week', DATEADD(week, -3, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_week
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_week FROM date_range) AND 
    (SELECT max_week FROM date_range)
GROUP BY 1
ORDER BY 1
```

**Data Rows:** 4

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-10-20 00:00:00",
    "revenue": 1720982.860000033
  },
  {
    "week": "2025-10-27 00:00:00",
    "revenue": 1711010.3700000723
  },
  {
    "week": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000836
  },
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$5.0M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical",
      "subtitle": "4-week total"
    },
    {
      "label": "Weekly Average",
      "value": "$1.3M",
      "icon": "calculator"
    },
    {
      "label": "Growth Rate",
      "value": "-35.8%",
      "icon": "trending-down"
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-10-20 00:00:00",
        "revenue": 1720982.860000033
      },
      {
        "week": "2025-10-27 00:00:00",
        "revenue": 1711010.3700000723
      },
      {
        "week": "2025-11-03 00:00:00",
        "revenue": 1595098.9700000836
      },
      {
        "week": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "4-Week Revenue Trend Analysis",
    "chart_data": {
      "data": [
        {
          "name": "2025-10-20",
          "revenue": 1720982.860000033
        },
        {
          "name": "2025-10-27",
          "revenue": 1711010.3700000723
        },
        {
          "name": "2025-11-03",
          "revenue": 1595098.9700000836
        },
        {
          "name": "2025-11-10",
          "revenue": 0.0
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "area_chart",
        "description": "Emphasize volume using area chart"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for week comparison"
      },
      {
        "type": "table",
        "description": "View as detailed data table"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped 100% in last week (Nov 10, $0) compared to $1.6M the previous week",
      "Average weekly revenue of $1.3M but significant week-to-week volatility (-35.8% average decline)",
      "Last 4 weeks show total revenue of $5.0M, with final week being zero"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Investigate Nov 10 zero revenue data point. Examine ETL pipelines and source system connectivity.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$1.6M/week",
          "deviation": "100%"
        },
        "actions": [
          "Review ETL logs for the Nov 10 data pipeline",
          "Check source system availability",
          "Engage data warehouse team for root-cause analysis"
        ]
      },
      {
        "category": "Revenue Analysis",
        "text": "Examine factors behind the consistent downward trend in revenue, particularly the Nov 4 drop from $1.7M to $1.6M.",
        "color": "blue",
        "priority": "medium"
      }
    ]
  },
  "metadata": {
    "row_count": 4,
    "column_count": 2,
    "columns": [
      "week",
      "revenue"
    ],
    "chart_reasoning": "Time series with critical anomaly and 4 points - line chart shows weekly performance and highlights anomaly",
    "question_id": null,
    "source": null
  }
}
```

---

#### 5. Revenue past 3 months
**Status**: ✅ Success
**Duration**: 10.32s
**Rows Returned**: 3
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.495s
- **Metadata Time**: 1.031s (10.9%)
- **Query Execution Time**: 3.214s (33.8%)
- **Visualization Time**: 5.249s (55.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH data_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,
        DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS trx_Date,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_month FROM data_range) AND 
    (SELECT max_month FROM data_range)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY trx_Date ASC
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "trx_date": "2025-09-01 00:00:00",
    "revenue": 7778920.269999828
  },
  {
    "trx_date": "2025-10-01 00:00:00",
    "revenue": 8017423.959999822
  },
  {
    "trx_date": "2025-11-01 00:00:00",
    "revenue": 1763444.9300001
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$1.7M",
      "icon": "dollar-sign",
      "trend": "-77.3%",
      "status": "critical"
    },
    {
      "label": "Avg Monthly",
      "value": "$593.8K",
      "icon": "calculator",
      "trend": "-37.5%"
    },
    {
      "label": "Volatility",
      "value": "HIGH",
      "icon": "activity"
    }
  ],
  "data": {
    "columns": [
      "trx_date",
      "revenue"
    ],
    "rows": [
      {
        "trx_date": "2025-09-01 00:00:00",
        "revenue": 7778920.269999828
      },
      {
        "trx_date": "2025-10-01 00:00:00",
        "revenue": 8017423.959999822
      },
      {
        "trx_date": "2025-11-01 00:00:00",
        "revenue": 1763444.9300001
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Monthly Revenue Trend",
    "chart_data": {
      "data": [
        {
          "name": "Sep",
          "revenue": 7778920.269999828
        },
        {
          "name": "Oct",
          "revenue": 8017423.959999822
        },
        {
          "name": "Nov",
          "revenue": 1763444.9300001
        }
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "area_chart",
        "description": "Area chart to emphasize revenue volume"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for month comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped 77.3% from $8.0M to $1.8M (Nov)",
      "Volatility detected: CV of 265% and average of $5.9M",
      "Revenue trend: decreasing from $7.8M to $1.8M"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "Investigate sudden drop from $8.0M to $1.8M in November. Check for data issues or market changes.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$6.2M/quarter",
          "deviation": "77.3%"
        },
        "actions": [
          "Verify ETL pipelines for November",
          "Compare with historical trends",
          "Speak to regional GMs about market events"
        ]
      },
      {
        "category": "Trend Analysis",
        "text": "Analyze factors contributing to high volatility (265%) and consider risk mitigation strategies.",
        "color": "blue",
        "priority": "medium"
      }
    ]
  },
  "metadata": {
    "row_count": 3,
    "column_count": 2,
    "columns": [
      "trx_date",
      "revenue"
    ],
    "chart_reasoning": "Time-series data - line chart best shows trend over time",
    "question_id": null,
    "source": null
  }
}
```

---

#### 6. Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 40.50s
**Rows Returned**: 13
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 39.712s
- **Metadata Time**: 1.191s (3.0%)
- **Query Execution Time**: 14.041s (35.4%)
- **Visualization Time**: 24.478s (61.6%)
- **Overhead**: 0.002s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH data_range AS (    SELECT         DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,         DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month     FROM quinsight.bt_pl_summary_13mo_ctas ), summary AS (    SELECT         DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS trx_Date,         SUM(COALESCE(revenue, 0)) AS revenue,         SUM(COALESCE(true_inquiry, 0)) AS inquiries,         SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0) AS RPI     FROM quinsight.bt_pl_summary_13mo_ctas     WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN         (SELECT min_month FROM data_range) AND         (SELECT max_month FROM data_range)     GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))     ORDER BY trx_Date ASC     LIMIT 5000 ) SELECT * FROM summary
```

**Data Rows:** 13

**Sample Data (first few rows):**
```json
[
  {
    "trx_date": "2024-11-01 00:00:00",
    "revenue": 6833259.910000358,
    "inquiries": 736714,
    "rpi": 9.275322458919415
  },
  {
    "trx_date": "2024-12-01 00:00:00",
    "revenue": 8508996.320001211,
    "inquiries": 801909,
    "rpi": 10.610925080029293
  },
  {
    "trx_date": "2025-01-01 00:00:00",
    "revenue": 8953911.220000695,
    "inquiries": 791523,
    "rpi": 11.312256523184665
  },
  {
    "trx_date": "2025-02-01 00:00:00",
    "revenue": 7683618.009999532,
    "inquiries": 671814,
    "rpi": 11.437121003729503
  },
  {
    "trx_date": "2025-03-01 00:00:00",
    "revenue": 8402706.140000772,
    "inquiries": 723992,
    "rpi": 11.606075951116548
  },
  {
    "trx_date": "2025-04-01 00:00:00",
    "revenue": 8409828.560001018,
    "inquiries": 773215,
    "rpi": 10.876442593587834
  },
  {
    "trx_date": "2025-05-01 00:00:00",
    "revenue": 8160728.000000431,
    "inquiries": 860254,
    "rpi": 9.486416802479768
  },
  {
    "trx_date": "2025-06-01 00:00:00",
    "revenue": 8734339.680000378,
    "inquiries": 880115,
    "rpi": 9.924089101992783
  },
  {
    "trx_date": "2025-07-01 00:00:00",
    "revenue": 9239565.419999857,
    "inquiries": 960957,
    "rpi": 9.61496239686048
  },
  {
    "trx_date": "2025-08-01 00:00:00",
    "revenue": 8617292.089998646,
    "inquiries": 996940,
    "rpi": 8.643741940336074
  }
]
```

*... and 3 more rows*

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$101.1M",
      "icon": "dollar-sign",
      "trend": "-74.2%",
      "status": "critical",
      "subtitle": "November 2025 drop to $1.8M"
    },
    {
      "label": "Total Inquiries",
      "value": "10.6M",
      "icon": "chart-bar",
      "trend": "-53.4%",
      "status": "critical",
      "subtitle": "November 2025 drop to 343K"
    },
    {
      "label": "Avg RPI",
      "value": "$9.00",
      "icon": "activity",
      "trend": "-44.6%",
      "status": "critical",
      "subtitle": "November 2025 drop to $5.14"
    }
  ],
  "data": {
    "columns": [
      "trx_date",
      "revenue",
      "inquiries",
      "rpi"
    ],
    "rows": [
      {
        "trx_date": "2024-11-01T00:00:00.000Z",
        "revenue": 6833259.910000358,
        "inquiries": 736714,
        "rpi": 9.275322458919415
      },
      {
        "trx_date": "2024-12-01T00:00:00.000Z",
        "revenue": 8508996.320001211,
        "inquiries": 801909,
        "rpi": 10.610925080029293
      },
      {
        "trx_date": "2025-01-01T00:00:00.000Z",
        "revenue": 8953911.220000695,
        "inquiries": 791523,
        "rpi": 11.312256523184665
      },
      {
        "trx_date": "2025-02-01T00:00:00.000Z",
        "revenue": 7683618.009999532,
        "inquiries": 671814,
        "rpi": 11.437121003729503
      },
      {
        "trx_date": "2025-03-01T00:00:00.000Z",
        "revenue": 8402706.140000772,
        "inquiries": 723992,
        "rpi": 11.606075951116548
      },
      {
        "trx_date": "2025-04-01T00:00:00.000Z",
        "revenue": 8409828.560001018,
        "inquiries": 773215,
        "rpi": 10.876442593587834
      },
      {
        "trx_date": "2025-05-01T00:00:00.000Z",
        "revenue": 8160728.000000431,
        "inquiries": 860254,
        "rpi": 9.486416802479768
      },
      {
        "trx_date": "2025-06-01T00:00:00.000Z",
        "revenue": 8734339.680000378,
        "inquiries": 880115,
        "rpi": 9.924089101992783
      },
      {
        "trx_date": "2025-07-01T00:00:00.000Z",
        "revenue": 9239565.419999857,
        "inquiries": 960957,
        "rpi": 9.61496239686048
      },
      {
        "trx_date": "2025-08-01T00:00:00.000Z",
        "revenue": 8617292.089998646,
        "inquiries": 996940,
        "rpi": 8.643741940336074
      },
      {
        "trx_date": "2025-09-01T00:00:00.000Z",
        "revenue": 7778920.26999991,
        "inquiries": 969196,
        "rpi": 8.026158042336029
      },
      {
        "trx_date": "2025-10-01T00:00:00.000Z",
        "revenue": 8017423.959999835,
        "inquiries": 1088525,
        "rpi": 7.365401768447978
      },
      {
        "trx_date": "2025-11-01T00:00:00.000Z",
        "revenue": 1763444.9300001217,
        "inquiries": 343218,
        "rpi": 5.137973328905016
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Monthly Revenue, Inquiries, and RPI",
    "chart_data": {
      "data": [
        {
          "name": "Nov 24",
          "revenue": 6833259.91,
          "inquiries": 736714,
          "rpi": 9.275
        },
        {
          "name": "Dec 24",
          "revenue": 8508996.32,
          "inquiries": 801909,
          "rpi": 10.611
        },
        {
          "name": "Jan 25",
          "revenue": 8953911.22,
          "inquiries": 791523,
          "rpi": 11.312
        },
        {
          "name": "Feb 25",
          "revenue": 7683618.01,
          "inquiries": 671814,
          "rpi": 11.437
        },
        {
          "name": "Mar 25",
          "revenue": 8402706.14,
          "inquiries": 723992,
          "rpi": 11.606
        },
        {
          "name": "Apr 25",
          "revenue": 8409828.56,
          "inquiries": 773215,
          "rpi": 10.876
        },
        {
          "name": "May 25",
          "revenue": 8160728.0,
          "inquiries": 860254,
          "rpi": 9.486
        },
        {
          "name": "Jun 25",
          "revenue": 8734339.68,
          "inquiries": 880115,
          "rpi": 9.924
        },
        {
          "name": "Jul 25",
          "revenue": 9239565.42,
          "inquiries": 960957,
          "rpi": 9.615
        },
        {
          "name": "Aug 25",
          "revenue": 8617292.09,
          "inquiries": 996940,
          "rpi": 8.644
        },
        {
          "name": "Sep 25",
          "revenue": 7778920.27,
          "inquiries": 969196,
          "rpi": 8.026
        },
        {
          "name": "Oct 25",
          "revenue": 8017423.96,
          "inquiries": 1088525,
          "rpi": 7.365
        },
        {
          "name": "Nov 25",
          "revenue": 1763444.93,
          "inquiries": 343218,
          "rpi": 5.138
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "strokeWidth": 2
        },
        {
          "
... (truncated)
```

---

#### 7. Top 5 clients by Revenue last 3 months
**Status**: ✅ Success
**Duration**: 13.02s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 13.022s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month, DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT be_lead_buyer_name, SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range) GROUP BY be_lead_buyer_name ORDER BY revenue DESC LIMIT 5
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "be_lead_buyer_name": "JG Wentworth",
    "revenue": 4237955.420000001
  },
  {
    "be_lead_buyer_name": "National Debt Relief",
    "revenue": 3559760.4899999937
  },
  {
    "be_lead_buyer_name": "Century",
    "revenue": 1161053.4200000002
  },
  {
    "be_lead_buyer_name": "SearchROI",
    "revenue": 943641.5500001155
  },
  {
    "be_lead_buyer_name": "SpringLeaf",
    "revenue": 904785.9799999993
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$10.8M",
      "icon": "dollar-sign",
      "trend": "-78.7%",
      "status": "critical"
    },
    {
      "label": "Average",
      "value": "$2.2M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Buyers",
      "value": "5",
      "icon": "users",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "be_lead_buyer_name",
      "revenue"
    ],
    "rows": [
      {
        "be_lead_buyer_name": "JG Wentworth",
        "revenue": 4237955.420000001
      },
      {
        "be_lead_buyer_name": "National Debt Relief",
        "revenue": 3559760.4899999937
      },
      {
        "be_lead_buyer_name": "Century",
        "revenue": 1161053.4200000002
      },
      {
        "be_lead_buyer_name": "SearchROI",
        "revenue": 943641.5500001155
      },
      {
        "be_lead_buyer_name": "SpringLeaf",
        "revenue": 904785.9799999993
      }
    ]
  },
  "visualization": {
    "type": "bar_chart",
    "title": "Top 5 Lead Buyers by Revenue (2-Month Period)",
    "chart_data": {
      "data": [
        {
          "name": "JG Wentworth",
          "revenue": 4237955.42
        },
        {
          "name": "National Debt Relief",
          "revenue": 3559760.49
        },
        {
          "name": "Century",
          "revenue": 1161053.42
        },
        {
          "name": "SearchROI",
          "revenue": 943641.55
        },
        {
          "name": "SpringLeaf",
          "revenue": 904786.0
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Lead Buyer",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 40,
        "bottom": 70
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12,
          "angle": -45,
          "textAnchor": "end"
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ],
        "tickFormatter": "function(val) { return '$' + (val / 1000000).toFixed(1) + 'M'; }"
      },
      "tooltip": {
        "contentStyle": {
          "backgroundColor": "rgba(17, 24, 39, 0.95)",
          "border": "1px solid rgba(59, 130, 246, 0.3)",
          "borderRadius": "8px",
          "padding": "12px",
          "color": "#fff"
        },
        "formatter": "function(val) { return '$' + (val / 1000000).toFixed(1) + 'M'; }"
      },
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bar chart for better label readability"
      },
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "pie_chart",
        "description": "Pie chart to show revenue proportion"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "JG Wentworth leads with $4.2M revenue (39% of total)",
      "Top 2 lead buyers account for $7.8M (72% of total revenue)",
      "Significant drop in revenue (-78.7%) suggests high risk"
    ],
    "recommendations": [
      {
        "category": "Risk Assessment",
        "text": "URGENT: Investigate 78.7% revenue drop over 2-month period. Check source system integrity and lead quality.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$8.8M/2 months",
          "deviation": "78.7%"
        },
        "actions": [
          "Audit lead conversion processes",
          "Validate revenue attribution accuracy",
          "Contact sales operations team"
        ]
      },
      {
        "category": "Strategic Planning",
        "text": "Analyze JG Wentworth's performance to replicate best practices across other buyers.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "be_lead_buyer_name",
      "revenue"
    ],
    "chart_reasoning": "Categorical comparison of revenue among 5 lead buyers - bar chart effectively visualizes the comparison",
    "question_id": null,
    "source": null
  }
}
```

---

#### 8. Top 5 publishers by Media Margin
**Status**: ✅ Success
**Duration**: 14.18s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 13.303s
- **Metadata Time**: 1.398s (10.5%)
- **Query Execution Time**: 3.480s (26.2%)
- **Visualization Time**: 8.424s (63.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(traffic_day, be_conversion_created_date))) as max_month,
        DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(traffic_day, be_conversion_created_date)))) as min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    ld_publisher,
    SUM(COALESCE(revenue,0)) as revenue,
    SUM(COALESCE(ld_commission,0)) as ld_commission,
    SUM(COALESCE(quad_cpc_commission,0)) as quad_cpc_commission,
    SUM(COALESCE(revenue,0)) - (SUM(COALESCE(ld_commission,0)) + SUM(COALESCE(quad_cpc_commission,0))) as "Media Margin $"
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(traffic_day, be_conversion_created_date)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY 1
ORDER BY 5 DESC
LIMIT 5
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "ld_publisher": "prosper_post_AM1_PL",
    "revenue": 11568296.599999297,
    "ld_commission": 7069058.5,
    "quad_cpc_commission": 0.0,
    "media margin $": 4499238.099999297
  },
  {
    "ld_publisher": "Upgrade_AM1_PL",
    "revenue": 4980082.35999867,
    "ld_commission": 2503595.31,
    "quad_cpc_commission": 0.0,
    "media margin $": 2476487.0499986704
  },
  {
    "ld_publisher": "EPCVIP_subid_PLDP",
    "revenue": 4722186.34999999,
    "ld_commission": 2473933.25,
    "quad_cpc_commission": 0.0,
    "media margin $": 2248253.0999999903
  },
  {
    "ld_publisher": "Upstart_AM1_PL",
    "revenue": 5543774.180000088,
    "ld_commission": 3736136.260000095,
    "quad_cpc_commission": 0.0,
    "media margin $": 1807637.9199999934
  },
  {
    "ld_publisher": "Leadgroup_PLDP",
    "revenue": 10986647.529999904,
    "ld_commission": 9296173.079999927,
    "quad_cpc_commission": 0.0,
    "media margin $": 1690474.449999977
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$37.8M",
      "icon": "dollar-sign",
      "trend": "-5.0%",
      "status": "critical"
    },
    {
      "label": "Average Commission",
      "value": "$5.0M",
      "icon": "chart-bar",
      "trend": "+31.5%",
      "status": "normal"
    },
    {
      "label": "Media Margin",
      "value": "$12.7M",
      "icon": "chart-bar",
      "trend": "-62.4%",
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "ld_publisher",
      "revenue",
      "ld_commission",
      "quad_cpc_commission",
      "media margin $"
    ],
    "rows": [
      {
        "ld_publisher": "prosper_post_AM1_PL",
        "revenue": 11568296.599999297,
        "ld_commission": 7069058.5,
        "quad_cpc_commission": 0.0,
        "media margin $": 4499238.099999297
      },
      {
        "ld_publisher": "Upgrade_AM1_PL",
        "revenue": 4980082.35999867,
        "ld_commission": 2503595.31,
        "quad_cpc_commission": 0.0,
        "media margin $": 2476487.0499986704
      },
      {
        "ld_publisher": "EPCVIP_subid_PLDP",
        "revenue": 4722186.34999999,
        "ld_commission": 2473933.25,
        "quad_cpc_commission": 0.0,
        "media margin $": 2248253.0999999903
      },
      {
        "ld_publisher": "Upstart_AM1_PL",
        "revenue": 5543774.180000088,
        "ld_commission": 3736136.260000095,
        "quad_cpc_commission": 0.0,
        "media margin $": 1807637.9199999934
      },
      {
        "ld_publisher": "Leadgroup_PLDP",
        "revenue": 10986647.529999904,
        "ld_commission": 9296173.079999927,
        "quad_cpc_commission": 0.0,
        "media margin $": 1690474.449999977
      }
    ]
  },
  "visualization": {
    "type": "grouped_bar_chart",
    "title": "Financial Performance by Publisher",
    "chart_data": {
      "data": [
        {
          "name": "prosper_post_AM1_PL",
          "revenue": 11568296.599999297,
          "ld_commission": 7069058.5,
          "quad_cpc_commission": 0.0,
          "media margin $": 4499238.099999297
        },
        {
          "name": "Upgrade_AM1_PL",
          "revenue": 4980082.35999867,
          "ld_commission": 2503595.31,
          "quad_cpc_commission": 0.0,
          "media margin $": 2476487.0499986704
        },
        {
          "name": "EPCVIP_subid_PLDP",
          "revenue": 4722186.34999999,
          "ld_commission": 2473933.25,
          "quad_cpc_commission": 0.0,
          "media margin $": 2248253.0999999903
        },
        {
          "name": "Upstart_AM1_PL",
          "revenue": 5543774.180000088,
          "ld_commission": 3736136.260000095,
          "quad_cpc_commission": 0.0,
          "media margin $": 1807637.9199999934
        },
        {
          "name": "Leadgroup_PLDP",
          "revenue": 10986647.529999904,
          "ld_commission": 9296173.079999927,
          "quad_cpc_commission": 0.0,
          "media margin $": 1690474.449999977
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        },
        {
          "key": "ld_commission",
          "name": "LD Commission",
          "stroke": "#22c55e",
          "fill": "#22c55e"
        },
        {
          "key": "media margin $",
          "name": "Media Margin",
          "stroke": "#ef4444",
          "fill": "#ef4444"
        },
        {
          "key": "quad_cpc_commission",
          "name": "Quad CPC Commission",
          "stroke": "#f59e0b",
          "fill": "#f59e0b"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Publisher",
      "yAxisLabel": "Amount ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "line_chart",
        "description": "Line chart for trend analysis"
      },
      {
        "ty
... (truncated)
```

---

## Priority 2: Qwen + Mistral

**Model Configuration:**
- Supervisor: `qwen.qwen3-32b-v1:0`
- Metadata: `qwen.qwen3-32b-v1:0`
- SQL Generation: `qwen.qwen3-coder-30b-a3b-v1:0`
- SQL Authorization: `mistral.mixtral-8x7b-instruct-v0:1`
- Visualization: `mistral.mixtral-8x7b-instruct-v0:1`

### FAQ Questions

#### FAQ_001: Revenue this month
**Status**: ✅ Success
**Duration**: 7.63s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.904s
- **FAQ Lambda Time**: 1.613s (23.4%)
- **Visualization Time**: 5.290s (76.6%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH recent_month AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week_start, SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = (SELECT max_month FROM recent_month) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "week_start": "2025-10-27 00:00:00",
    "revenue": 168345.9599999986
  },
  {
    "week_start": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000791
  },
  {
    "week_start": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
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
    "columns": [
      "week_start",
      "revenue"
    ],
    "rows": [
      {
        "week_start": "2025-10-27 00:00:00",
        "revenue": 168345.9599999986
      },
      {
        "week_start": "2025-11-03 00:00:00",
        "revenue": 1595098.9700000791
      },
      {
        "week_start": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "area_chart",
    "title": "Weekly Revenue Trend - Critical Anomaly",
    "chart_data": {
      "data": [
        {
          "name": "Oct 27",
          "revenue": 168345.9599999986
        },
        {
          "name": "Nov 3",
          "revenue": 1595098.9700000791
        },
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
        "x1": "0",
        "y1": "0",
        "x2": "0",
        "y2": "1",
        "stops": [
          {
            "offset": "0%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.8
          },
          {
            "offset": "95%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.05
          }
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "line_chart",
        "description": "Line chart without fill"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped 100% from $1.6M to $0 (Nov 10)",
      "Previous week spiked 847% ($168K\u2192$1.6M)",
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
    "columns": [
      "week_start",
      "revenue"
    ],
    "chart_reasoning": "Time-series with critical anomaly. Area chart emphasizes drop magnitude.",
    "question_id": null,
    "source": null,
    "total_rows": 3,
    "visualization_rows": 3
  }
}
```

---

#### FAQ_002: Revenue last month
**Status**: ✅ Success
**Duration**: 9.71s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.712s
- **FAQ Lambda Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH last_month AS (SELECT DATE_TRUNC('month', DATEADD(month, -1, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as last_month FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week_start,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= (SELECT last_month FROM last_month)
AND COALESCE(be_conversion_created_date,traffic_day) < DATEADD(month, 1, (SELECT last_month FROM last_month))
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "week_start": "2025-09-29 00:00:00",
    "revenue": 1155059.8499999903
  },
  {
    "week_start": "2025-10-06 00:00:00",
    "revenue": 1888644.4000000213
  },
  {
    "week_start": "2025-10-13 00:00:00",
    "revenue": 1710072.440000026
  },
  {
    "week_start": "2025-10-20 00:00:00",
    "revenue": 1720982.8600000339
  },
  {
    "week_start": "2025-10-27 00:00:00",
    "revenue": 1542664.4100000416
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$8.0M",
      "icon": "dollar-sign",
      "trend": "+33.6%"
    },
    {
      "label": "Average Weekly",
      "value": "$1.6M",
      "icon": "calculator"
    },
    {
      "label": "Volatility",
      "value": "Moderate",
      "icon": "activity"
    }
  ],
  "data": {
    "columns": [
      "week_start",
      "revenue"
    ],
    "rows": [
      {
        "week_start": "2025-09-29 00:00:00",
        "revenue": 1155059.8499999903
      },
      {
        "week_start": "2025-10-06 00:00:00",
        "revenue": 1888644.4000000213
      },
      {
        "week_start": "2025-10-13 00:00:00",
        "revenue": 1710072.440000026
      },
      {
        "week_start": "2025-10-20 00:00:00",
        "revenue": 1720982.8600000339
      },
      {
        "week_start": "2025-10-27 00:00:00",
        "revenue": 1542664.4100000416
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Monthly Revenue Trend",
    "chart_data": {
      "data": [
        {
          "name": "Sep 29",
          "revenue": 1155059.8499999903
        },
        {
          "name": "Oct 6",
          "revenue": 1888644.4000000213
        },
        {
          "name": "Oct 13",
          "revenue": 1710072.440000026
        },
        {
          "name": "Oct 20",
          "revenue": 1720982.8600000339
        },
        {
          "name": "Oct 27",
          "revenue": 1542664.4100000416
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "referenceLines": [
        {
          "type": "horizontal",
          "value": 1600000,
          "label": "Avg: $1.6M",
          "stroke": "#f59e0b",
          "strokeDasharray": "5 5",
          "strokeWidth": 2
        }
      ],
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "area_chart",
        "description": "Area chart to emphasize volume"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for week comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue increased from $1.16M to $1.89M in early October",
      "Average weekly revenue is $1.6M, showing consistent performance",
      "Revenue declined slightly to $1.54M by the last week of the period"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "Analyze drivers behind early October growth to sustain performance.",
        "color": "blue"
      },
      {
        "category": "Performance Analysis",
        "text": "Investigate cause of revenue dip in October 27 week for any potential risks.",
        "color": "orange"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "week_start",
      "revenue"
    ],
    "chart_reasoning": "Time series data - line chart best shows revenue trend",
    "question_id": null,
    "source": null,
    "total_rows": 5,
    "visualization_rows": 5
  }
}
```

---

#### FAQ_003: Revenue this week
**Status**: ✅ Success
**Duration**: 6.00s
**Rows Returned**: 1
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 5.222s
- **FAQ Lambda Time**: 1.529s (29.3%)
- **Visualization Time**: 3.692s (70.7%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH recent_date AS (SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week, SUM(COALESCE(revenue,0)) as revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) = (SELECT max_week FROM recent_date) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Revenue",
      "value": "$0",
      "icon": "dollar-sign",
      "trend": "0%",
      "status": "critical",
      "subtitle": "Last completed week"
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue for Latest Week",
    "chart_data": {
      "data": [
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#ef4444",
          "fill": "rgba(239, 68, 68, 0.2)"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for single week comparison"
      },
      {
        "type": "area_chart",
        "description": "Emphasize revenue volume with area chart"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "No revenue recorded for the most recent completed week (Nov 10)",
      "This could indicate potential issues with data collection or an actual revenue outage"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Investigate the revenue zero in the latest week. Confirm if this is an actual anomaly or data collection issue.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$0 recorded",
          "deviation": "100%"
        },
        "actions": [
          "Verify source systems for the latest week (Nov 10)",
          "Confirm ETL job completed for this period",
          "Check for any known sales disruptions"
        ]
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 2,
    "columns": [
      "week",
      "revenue"
    ],
    "chart_reasoning": "Single data point for revenue requires clear visualization of the critical finding",
    "question_id": null,
    "source": null,
    "total_rows": 1,
    "visualization_rows": 1
  }
}
```

---

#### FAQ_004: Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 8.61s
**Rows Returned**: 4
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.862s
- **FAQ Lambda Time**: 1.530s (19.5%)
- **Visualization Time**: 6.331s (80.5%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week, DATE_TRUNC('week', DATEADD(week, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_week FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week, SUM(COALESCE(revenue,0)) as revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_week FROM date_range) AND 
    (SELECT max_week FROM date_range)
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 4

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-10-20 00:00:00",
    "revenue": 1720982.860000033
  },
  {
    "week": "2025-10-27 00:00:00",
    "revenue": 1711010.3700000723
  },
  {
    "week": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000836
  },
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$5.0M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical",
      "subtitle": "4-week total"
    },
    {
      "label": "Average Weekly",
      "value": "$1.3M",
      "icon": "calculator",
      "trend": "-35.8%"
    },
    {
      "label": "Final Week",
      "value": "$0.00",
      "icon": "trending-down",
      "trend": "-100.0%"
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-10-20T00:00:00",
        "revenue": 1720982.860000033
      },
      {
        "week": "2025-10-27T00:00:00",
        "revenue": 1711010.3700000723
      },
      {
        "week": "2025-11-03T00:00:00",
        "revenue": 1595098.9700000836
      },
      {
        "week": "2025-11-10T00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue Trend - Sharp Decline",
    "chart_data": {
      "data": [
        {
          "name": "Oct 20",
          "revenue": 1720982.86
        },
        {
          "name": "Oct 27",
          "revenue": 1711010.37
        },
        {
          "name": "Nov 3",
          "revenue": 1595098.97
        },
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 1256495.71,
        "label": "Avg: $1.3M",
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "area_chart",
        "description": "Area chart to emphasize volume"
      },
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for week-by-week comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped to $0 in final week (Nov 10), 100% decrease from previous week",
      "Week of Nov 3 shows $71.9K decline compared to prior week ($1.72M\u2192$1.6M)",
      "High volatility: CV=142%, weekly average=$1.3M"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Investigate Nov 10 zero revenue. Verify ETL pipeline for data loss or system issues.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$1.6M/week",
          "deviation": "100%"
        },
        "actions": [
          "Check ETL logs for Nov 10",
          "Verify source system connectivity",
          "Review pipeline error notifications"
        ]
      },
      {
        "category": "Trend Analysis",
        "text": "Monitor the downward trend (36% decline in average) for sustained pattern.",
        "color": "blue",
        "priority": "medium"
      }
    ]
  },
  "metadata": {
    "row_count": 4,
    "column_count": 2,
    "columns": [
      "week",
      "revenue"
    ],
    "chart_reasoning": "Time series with anomaly. Line chart shows decreasing pattern and critical drop.",
    "question_id": null,
    "source": null,
    "total_rows": 4,
    "visualization_rows": 4
  }
}
```

---

#### FAQ_005: Revenue past 3 months
**Status**: ✅ Success
**Duration**: 7.48s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.798s
- **FAQ Lambda Time**: 1.578s (23.2%)
- **Visualization Time**: 5.219s (76.8%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH last_3_months AS (SELECT DATE_TRUNC('month', DATEADD(month, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as start_date FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= (SELECT start_date FROM last_3_months)
AND COALESCE(be_conversion_created_date,traffic_day) < DATEADD(month, 3, (SELECT start_date FROM last_3_months))
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "month": "2025-08-01 00:00:00",
    "revenue": 8617292.089998845
  },
  {
    "month": "2025-09-01 00:00:00",
    "revenue": 7778920.269999882
  },
  {
    "month": "2025-10-01 00:00:00",
    "revenue": 8017423.959999856
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$24.4M",
      "icon": "dollar-sign",
      "trend": "-7.0%",
      "subtitle": "3-month total"
    },
    {
      "label": "Monthly Average",
      "value": "$8.1M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Revenue Trend",
      "value": "Decreasing",
      "icon": "trending-down",
      "trend": "-3.3%"
    }
  ],
  "data": {
    "columns": [
      "month",
      "revenue"
    ],
    "rows": [
      {
        "month": "2025-08-01T00:00:00",
        "revenue": 8617292.089998845
      },
      {
        "month": "2025-09-01T00:00:00",
        "revenue": 7778920.269999882
      },
      {
        "month": "2025-10-01T00:00:00",
        "revenue": 8017423.959999856
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "3-Month Revenue Trend",
    "chart_data": {
      "data": [
        {
          "name": "Aug",
          "revenue": 8617292.089998845
        },
        {
          "name": "Sep",
          "revenue": 7778920.269999882
        },
        {
          "name": "Oct",
          "revenue": 8017423.959999856
        }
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 8131211,
        "label": "Avg: $8.1M",
        "stroke": "#f59e0b",
        "strokeDasharray": "5 5",
        "strokeWidth": 2
      }
    ],
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "area_chart",
        "description": "Area chart to emphasize volume"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for month-over-month comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Total revenue of $24.4M across 3 months shows 7.0% decrease from peak to trough",
      "Revenue dipped 9.7% from August to September ($861K \u2192 $778K), but partially recovered in October",
      "Low volatility observed - standard deviation of $377K (3.8% of total)"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "Investigate causes for September decline ($978K drop from August). Check seasonal factors or operational changes.",
        "color": "blue"
      },
      {
        "category": "Trend Monitoring",
        "text": "Monitor October's $8.0M to confirm if recovery is consistent with historical patterns.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 3,
    "column_count": 2,
    "columns": [
      "month",
      "revenue"
    ],
    "chart_reasoning": "Time series with clear trend pattern - line chart best shows monthly changes",
    "question_id": null,
    "source": null,
    "total_rows": 3,
    "visualization_rows": 3
  }
}
```

---

#### FAQ_006: Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 27.43s
**Rows Returned**: 13
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 26.666s
- **FAQ Lambda Time**: 1.492s (5.6%)
- **Visualization Time**: 25.173s (94.4%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month, DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month, SUM(COALESCE(true_inquiry,0)) as inquiries, SUM(COALESCE(revenue,0)) as revenue, SUM(COALESCE(revenue,0)) / NULLIF(SUM(COALESCE(true_inquiry,0)), 0) as rpi FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 13

**Sample Data (first few rows):**
```json
[
  {
    "month": "2024-11-01 00:00:00",
    "inquiries": 736714,
    "revenue": 6833259.91000035,
    "rpi": 9.275322458919405
  },
  {
    "month": "2024-12-01 00:00:00",
    "inquiries": 801909,
    "revenue": 8508996.32000119,
    "rpi": 10.610925080029268
  },
  {
    "month": "2025-01-01 00:00:00",
    "inquiries": 791523,
    "revenue": 8953911.220000692,
    "rpi": 11.31225652318466
  },
  {
    "month": "2025-02-01 00:00:00",
    "inquiries": 671814,
    "revenue": 7683618.009999608,
    "rpi": 11.437121003729615
  },
  {
    "month": "2025-03-01 00:00:00",
    "inquiries": 723992,
    "revenue": 8402706.140001122,
    "rpi": 11.606075951117031
  },
  {
    "month": "2025-04-01 00:00:00",
    "inquiries": 773215,
    "revenue": 8409828.560000956,
    "rpi": 10.876442593587756
  },
  {
    "month": "2025-05-01 00:00:00",
    "inquiries": 860254,
    "revenue": 8160728.000000432,
    "rpi": 9.48641680247977
  },
  {
    "month": "2025-06-01 00:00:00",
    "inquiries": 880115,
    "revenue": 8734339.680000383,
    "rpi": 9.92408910199279
  },
  {
    "month": "2025-07-01 00:00:00",
    "inquiries": 960957,
    "revenue": 9239565.41999989,
    "rpi": 9.614962396860514
  },
  {
    "month": "2025-08-01 00:00:00",
    "inquiries": 996940,
    "revenue": 8617292.089998849,
    "rpi": 8.643741940336279
  }
]
```

*... and 3 more rows*

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$101.1M",
      "icon": "dollar-sign",
      "trend": "-74.2%"
    },
    {
      "label": "Total Inquiries",
      "value": "10.6M",
      "icon": "chart-bar",
      "trend": "-53.4%"
    },
    {
      "label": "Total Rpi",
      "value": "123",
      "icon": "chart-bar",
      "trend": "-44.6%"
    },
    {
      "label": "Avg Rpi",
      "value": "9",
      "icon": "calculator",
      "trend": "-44.6%"
    }
  ],
  "data": {
    "columns": [
      "month",
      "inquiries",
      "revenue",
      "rpi"
    ],
    "rows": [
      {
        "month": "2024-11-01 00:00:00",
        "inquiries": 736714,
        "revenue": 6833259.91000035,
        "rpi": 9.275322458919405
      },
      {
        "month": "2024-12-01 00:00:00",
        "inquiries": 801909,
        "revenue": 8508996.32000119,
        "rpi": 10.610925080029268
      },
      {
        "month": "2025-01-01 00:00:00",
        "inquiries": 791523,
        "revenue": 8953911.220000692,
        "rpi": 11.31225652318466
      },
      {
        "month": "2025-02-01 00:00:00",
        "inquiries": 671814,
        "revenue": 7683618.009999608,
        "rpi": 11.437121003729615
      },
      {
        "month": "2025-03-01 00:00:00",
        "inquiries": 723992,
        "revenue": 8402706.140001122,
        "rpi": 11.606075951117031
      },
      {
        "month": "2025-04-01 00:00:00",
        "inquiries": 773215,
        "revenue": 8409828.560000956,
        "rpi": 10.876442593587756
      },
      {
        "month": "2025-05-01 00:00:00",
        "inquiries": 860254,
        "revenue": 8160728.000000432,
        "rpi": 9.48641680247977
      },
      {
        "month": "2025-06-01 00:00:00",
        "inquiries": 880115,
        "revenue": 8734339.680000383,
        "rpi": 9.92408910199279
      },
      {
        "month": "2025-07-01 00:00:00",
        "inquiries": 960957,
        "revenue": 9239565.41999989,
        "rpi": 9.614962396860514
      },
      {
        "month": "2025-08-01 00:00:00",
        "inquiries": 996940,
        "revenue": 8617292.089998849,
        "rpi": 8.643741940336279
      },
      {
        "month": "2025-09-01 00:00:00",
        "inquiries": 969196,
        "revenue": 7778920.269999868,
        "rpi": 8.026158042335986
      },
      {
        "month": "2025-10-01 00:00:00",
        "inquiries": 1088525,
        "revenue": 8017423.95999982,
        "rpi": 7.365401768447964
      },
      {
        "month": "2025-11-01 00:00:00",
        "inquiries": 343218,
        "revenue": 1763444.93000012,
        "rpi": 5.137973328905011
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Monthly Trends: Inquiries, Revenue, and RPI",
    "chart_data": {
      "data": [
        {
          "name": "Nov 2024",
          "inquiries": 736714,
          "revenue": 6833259.91000035,
          "rpi": 9.275322458919405
        },
        {
          "name": "Dec 2024",
          "inquiries": 801909,
          "revenue": 8508996.32000119,
          "rpi": 10.610925080029268
        },
        {
          "name": "Jan 2025",
          "inquiries": 791523,
          "revenue": 8953911.220000692,
          "rpi": 11.31225652318466
        },
        {
          "name": "Feb 2025",
          "inquiries": 671814,
          "revenue": 7683618.009999608,
          "rpi": 11.437121003729615
        },
        {
          "name": "Mar 2025",
          "inquiries": 723992,
          "revenue": 8402706.140001122,
          "rpi": 11.606075951117031
        },
        {
          "name": "Apr 2025",
          "inquiries": 773215,
          "revenue": 8409828.560000956,
          "rpi": 10.876442593587756
        },
        {
          "name": "May 2025",
          "inquiries": 860254,
          "revenue": 8160728.000000432,
          "rpi": 9.48641680247977
        },
        {
          "name": "Jun 2025",
          "inquiries": 880115,
          "revenue": 8734339.680000383,
          "rpi": 9.92408910199279
        },
        {
          "name": "Jul 2025",
          "inquiries": 960957,
          "revenue": 9239565.41999989,
          "rpi": 9.614962396860514
        },
        {
          "name": "Aug 2025",
          "inquiries": 996940,
          "revenue": 8617292.089998849,
          "rpi": 8.643741940336279
        },
        {
          "name": "Sep 2025",
          "inquiries": 969196,
          "revenue": 7778920.269999868,
          "rpi": 8.026158042335986
        },
        {
          "name": "Oct 2025",
          "inquiries": 1088525,
          "revenue": 8017423.95999982,
          "rpi": 7.365401768447964
        },
        {
          "name": "Nov 2025",
          "inquiries": 343218,
          "revenue": 1763444.93000012,
          "rpi": 5.137973328905011
        }
      ],
      "dataKeys": [
        {
          "key": "inquiries",
          "name": "Inquiries",
          "stroke": "#3b82f6",
          "fi
... (truncated)
```

---

#### FAQ_007: Top 5 clients by Revenue (last 3 months)
**Status**: ✅ Success
**Duration**: 7.89s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.142s
- **FAQ Lambda Time**: 1.544s (21.6%)
- **Visualization Time**: 5.598s (78.4%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (    SELECT         DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month,         DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT     CASE         WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name        WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name        WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name        ELSE ld_vendor_name     END AS vendor_derived,    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN     (SELECT min_month FROM date_range) AND     (SELECT max_month FROM date_range)
GROUP BY 1
HAVING SUM(COALESCE(revenue,0)) > 0
ORDER BY 2 DESC
LIMIT 5;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "vendor_derived": "JG Wentworth",
    "revenue": 4232569.410000001
  },
  {
    "vendor_derived": "National Debt Relief",
    "revenue": 3546250.1499999976
  },
  {
    "vendor_derived": "Century",
    "revenue": 1160465.6100000003
  },
  {
    "vendor_derived": "SpringLeaf",
    "revenue": 904785.979999999
  },
  {
    "vendor_derived": "Search ROI_PL2",
    "revenue": 726790.1100000994
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$10.6M",
      "icon": "dollar-sign",
      "trend": "-82.8%",
      "status": "critical"
    },
    {
      "label": "Top Vendor",
      "value": "JG Wentworth",
      "icon": "chart-bar",
      "trend": "+18.6%"
    },
    {
      "label": "Average per Vendor",
      "value": "$2.1M",
      "icon": "calculator"
    }
  ],
  "data": {
    "columns": [
      "vendor_derived",
      "revenue"
    ],
    "rows": [
      {
        "vendor_derived": "JG Wentworth",
        "revenue": 4232569.410000001
      },
      {
        "vendor_derived": "National Debt Relief",
        "revenue": 3546250.1499999976
      },
      {
        "vendor_derived": "Century",
        "revenue": 1160465.6100000003
      },
      {
        "vendor_derived": "SpringLeaf",
        "revenue": 904785.979999999
      },
      {
        "vendor_derived": "Search ROI_PL2",
        "revenue": 726790.1100000994
      }
    ]
  },
  "visualization": {
    "type": "bar_chart",
    "title": "Top Revenue Vendors (Last 3 Months)",
    "chart_data": {
      "data": [
        {
          "name": "JG Wentworth",
          "revenue": 4232569.41
        },
        {
          "name": "National Debt Relief",
          "revenue": 3546250.15
        },
        {
          "name": "Century",
          "revenue": 1160465.61
        },
        {
          "name": "SpringLeaf",
          "revenue": 904785.98
        },
        {
          "name": "Search ROI_PL2",
          "revenue": 726790.11
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Vendor",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bar chart for better readability"
      },
      {
        "type": "pie_chart",
        "description": "Pie chart showing revenue distribution"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "JG Wentworth outperforms others with $4.2M revenue (39.9% share)",
      "Top 2 vendors account for 73.6% of total revenue ($7.8M)",
      "High volatility in vendor performance suggests potential for strategic shifts"
    ],
    "recommendations": [
      {
        "category": "Performance Analysis",
        "text": "Focus resources on top performer JG Wentworth while auditing lower-performing vendors.",
        "color": "blue"
      },
      {
        "category": "Data Quality",
        "text": "URGENT: Investigate -82.8% period change in total revenue. Check for pipeline issues or data errors.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$10.6M revenue drop",
          "deviation": "-82.8%"
        },
        "actions": [
          "Verify revenue calculation rules",
          "Check ETL pipeline logs",
          "Validate source system connectivity"
        ]
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "vendor_derived",
      "revenue"
    ],
    "chart_reasoning": "Categorical revenue comparison - bar chart effectively compares values across vendors",
    "question_id": null,
    "source": null,
    "total_rows": 5,
    "visualization_rows": 5
  }
}
```

---

#### FAQ_008: Top 5 publishers by Media Margin$
**Status**: ✅ Success
**Duration**: 10.25s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.503s
- **FAQ Lambda Time**: 1.628s (17.1%)
- **Visualization Time**: 7.874s (82.9%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month,
        DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    ld_publisher,
    SUM(COALESCE(revenue,0)) as revenue,
    SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_cost,
    SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_margin
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY 1
HAVING SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) > 0
ORDER BY 4 DESC
LIMIT 5;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "ld_publisher": "prosper_post_AM1_PL",
    "revenue": 2250860.3899999997,
    "media_cost": 1343832.5,
    "media_margin": 907027.8899999997
  },
  {
    "ld_publisher": "Upgrade_AM1_PL",
    "revenue": 901463.4000000046,
    "media_cost": 447023.31,
    "media_margin": 454440.09000000457
  },
  {
    "ld_publisher": "Upstart_AM1_PL",
    "revenue": 1038004.7900000012,
    "media_cost": 715694.9300000491,
    "media_margin": 322309.85999995214
  },
  {
    "ld_publisher": "Leadgroup_PLDP",
    "revenue": 1863313.0100000007,
    "media_cost": 1575444.1,
    "media_margin": 287868.9100000006
  },
  {
    "ld_publisher": "qsppc",
    "revenue": 283235.5799999982,
    "media_cost": 0.0,
    "media_margin": 283235.5799999982
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$6.3M",
      "icon": "dollar-sign",
      "trend": "-87.4%",
      "status": "critical"
    },
    {
      "label": "Total Media Cost",
      "value": "$4.1M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical"
    },
    {
      "label": "Total Media Margin",
      "value": "$2.3M",
      "icon": "chart-bar",
      "trend": "-68.8%",
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "ld_publisher",
      "revenue",
      "media_cost",
      "media_margin"
    ],
    "rows": [
      {
        "ld_publisher": "prosper_post_AM1_PL",
        "revenue": 2250860.3899999997,
        "media_cost": 1343832.5,
        "media_margin": 907027.8899999997
      },
      {
        "ld_publisher": "Upgrade_AM1_PL",
        "revenue": 901463.4000000046,
        "media_cost": 447023.31,
        "media_margin": 454440.09000000457
      },
      {
        "ld_publisher": "Upstart_AM1_PL",
        "revenue": 1038004.7900000012,
        "media_cost": 715694.9300000491,
        "media_margin": 322309.85999995214
      },
      {
        "ld_publisher": "Leadgroup_PLDP",
        "revenue": 1863313.0100000007,
        "media_cost": 1575444.1,
        "media_margin": 287868.9100000006
      },
      {
        "ld_publisher": "qsppc",
        "revenue": 283235.5799999982,
        "media_cost": 0.0,
        "media_margin": 283235.5799999982
      }
    ]
  },
  "visualization": {
    "type": "grouped_bar_chart",
    "title": "Publisher Revenue, Cost, and Margin",
    "chart_data": {
      "data": [
        {
          "name": "prosper_post_AM1_PL",
          "revenue": 2250860.4,
          "media_cost": 1343832.5,
          "media_margin": 907027.89
        },
        {
          "name": "Upgrade_AM1_PL",
          "revenue": 901463.4,
          "media_cost": 447023.31,
          "media_margin": 454440.09
        },
        {
          "name": "Upstart_AM1_PL",
          "revenue": 1038004.8,
          "media_cost": 715694.93,
          "media_margin": 322309.86
        },
        {
          "name": "Leadgroup_PLDP",
          "revenue": 1863313.01,
          "media_cost": 1575444.1,
          "media_margin": 287868.91
        },
        {
          "name": "qsppc",
          "revenue": 283235.58,
          "media_cost": 0.0,
          "media_margin": 283235.58
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        },
        {
          "key": "media_cost",
          "name": "Media Cost",
          "stroke": "#ef4444",
          "fill": "#ef4444"
        },
        {
          "key": "media_margin",
          "name": "Media Margin",
          "stroke": "#22c55e",
          "fill": "#22c55e"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Publisher",
      "yAxisLabel": "Amount ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "line_chart",
        "description": "Line chart showing trends per publisher"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart per metric stacked"
      },
      {
        "type": "table",
        "description": "Detailed data table with publisher breakdowns"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "prosper_post_AM1_PL generates highest revenue and media margin ($907K)",
      "qsppc has $0 media cost but generates media margin of $283K",
      "All metrics show decreasing trends (-87.4% revenue, -68.8% margin)"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "Investigate high-performing publisher prosper_post_AM1_PL and replicate successful strategies.",
        "color": "blue"
      },
      {
        "category": "Data Quality",
        "tex
... (truncated)
```

---

### Non-FAQ Questions

#### 1. Revenue this month
**Status**: ✅ Success
**Duration**: 6.81s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.001s
- **Metadata Time**: 0.988s (16.5%)
- **Query Execution Time**: 2.771s (46.2%)
- **Visualization Time**: 2.241s (37.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH current_month AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = (SELECT max_month FROM current_month)
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 1763444.9300001217
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Revenue",
      "value": "$1.8M",
      "icon": "dollar-sign"
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 1763444.9300001217
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Monthly Revenue Summary",
    "chart_data": {
      "data": [
        {
          "name": "Current Month",
          "revenue": 1763444.9300001217
        }
      ],
      "columns": [
        {
          "title": "Month",
          "dataIndex": "name"
        },
        {
          "title": "Revenue ($)",
          "dataIndex": "revenue"
        }
      ]
    },
    "config": {
      "width": "100%",
      "border": true,
      "borderColor": "#3b82f6",
      "borders": {
        "head": true,
        "borderColor": "#3b82f6"
      },
      "tableStyle": {
        "border": "1px solid #3b82f6"
      },
      "striped": true
    },
    "alternative_views": []
  },
  "insights": {
    "key_findings": [
      "Current month revenue is $1.8M"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "Analyze the factors contributing to the monthly revenue to optimize for future months.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "One metric with a single data point. Displayed in a simple table format for clarity.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 2. Revenue last month
**Status**: ✅ Success
**Duration**: 7.92s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.048s
- **Metadata Time**: 1.009s (14.3%)
- **Query Execution Time**: 3.108s (44.1%)
- **Visualization Time**: 2.930s (41.6%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (    SELECT         DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,         DATE_TRUNC('month', DATEADD(month, -1, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN     (SELECT min_month FROM date_range) AND     (SELECT max_month FROM date_range)
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 9780868.889998363
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Revenue",
      "value": "$9.8M",
      "icon": "dollar-sign",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 9780868.889998363
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Revenue Summary",
    "chart_data": {
      "data": [
        {
          "revenue": "$9.8M"
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "value": true
        }
      ],
      "xAxisKey": null,
      "xAxisLabel": null,
      "yAxisLabel": null
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "kpi",
        "description": "Show as KPI"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue amounts to $9.8M for most recent month and prior"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "Maintain current strategies to sustain reported $9.8M revenue.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "Single metric with one data point. Table format provides clear numeric display.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 3. Revenue this week
**Status**: ✅ Success
**Duration**: 8.95s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 8.140s
- **Metadata Time**: 0.983s (12.1%)
- **Query Execution Time**: 3.357s (41.2%)
- **Visualization Time**: 3.798s (46.7%)
- **Overhead**: 0.002s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (    SELECT        DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_week,        DATE_TRUNC('week', DATEADD(week, -0, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_week    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS trx_Date,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_week FROM date_range) AND 
    (SELECT max_week FROM date_range)
GROUP BY 1
ORDER BY 1
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "trx_date": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$0",
      "icon": "dollar-sign",
      "trend": "0.0%",
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "trx_date",
      "revenue"
    ],
    "rows": [
      {
        "trx_date": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue Trend",
    "chart_data": {
      "data": [
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for simple visualization"
      },
      {
        "type": "area_chart",
        "description": "Area chart to emphasize volume"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue is zero for the week of November 10, 2025.",
      "This indicates potential data issues, lack of activity, or system outages."
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Verify if the week of November 10 is complete and investigate data pipeline for errors.",
        "color": "orange",
        "priority": "high"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 2,
    "columns": [
      "trx_date",
      "revenue"
    ],
    "chart_reasoning": "Time series data but only one point available. Line chart selected but limited usefulness with single point.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 4. Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 10.86s
**Rows Returned**: 4
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.083s
- **Metadata Time**: 1.164s (11.5%)
- **Query Execution Time**: 3.141s (31.2%)
- **Visualization Time**: 5.777s (57.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_week, DATE_TRUNC('week', DATEADD(week, -3, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_week FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week, SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN (SELECT min_week FROM date_range) AND (SELECT max_week FROM date_range) GROUP BY 1 ORDER BY 1
```

**Data Rows:** 4

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-10-20 00:00:00",
    "revenue": 1720982.860000033
  },
  {
    "week": "2025-10-27 00:00:00",
    "revenue": 1711010.3700000723
  },
  {
    "week": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000836
  },
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$5.0M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical",
      "subtitle": "4-week total"
    },
    {
      "label": "Average Weekly Revenue",
      "value": "$1.3M",
      "icon": "calculator",
      "trend": "-35.8%"
    },
    {
      "label": "Volatility",
      "value": "HIGH",
      "icon": "activity",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-10-20T00:00:00",
        "revenue": 1720982.860000033
      },
      {
        "week": "2025-10-27T00:00:00",
        "revenue": 1711010.3700000723
      },
      {
        "week": "2025-11-03T00:00:00",
        "revenue": 1595098.9700000836
      },
      {
        "week": "2025-11-10T00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "area_chart",
    "title": "Weekly Revenue Trend - Sharp Decline to Zero",
    "chart_data": {
      "data": [
        {
          "name": "Oct 20",
          "revenue": 1720982.860000033
        },
        {
          "name": "Oct 27",
          "revenue": 1711010.3700000723
        },
        {
          "name": "Nov 3",
          "revenue": 1595098.9700000836
        },
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
        "x1": "0",
        "y1": "0",
        "x2": "0",
        "y2": "1",
        "stops": [
          {
            "offset": "0%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.8
          },
          {
            "offset": "95%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.05
          }
        ]
      }
    ],
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 1250000,
        "label": "Avg: $1.3M",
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "line_chart",
        "description": "Line chart"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped to zero in Nov 10 ($1.6M in Nov 3 vs. $0 in Nov 10)",
      "Volatility: Revenue decreased by 100% in one week",
      "Average weekly revenue of $1.3M was dropped to zero"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Investigate reasons behind zero revenue in Nov 10. Examine source data and ETL processes.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$1.6M/week",
          "deviation": "100%"
        },
        "actions": [
          "Verify source system data for Nov 10",
          "Review ETL job logs for data loading",
          "Investigate marketing attribution issues if relevant"
        ]
      },
      {
        "category": "Strategic Planning",
        "text": "Consider proactive monitoring for early signs of revenue volatility and implement contingency plans.",
        "color": "blue",
        "priority": "medium"
      }
    ]
  },
  "metadata": {
    "row_cou
... (truncated)
```

---

#### 5. Revenue past 3 months
**Status**: ✅ Success
**Duration**: 10.93s
**Rows Returned**: 3
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.201s
- **Metadata Time**: 1.268s (12.4%)
- **Query Execution Time**: 3.036s (29.8%)
- **Visualization Time**: 5.896s (57.8%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH data_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,
        DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS trx_Date,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_month FROM data_range) AND 
    (SELECT max_month FROM data_range)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY trx_Date ASC
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "trx_date": "2025-09-01 00:00:00",
    "revenue": 7778920.269999828
  },
  {
    "trx_date": "2025-10-01 00:00:00",
    "revenue": 8017423.959999822
  },
  {
    "trx_date": "2025-11-01 00:00:00",
    "revenue": 1763444.9300001
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$17.6M",
      "icon": "dollar-sign",
      "trend": "-77.3%",
      "status": "critical",
      "subtitle": "3-month total"
    },
    {
      "label": "Avg Monthly",
      "value": "$5.9M",
      "icon": "calculator",
      "trend": "-37.5%"
    },
    {
      "label": "Volatility",
      "value": "HIGH",
      "icon": "activity",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "trx_date",
      "revenue"
    ],
    "rows": [
      {
        "trx_date": "2025-09-01T00:00:00.000Z",
        "revenue": 7778920.269999828
      },
      {
        "trx_date": "2025-10-01T00:00:00.000Z",
        "revenue": 8017423.959999822
      },
      {
        "trx_date": "2025-11-01T00:00:00.000Z",
        "revenue": 1763444.9300001
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "3-Month Revenue Trend",
    "chart_data": {
      "data": [
        {
          "name": "Sep",
          "revenue": 7778920.269999828
        },
        {
          "name": "Oct",
          "revenue": 8017423.959999822
        },
        {
          "name": "Nov",
          "revenue": 1763444.9300001
        }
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
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 587814,
        "label": "Avg: $5.88M",
        "stroke": "#f59e0b",
        "strokeDasharray": "5 5",
        "strokeWidth": 2
      }
    ],
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "area_chart",
        "description": "Area chart to emphasize volume"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped 77% from $8.0M to $1.8M (Nov)",
      "Average monthly revenue fell from $7.9M to $1.8M",
      "High volatility: 86% change from peak in October"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "Investigate November's significant revenue drop and assess root cause of volatility.",
        "color": "blue"
      },
      {
        "category": "Data Quality",
        "text": "Verify October revenue accuracy as it appears abnormally high compared to trend.",
        "color": "orange"
      }
    ]
  },
  "metadata": {
    "row_count": 3,
    "column_count": 2,
    "columns": [
      "trx_date",
      "revenue"
    ],
    "chart_reasoning": "Time series data - line chart best shows trend over time",
    "question_id": null,
    "source": null
  }
}
```

---

#### 6. Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 5.14s
**Rows Returned**: 0
**Has Query**: True
**Has Visualization**: False
**Error**: Unknown

**Module-Level Timings:**

- **Total Time**: 4.333s
- **Metadata Time**: 1.246s (28.8%)
- **Query Execution Time**: 3.086s (71.2%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH data_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(trx_Date)) AS max_month,
        DATE_TRUNC('month', DATEADD(month, -12, MAX(trx_Date))) AS min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('month', trx_Date) AS month,
    SUM(COALESCE(true_inquiry, 0)) AS inquiries,
    SUM(COALESCE(revenue, 0)) AS revenue,
    SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0) AS rpi
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', trx_Date) BETWEEN 
    (SELECT min_month FROM data_range) AND 
    (SELECT max_month FROM data_range)
GROUP BY DATE_TRUNC('month', trx_Date)
ORDER BY month ASC
LIMIT 5000
```

**Data Rows:** 0

**Error:** Query authorized

---

#### 7. Top 5 clients by Revenue last 3 months
**Status**: ✅ Success
**Duration**: 9.64s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 8.937s
- **Metadata Time**: 1.106s (12.4%)
- **Query Execution Time**: 3.188s (35.7%)
- **Visualization Time**: 4.642s (51.9%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month, DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT be_lead_buyer_name, SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range) GROUP BY be_lead_buyer_name ORDER BY SUM(COALESCE(revenue, 0)) DESC LIMIT 5
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "be_lead_buyer_name": "JG Wentworth",
    "revenue": 4237955.420000001
  },
  {
    "be_lead_buyer_name": "National Debt Relief",
    "revenue": 3559760.4899999937
  },
  {
    "be_lead_buyer_name": "Century",
    "revenue": 1161053.4200000002
  },
  {
    "be_lead_buyer_name": "SearchROI",
    "revenue": 943641.5500001155
  },
  {
    "be_lead_buyer_name": "SpringLeaf",
    "revenue": 904785.9799999993
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$10.8M",
      "icon": "dollar-sign",
      "trend": "-78.7%"
    },
    {
      "label": "Top Buyer",
      "value": "JG Wentworth",
      "icon": "calculator"
    },
    {
      "label": "Buyers",
      "value": "5",
      "icon": "users"
    }
  ],
  "data": {
    "columns": [
      "be_lead_buyer_name",
      "revenue"
    ],
    "rows": [
      {
        "be_lead_buyer_name": "JG Wentworth",
        "revenue": 4237955.420000001
      },
      {
        "be_lead_buyer_name": "National Debt Relief",
        "revenue": 3559760.4899999937
      },
      {
        "be_lead_buyer_name": "Century",
        "revenue": 1161053.4200000002
      },
      {
        "be_lead_buyer_name": "SearchROI",
        "revenue": 943641.5500001155
      },
      {
        "be_lead_buyer_name": "SpringLeaf",
        "revenue": 904785.9799999993
      }
    ]
  },
  "visualization": {
    "type": "bar_chart",
    "title": "Top 5 Lead Buyers by Revenue",
    "chart_data": {
      "data": [
        {
          "name": "JG Wentworth",
          "revenue": 4237955.42
        },
        {
          "name": "National Debt Relief",
          "revenue": 3559760.49
        },
        {
          "name": "Century",
          "revenue": 1161053.42
        },
        {
          "name": "SearchROI",
          "revenue": 943641.55
        },
        {
          "name": "SpringLeaf",
          "revenue": 904786
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Lead Buyer",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bar chart for better readability"
      },
      {
        "type": "pie_chart",
        "description": "Pie chart for revenue distribution by buyer"
      },
      {
        "type": "table",
        "description": "View as data table"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "JG Wentworth leads in revenue ($4.24M, 39% of total)",
      "Top 2 buyers account for 74% of total revenue ($7.8M out of $10.8M)",
      "High volatility and significant 78.7% decline in total revenue"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "Focus on retention and growth strategies for JG Wentworth and National Debt Relief, the top contributors.",
        "color": "blue"
      },
      {
        "category": "Performance Analysis",
        "text": "Investigate the 78.7% decline in total revenue and its causes, especially as it involves high volatility.",
        "color": "orange",
        "priority": "high"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "be_lead_buyer_name",
      "revenue"
    ],
    "chart_reasoning": "Top-5 ranked buyers by revenue - bar chart compares values directly",
    "question_id": null,
    "source": null
  }
}
```

---

#### 8. Top 5 publishers by Media Margin
**Status**: ✅ Success
**Duration**: 40.15s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 40.148s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month, DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT ld_publisher, publisher_company_name, SUM(COALESCE(revenue, 0)) AS revenue, SUM(COALESCE(ld_commission, 0)) AS ld_commission, SUM(COALESCE(quad_cpc_commission, 0)) AS quad_cpc_commission, SUM(COALESCE(revenue, 0)) - (SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0))) AS "Media Margin $" FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range) GROUP BY ld_publisher, publisher_company_name ORDER BY 6 DESC LIMIT 5
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "ld_publisher": "prosper_post_AM1_PL",
    "publisher_company_name": "Prosper Marketplace Inc",
    "revenue": 2250860.3900000034,
    "ld_commission": 1343832.5,
    "quad_cpc_commission": 0.0,
    "media margin $": 907027.8900000034
  },
  {
    "ld_publisher": "Upgrade_AM1_PL",
    "publisher_company_name": "Upgrade Inc",
    "revenue": 901463.4000000083,
    "ld_commission": 447023.31,
    "quad_cpc_commission": 0.0,
    "media margin $": 454440.0900000083
  },
  {
    "ld_publisher": "Upstart_AM1_PL",
    "publisher_company_name": "Upstart Network Inc",
    "revenue": 1038004.79,
    "ld_commission": 715694.9300000536,
    "quad_cpc_commission": 0.0,
    "media margin $": 322309.85999994643
  },
  {
    "ld_publisher": "Leadgroup_PLDP",
    "publisher_company_name": "Search Roi, Llc",
    "revenue": 1863313.0100000016,
    "ld_commission": 1575444.0999999996,
    "quad_cpc_commission": 0.0,
    "media margin $": 287868.910000002
  },
  {
    "ld_publisher": "qsppc",
    "publisher_company_name": "QuinStreet SEM",
    "revenue": 283235.5799999978,
    "ld_commission": 0.0,
    "quad_cpc_commission": 0.0,
    "media margin $": 283235.5799999978
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$6.3M",
      "icon": "dollar-sign",
      "trend": "-87.4%",
      "status": "critical"
    },
    {
      "label": "Total Commission",
      "value": "$4.1M",
      "icon": "chart-bar",
      "trend": "-100.0%",
      "status": "critical"
    },
    {
      "label": "Media Margin Total",
      "value": "$2.3M",
      "icon": "chart-bar",
      "trend": "-68.8%"
    },
    {
      "label": "Top Publisher",
      "value": "Prosper",
      "icon": "chart-bar",
      "trend": "2.5% of top 5"
    }
  ],
  "data": {
    "columns": [
      "ld_publisher",
      "publisher_company_name",
      "revenue",
      "ld_commission",
      "quad_cpc_commission",
      "media margin $"
    ],
    "rows": [
      {
        "ld_publisher": "prosper_post_AM1_PL",
        "publisher_company_name": "Prosper Marketplace Inc",
        "revenue": 2250860.3900000034,
        "ld_commission": 1343832.5,
        "quad_cpc_commission": 0.0,
        "media margin $": 907027.8900000034
      },
      {
        "ld_publisher": "Upgrade_AM1_PL",
        "publisher_company_name": "Upgrade Inc",
        "revenue": 901463.4000000083,
        "ld_commission": 447023.31,
        "quad_cpc_commission": 0.0,
        "media margin $": 454440.0900000083
      },
      {
        "ld_publisher": "Upstart_AM1_PL",
        "publisher_company_name": "Upstart Network Inc",
        "revenue": 1038004.79,
        "ld_commission": 715694.9300000536,
        "quad_cpc_commission": 0.0,
        "media margin $": 322309.85999994643
      },
      {
        "ld_publisher": "Leadgroup_PLDP",
        "publisher_company_name": "Search Roi, Llc",
        "revenue": 1863313.0100000016,
        "ld_commission": 1575444.0999999996,
        "quad_cpc_commission": 0.0,
        "media margin $": 287868.910000002
      },
      {
        "ld_publisher": "qsppc",
        "publisher_company_name": "QuinStreet SEM",
        "revenue": 283235.5799999978,
        "ld_commission": 0.0,
        "quad_cpc_commission": 0.0,
        "media margin $": 283235.5799999978
      }
    ]
  },
  "visualization": {
    "type": "grouped_bar_chart",
    "title": "Revenue, Commission, and Margin by Publisher",
    "chart_data": {
      "data": [
        {
          "name": "Prosp.",
          "revenue": 2250860.3900000034,
          "ld_commission": 1343832.5,
          "quad_cpc_commission": 0.0,
          "media margin $": 907027.8900000034
        },
        {
          "name": "Upgrad.",
          "revenue": 901463.4000000083,
          "ld_commission": 447023.31,
          "quad_cpc_commission": 0.0,
          "media margin $": 454440.0900000083
        },
        {
          "name": "Upstar.",
          "revenue": 1038004.79,
          "ld_commission": 715694.9300000536,
          "quad_cpc_commission": 0.0,
          "media margin $": 322309.85999994643
        },
        {
          "name": "Leadgr.",
          "revenue": 1863313.0100000016,
          "ld_commission": 1575444.0999999996,
          "quad_cpc_commission": 0.0,
          "media margin $": 287868.910000002
        },
        {
          "name": "QuinSt",
          "revenue": 283235.5799999978,
          "ld_commission": 0.0,
          "quad_cpc_commission": 0.0,
          "media margin $": 283235.5799999978
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        },
        {
          "key": "ld_commission",
          "name": "LD Commission",
          "stroke": "#22c55e",
          "fill": "#22c55e"
        },
        {
          "key": "media margin $",
          "name": "Media Margin $",
          "stroke": "#ef4444",
          "fill": "#ef4444"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Publisher",
      "yAxisLabel": "Dollars ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
    
... (truncated)
```

---

## Priority 3: Google Gemma + Qwen

**Model Configuration:**
- Supervisor: `google.gemma-3-4b-it`
- Metadata: `qwen.qwen3-32b-v1:0`
- SQL Generation: `qwen.qwen3-coder-30b-a3b-v1:0`
- SQL Authorization: `qwen.qwen3-32b-v1:0`
- Visualization: `google.gemma-3-4b-it`

### FAQ Questions

#### FAQ_001: Revenue this month
**Status**: ✅ Success
**Duration**: 8.35s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.625s
- **FAQ Lambda Time**: 1.801s (23.6%)
- **Visualization Time**: 5.823s (76.4%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH recent_month AS (    SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week_start,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = (
        SELECT max_month FROM recent_month
    )
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "week_start": "2025-10-27 00:00:00",
    "revenue": 168345.9599999986
  },
  {
    "week_start": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000791
  },
  {
    "week_start": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$1.8M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical",
      "subtitle": "3-week period"
    },
    {
      "label": "Weekly Average",
      "value": "$587.8K",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Highest Week",
      "value": "$1.6M",
      "icon": "trending-up",
      "trend": "+847%"
    }
  ],
  "data": {
    "columns": [
      "week_start",
      "revenue"
    ],
    "rows": [
      {
        "week_start": "2025-10-27T00:00:00",
        "revenue": 168345.96
      },
      {
        "week_start": "2025-11-03T00:00:00",
        "revenue": 1595098.97
      },
      {
        "week_start": "2025-11-10T00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "area_chart",
    "title": "Weekly Revenue Trend (Most Recent Month)",
    "chart_data": {
      "data": [
        {
          "name": "Oct 27",
          "revenue": 168345.96
        },
        {
          "name": "Nov 3",
          "revenue": 1595098.97
        },
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
        "x1": "0",
        "y1": "0",
        "x2": "0",
        "y2": "1",
        "stops": [
          {
            "offset": "0%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.8
          },
          {
            "offset": "95%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.05
          }
        ]
      }
    ],
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 587814,
        "label": "Avg: $587.8K",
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "line_chart",
        "description": "Line chart for simpler visualization"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for weekly comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped 100% from $1.6M to $0 during the last week (Nov 10)",
      "Previous week saw an 847% increase in revenue ($168K\u2192$1.6M)",
      "Very high volatility with revenue fluctuating from near-zero to $1.6M"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Investigate the zero revenue in the most recent week. Check data completeness, ETL pipelines, and source system connectivity.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$1.6M/week",
          "deviation": "100%"
        },
        "actions": [
          "Verify ETL pipeline logs",
          "Check source system data",
          "Investigate system integrations"
        ]
      },
      {
        "category": "Performance Analysis",
        "text": "Investigate the 847% revenue increase in the second week. Check for potential one-time events and ensure data accuracy.",
        "color": "blue",
        "priority": "medium"
      }
    ]
  },
  "metadata": {
    "row_count": 3,
    "column_count": 2,
    "columns": [
      "week_start",
      "revenue"
    ],
    "chart
... (truncated)
```

---

#### FAQ_002: Revenue last month
**Status**: ✅ Success
**Duration**: 8.14s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.416s
- **FAQ Lambda Time**: 1.503s (20.3%)
- **Visualization Time**: 5.912s (79.7%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH last_month AS (
    SELECT DATE_TRUNC('month', DATEADD(month, -1, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as last_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week_start,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= (SELECT last_month FROM last_month)
AND COALESCE(be_conversion_created_date,traffic_day) < DATEADD(month, 1, (SELECT last_month FROM last_month))
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "week_start": "2025-09-29 00:00:00",
    "revenue": 1155059.8499999903
  },
  {
    "week_start": "2025-10-06 00:00:00",
    "revenue": 1888644.4000000213
  },
  {
    "week_start": "2025-10-13 00:00:00",
    "revenue": 1710072.440000026
  },
  {
    "week_start": "2025-10-20 00:00:00",
    "revenue": 1720982.8600000339
  },
  {
    "week_start": "2025-10-27 00:00:00",
    "revenue": 1542664.4100000416
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$8.0M",
      "icon": "dollar-sign",
      "trend": "+33.6%"
    },
    {
      "label": "Avg Weekly Revenue",
      "value": "$1.6M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Growth Rate",
      "value": "11.1%",
      "icon": "trending-up",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "week_start",
      "revenue"
    ],
    "rows": [
      {
        "week_start": "2025-09-29 00:00:00",
        "revenue": 1155059.8499999903
      },
      {
        "week_start": "2025-10-06 00:00:00",
        "revenue": 1888644.4000000213
      },
      {
        "week_start": "2025-10-13 00:00:00",
        "revenue": 1710072.440000026
      },
      {
        "week_start": "2025-10-20 00:00:00",
        "revenue": 1720982.8600000339
      },
      {
        "week_start": "2025-10-27 00:00:00",
        "revenue": 1542664.4100000416
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue Trend",
    "chart_data": {
      "data": [
        {
          "name": "29-Sep",
          "revenue": 1155059.85
        },
        {
          "name": "06-Oct",
          "revenue": 1888644.4
        },
        {
          "name": "13-Oct",
          "revenue": 1710072.44
        },
        {
          "name": "20-Oct",
          "revenue": 1720982.86
        },
        {
          "name": "27-Oct",
          "revenue": 1542664.41
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "area_chart",
        "description": "Area chart to visualize total revenue accumulation"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart comparison"
      },
      {
        "type": "table",
        "description": "View as detailed data table"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue increased from $1.16M in week 29-Sep to $1.89M in week 06-Oct before trending downward",
      "Top peak at +64% from first week with $1.89M revenue reported in week 06-Oct",
      "Modest fluctuations with overall increasing trend (+33.6% total monthly growth)"
    ],
    "recommendations": [
      {
        "category": "Trend Analysis",
        "text": "Analyze drivers behind 06-Oct revenue peak to understand growth opportunities for future months.",
        "color": "blue"
      },
      {
        "category": "Performance Analysis",
        "text": "Monitor performance in later weeks to determine if the dip in week 27-Oct is anomalous or trend-related.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "week_start",
      "revenue"
    ],
    "chart_reasoning": "Time series data - line chart effectively shows the trend over time",
    "question_id": null,
    "source": null,
    "total_rows": 5,
    "visualization_rows": 5
  }
}
```

---

#### FAQ_003: Revenue this week
**Status**: ✅ Success
**Duration**: 6.06s
**Rows Returned**: 1
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 5.231s
- **FAQ Lambda Time**: 1.819s (34.8%)
- **Visualization Time**: 3.411s (65.2%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH recent_date AS (SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week, SUM(COALESCE(revenue,0)) as revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) = (SELECT max_week FROM recent_date) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$0",
      "icon": "dollar-sign",
      "trend": "N/A",
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-11-10T00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue for Most Recent Week",
    "chart_data": {
      "data": [
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#ef4444",
          "fill": "rgba(239, 68, 68, 0.2)"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for single point comparison"
      },
      {
        "type": "area_chart",
        "description": "Emphasize zero values with area chart"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Zero revenue in the most recent week (Nov 10)"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Verify data completeness for the most recent week. Check ETL logs and source systems.",
        "color": "orange",
        "priority": "high",
        "actions": [
          "Check ETL pipeline logs",
          "Verify source data connectivity",
          "Contact data engineering"
        ]
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 2,
    "columns": [
      "week",
      "revenue"
    ],
    "chart_reasoning": "Single point time series - line chart indicates potential issue with no trend",
    "question_id": null,
    "source": null,
    "total_rows": 1,
    "visualization_rows": 1
  }
}
```

---

#### FAQ_004: Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 8.67s
**Rows Returned**: 4
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.942s
- **FAQ Lambda Time**: 1.521s (19.2%)
- **Visualization Time**: 6.420s (80.8%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week, DATE_TRUNC('week', DATEADD(week, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_week FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week, SUM(COALESCE(revenue,0)) as revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_week FROM date_range) AND (SELECT max_week FROM date_range) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 4

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-10-20 00:00:00",
    "revenue": 1720982.860000033
  },
  {
    "week": "2025-10-27 00:00:00",
    "revenue": 1711010.3700000723
  },
  {
    "week": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000836
  },
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$5.0M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical",
      "subtitle": "4-week total"
    },
    {
      "label": "Weekly Average",
      "value": "$1.3M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Peak Week",
      "value": "$1.72M",
      "icon": "trending-up",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-10-20 00:00:00",
        "revenue": 1720982.860000033
      },
      {
        "week": "2025-10-27 00:00:00",
        "revenue": 1711010.3700000723
      },
      {
        "week": "2025-11-03 00:00:00",
        "revenue": 1595098.9700000836
      },
      {
        "week": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "area_chart",
    "title": "4-Week Revenue Trend - Critical Drop",
    "chart_data": {
      "data": [
        {
          "name": "Oct 20",
          "revenue": 1720982.86
        },
        {
          "name": "Oct 27",
          "revenue": 1711010.37
        },
        {
          "name": "Nov 3",
          "revenue": 1595098.97
        },
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
        "x1": "0",
        "y1": "0",
        "x2": "0",
        "y2": "1",
        "stops": [
          {
            "offset": "0%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.8
          },
          {
            "offset": "95%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.05
          }
        ]
      }
    ],
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 1253245.72,
        "label": "Avg: $1.25M",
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for weekly comparison"
      },
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bar chart for easy reading"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped to $0 in final week (Nov 10) after peaking at $1.72M (Oct 20)",
      "Week-over-week decline of 65.6% from peak to last week",
      "High volatility: CV=134.7%, avg=$1.25M"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Validate Nov 10 data. Check for missing source data and ETL issues.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$1.6M/week",
          "deviation": "100%"
        },
        "actions": [
          "Investigate November source systems for data gaps",
          "Validate ETL logs for November pipeline",
          "Contact finance team for manual validation"
        ]
      },
      {
        "category": "Revenue Analysis",
        "text": "Review October revenue growth trajectory vs. November collapse to identify root cause.",
        "color": "blue",
        "priority": "medium"
      }
    ]
  },
  "metadata": {
    "row_count": 4
... (truncated)
```

---

#### FAQ_005: Revenue past 3 months
**Status**: ✅ Success
**Duration**: 7.25s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.493s
- **FAQ Lambda Time**: 1.590s (24.5%)
- **Visualization Time**: 4.902s (75.5%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH last_3_months AS (
    SELECT DATE_TRUNC('month', DATEADD(month, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as start_date
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= (SELECT start_date FROM last_3_months)
AND COALESCE(be_conversion_created_date,traffic_day) < DATEADD(month, 3, (SELECT start_date FROM last_3_months))
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "month": "2025-08-01 00:00:00",
    "revenue": 8617292.089998845
  },
  {
    "month": "2025-09-01 00:00:00",
    "revenue": 7778920.269999882
  },
  {
    "month": "2025-10-01 00:00:00",
    "revenue": 8017423.959999856
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$24.4M",
      "icon": "dollar-sign",
      "trend": "-7.0%"
    },
    {
      "label": "Monthly Avg",
      "value": "$8.1M",
      "icon": "chart-bar",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "month",
      "revenue"
    ],
    "rows": [
      {
        "month": "2025-08-01T00:00:00",
        "revenue": 8617292.089998845
      },
      {
        "month": "2025-09-01T00:00:00",
        "revenue": 7778920.269999882
      },
      {
        "month": "2025-10-01T00:00:00",
        "revenue": 8017423.959999856
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Monthly Revenue Trend (3-Month Period)",
    "chart_data": {
      "data": [
        {
          "name": "August",
          "revenue": 8617292.089998845
        },
        {
          "name": "September",
          "revenue": 7778920.269999882
        },
        {
          "name": "October",
          "revenue": 8017423.959999856
        }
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "area_chart",
        "description": "Area chart to emphasize volume"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue for the 3-month period totals $24.4M, showing an overall decrease of -7.0%",
      "Average monthly revenue was $8.1M, with volatility classified as low"
    ],
    "recommendations": [
      {
        "category": "Trend Analysis",
        "text": "Investigate the month-over-month decreases for strategic planning. Monitor trends in August and October for growth opportunities.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 3,
    "column_count": 2,
    "columns": [
      "month",
      "revenue"
    ],
    "chart_reasoning": "Time series data with a decreasing trend. Line chart best shows the gradual change over time.",
    "question_id": null,
    "source": null,
    "total_rows": 3,
    "visualization_rows": 3
  }
}
```

---

#### FAQ_006: Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 24.68s
**Rows Returned**: 13
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 23.886s
- **FAQ Lambda Time**: 1.498s (6.3%)
- **Visualization Time**: 22.387s (93.7%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month, DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month, SUM(COALESCE(true_inquiry,0)) as inquiries, SUM(COALESCE(revenue,0)) as revenue, SUM(COALESCE(revenue,0)) / NULLIF(SUM(COALESCE(true_inquiry,0)), 0) as rpi FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 13

**Sample Data (first few rows):**
```json
[
  {
    "month": "2024-11-01 00:00:00",
    "inquiries": 736714,
    "revenue": 6833259.91000035,
    "rpi": 9.275322458919405
  },
  {
    "month": "2024-12-01 00:00:00",
    "inquiries": 801909,
    "revenue": 8508996.32000119,
    "rpi": 10.610925080029268
  },
  {
    "month": "2025-01-01 00:00:00",
    "inquiries": 791523,
    "revenue": 8953911.220000692,
    "rpi": 11.31225652318466
  },
  {
    "month": "2025-02-01 00:00:00",
    "inquiries": 671814,
    "revenue": 7683618.009999608,
    "rpi": 11.437121003729615
  },
  {
    "month": "2025-03-01 00:00:00",
    "inquiries": 723992,
    "revenue": 8402706.140001122,
    "rpi": 11.606075951117031
  },
  {
    "month": "2025-04-01 00:00:00",
    "inquiries": 773215,
    "revenue": 8409828.560000956,
    "rpi": 10.876442593587756
  },
  {
    "month": "2025-05-01 00:00:00",
    "inquiries": 860254,
    "revenue": 8160728.000000432,
    "rpi": 9.48641680247977
  },
  {
    "month": "2025-06-01 00:00:00",
    "inquiries": 880115,
    "revenue": 8734339.680000383,
    "rpi": 9.92408910199279
  },
  {
    "month": "2025-07-01 00:00:00",
    "inquiries": 960957,
    "revenue": 9239565.41999989,
    "rpi": 9.614962396860514
  },
  {
    "month": "2025-08-01 00:00:00",
    "inquiries": 996940,
    "revenue": 8617292.089998849,
    "rpi": 8.643741940336279
  }
]
```

*... and 3 more rows*

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$101.1M",
      "icon": "dollar-sign",
      "trend": "-74.2%",
      "status": "critical",
      "subtitle": "13-month total"
    },
    {
      "label": "Total Inquiries",
      "value": "10.6M",
      "icon": "users",
      "trend": "-53.4%",
      "subtitle": "13-month total"
    },
    {
      "label": "Average RPI",
      "value": "$9.0",
      "icon": "calculator",
      "trend": "-44.6%"
    }
  ],
  "data": {
    "columns": [
      "month",
      "inquiries",
      "revenue",
      "rpi"
    ],
    "rows": [
      {
        "month": "2024-11-01T00:00:00",
        "inquiries": 736714,
        "revenue": 6833259.91000035,
        "rpi": 9.275322458919405
      },
      {
        "month": "2024-12-01T00:00:00",
        "inquiries": 801909,
        "revenue": 8508996.32000119,
        "rpi": 10.610925080029268
      },
      {
        "month": "2025-01-01T00:00:00",
        "inquiries": 791523,
        "revenue": 8953911.220000692,
        "rpi": 11.31225652318466
      },
      {
        "month": "2025-02-01T00:00:00",
        "inquiries": 671814,
        "revenue": 7683618.009999608,
        "rpi": 11.437121003729615
      },
      {
        "month": "2025-03-01T00:00:00",
        "inquiries": 723992,
        "revenue": 8402706.140001122,
        "rpi": 11.606075951117031
      },
      {
        "month": "2025-04-01T00:00:00",
        "inquiries": 773215,
        "revenue": 8409828.560000956,
        "rpi": 10.876442593587756
      },
      {
        "month": "2025-05-01T00:00:00",
        "inquiries": 860254,
        "revenue": 8160728.000000432,
        "rpi": 9.48641680247977
      },
      {
        "month": "2025-06-01T00:00:00",
        "inquiries": 880115,
        "revenue": 8734339.680000383,
        "rpi": 9.92408910199279
      },
      {
        "month": "2025-07-01T00:00:00",
        "inquiries": 960957,
        "revenue": 9239565.41999989,
        "rpi": 9.614962396860514
      },
      {
        "month": "2025-08-01T00:00:00",
        "inquiries": 996940,
        "revenue": 8617292.089998849,
        "rpi": 8.643741940336279
      },
      {
        "month": "2025-09-01T00:00:00",
        "inquiries": 969196,
        "revenue": 7778920.269999868,
        "rpi": 8.026158042335986
      },
      {
        "month": "2025-10-01T00:00:00",
        "inquiries": 1088525,
        "revenue": 8017423.95999982,
        "rpi": 7.365401768447964
      },
      {
        "month": "2025-11-01T00:00:00",
        "inquiries": 343218,
        "revenue": 1763444.93000012,
        "rpi": 5.137973328905011
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "13-Month Revenue, Inquiries, and RPI Trends",
    "chart_data": {
      "data": [
        {
          "name": "Nov 2024",
          "inquiries": 736714,
          "revenue": 6833259.91,
          "rpi": 9.275
        },
        {
          "name": "Dec 2024",
          "inquiries": 801909,
          "revenue": 8508996.32,
          "rpi": 10.611
        },
        {
          "name": "Jan 2025",
          "inquiries": 791523,
          "revenue": 8953911.22,
          "rpi": 11.312
        },
        {
          "name": "Feb 2025",
          "inquiries": 671814,
          "revenue": 7683618.01,
          "rpi": 11.437
        },
        {
          "name": "Mar 2025",
          "inquiries": 723992,
          "revenue": 8402706.14,
          "rpi": 11.606
        },
        {
          "name": "Apr 2025",
          "inquiries": 773215,
          "revenue": 8409828.56,
          "rpi": 10.876
        },
        {
          "name": "May 2025",
          "inquiries": 860254,
          "revenue": 8160728.0,
          "rpi": 9.486
        },
        {
          "name": "Jun 2025",
          "inquiries": 880115,
          "revenue": 8734339.68,
          "rpi": 9.924
        },
        {
          "name": "Jul 2025",
          "inquiries": 960957,
          "revenue": 9239565.42,
          "rpi": 9.615
        },
        {
          "name": "Aug 2025",
          "inquiries": 996940,
          "revenue": 8617292.09,
          "rpi": 8.644
        },
        {
          "name": "Sep 2025",
          "inquiries": 969196,
          "revenue": 7778920.27,
          "rpi": 8.026
        },
        {
          "name": "Oct 2025",
          "inquiries": 1088525,
          "revenue": 8017423.96,
          "rpi": 7.365
        },
        {
          "name": "Nov 2025",
          "inquiries": 343218,
          "revenue": 1763444.93,
          "rpi": 5.138
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue ($)",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        },
        {
          "key": "inquiries",
          "name": "Inquiries",
          "stroke": "#8b5cf6",
          "fill": "#8b5cf6"
        },
        {
          "key": "rpi",
          "name": "RPI ($)",
          "stroke": "
... (truncated)
```

---

#### FAQ_007: Top 5 clients by Revenue (last 3 months)
**Status**: ✅ Success
**Duration**: 8.82s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 8.004s
- **FAQ Lambda Time**: 1.609s (20.1%)
- **Visualization Time**: 6.395s (79.9%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month,
        DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    CASE 
        WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name
        WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name
        WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name
        ELSE ld_vendor_name 
    END AS vendor_derived,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY 1
HAVING SUM(COALESCE(revenue,0)) > 0
ORDER BY 2 DESC
LIMIT 5;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "vendor_derived": "JG Wentworth",
    "revenue": 4232569.410000001
  },
  {
    "vendor_derived": "National Debt Relief",
    "revenue": 3546250.1499999976
  },
  {
    "vendor_derived": "Century",
    "revenue": 1160465.6100000003
  },
  {
    "vendor_derived": "SpringLeaf",
    "revenue": 904785.979999999
  },
  {
    "vendor_derived": "Search ROI_PL2",
    "revenue": 726790.1100000994
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$10.6M",
      "icon": "dollar-sign",
      "trend": "-82.8%",
      "status": "critical"
    },
    {
      "label": "Average Weekly",
      "value": "$2.1M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Vendors",
      "value": "5",
      "icon": "hash",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "vendor_derived",
      "revenue"
    ],
    "rows": [
      {
        "vendor_derived": "JG Wentworth",
        "revenue": 4232569.410000001
      },
      {
        "vendor_derived": "National Debt Relief",
        "revenue": 3546250.1499999976
      },
      {
        "vendor_derived": "Century",
        "revenue": 1160465.6100000003
      },
      {
        "vendor_derived": "SpringLeaf",
        "revenue": 904785.979999999
      },
      {
        "vendor_derived": "Search ROI_PL2",
        "revenue": 726790.1100000994
      }
    ]
  },
  "visualization": {
    "type": "bar_chart",
    "title": "Top Revenue-Generating Financial Vendors",
    "chart_data": {
      "data": [
        {
          "name": "JG Wentworth",
          "revenue": 4232569.410000001
        },
        {
          "name": "National Debt Relief",
          "revenue": 3546250.1499999976
        },
        {
          "name": "Century",
          "revenue": 1160465.6100000003
        },
        {
          "name": "SpringLeaf",
          "revenue": 904785.979999999
        },
        {
          "name": "Search ROI_PL2",
          "revenue": 726790.1100000994
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Vendor",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bars for better vendor labeling"
      },
      {
        "type": "pie_chart",
        "description": "Pie chart for proportional vendor revenue breakdown"
      },
      {
        "type": "table",
        "description": "View as detailed data table"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "JG Wentworth leads with $4.23M (40% of total revenue), a 25% gap over next vendor",
      "Top 2 vendors account for 73% of total ($7.78M), suggesting concentrated revenue",
      "Revenue decreased 82.8% period-over-period with high volatility"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Investigate the 82.8% period-over-period revenue drop. Validate reporting periods and source data.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$10.6M",
          "deviation": "82.8%"
        },
        "actions": [
          "Verify date filtering logic",
          "Check source systems for data completeness",
          "Review financial accounting periods"
        ]
      },
      {
        "category": "Strategic Planning",
        "text": "Analyze JG Wentworth's dominance (40% revenue share) and explore diversification opportunities.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "vendor_derived",
      "revenue"
    ],
    "chart_reasoning": "Categorical revenue comparison - bar chart emphasizes vendor performance",
    "question_id": null,
    "source": null,
    "total_rows": 5,
    "visualization_rows": 5
  }
}
```

---

#### FAQ_008: Top 5 publishers by Media Margin$
**Status**: ✅ Success
**Duration**: 10.66s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.899s
- **FAQ Lambda Time**: 1.517s (15.3%)
- **Visualization Time**: 8.380s (84.7%)
- **Overhead**: 0.002s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month, DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT ld_publisher, SUM(COALESCE(revenue,0)) as revenue, SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_cost, SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_margin FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range) GROUP BY 1 HAVING SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) > 0 ORDER BY 4 DESC LIMIT 5;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "ld_publisher": "prosper_post_AM1_PL",
    "revenue": 2250860.3899999997,
    "media_cost": 1343832.5,
    "media_margin": 907027.8899999997
  },
  {
    "ld_publisher": "Upgrade_AM1_PL",
    "revenue": 901463.4000000046,
    "media_cost": 447023.31,
    "media_margin": 454440.09000000457
  },
  {
    "ld_publisher": "Upstart_AM1_PL",
    "revenue": 1038004.7900000012,
    "media_cost": 715694.9300000491,
    "media_margin": 322309.85999995214
  },
  {
    "ld_publisher": "Leadgroup_PLDP",
    "revenue": 1863313.0100000007,
    "media_cost": 1575444.1,
    "media_margin": 287868.9100000006
  },
  {
    "ld_publisher": "qsppc",
    "revenue": 283235.5799999982,
    "media_cost": 0.0,
    "media_margin": 283235.5799999982
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$6.3M",
      "icon": "dollar-sign",
      "trend": "-87.4%",
      "status": "critical"
    },
    {
      "label": "Total Media Cost",
      "value": "$4.1M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical"
    },
    {
      "label": "Total Media Margin",
      "value": "$2.3M",
      "icon": "chart-bar",
      "trend": "-68.8%"
    }
  ],
  "data": {
    "columns": [
      "ld_publisher",
      "revenue",
      "media_cost",
      "media_margin"
    ],
    "rows": [
      {
        "ld_publisher": "prosper_post_AM1_PL",
        "revenue": 2250860.3899999997,
        "media_cost": 1343832.5,
        "media_margin": 907027.8899999997
      },
      {
        "ld_publisher": "Upgrade_AM1_PL",
        "revenue": 901463.4000000046,
        "media_cost": 447023.31,
        "media_margin": 454440.09000000457
      },
      {
        "ld_publisher": "Upstart_AM1_PL",
        "revenue": 1038004.7900000012,
        "media_cost": 715694.9300000491,
        "media_margin": 322309.85999995214
      },
      {
        "ld_publisher": "Leadgroup_PLDP",
        "revenue": 1863313.0100000007,
        "media_cost": 1575444.1,
        "media_margin": 287868.9100000006
      },
      {
        "ld_publisher": "qsppc",
        "revenue": 283235.5799999982,
        "media_cost": 0.0,
        "media_margin": 283235.5799999982
      }
    ]
  },
  "visualization": {
    "type": "grouped_bar_chart",
    "title": "Top Performing Publishers: Revenue vs Media Cost vs Media Margin",
    "chart_data": {
      "data": [
        {
          "name": "prosper_post_AM1_PL",
          "revenue": 2250.86,
          "media_cost": 1343.83,
          "media_margin": 907.03
        },
        {
          "name": "Upgrade_AM1_PL",
          "revenue": 901.46,
          "media_cost": 447.02,
          "media_margin": 454.44
        },
        {
          "name": "Upstart_AM1_PL",
          "revenue": 1038.0,
          "media_cost": 715.69,
          "media_margin": 322.31
        },
        {
          "name": "Leadgroup_PLDP",
          "revenue": 1863.31,
          "media_cost": 1575.44,
          "media_margin": 287.87
        },
        {
          "name": "qsppc",
          "revenue": 283.24,
          "media_cost": 0.0,
          "media_margin": 283.24
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue ($K)",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        },
        {
          "key": "media_cost",
          "name": "Media Cost ($K)",
          "stroke": "#ef4444",
          "fill": "#ef4444"
        },
        {
          "key": "media_margin",
          "name": "Media Margin ($K)",
          "stroke": "#22c55e",
          "fill": "#22c55e"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Publisher",
      "yAxisLabel": "Amount ($K)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "bar_chart",
        "description": "Revenue only"
      },
      {
        "type": "line_chart",
        "description": "Line trend"
      },
      {
        "type": "table",
        "description": "View as detailed data table"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "prosper_post_AM1_PL generates 43% of total revenue with $907K media margin",
      "qsppc has zero media costs but only contributes 5% to total revenue",
      "Leadgroup_PLDP has the lowest margin despite second-highest revenue"
    ],
    "recommendations": [
      {
        "category": "Cost Optimization",
        "text": "Evaluate Leadgroup_PLDP's cost structure - high costs but low margins. Investigate efficiency gaps.",
        "color": "orange"
      },
      {
        "category": "Performance Analysis",
        "text": "Analyze prosper_post_AM1_PL's success factors and 
... (truncated)
```

---

### Non-FAQ Questions

#### 1. Revenue this month
**Status**: ✅ Success
**Duration**: 8.10s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.334s
- **Metadata Time**: 1.006s (13.7%)
- **Query Execution Time**: 2.766s (37.7%)
- **Visualization Time**: 3.561s (48.6%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH current_month AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = (SELECT max_month FROM current_month)
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 1763444.9300001217
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$1.8M",
      "icon": "dollar-sign",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 1763444.9300001217
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Revenue for Current Month",
    "chart_data": {
      "data": [
        {
          "name": "Revenue",
          "revenue": 1763444.9300001217
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue ($)",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Metric",
      "yAxisLabel": "Value ($)"
    },
    "config": {
      "width": 600,
      "height": 200,
      "margin": {
        "top": 10,
        "right": 30,
        "left": 40,
        "bottom": 20
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3"
      },
      "xAxis": {
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "tick": {
          "fill": "#9CA3AF"
        }
      },
      "yAxis": {
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "tick": {
          "fill": "#9CA3AF"
        }
      },
      "tooltip": {
        "contentStyle": {
          "backgroundColor": "#111827",
          "border": "1px solid #3b82f6",
          "color": "#fff"
        }
      },
      "legend": {
        "wrapperStyle": {
          "paddingTop": "10px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "kpi",
        "description": "Display as a single KPI with visualization enhancements"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Current month revenue is $1.8M, the highest available data point per query context"
    ],
    "recommendations": [
      {
        "category": "Revenue Planning",
        "text": "Use this monthly benchmark for financial projections and goal-setting.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "Single data point for revenue - table visualization chosen to display exact value and structure, as KPI chart is not needed with no trends to display.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 2. Revenue last month
**Status**: ✅ Success
**Duration**: 47.30s
**Rows Returned**: 41
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 46.551s
- **Metadata Time**: 0.968s (2.1%)
- **Query Execution Time**: 10.303s (22.1%)
- **Visualization Time**: 35.278s (75.8%)
- **Overhead**: 0.002s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,
        DATE_TRUNC('month', DATEADD(month, -1, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('day', COALESCE(be_conversion_created_date, traffic_day)) AS trx_Date,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY DATE_TRUNC('day', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY trx_Date ASC
```

**Data Rows:** 41

**Sample Data (first few rows):**
```json
[
  {
    "trx_date": "2025-10-01 00:00:00",
    "revenue": 354287.9000000013
  },
  {
    "trx_date": "2025-10-02 00:00:00",
    "revenue": 365567.96000000124
  },
  {
    "trx_date": "2025-10-03 00:00:00",
    "revenue": 272012.10999999894
  },
  {
    "trx_date": "2025-10-04 00:00:00",
    "revenue": 108981.25999999937
  },
  {
    "trx_date": "2025-10-05 00:00:00",
    "revenue": 54210.62000000015
  },
  {
    "trx_date": "2025-10-06 00:00:00",
    "revenue": 238166.57999999903
  },
  {
    "trx_date": "2025-10-07 00:00:00",
    "revenue": 245253.9899999993
  },
  {
    "trx_date": "2025-10-08 00:00:00",
    "revenue": 609206.3299999995
  },
  {
    "trx_date": "2025-10-09 00:00:00",
    "revenue": 362762.33999999904
  },
  {
    "trx_date": "2025-10-10 00:00:00",
    "revenue": 280880.95999999845
  }
]
```

*... and 31 more rows*

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$9.8M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical",
      "subtitle": "41-day total"
    },
    {
      "label": "Average Revenue",
      "value": "$238.6K",
      "icon": "calculator",
      "trend": "+37.6%"
    },
    {
      "label": "Recent Revenue",
      "value": "$0.00",
      "icon": "trending-down",
      "trend": "-100%",
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "trx_date",
      "revenue"
    ],
    "rows": [
      {
        "trx_date": "2025-10-01 00:00:00",
        "revenue": 354287.9000000013
      },
      {
        "trx_date": "2025-10-02 00:00:00",
        "revenue": 365567.96000000124
      },
      {
        "trx_date": "2025-10-03 00:00:00",
        "revenue": 272012.10999999894
      },
      {
        "trx_date": "2025-10-04 00:00:00",
        "revenue": 108981.25999999937
      },
      {
        "trx_date": "2025-10-05 00:00:00",
        "revenue": 54210.62000000015
      },
      {
        "trx_date": "2025-10-06 00:00:00",
        "revenue": 238166.57999999903
      },
      {
        "trx_date": "2025-10-07 00:00:00",
        "revenue": 245253.9899999993
      },
      {
        "trx_date": "2025-10-08 00:00:00",
        "revenue": 609206.3299999995
      },
      {
        "trx_date": "2025-10-09 00:00:00",
        "revenue": 362762.33999999904
      },
      {
        "trx_date": "2025-10-10 00:00:00",
        "revenue": 280880.95999999845
      },
      {
        "trx_date": "2025-10-11 00:00:00",
        "revenue": 97563.49999999936
      },
      {
        "trx_date": "2025-10-12 00:00:00",
        "revenue": 54810.70000000011
      },
      {
        "trx_date": "2025-10-13 00:00:00",
        "revenue": 325644.4299999998
      },
      {
        "trx_date": "2025-10-14 00:00:00",
        "revenue": 149549.58999999907
      },
      {
        "trx_date": "2025-10-15 00:00:00",
        "revenue": 232262.15999999922
      },
      {
        "trx_date": "2025-10-16 00:00:00",
        "revenue": 603366.8499999985
      },
      {
        "trx_date": "2025-10-17 00:00:00",
        "revenue": 240542.02999999947
      },
      {
        "trx_date": "2025-10-18 00:00:00",
        "revenue": 106907.33999999924
      },
      {
        "trx_date": "2025-10-19 00:00:00",
        "revenue": 51800.04000000011
      },
      {
        "trx_date": "2025-10-20 00:00:00",
        "revenue": 197638.31999999925
      },
      {
        "trx_date": "2025-10-21 00:00:00",
        "revenue": 320673.6200000001
      },
      {
        "trx_date": "2025-10-22 00:00:00",
        "revenue": 340771.61999999953
      },
      {
        "trx_date": "2025-10-23 00:00:00",
        "revenue": 356294.7
      },
      {
        "trx_date": "2025-10-24 00:00:00",
        "revenue": 341914.68000000087
      },
      {
        "trx_date": "2025-10-25 00:00:00",
        "revenue": 107199.85999999955
      },
      {
        "trx_date": "2025-10-26 00:00:00",
        "revenue": 56490.059999999954
      },
      {
        "trx_date": "2025-10-27 00:00:00",
        "revenue": 351652.4699999999
      },
      {
        "trx_date": "2025-10-28 00:00:00",
        "revenue": 260615.16000000015
      },
      {
        "trx_date": "2025-10-29 00:00:00",
        "revenue": 300803.4500000002
      },
      {
        "trx_date": "2025-10-30 00:00:00",
        "revenue": 328630.86999999883
      },
      {
        "trx_date": "2025-10-31 00:00:00",
        "revenue": 300962.45999999833
      },
      {
        "trx_date": "2025-11-01 00:00:00",
        "revenue": 112554.64999999941
      },
      {
        "trx_date": "2025-11-02 00:00:00",
        "revenue": 55791.31000000019
      },
      {
        "trx_date": "2025-11-03 00:00:00",
        "revenue": 279668.52999999945
      },
      {
        "trx_date": "2025-11-04 00:00:00",
        "revenue": 241451.37999999925
      },
      {
        "trx_date": "2025-11-05 00:00:00",
        "revenue": 382246.4799999988
      },
      {
        "trx_date": "2025-11-06 00:00:00",
        "revenue": 308241.58999999857
      },
      {
        "trx_date": "2025-11-07 00:00:00",
        "revenue": 225725.7999999986
      },
      {
        "trx_date": "2025-11-08 00:00:00",
        "revenue": 104935.12999999966
      },
      {
        "trx_date": "2025-11-09 00:00:00",
        "revenue": 52830.06000000013
      },
      {
        "trx_date": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Daily Revenue Trend",
    "chart_data": {
      "data": [
        {
          "name": "10/1",
          "revenue": 354287.9000000013
        },
        {
          "name": "10/2",
          "revenue": 365567.96000000124
        },
        {
          "name": "10/3",
          "revenue": 272012.10999999894
        },
        {
          "name": "10/4",
          
... (truncated)
```

---

#### 3. Revenue this week
**Status**: ✅ Success
**Duration**: 17.43s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 16.641s
- **Metadata Time**: 1.003s (6.0%)
- **Query Execution Time**: 13.280s (79.8%)
- **Visualization Time**: 2.358s (14.2%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_week, DATE_TRUNC('week', DATEADD(week, -1, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_week FROM quinsight.bt_pl_summary_13mo_ctas) SELECT SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) >= (SELECT min_week FROM date_range) AND DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) < (SELECT max_week FROM date_range)
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 1595098.9700000708
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Revenue",
      "value": "$1.6M",
      "icon": "dollar-sign"
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 1595098.9700000708
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Revenue for Previous Week",
    "chart_data": {
      "data": [
        {
          "Revenue": "$1.6M"
        }
      ],
      "columns": [
        {
          "key": "Revenue",
          "label": "Revenue"
        }
      ]
    },
    "config": {
      "width": "100%",
      "height": 100,
      "margin": {
        "top": 5,
        "right": 10,
        "left": 10,
        "bottom": 5
      }
    },
    "alternative_views": []
  },
  "insights": {
    "key_findings": [
      "Revenue for the most recent week is $1.6M",
      "Only one data point provided for this query"
    ],
    "recommendations": [
      {
        "category": "Data Analysis",
        "text": "Consider providing a longer time period to better understand revenue trends",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "Single metric with one data point. Displaying as KPI with table backup.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 4. Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 11.33s
**Rows Returned**: 4
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.589s
- **Metadata Time**: 1.057s (10.0%)
- **Query Execution Time**: 3.298s (31.1%)
- **Visualization Time**: 6.233s (58.9%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_week, DATE_TRUNC('week', DATEADD(week, -3, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_week FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS trx_Date, SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN (SELECT min_week FROM date_range) AND (SELECT max_week FROM date_range) GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) ORDER BY trx_Date ASC
```

**Data Rows:** 4

**Sample Data (first few rows):**
```json
[
  {
    "trx_date": "2025-10-20 00:00:00",
    "revenue": 1720982.8600000427
  },
  {
    "trx_date": "2025-10-27 00:00:00",
    "revenue": 1711010.3700000658
  },
  {
    "trx_date": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000677
  },
  {
    "trx_date": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$5.0M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical",
      "subtitle": "4-week total"
    },
    {
      "label": "Avg Weekly",
      "value": "$1.3M",
      "icon": "calculator",
      "trend": "-35.8%"
    },
    {
      "label": "Trend",
      "value": "DECREASING",
      "icon": "trending-down",
      "trend": "7.5%"
    }
  ],
  "data": {
    "columns": [
      "trx_date",
      "revenue"
    ],
    "rows": [
      {
        "trx_date": "2025-10-20 00:00:00",
        "revenue": 1720982.8600000427
      },
      {
        "trx_date": "2025-10-27 00:00:00",
        "revenue": 1711010.3700000658
      },
      {
        "trx_date": "2025-11-03 00:00:00",
        "revenue": 1595098.9700000677
      },
      {
        "trx_date": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "area_chart",
    "title": "4-Week Revenue Trend - Critical Anomaly",
    "chart_data": {
      "data": [
        {
          "name": "Oct 20",
          "revenue": 1720982.8600000427
        },
        {
          "name": "Oct 27",
          "revenue": 1711010.3700000658
        },
        {
          "name": "Nov 3",
          "revenue": 1595098.9700000677
        },
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
        "x1": "0",
        "y1": "0",
        "x2": "0",
        "y2": "1",
        "stops": [
          {
            "offset": "0%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.8
          },
          {
            "offset": "95%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.05
          }
        ]
      }
    ],
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 1248245.7175,
        "label": "Avg: $1.2M",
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "line_chart",
        "description": "Line chart without fill"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for volume comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped to $0 in the last week (Nov 10) from ~$1.6M the prior week",
      "Steady downward trend of 35.8% weekly average over 4 weeks",
      "High volatility in revenue: CV=140%, avg=$1.2M"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Verify the Nov 10 data completeness. Check ETL pipeline logs and source system connectivity.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$1.6M/week",
          "deviation": "100%"
        },
        "actions": [
          "Check ETL pipeline logs",
          "Verify source systems",
          "Investigate possible data ingestion failure"
        ]
      },
      {
        "category": "Revenue Analysis",
        "text": "Review the downward trend. Determine if the decline is part of a normal seasonal pattern or an operational issue.",
        "color": "blue",
        "priority": "medium"
      
... (truncated)
```

---

#### 5. Revenue past 3 months
**Status**: ✅ Success
**Duration**: 7.94s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.106s
- **Metadata Time**: 1.105s (15.6%)
- **Query Execution Time**: 2.919s (41.1%)
- **Visualization Time**: 3.082s (43.4%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH data_range AS (    SELECT         DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,         DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT     SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN     (SELECT min_month FROM data_range) AND     (SELECT max_month FROM data_range)
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 17559789.159991782
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$17.6M",
      "icon": "dollar-sign"
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 17559789.159991782
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Total Revenue Summary",
    "chart_data": {
      "data": [
        {
          "revenue": "$17.6M"
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Total Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "revenue",
      "xAxisLabel": "Metrics",
      "yAxisLabel": "Amount ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          "auto",
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "kpi",
        "description": "KPI display of total revenue"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue for the latest three months amounted to $17.6M",
      "No month-over-month comparison available due to aggregated data"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "Break down revenue by month to identify seasonal trends and performance patterns.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "Single data point. Displaying as a simple table to present the total revenue amount.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 6. Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 5.83s
**Rows Returned**: 0
**Has Query**: True
**Has Visualization**: False
**Error**: Unknown

**Module-Level Timings:**

- **Total Time**: 5.835s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(trx_Date)) AS max_month,
        DATE_TRUNC('month', DATEADD(month, -12, MAX(trx_Date))) AS min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('month', trx_Date) AS month,
    SUM(COALESCE(true_inquiry, 0)) AS inquiries,
    SUM(COALESCE(revenue, 0)) AS revenue,
    SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0) AS rpi
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE trx_Date BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range)
GROUP BY DATE_TRUNC('month', trx_Date)
ORDER BY DATE_TRUNC('month', trx_Date) ASC
```

**Data Rows:** 0

**Error:** Query authorized

---

#### 7. Top 5 clients by Revenue last 3 months
**Status**: ✅ Success
**Duration**: 13.57s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 12.706s
- **Metadata Time**: 1.219s (9.6%)
- **Query Execution Time**: 4.690s (36.9%)
- **Visualization Time**: 6.795s (53.5%)
- **Overhead**: 0.002s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (    SELECT        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,        DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT    be_lead_buyer_name,    SUM(COALESCE(revenue, 0)) AS total_revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN    (SELECT min_month FROM date_range) AND    (SELECT max_month FROM date_range)
GROUP BY be_lead_buyer_name
ORDER BY total_revenue DESC
LIMIT 5
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "be_lead_buyer_name": "JG Wentworth",
    "total_revenue": 4237955.420000003
  },
  {
    "be_lead_buyer_name": "National Debt Relief",
    "total_revenue": 3559760.4899999974
  },
  {
    "be_lead_buyer_name": "Century",
    "total_revenue": 1161053.4200000004
  },
  {
    "be_lead_buyer_name": "SearchROI",
    "total_revenue": 943641.5500001186
  },
  {
    "be_lead_buyer_name": "SpringLeaf",
    "total_revenue": 904785.979999999
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$10.8M",
      "icon": "dollar-sign",
      "trend": "-78.7%",
      "status": "critical"
    },
    {
      "label": "Top Buyer",
      "value": "JG Wentworth",
      "icon": "chart-bar",
      "trend": "+18.7%"
    }
  ],
  "data": {
    "columns": [
      "be_lead_buyer_name",
      "total_revenue"
    ],
    "rows": [
      {
        "be_lead_buyer_name": "JG Wentworth",
        "total_revenue": 4237955.420000003
      },
      {
        "be_lead_buyer_name": "National Debt Relief",
        "total_revenue": 3559760.4899999974
      },
      {
        "be_lead_buyer_name": "Century",
        "total_revenue": 1161053.4200000004
      },
      {
        "be_lead_buyer_name": "SearchROI",
        "total_revenue": 943641.5500001186
      },
      {
        "be_lead_buyer_name": "SpringLeaf",
        "total_revenue": 904785.979999999
      }
    ]
  },
  "visualization": {
    "type": "bar_chart",
    "title": "Top Revenue by Lead Buyer for Last 3 Months",
    "chart_data": {
      "data": [
        {
          "name": "JG Wentworth",
          "revenue": 4237955.420000003
        },
        {
          "name": "National Debt Relief",
          "revenue": 3559760.4899999974
        },
        {
          "name": "Century",
          "revenue": 1161053.4200000004
        },
        {
          "name": "SearchROI",
          "revenue": 943641.5500001186
        },
        {
          "name": "SpringLeaf",
          "revenue": 904785.979999999
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Lead Buyer",
      "yAxisLabel": "Revenue ($)"
    },
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 2156392,
        "label": "Avg: $2.2M",
        "stroke": "#f59e0b",
        "strokeDasharray": "5 5",
        "strokeWidth": 2
      }
    ],
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bars for better readability"
      },
      {
        "type": "table",
        "description": "View as data table"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "JG Wentworth is the top lead buyer with $4.24M revenue (40% of total revenue)",
      "Strong performance difference between top and bottom performers (461% revenue gap)",
      "Total 3-month revenue of $10.8M shows high volatility and downward trend"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "URGENT: Investigate 78.7% period revenue drop. Check for market changes, pricing issues, or data gaps.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$10.8M loss in 3 months",
          "deviation": "-78.7%"
        },
        "actions": [
          "Analyze revenue trends from prior months",
          "Check marketing spend and lead conversion rates",
          "Verify data completeness in source systems"
        ]
      },
      {
        "category": "Strategic Planning",
        "text": "Consider doubling down on JG Wentworth's success while optimizing underperforming buyers.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "be_lead_buyer_name",
      "total_revenue"
    ],
    "chart_reasoning": "Categorical comparison of top lead buyers - bar chart effectively compares values",
    "question_id": null,
    "source": null
  }
}
```

---

#### 8. Top 5 publishers by Media Margin
**Status**: ✅ Success
**Duration**: 29.94s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 29.109s
- **Metadata Time**: 1.287s (4.4%)
- **Query Execution Time**: 17.417s (59.8%)
- **Visualization Time**: 10.403s (35.7%)
- **Overhead**: 0.002s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (    SELECT        DATE_TRUNC('month', MAX(COALESCE(traffic_day, be_conversion_created_date))) as max_month,        DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(traffic_day, be_conversion_created_date)))) as min_month    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT    ld_publisher,    publisher_company_name,    SUM(COALESCE(revenue,0)) as revenue,    SUM(COALESCE(ld_commission,0)) as ld_commission,    SUM(COALESCE(quad_cpc_commission,0)) as quad_cpc_commission,    SUM(COALESCE(revenue,0)) - (SUM(COALESCE(ld_commission,0)) + SUM(COALESCE(quad_cpc_commission,0))) as "Media Margin $"
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(traffic_day, be_conversion_created_date)) BETWEEN     (SELECT min_month FROM date_range) AND     (SELECT max_month FROM date_range)
GROUP BY 1, 2
ORDER BY 6 DESC
LIMIT 5
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "ld_publisher": "prosper_post_AM1_PL",
    "publisher_company_name": "Prosper Marketplace Inc",
    "revenue": 11568296.599999309,
    "ld_commission": 7069058.5,
    "quad_cpc_commission": 0.0,
    "media margin $": 4499238.099999309
  },
  {
    "ld_publisher": "Upgrade_AM1_PL",
    "publisher_company_name": "Upgrade Inc",
    "revenue": 4980082.359998674,
    "ld_commission": 2503595.31,
    "quad_cpc_commission": 0.0,
    "media margin $": 2476487.049998674
  },
  {
    "ld_publisher": "EPCVIP_subid_PLDP",
    "publisher_company_name": "Golden Entropy Marketing Inc Dba Epcvip",
    "revenue": 3709193.6299999934,
    "ld_commission": 1497618.5,
    "quad_cpc_commission": 0.0,
    "media margin $": 2211575.1299999934
  },
  {
    "ld_publisher": "Upstart_AM1_PL",
    "publisher_company_name": "Upstart Network Inc",
    "revenue": 5543774.180000081,
    "ld_commission": 3736136.260000064,
    "quad_cpc_commission": 0.0,
    "media margin $": 1807637.9200000167
  },
  {
    "ld_publisher": "Leadgroup_PLDP",
    "publisher_company_name": "Search Roi, Llc",
    "revenue": 10986647.529999904,
    "ld_commission": 9296173.07999993,
    "quad_cpc_commission": 0.0,
    "media margin $": 1690474.449999975
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$36.8M",
      "icon": "dollar-sign",
      "trend": "-5.0%",
      "status": "warning"
    },
    {
      "label": "Avg LD Commission",
      "value": "$4.8M",
      "icon": "chart-bar",
      "trend": "+31.5%"
    },
    {
      "label": "Media Margin $",
      "value": "$2.5M",
      "icon": "activity",
      "trend": "-62.4%",
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "ld_publisher",
      "publisher_company_name",
      "revenue",
      "ld_commission",
      "quad_cpc_commission",
      "media margin $"
    ],
    "rows": [
      {
        "ld_publisher": "prosper_post_AM1_PL",
        "publisher_company_name": "Prosper Marketplace Inc",
        "revenue": 11568296.599999309,
        "ld_commission": 7069058.5,
        "quad_cpc_commission": 0.0,
        "media margin $": 4499238.099999309
      },
      {
        "ld_publisher": "Upgrade_AM1_PL",
        "publisher_company_name": "Upgrade Inc",
        "revenue": 4980082.359998674,
        "ld_commission": 2503595.31,
        "quad_cpc_commission": 0.0,
        "media margin $": 2476487.049998674
      },
      {
        "ld_publisher": "EPCVIP_subid_PLDP",
        "publisher_company_name": "Golden Entropy Marketing Inc Dba Epcvip",
        "revenue": 3709193.6299999934,
        "ld_commission": 1497618.5,
        "quad_cpc_commission": 0.0,
        "media margin $": 2211575.1299999934
      },
      {
        "ld_publisher": "Upstart_AM1_PL",
        "publisher_company_name": "Upstart Network Inc",
        "revenue": 5543774.180000081,
        "ld_commission": 3736136.260000064,
        "quad_cpc_commission": 0.0,
        "media margin $": 1807637.9200000167
      },
      {
        "ld_publisher": "Leadgroup_PLDP",
        "publisher_company_name": "Search Roi, Llc",
        "revenue": 10986647.529999904,
        "ld_commission": 9296173.07999993,
        "quad_cpc_commission": 0.0,
        "media margin $": 1690474.449999975
      }
    ]
  },
  "visualization": {
    "type": "grouped_bar_chart",
    "title": "Publisher Revenue and Commissions",
    "chart_data": {
      "data": [
        {
          "name": "Prosper Marketplace",
          "revenue": 11568.2966,
          "ld_commission": 7069.0585,
          "quad_cpc_commission": 0.0,
          "media_margin": 4499.2381
        },
        {
          "name": "Upgrade Inc",
          "revenue": 4980.0824,
          "ld_commission": 2503.5953,
          "quad_cpc_commission": 0.0,
          "media_margin": 2476.487
        },
        {
          "name": "EPCVIP",
          "revenue": 3709.1936,
          "ld_commission": 1497.6185,
          "quad_cpc_commission": 0.0,
          "media_margin": 2211.5751
        },
        {
          "name": "Upstart Network",
          "revenue": 5543.7742,
          "ld_commission": 3736.1363,
          "quad_cpc_commission": 0.0,
          "media_margin": 1807.6379
        },
        {
          "name": "Search Roi",
          "revenue": 10986.6475,
          "ld_commission": 9296.1731,
          "quad_cpc_commission": 0.0,
          "media_margin": 1690.4744
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        },
        {
          "key": "ld_commission",
          "name": "LD Commission",
          "stroke": "#22c55e",
          "fill": "#22c55e"
        },
        {
          "key": "media_margin",
          "name": "Media Margin",
          "stroke": "#f97316",
          "fill": "#f97316"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Publisher",
      "yAxisLabel": "Amount ($K)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 40,
        "bottom": 50
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "angle": -20
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ],
        "prefix": "$"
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as
... (truncated)
```

---

## Priority 4: Claude Haiku + Mistral

**Model Configuration:**
- Supervisor: `anthropic.claude-3-haiku-20240307-v1:0`
- Metadata: `anthropic.claude-3-haiku-20240307-v1:0`
- SQL Generation: `qwen.qwen3-coder-30b-a3b-v1:0`
- SQL Authorization: `qwen.qwen3-32b-v1:0`
- Visualization: `mistral.mixtral-8x7b-instruct-v0:1`

### FAQ Questions

#### FAQ_001: Revenue this month
**Status**: ✅ Success
**Duration**: 7.93s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.057s
- **FAQ Lambda Time**: 1.596s (22.6%)
- **Visualization Time**: 5.460s (77.4%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH recent_month AS (    SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week_start,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = (
        SELECT max_month FROM recent_month
    )
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "week_start": "2025-10-27 00:00:00",
    "revenue": 168345.9599999986
  },
  {
    "week_start": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000791
  },
  {
    "week_start": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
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
    "columns": [
      "week_start",
      "revenue"
    ],
    "rows": [
      {
        "week_start": "2025-10-27 00:00:00",
        "revenue": 168345.9599999986
      },
      {
        "week_start": "2025-11-03 00:00:00",
        "revenue": 1595098.9700000791
      },
      {
        "week_start": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "area_chart",
    "title": "Weekly Revenue Trend - Critical Anomaly",
    "chart_data": {
      "data": [
        {
          "name": "Oct 27",
          "revenue": 168345.9599999986
        },
        {
          "name": "Nov 3",
          "revenue": 1595098.9700000791
        },
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
        "x1": "0",
        "y1": "0",
        "x2": "0",
        "y2": "1",
        "stops": [
          {
            "offset": "0%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.8
          },
          {
            "offset": "95%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.05
          }
        ]
      }
    ],
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 587814.6699999922,
        "label": "Avg: $587.8K",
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "line_chart",
        "description": "Line chart without fill"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped 100% from $1.6M to $0 (Nov 10)",
      "Previous week spiked 847% ($168K\u2192$1.6M)",
      "High volatility: CV=140%, avg=$587.8K"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Verify Nov 10 data. Check ETL logs and source connectivity.",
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
    "columns": [
      "week_start",
      "revenue"
    ],
    "chart_reasoning": "Time-series with critical anomaly. Area chart emphasizes drop magnitude.",
    "question_id": null,
    "source": null,
    "total_rows": 3,
    "visualization_rows
... (truncated)
```

---

#### FAQ_002: Revenue last month
**Status**: ✅ Success
**Duration**: 7.83s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.083s
- **FAQ Lambda Time**: 1.509s (21.3%)
- **Visualization Time**: 5.573s (78.7%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH last_month AS (SELECT DATE_TRUNC('month', DATEADD(month, -1, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as last_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week_start, SUM(COALESCE(revenue,0)) as revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE COALESCE(be_conversion_created_date,traffic_day) >= (SELECT last_month FROM last_month) AND COALESCE(be_conversion_created_date,traffic_day) < DATEADD(month, 1, (SELECT last_month FROM last_month)) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "week_start": "2025-09-29 00:00:00",
    "revenue": 1155059.8499999903
  },
  {
    "week_start": "2025-10-06 00:00:00",
    "revenue": 1888644.4000000213
  },
  {
    "week_start": "2025-10-13 00:00:00",
    "revenue": 1710072.440000026
  },
  {
    "week_start": "2025-10-20 00:00:00",
    "revenue": 1720982.8600000339
  },
  {
    "week_start": "2025-10-27 00:00:00",
    "revenue": 1542664.4100000416
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$8.0M",
      "icon": "dollar-sign",
      "trend": "+33.6%"
    },
    {
      "label": "Average Weekly",
      "value": "$1.6M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Growth Rate",
      "value": "11.1%",
      "icon": "trending-up",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "week_start",
      "revenue"
    ],
    "rows": [
      {
        "week_start": "2025-09-29 00:00:00",
        "revenue": 1155059.8499999903
      },
      {
        "week_start": "2025-10-06 00:00:00",
        "revenue": 1888644.4000000213
      },
      {
        "week_start": "2025-10-13 00:00:00",
        "revenue": 1710072.440000026
      },
      {
        "week_start": "2025-10-20 00:00:00",
        "revenue": 1720982.8600000339
      },
      {
        "week_start": "2025-10-27 00:00:00",
        "revenue": 1542664.4100000416
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue Trend",
    "chart_data": {
      "data": [
        {
          "name": "9-29",
          "revenue": 1155059.85
        },
        {
          "name": "10-6",
          "revenue": 1888644.4
        },
        {
          "name": "10-13",
          "revenue": 1710072.44
        },
        {
          "name": "10-20",
          "revenue": 1720982.86
        },
        {
          "name": "10-27",
          "revenue": 1542664.41
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 1600000,
        "label": "Avg: $1.6M",
        "stroke": "#f59e0b",
        "strokeDasharray": "5 5",
        "strokeWidth": 2
      }
    ],
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "area_chart",
        "description": "Area chart to emphasize volume"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for week comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Consistent growth in revenue, increasing from $1.16M to $1.73M in mid-October.",
      "Average weekly revenue is $1.6M, with all weeks above or near this average.",
      "Trend shows increasing pattern with moderate volatility (11.1% weekly average growth)."
    ],
    "recommendations": [
      {
        "category": "Growth Strategy",
        "text": "Analyze the factors driving the consistent weekly growth and replicate them.",
        "color": "blue"
      },
      {
        "category": "Trend Planning",
        "text": "Leverage the steady growth trajectory to set higher forecasting targets.",
        "color": "green"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "week_start",
      "revenue"
    ],
    "chart_reasoning": "Time series data - line chart best shows trend over time",
    "question_id": null,
    "source": null,
    "total_rows": 5,
    "visualization_rows": 5
  }
}
```

---

#### FAQ_003: Revenue this week
**Status**: ✅ Success
**Duration**: 5.13s
**Rows Returned**: 1
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 4.394s
- **FAQ Lambda Time**: 1.888s (43.0%)
- **Visualization Time**: 2.505s (57.0%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH recent_date AS (
SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week
FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) = (SELECT max_week FROM recent_date)
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Revenue",
      "value": "$0",
      "icon": "dollar-sign",
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Latest Weekly Revenue",
    "chart_data": {
      "columns": [
        {
          "title": "Week",
          "dataKey": "week"
        },
        {
          "title": "Revenue",
          "dataKey": "revenue"
        }
      ],
      "rows": [
        {
          "week": "2025-11-10",
          "revenue": "$0"
        }
      ]
    },
    "config": {
      "width": "100%",
      "height": 400
    },
    "alternative_views": [
      {
        "type": "line_chart",
        "description": "Line chart for trend visualization"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "No revenue recorded for the week ending Nov 10, 2025",
      "Zero revenue signals potential data issues or operational disruptions"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Verify the ETL pipelines and source systems for data completeness for Nov 10 week.",
        "color": "orange",
        "priority": "high"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 2,
    "columns": [
      "week",
      "revenue"
    ],
    "chart_reasoning": "Single data point with zero value - table view provides clarity",
    "question_id": null,
    "source": null,
    "total_rows": 1,
    "visualization_rows": 1
  }
}
```

---

#### FAQ_004: Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 8.58s
**Rows Returned**: 4
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.871s
- **FAQ Lambda Time**: 1.556s (19.8%)
- **Visualization Time**: 6.314s (80.2%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week, DATE_TRUNC('week', DATEADD(week, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_week FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week, SUM(COALESCE(revenue,0)) as revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_week FROM date_range) AND (SELECT max_week FROM date_range) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 4

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-10-20 00:00:00",
    "revenue": 1720982.860000033
  },
  {
    "week": "2025-10-27 00:00:00",
    "revenue": 1711010.3700000723
  },
  {
    "week": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000836
  },
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$5.0M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical",
      "subtitle": "4-week total"
    },
    {
      "label": "Avg Weekly",
      "value": "$1.3M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Peak Week",
      "value": "$1.72M",
      "icon": "trending-up",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-10-20 00:00:00",
        "revenue": 1720982.860000033
      },
      {
        "week": "2025-10-27 00:00:00",
        "revenue": 1711010.3700000723
      },
      {
        "week": "2025-11-03 00:00:00",
        "revenue": 1595098.9700000836
      },
      {
        "week": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "area_chart",
    "title": "Weekly Revenue Trend - Critical Drop",
    "chart_data": {
      "data": [
        {
          "name": "Oct 20",
          "revenue": 1720982.860000033
        },
        {
          "name": "Oct 27",
          "revenue": 1711010.3700000723
        },
        {
          "name": "Nov 3",
          "revenue": 1595098.9700000836
        },
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
        "x1": "0",
        "y1": "0",
        "x2": "0",
        "y2": "1",
        "stops": [
          {
            "offset": "0%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.8
          },
          {
            "offset": "95%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.05
          }
        ]
      }
    ],
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 1257745.72,
        "label": "Avg: $1.26M",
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "line_chart",
        "description": "Line chart without fill"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for week comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped 100% from $1.6M to $0 in the last week (Nov 10)",
      "High volatility: Coefficient of variation = 57.6%",
      "Average weekly revenue = $1.26M showing declining trend over time"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Verify Nov 10 data for data issues. Check ETL processes and source system availability.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$1.6M/week",
          "deviation": "100%"
        },
        "actions": [
          "Investigate zero revenue in last week",
          "Verify ETL pipeline for data loss",
          "Confirm source system connectivity"
        ]
      },
      {
        "category": "Growth Opportunity",
        "text": "Maintain momentum in early weeks with positive revenue to increase total quarterly revenue.",
        "color": "green",
        "priority": "medium"
      }
    ]
  },
  "metadata": {
    "r
... (truncated)
```

---

#### FAQ_005: Revenue past 3 months
**Status**: ✅ Success
**Duration**: 7.30s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.523s
- **FAQ Lambda Time**: 1.513s (23.2%)
- **Visualization Time**: 5.009s (76.8%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH last_3_months AS (
SELECT DATE_TRUNC('month', DATEADD(month, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as start_date
FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= (SELECT start_date FROM last_3_months)
AND COALESCE(be_conversion_created_date,traffic_day) < DATEADD(month, 3, (SELECT start_date FROM last_3_months))
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "month": "2025-08-01 00:00:00",
    "revenue": 8617292.089998845
  },
  {
    "month": "2025-09-01 00:00:00",
    "revenue": 7778920.269999882
  },
  {
    "month": "2025-10-01 00:00:00",
    "revenue": 8017423.959999856
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$24.4M",
      "icon": "dollar-sign",
      "trend": "-7.0%"
    },
    {
      "label": "Monthly Average",
      "value": "$8.1M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Trend",
      "value": "Decreasing",
      "icon": "trending-down",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "month",
      "revenue"
    ],
    "rows": [
      {
        "month": "2025-08-01 00:00:00",
        "revenue": 8617292.089998845
      },
      {
        "month": "2025-09-01 00:00:00",
        "revenue": 7778920.269999882
      },
      {
        "month": "2025-10-01 00:00:00",
        "revenue": 8017423.959999856
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "3-Month Revenue Trend",
    "chart_data": {
      "data": [
        {
          "name": "Aug",
          "revenue": 8617292.09
        },
        {
          "name": "Sep",
          "revenue": 7778920.27
        },
        {
          "name": "Oct",
          "revenue": 8017423.96
        }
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "area_chart",
        "description": "Area chart to emphasize trend volume"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for month-to-month comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue decreased from $8.6M in August to $7.8M in September before stabilizing slightly in October to $8.0M",
      "Overall 3-month revenue: $24.4M, with a negative growth rate of -3.3% per month on average.",
      "September marks the lowest point, representing a -9.8% drop from August."
    ],
    "recommendations": [
      {
        "category": "Trend Analysis",
        "text": "Investigate causes for the September revenue drop while analyzing factors behind the slight October improvement.",
        "color": "blue"
      },
      {
        "category": "Performance Monitoring",
        "text": "Monitor October's performance closely to determine if the slight increase indicates stabilization.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 3,
    "column_count": 2,
    "columns": [
      "month",
      "revenue"
    ],
    "chart_reasoning": "Time series data with clear trend pattern - line chart best for visualizing change over time",
    "question_id": null,
    "source": null,
    "total_rows": 3,
    "visualization_rows": 3
  }
}
```

---

#### FAQ_006: Show inquiries, revenue and RPI for past 13 months
**Status**: ⚠️ Not tested

---

#### FAQ_007: Top 5 clients by Revenue (last 3 months)
**Status**: ✅ Success
**Duration**: 9.90s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.904s
- **FAQ Lambda Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month, DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT CASE WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name ELSE ld_vendor_name END AS vendor_derived, SUM(COALESCE(revenue,0)) as revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range) GROUP BY 1 HAVING SUM(COALESCE(revenue,0)) > 0 ORDER BY 2 DESC LIMIT 5;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "vendor_derived": "JG Wentworth",
    "revenue": 4232569.410000001
  },
  {
    "vendor_derived": "National Debt Relief",
    "revenue": 3546250.1499999976
  },
  {
    "vendor_derived": "Century",
    "revenue": 1160465.6100000003
  },
  {
    "vendor_derived": "SpringLeaf",
    "revenue": 904785.979999999
  },
  {
    "vendor_derived": "Search ROI_PL2",
    "revenue": 726790.1100000994
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$10.6M",
      "icon": "dollar-sign",
      "trend": "-82.8%",
      "status": "critical",
      "subtitle": "2-month total"
    },
    {
      "label": "Avg Vendor Revenue",
      "value": "$2.1M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Top Vendor",
      "value": "JG Wentworth",
      "icon": "chart-bar"
    }
  ],
  "data": {
    "columns": [
      "vendor_derived",
      "revenue"
    ],
    "rows": [
      {
        "vendor_derived": "JG Wentworth",
        "revenue": 4232569.410000001
      },
      {
        "vendor_derived": "National Debt Relief",
        "revenue": 3546250.1499999976
      },
      {
        "vendor_derived": "Century",
        "revenue": 1160465.6100000003
      },
      {
        "vendor_derived": "SpringLeaf",
        "revenue": 904785.979999999
      },
      {
        "vendor_derived": "Search ROI_PL2",
        "revenue": 726790.1100000994
      }
    ]
  },
  "visualization": {
    "type": "bar_chart",
    "title": "Top Vendors by Revenue - 2-Month Total",
    "chart_data": {
      "data": [
        {
          "name": "JG Wentworth",
          "revenue": 4232569.41
        },
        {
          "name": "National Debt Relief",
          "revenue": 3546250.15
        },
        {
          "name": "Century",
          "revenue": 1160465.61
        },
        {
          "name": "SpringLeaf",
          "revenue": 904785.98
        },
        {
          "name": "Search ROI_PL2",
          "revenue": 726790.11
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Vendor",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bar chart for better vendor labeling"
      },
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "pie_chart",
        "description": "Pie chart to visualize revenue share"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "JG Wentworth top vendor with $4.23M (40% of total revenue)",
      "Revenue declined 82.8% compared to prior period - investigate cause",
      "Top 2 vendors account for 73% of total revenue ($7.78M)"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Verify revenue decline of 82.8%. Check data for time period alignment and data completeness.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$10.6M/2-month period",
          "deviation": "82.8%"
        },
        "actions": [
          "Validate time period calculations",
          "Check source system connectivity",
          "Review data loading logs"
        ]
      },
      {
        "category": "Sales Strategy",
        "text": "Focus on top performers JG Wentworth and National Debt Relief while monitoring smaller vendors.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "vendor_derived",
      "revenue"
    ],
    "chart_reasoning": "Categorical comparison - bar chart effectively compares revenue among vendors",
    "question_id": null,
    "source": null,
    "total_rows": 5,
    "visualization_rows": 5
  }
}
```

---

#### FAQ_008: Top 5 publishers by Media Margin$
**Status**: ✅ Success
**Duration**: 11.12s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.482s
- **FAQ Lambda Time**: 1.536s (14.7%)
- **Visualization Time**: 8.946s (85.3%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT  DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month, DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT  ld_publisher, SUM(COALESCE(revenue,0)) as revenue, SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_cost, SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_margin FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN     (SELECT min_month FROM date_range) AND     (SELECT max_month FROM date_range) GROUP BY 1 HAVING SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) > 0 ORDER BY 4 DESC LIMIT 5;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "ld_publisher": "prosper_post_AM1_PL",
    "revenue": 2250860.3899999997,
    "media_cost": 1343832.5,
    "media_margin": 907027.8899999997
  },
  {
    "ld_publisher": "Upgrade_AM1_PL",
    "revenue": 901463.4000000046,
    "media_cost": 447023.31,
    "media_margin": 454440.09000000457
  },
  {
    "ld_publisher": "Upstart_AM1_PL",
    "revenue": 1038004.7900000012,
    "media_cost": 715694.9300000491,
    "media_margin": 322309.85999995214
  },
  {
    "ld_publisher": "Leadgroup_PLDP",
    "revenue": 1863313.0100000007,
    "media_cost": 1575444.1,
    "media_margin": 287868.9100000006
  },
  {
    "ld_publisher": "qsppc",
    "revenue": 283235.5799999982,
    "media_cost": 0.0,
    "media_margin": 283235.5799999982
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue ($6.3M)",
      "value": "$2.3M",
      "icon": "dollar-sign",
      "trend": "-68.8%",
      "status": "critical"
    },
    {
      "label": "Top Publisher",
      "value": "prosper_post_AM1_PL",
      "icon": "chart-bar"
    },
    {
      "label": "Media Cost Total",
      "value": "$4.1M",
      "icon": "trending-down",
      "trend": "-100.0%"
    }
  ],
  "data": {
    "columns": [
      "ld_publisher",
      "revenue",
      "media_cost",
      "media_margin"
    ],
    "rows": [
      {
        "ld_publisher": "prosper_post_AM1_PL",
        "revenue": 2250860.3899999997,
        "media_cost": 1343832.5,
        "media_margin": 907027.8899999997
      },
      {
        "ld_publisher": "Upgrade_AM1_PL",
        "revenue": 901463.4000000046,
        "media_cost": 447023.31,
        "media_margin": 454440.09000000457
      },
      {
        "ld_publisher": "Upstart_AM1_PL",
        "revenue": 1038004.7900000012,
        "media_cost": 715694.9300000491,
        "media_margin": 322309.85999995214
      },
      {
        "ld_publisher": "Leadgroup_PLDP",
        "revenue": 1863313.0100000007,
        "media_cost": 1575444.1,
        "media_margin": 287868.9100000006
      },
      {
        "ld_publisher": "qsppc",
        "revenue": 283235.5799999982,
        "media_cost": 0.0,
        "media_margin": 283235.5799999982
      }
    ]
  },
  "visualization": {
    "type": "grouped_bar_chart",
    "title": "Top Publishers by Revenue, Media Cost, and Margin",
    "chart_data": {
      "data": [
        {
          "name": "prosper_post_AM1_PL",
          "revenue": 2250860.3899999997,
          "media_cost": 1343832.5,
          "media_margin": 907027.8899999997
        },
        {
          "name": "Upgrade_AM1_PL",
          "revenue": 901463.4000000046,
          "media_cost": 447023.31,
          "media_margin": 454440.09000000457
        },
        {
          "name": "Upstart_AM1_PL",
          "revenue": 1038004.7900000012,
          "media_cost": 715694.9300000491,
          "media_margin": 322309.85999995214
        },
        {
          "name": "Leadgroup_PLDP",
          "revenue": 1863313.0100000007,
          "media_cost": 1575444.1,
          "media_margin": 287868.9100000006
        },
        {
          "name": "qsppc",
          "revenue": 283235.5799999982,
          "media_cost": 0.0,
          "media_margin": 283235.5799999982
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        },
        {
          "key": "media_cost",
          "name": "Media Cost",
          "stroke": "#ef4444",
          "fill": "#ef4444"
        },
        {
          "key": "media_margin",
          "name": "Media Margin",
          "stroke": "#22c55e",
          "fill": "#22c55e"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Publisher",
      "yAxisLabel": "Amount ($)"
    },
    "gradients": [],
    "referenceLines": [],
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "line_chart",
        "description": "Trend across publishers for all metrics"
      },
      {
        "type": "table",
        "description": "View as detailed data table"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "prosper_post_AM1_PL is the top publisher with $907K margin on $2.3M revenue",
      "qsppc has the best margin ratio (100%) with zero media cost",
      "Most publishers show decreasing trends in both revenue and margin"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "Investigate prosper_post_AM1_PL's success factors for potential replication across other publishers.",
        "color": "blue"
      },
      {
        "category": "Cost Optimization",
        "text": "Analyz
... (truncated)
```

---

### Non-FAQ Questions

#### 1. Revenue this month
**Status**: ✅ Success
**Duration**: 7.43s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.693s
- **Metadata Time**: 1.015s (15.2%)
- **Query Execution Time**: 2.919s (43.6%)
- **Visualization Time**: 2.757s (41.2%)
- **Overhead**: 0.002s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH data_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,
        DATE_TRUNC('month', DATEADD(month, -1, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_month FROM data_range) AND 
    (SELECT max_month FROM data_range)
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 9780868.889998302
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Revenue",
      "value": "$9.8M",
      "icon": "dollar-sign"
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 9780868.889998302
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Revenue Summary",
    "chart_data": {
      "columns": [
        "Metric",
        "Value"
      ],
      "rows": [
        [
          "Revenue",
          "$9.8M"
        ]
      ]
    },
    "config": {
      "width": "100%",
      "height": 200,
      "margin": {
        "top": 20,
        "right": 20,
        "left": 20,
        "bottom": 20
      }
    },
    "alternative_views": [
      {
        "type": "kpi_chart",
        "description": "Display KPI card view"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Reported revenue is $9.8M for the selected month range"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "Consider expanding metrics to show additional performance indicators (e.g., profit, margin, growth rate).",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "Single metric, no trend data available for chart visualization.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 2. Revenue last month
**Status**: ✅ Success
**Duration**: 6.83s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.104s
- **Metadata Time**: 0.783s (12.8%)
- **Query Execution Time**: 2.929s (48.0%)
- **Visualization Time**: 2.391s (39.2%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month, DATE_TRUNC('month', DATEADD(month, -1, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range)
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 9780868.889998363
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$9.8M",
      "icon": "dollar-sign",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 9780868.889998363
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Total Revenue Summary",
    "chart_data": {
      "columns": [
        {
          "title": "Metric",
          "key": "metric"
        },
        {
          "title": "Value",
          "key": "value"
        }
      ],
      "rows": [
        {
          "metric": "Total Revenue",
          "value": "$9.8M"
        }
      ]
    },
    "config": {
      "width": "100%",
      "height": 100,
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "kpi",
        "description": "KPI card view for revenue display"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Total revenue in last month: $9.8M"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "Monitor this month's revenue performance to track month-over-month trends.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "Single data point - table or KPI display most appropriate",
    "question_id": null,
    "source": null
  }
}
```

---

#### 3. Revenue this week
**Status**: ✅ Success
**Duration**: 8.69s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.952s
- **Metadata Time**: 1.041s (13.1%)
- **Query Execution Time**: 2.985s (37.5%)
- **Visualization Time**: 3.924s (49.3%)
- **Overhead**: 0.002s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_week,
        DATE_TRUNC('week', DATEADD(week, -0, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_week
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS trx_Date,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_week FROM date_range) AND 
    (SELECT max_week FROM date_range)
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY trx_Date ASC
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "trx_date": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$0",
      "icon": "dollar-sign",
      "trend": null,
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "trx_date",
      "revenue"
    ],
    "rows": [
      {
        "trx_date": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue Trend",
    "chart_data": {
      "data": [
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "area_chart",
        "description": "Area chart to emphasize volume"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for visibility of zero revenue"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Reported revenue is $0 for the week of Nov 10"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Verify if the week of Nov 10 is a reporting gap or an actual zero revenue period. Check source systems and data loading pipelines.",
        "color": "orange",
        "priority": "high"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 2,
    "columns": [
      "trx_date",
      "revenue"
    ],
    "chart_reasoning": "Time series data with critical anomaly (zero revenue). Line chart shows the lack of revenue trend.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 4. Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 10.66s
**Rows Returned**: 4
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.891s
- **Metadata Time**: 0.981s (9.9%)
- **Query Execution Time**: 3.213s (32.5%)
- **Visualization Time**: 5.696s (57.6%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS ( SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_week, DATE_TRUNC('week', DATEADD(week, -3, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_week FROM quinsight.bt_pl_summary_13mo_ctas ) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week, SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN (SELECT min_week FROM date_range) AND (SELECT max_week FROM date_range) GROUP BY 1 ORDER BY 1
```

**Data Rows:** 4

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-10-20 00:00:00",
    "revenue": 1720982.860000033
  },
  {
    "week": "2025-10-27 00:00:00",
    "revenue": 1711010.3700000723
  },
  {
    "week": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000836
  },
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$5.0M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical"
    },
    {
      "label": "Average Weekly Revenue",
      "value": "$1.3M",
      "icon": "calculator",
      "trend": "-35.8%"
    },
    {
      "label": "Volatility",
      "value": "High",
      "icon": "activity"
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-10-20 00:00:00",
        "revenue": 1720982.860000033
      },
      {
        "week": "2025-10-27 00:00:00",
        "revenue": 1711010.3700000723
      },
      {
        "week": "2025-11-03 00:00:00",
        "revenue": 1595098.9700000836
      },
      {
        "week": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue Trend - Critical Drop",
    "chart_data": {
      "data": [
        {
          "name": "Oct 20",
          "revenue": 1720982.86
        },
        {
          "name": "Oct 27",
          "revenue": 1711010.37
        },
        {
          "name": "Nov 3",
          "revenue": 1595098.97
        },
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 1251545,
        "label": "Avg: $1.3M",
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "area_chart",
        "description": "Area chart for volume emphasis"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue drops to $0 in week ending November 10, representing a full loss of revenue",
      "Average weekly revenue decreased by 35.8% over the 4-week period",
      "High volatility detected with coefficient of variation exceeding 100%"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Verify November 10 data. Check ETL logs for failures and source system connectivity.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$1.6M",
          "deviation": "100%"
        },
        "actions": [
          "Check pipeline logs",
          "Review source connectivity",
          "Engage data engineering team"
        ]
      },
      {
        "category": "Performance Assessment",
        "text": "Investigate declining trend of the 3 weeks prior to zero revenue to identify potential issues.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 4,
    "column_count": 2,
    "columns": [
      "week",
      "revenue"
    ],
    "chart_reasoning": "Time-series with zero value detected. Line chart chosen to show trend with reference lines for context.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 5. Revenue past 3 months
**Status**: ✅ Success
**Duration**: 11.89s
**Rows Returned**: 3
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 11.038s
- **Metadata Time**: 0.964s (8.7%)
- **Query Execution Time**: 3.189s (28.9%)
- **Visualization Time**: 6.885s (62.4%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH data_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month, DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS trx_Date, SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN (SELECT min_month FROM data_range) AND (SELECT max_month FROM data_range) GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) ORDER BY trx_Date ASC LIMIT 5000
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "trx_date": "2025-09-01 00:00:00",
    "revenue": 7778920.269999873
  },
  {
    "trx_date": "2025-10-01 00:00:00",
    "revenue": 8017423.959999857
  },
  {
    "trx_date": "2025-11-01 00:00:00",
    "revenue": 1763444.9300001152
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$17.6M",
      "icon": "dollar-sign",
      "trend": "-77.3%",
      "status": "critical",
      "subtitle": "3-month period"
    },
    {
      "label": "Avg Monthly",
      "value": "$5.9M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Growth Rate",
      "value": "-37.5%",
      "icon": "trending-down",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "trx_date",
      "revenue"
    ],
    "rows": [
      {
        "trx_date": "2025-09-01 00:00:00",
        "revenue": 7778920.269999873
      },
      {
        "trx_date": "2025-10-01 00:00:00",
        "revenue": 8017423.959999857
      },
      {
        "trx_date": "2025-11-01 00:00:00",
        "revenue": 1763444.9300001152
      }
    ]
  },
  "visualization": {
    "type": "area_chart",
    "title": "3-Month Revenue Trend - Strong Decline",
    "chart_data": {
      "data": [
        {
          "name": "Sep",
          "revenue": 7778920.27
        },
        {
          "name": "Oct",
          "revenue": 8017423.96
        },
        {
          "name": "Nov",
          "revenue": 1763444.93
        }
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
      "xAxisLabel": "Month",
      "yAxisLabel": "Revenue ($)"
    },
    "gradients": [
      {
        "id": "colorRevenue",
        "type": "linear",
        "x1": "0",
        "y1": "0",
        "x2": "0",
        "y2": "1",
        "stops": [
          {
            "offset": "0%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.8
          },
          {
            "offset": "95%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.05
          }
        ]
      }
    ],
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 587814,
        "label": "Avg: $5.9M",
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "line_chart",
        "description": "Line chart without area fill"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped 77% from $8.0M (Oct) to $1.8M (Nov)",
      "High volatility: CV=140%, avg=$5.9M",
      "Decided downward trend with -37.5% growth between October and November"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Investigate November's 77% revenue decline. Verify data integrity and external economic factors.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$6.2M drop in revenue",
          "deviation": "77%"
        },
        "actions": [
          "Review data source reliability for November",
          "Check for anomalies in external factors (economy, seasonality)",
          "Compare with prior months' revenue drivers"
        ]
      },
      {
        "category": "Trend Analysis",
        "text": "Analyze October to November drop (November was 78% below October) to understand root reasons.",
        "color": "blue",
        "priority": "medium"
      }
    ]
  },
  "metadata": {
    "row_count": 3,
    "column_count": 2,
    "columns": [
      "trx_date",
      "revenue"
    ],
    "chart_reasoning": "Time se
... (truncated)
```

---

#### 6. Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 34.18s
**Rows Returned**: 13
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 33.437s
- **Metadata Time**: 1.335s (4.0%)
- **Query Execution Time**: 8.321s (24.9%)
- **Visualization Time**: 23.781s (71.1%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH data_range AS (    SELECT         DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,         DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT     DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS month,    SUM(COALESCE(true_inquiry, 0)) AS inquiries,    SUM(COALESCE(revenue, 0)) AS revenue,    SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0) AS rpi
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN     (SELECT min_month FROM data_range) AND     (SELECT max_month FROM data_range)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY month ASC
LIMIT 5000
```

**Data Rows:** 13

**Sample Data (first few rows):**
```json
[
  {
    "month": "2024-11-01 00:00:00",
    "inquiries": 736714,
    "revenue": 6833259.910000358,
    "rpi": 9.275322458919415
  },
  {
    "month": "2024-12-01 00:00:00",
    "inquiries": 801909,
    "revenue": 8508996.320001211,
    "rpi": 10.610925080029293
  },
  {
    "month": "2025-01-01 00:00:00",
    "inquiries": 791523,
    "revenue": 8953911.220000695,
    "rpi": 11.312256523184665
  },
  {
    "month": "2025-02-01 00:00:00",
    "inquiries": 671814,
    "revenue": 7683618.009999532,
    "rpi": 11.437121003729503
  },
  {
    "month": "2025-03-01 00:00:00",
    "inquiries": 723992,
    "revenue": 8402706.140000772,
    "rpi": 11.606075951116548
  },
  {
    "month": "2025-04-01 00:00:00",
    "inquiries": 773215,
    "revenue": 8409828.560001018,
    "rpi": 10.876442593587834
  },
  {
    "month": "2025-05-01 00:00:00",
    "inquiries": 860254,
    "revenue": 8160728.000000431,
    "rpi": 9.486416802479768
  },
  {
    "month": "2025-06-01 00:00:00",
    "inquiries": 880115,
    "revenue": 8734339.680000378,
    "rpi": 9.924089101992783
  },
  {
    "month": "2025-07-01 00:00:00",
    "inquiries": 960957,
    "revenue": 9239565.419999857,
    "rpi": 9.61496239686048
  },
  {
    "month": "2025-08-01 00:00:00",
    "inquiries": 996940,
    "revenue": 8617292.089998646,
    "rpi": 8.643741940336074
  }
]
```

*... and 3 more rows*

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Inquiries",
      "value": "10.6M",
      "icon": "chart-bar",
      "trend": "-53.4%",
      "status": "warning"
    },
    {
      "label": "Total Revenue",
      "value": "$101.1M",
      "icon": "dollar-sign",
      "trend": "-74.2%",
      "status": "danger"
    },
    {
      "label": "Average RPI",
      "value": "$9.00",
      "icon": "calculator",
      "trend": "-44.6%",
      "status": "warning"
    },
    {
      "label": "Month",
      "value": "12",
      "icon": "calendar",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "month",
      "inquiries",
      "revenue",
      "rpi"
    ],
    "rows": [
      {
        "month": "2024-11-01T00:00:00.000Z",
        "inquiries": 736714,
        "revenue": 6833259.910000358,
        "rpi": 9.275322458919415
      },
      {
        "month": "2024-12-01T00:00:00.000Z",
        "inquiries": 801909,
        "revenue": 8508996.320001211,
        "rpi": 10.610925080029293
      },
      {
        "month": "2025-01-01T00:00:00.000Z",
        "inquiries": 791523,
        "revenue": 8953911.220000695,
        "rpi": 11.312256523184665
      },
      {
        "month": "2025-02-01T00:00:00.000Z",
        "inquiries": 671814,
        "revenue": 7683618.009999532,
        "rpi": 11.437121003729503
      },
      {
        "month": "2025-03-01T00:00:00.000Z",
        "inquiries": 723992,
        "revenue": 8402706.140000772,
        "rpi": 11.606075951116548
      },
      {
        "month": "2025-04-01T00:00:00.000Z",
        "inquiries": 773215,
        "revenue": 8409828.560001018,
        "rpi": 10.876442593587834
      },
      {
        "month": "2025-05-01T00:00:00.000Z",
        "inquiries": 860254,
        "revenue": 8160728.000000431,
        "rpi": 9.486416802479768
      },
      {
        "month": "2025-06-01T00:00:00.000Z",
        "inquiries": 880115,
        "revenue": 8734339.680000378,
        "rpi": 9.924089101992783
      },
      {
        "month": "2025-07-01T00:00:00.000Z",
        "inquiries": 960957,
        "revenue": 9239565.419999857,
        "rpi": 9.61496239686048
      },
      {
        "month": "2025-08-01T00:00:00.000Z",
        "inquiries": 996940,
        "revenue": 8617292.089998646,
        "rpi": 8.643741940336074
      },
      {
        "month": "2025-09-01T00:00:00.000Z",
        "inquiries": 969196,
        "revenue": 7778920.26999991,
        "rpi": 8.026158042336029
      },
      {
        "month": "2025-10-01T00:00:00.000Z",
        "inquiries": 1088525,
        "revenue": 8017423.959999835,
        "rpi": 7.365401768447978
      },
      {
        "month": "2025-11-01T00:00:00.000Z",
        "inquiries": 343218,
        "revenue": 1763444.9300001217,
        "rpi": 5.137973328905016
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Inquiries, Revenue, and RPI Over the Past 12 Months",
    "chart_data": {
      "data": [
        {
          "name": "Nov'24",
          "inquiries": 736714,
          "revenue": 6833.26,
          "rpi": 9.2753
        },
        {
          "name": "Dec'24",
          "inquiries": 801909,
          "revenue": 8508.99,
          "rpi": 10.6109
        },
        {
          "name": "Jan'25",
          "inquiries": 791523,
          "revenue": 8953.91,
          "rpi": 11.3123
        },
        {
          "name": "Feb'25",
          "inquiries": 671814,
          "revenue": 7683.62,
          "rpi": 11.4371
        },
        {
          "name": "Mar'25",
          "inquiries": 723992,
          "revenue": 8402.71,
          "rpi": 11.6061
        },
        {
          "name": "Apr'25",
          "inquiries": 773215,
          "revenue": 8409.83,
          "rpi": 10.8764
        },
        {
          "name": "May'25",
          "inquiries": 860254,
          "revenue": 8160.73,
          "rpi": 9.4864
        },
        {
          "name": "Jun'25",
          "inquiries": 880115,
          "revenue": 8734.34,
          "rpi": 9.9241
        },
        {
          "name": "Jul'25",
          "inquiries": 960957,
          "revenue": 9239.57,
          "rpi": 9.615
        },
        {
          "name": "Aug'25",
          "inquiries": 996940,
          "revenue": 8617.29,
          "rpi": 8.6437
        },
        {
          "name": "Sep'25",
          "inquiries": 969196,
          "revenue": 7778.92,
          "rpi": 8.0262
        },
        {
          "name": "Oct'25",
          "inquiries": 1088525,
          "revenue": 8017.42,
          "rpi": 7.3654
        },
        {
          "name": "Nov'25",
          "inquiries": 343218,
          "revenue": 1763.44,
          "rpi": 5.138
        }
      ],
      "dataKeys": [
        {
          "key": "inquiries",
          "name": "Inquiries (K)",
          "stroke": "#3b82f6"
        },
        {
          "key": "revenue",
          "name": "Revenue (K$)",
          "stroke": "#22c55e"
        },
        {
          "
... (truncated)
```

---

#### 7. Top 5 clients by Revenue last 3 months
**Status**: ✅ Success
**Duration**: 10.67s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 9.772s
- **Metadata Time**: 0.971s (9.9%)
- **Query Execution Time**: 2.953s (30.2%)
- **Visualization Time**: 5.847s (59.8%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (    SELECT         DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,         DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT     be_lead_buyer_name,    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN     (SELECT min_month FROM date_range) AND     (SELECT max_month FROM date_range)
GROUP BY be_lead_buyer_name
HAVING SUM(COALESCE(revenue, 0)) > 0
ORDER BY revenue DESC
LIMIT 5
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "be_lead_buyer_name": "JG Wentworth",
    "revenue": 4237955.42
  },
  {
    "be_lead_buyer_name": "National Debt Relief",
    "revenue": 3559760.489999997
  },
  {
    "be_lead_buyer_name": "Century",
    "revenue": 1161053.4200000009
  },
  {
    "be_lead_buyer_name": "SearchROI",
    "revenue": 943641.5500001176
  },
  {
    "be_lead_buyer_name": "SpringLeaf",
    "revenue": 904785.979999999
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Top 5 Buyer Revenue",
      "value": "$10.8M",
      "icon": "dollar-sign",
      "trend": "-78.7%",
      "status": "critical",
      "subtitle": "2-month total"
    },
    {
      "label": "Average Buyer",
      "value": "$2.2M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Buyers",
      "value": "5",
      "icon": "users",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "be_lead_buyer_name",
      "revenue"
    ],
    "rows": [
      {
        "be_lead_buyer_name": "JG Wentworth",
        "revenue": 4237955.42
      },
      {
        "be_lead_buyer_name": "National Debt Relief",
        "revenue": 3559760.489999997
      },
      {
        "be_lead_buyer_name": "Century",
        "revenue": 1161053.4200000009
      },
      {
        "be_lead_buyer_name": "SearchROI",
        "revenue": 943641.5500001176
      },
      {
        "be_lead_buyer_name": "SpringLeaf",
        "revenue": 904785.979999999
      }
    ]
  },
  "visualization": {
    "type": "bar_chart",
    "title": "Top 5 Lead Buyers by Revenue (2-Month Total)",
    "chart_data": {
      "data": [
        {
          "name": "JG Wentworth",
          "value": 4237955.42
        },
        {
          "name": "National Debt Relief",
          "value": 3559760.489999997
        },
        {
          "name": "Century",
          "value": 1161053.4200000009
        },
        {
          "name": "SearchROI",
          "value": 943641.5500001176
        },
        {
          "name": "SpringLeaf",
          "value": 904785.979999999
        }
      ],
      "dataKeys": [
        {
          "key": "value",
          "name": "Revenue ($)",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Buyer",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "horizontal_bar_chart",
        "description": "Better readability for text-heavy categories"
      },
      {
        "type": "pie_chart",
        "description": "View revenue distribution"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Top 2 buyers (JG & Debt Relief) account for 74% of total revenue ($7.8M)",
      "Revenue volume indicates high opportunity from top 3 buyers (84% of total)",
      "Decreasing trend suggests need for buyer revitalization"
    ],
    "recommendations": [
      {
        "category": "Revenue Analysis",
        "text": "URGENT: Review declining revenue (-78.7%) and identify root causes in top 5 buyers.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$10.8M",
          "deviation": "78.7%"
        },
        "actions": [
          "Review channel performance",
          "Audit campaign quality",
          "Check for data freshness"
        ]
      },
      {
        "category": "Growth Strategy",
        "text": "Focus optimization on top 3 buyers generating 84% of revenue while exploring mid-tier buyer potential.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "be_lead_buyer_name",
      "revenue"
    ],
    "chart_reasoning": "Top N buyer ranking with decreasing trend - simple bar chart effectively reveals revenue hierarchy",
    "question_id": null,
    "source": null
  }
}
```

---

#### 8. Top 5 publishers by Media Margin
**Status**: ✅ Success
**Duration**: 15.93s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 15.926s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(traffic_day, be_conversion_created_date))) as max_month,
        DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(traffic_day, be_conversion_created_date)))) as min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    ld_publisher,
    SUM(COALESCE(revenue,0)) as revenue,
    SUM(COALESCE(ld_commission,0)) as ld_commission,
    SUM(COALESCE(quad_cpc_commission,0)) as quad_cpc_commission,
    SUM(COALESCE(revenue,0)) - (SUM(COALESCE(ld_commission,0)) + SUM(COALESCE(quad_cpc_commission,0))) as "Media Margin $"
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(traffic_day, be_conversion_created_date)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY 1
ORDER BY 5 DESC
LIMIT 5
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "ld_publisher": "prosper_post_AM1_PL",
    "revenue": 11568296.599999297,
    "ld_commission": 7069058.5,
    "quad_cpc_commission": 0.0,
    "media margin $": 4499238.099999297
  },
  {
    "ld_publisher": "Upgrade_AM1_PL",
    "revenue": 4980082.35999867,
    "ld_commission": 2503595.31,
    "quad_cpc_commission": 0.0,
    "media margin $": 2476487.0499986704
  },
  {
    "ld_publisher": "EPCVIP_subid_PLDP",
    "revenue": 4722186.34999999,
    "ld_commission": 2473933.25,
    "quad_cpc_commission": 0.0,
    "media margin $": 2248253.0999999903
  },
  {
    "ld_publisher": "Upstart_AM1_PL",
    "revenue": 5543774.180000088,
    "ld_commission": 3736136.260000095,
    "quad_cpc_commission": 0.0,
    "media margin $": 1807637.9199999934
  },
  {
    "ld_publisher": "Leadgroup_PLDP",
    "revenue": 10986647.529999904,
    "ld_commission": 9296173.079999927,
    "quad_cpc_commission": 0.0,
    "media margin $": 1690474.449999977
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$37.8M",
      "icon": "dollar-sign",
      "trend": "-5.0%",
      "status": "critical"
    },
    {
      "label": "Average Revenue",
      "value": "$7.6M",
      "icon": "calculator",
      "trend": "-8.4%"
    },
    {
      "label": "Ld Commission",
      "value": "$5M",
      "icon": "chart-bar",
      "trend": "+31.5%",
      "status": "warning"
    },
    {
      "label": "Media Margin",
      "value": "$2.5M",
      "icon": "percent",
      "trend": "-62.4%",
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "ld_publisher",
      "revenue",
      "ld_commission",
      "quad_cpc_commission",
      "media margin $"
    ],
    "rows": [
      {
        "ld_publisher": "prosper_post_AM1_PL",
        "revenue": 11568296.599999297,
        "ld_commission": 7069058.5,
        "quad_cpc_commission": 0.0,
        "media margin $": 4499238.099999297
      },
      {
        "ld_publisher": "Upgrade_AM1_PL",
        "revenue": 4980082.35999867,
        "ld_commission": 2503595.31,
        "quad_cpc_commission": 0.0,
        "media margin $": 2476487.0499986704
      },
      {
        "ld_publisher": "EPCVIP_subid_PLDP",
        "revenue": 4722186.34999999,
        "ld_commission": 2473933.25,
        "quad_cpc_commission": 0.0,
        "media margin $": 2248253.0999999903
      },
      {
        "ld_publisher": "Upstart_AM1_PL",
        "revenue": 5543774.180000088,
        "ld_commission": 3736136.260000095,
        "quad_cpc_commission": 0.0,
        "media margin $": 1807637.9199999934
      },
      {
        "ld_publisher": "Leadgroup_PLDP",
        "revenue": 10986647.529999904,
        "ld_commission": 9296173.079999927,
        "quad_cpc_commission": 0.0,
        "media margin $": 1690474.449999977
      }
    ]
  },
  "visualization": {
    "type": "grouped_bar_chart",
    "title": "Publisher Revenue Metrics and Media Margins",
    "chart_data": {
      "data": [
        {
          "name": "prosper_post_AM1_PL",
          "revenue": 11568297,
          "ld_commission": 7069058.5,
          "quad_cpc_commission": 0,
          "media_margin": 4499238.1
        },
        {
          "name": "Upgrade_AM1_PL",
          "revenue": 4980082.4,
          "ld_commission": 2503595.31,
          "quad_cpc_commission": 0,
          "media_margin": 2476487.05
        },
        {
          "name": "EPCVIP_subid_PLDP",
          "revenue": 4722186.35,
          "ld_commission": 2473933.25,
          "quad_cpc_commission": 0,
          "media_margin": 2248253.1
        },
        {
          "name": "Upstart_AM1_PL",
          "revenue": 5543774.18,
          "ld_commission": 3736136.26,
          "quad_cpc_commission": 0,
          "media_margin": 1807637.92
        },
        {
          "name": "Leadgroup_PLDP",
          "revenue": 10986647.53,
          "ld_commission": 9296173.08,
          "quad_cpc_commission": 0,
          "media_margin": 1690474.45
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6",
          "tooltip": "Total Revenue ($)"
        },
        {
          "key": "ld_commission",
          "name": "LD Commission",
          "stroke": "#22c55e",
          "fill": "#22c55e",
          "tooltip": "LD Commission ($)"
        },
        {
          "key": "quad_cpc_commission",
          "name": "Quad CPC Commission",
          "stroke": "#f59e0b",
          "fill": "#f59e0b",
          "tooltip": "Quad CPC Commission ($)"
        },
        {
          "key": "media_margin",
          "name": "Media Margin",
          "stroke": "#ef4444",
          "fill": "#ef4444",
          "tooltip": "Media Margin ($)"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Publisher",
      "yAxisLabel": "Amount ($)"
    },
    "gradients": [],
    "referenceLines": [],
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 40,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
 
... (truncated)
```

---

## Priority 5: Claude Haiku + Mistral (Full)

**Model Configuration:**
- Supervisor: `anthropic.claude-3-haiku-20240307-v1:0`
- Metadata: `anthropic.claude-3-haiku-20240307-v1:0`
- SQL Generation: `mistral.mixtral-8x7b-instruct-v0:1`
- SQL Authorization: `mistral.mixtral-8x7b-instruct-v0:1`
- Visualization: `mistral.mixtral-8x7b-instruct-v0:1`

### FAQ Questions

#### FAQ_001: Revenue this month
**Status**: ✅ Success
**Duration**: 7.78s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.978s
- **FAQ Lambda Time**: 1.585s (22.7%)
- **Visualization Time**: 5.393s (77.3%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH recent_month AS (
    SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week_start,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = (
        SELECT max_month FROM recent_month
    )
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "week_start": "2025-10-27 00:00:00",
    "revenue": 168345.9599999986
  },
  {
    "week_start": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000791
  },
  {
    "week_start": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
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
    "columns": [
      "week_start",
      "revenue"
    ],
    "rows": [
      {
        "week_start": "2025-10-27 00:00:00",
        "revenue": 168345.9599999986
      },
      {
        "week_start": "2025-11-03 00:00:00",
        "revenue": 1595098.9700000791
      },
      {
        "week_start": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "area_chart",
    "title": "Weekly Revenue Trend - Critical Anomaly",
    "chart_data": {
      "data": [
        {
          "name": "Oct 27",
          "revenue": 168345.96
        },
        {
          "name": "Nov 3",
          "revenue": 1595098.97
        },
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
        "x1": "0",
        "y1": "0",
        "x2": "0",
        "y2": "1",
        "stops": [
          {
            "offset": "0%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.8
          },
          {
            "offset": "95%",
            "stopColor": "#3b82f6",
            "stopOpacity": 0.05
          }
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "line_chart",
        "description": "Line chart without fill"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped 100% from $1.6M to $0 (Nov 10)",
      "Previous week spiked 847% ($168K\u2192$1.6M)",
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
    "columns": [
      "week_start",
      "revenue"
    ],
    "chart_reasoning": "Time-series with critical anomaly. Area chart emphasizes drop magnitude.",
    "question_id": null,
    "source": null,
    "total_rows": 3,
    "visualization_rows": 3
  }
}
```

---

#### FAQ_002: Revenue last month
**Status**: ✅ Success
**Duration**: 7.61s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.846s
- **FAQ Lambda Time**: 1.544s (22.6%)
- **Visualization Time**: 5.301s (77.4%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH last_month AS (
SELECT DATE_TRUNC('month', DATEADD(month, -1, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as last_month
FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week_start,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= (SELECT last_month FROM last_month)
AND COALESCE(be_conversion_created_date,traffic_day) < DATEADD(month, 1, (SELECT last_month FROM last_month))
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "week_start": "2025-09-29 00:00:00",
    "revenue": 1155059.8499999903
  },
  {
    "week_start": "2025-10-06 00:00:00",
    "revenue": 1888644.4000000213
  },
  {
    "week_start": "2025-10-13 00:00:00",
    "revenue": 1710072.440000026
  },
  {
    "week_start": "2025-10-20 00:00:00",
    "revenue": 1720982.8600000339
  },
  {
    "week_start": "2025-10-27 00:00:00",
    "revenue": 1542664.4100000416
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$8.0M",
      "icon": "dollar-sign",
      "trend": "+33.6%"
    },
    {
      "label": "Weekly Average",
      "value": "$1.6M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Growth Rate",
      "value": "11.1%",
      "icon": "trending-up",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "week_start",
      "revenue"
    ],
    "rows": [
      {
        "week_start": "2025-09-29 00:00:00",
        "revenue": 1155059.8499999903
      },
      {
        "week_start": "2025-10-06 00:00:00",
        "revenue": 1888644.4000000213
      },
      {
        "week_start": "2025-10-13 00:00:00",
        "revenue": 1710072.440000026
      },
      {
        "week_start": "2025-10-20 00:00:00",
        "revenue": 1720982.8600000339
      },
      {
        "week_start": "2025-10-27 00:00:00",
        "revenue": 1542664.4100000416
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue Trend",
    "chart_data": {
      "data": [
        {
          "name": "Sep 29",
          "revenue": 1155059.85
        },
        {
          "name": "Oct 6",
          "revenue": 1888644.4
        },
        {
          "name": "Oct 13",
          "revenue": 1710072.44
        },
        {
          "name": "Oct 20",
          "revenue": 1720982.86
        },
        {
          "name": "Oct 27",
          "revenue": 1542664.41
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "area_chart",
        "description": "Area chart to emphasize volume"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for weekly comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue shows consistent upward trend, increasing from $1.15M to $1.54M",
      "Week of Oct 6 shows the highest weekly revenue at $1.89M",
      "Moderate volatility detected in the last 2 weeks (Oct 13-27)"
    ],
    "recommendations": [
      {
        "category": "Trend Analysis",
        "text": "Analyze the factors contributing to the peak in Oct 6 and evaluate how to sustain growth.",
        "color": "blue"
      },
      {
        "category": "Performance Monitoring",
        "text": "Monitor revenue fluctuations in the last 2 weeks to identify potential dips or opportunities.",
        "color": "orange"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "week_start",
      "revenue"
    ],
    "chart_reasoning": "Time series with moderate volatility and increasing trend. Line chart best shows weekly progression.",
    "question_id": null,
    "source": null,
    "total_rows": 5,
    "visualization_rows": 5
  }
}
```

---

#### FAQ_003: Revenue this week
**Status**: ✅ Success
**Duration**: 5.88s
**Rows Returned**: 1
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 4.964s
- **FAQ Lambda Time**: 1.483s (29.9%)
- **Visualization Time**: 3.481s (70.1%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH recent_date AS (SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week, SUM(COALESCE(revenue,0)) as revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) = (SELECT max_week FROM recent_date) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$0",
      "icon": "dollar-sign",
      "trend": null,
      "status": "critical",
      "subtitle": "For week of 2025-11-10"
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue - No Revenue Recorded",
    "chart_data": {
      "data": [
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#ef4444",
          "fill": "rgba(239, 68, 68, 0.1)"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
      },
      "tooltip": {
        "contentStyle": {
          "backgroundColor": "rgba(17, 24, 39, 0.95)",
          "border": "1px solid rgba(239, 68, 68, 0.3)",
          "borderRadius": "8px",
          "padding": "12px",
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
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for value comparison"
      },
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bar for better readability"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Zero revenue reported in the latest week (2025-11-10)",
      "Revenue for the most recent week shows a complete absence of performance"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Investigate the cause of zero revenue for the week. Verify data completeness, ETL pipelines, and source systems.",
        "color": "orange",
        "priority": "high"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 2,
    "columns": [
      "week",
      "revenue"
    ],
    "chart_reasoning": "Time series with 1 data point. Line chart selected for consistency with trends.",
    "question_id": null,
    "source": null,
    "total_rows": 1,
    "visualization_rows": 1
  }
}
```

---

#### FAQ_004: Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 8.25s
**Rows Returned**: 4
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 8.252s
- **FAQ Lambda Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_week, DATE_TRUNC('week', DATEADD(week, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_week FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) as week, SUM(COALESCE(revenue,0)) as revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_week FROM date_range) AND (SELECT max_week FROM date_range) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 4

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-10-20 00:00:00",
    "revenue": 1720982.860000033
  },
  {
    "week": "2025-10-27 00:00:00",
    "revenue": 1711010.3700000723
  },
  {
    "week": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000836
  },
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$5.0M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical",
      "subtitle": "4-week total"
    },
    {
      "label": "Weekly Average",
      "value": "$1.3M",
      "icon": "calculator",
      "trend": null
    },
    {
      "label": "Volatility",
      "value": "High",
      "icon": "activity",
      "trend": "-35.8%"
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-10-20 00:00:00",
        "revenue": 1720982.860000033
      },
      {
        "week": "2025-10-27 00:00:00",
        "revenue": 1711010.3700000723
      },
      {
        "week": "2025-11-03 00:00:00",
        "revenue": 1595098.9700000836
      },
      {
        "week": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue Trend",
    "chart_data": {
      "data": [
        {
          "name": "10/20",
          "revenue": 1720982.86
        },
        {
          "name": "10/27",
          "revenue": 1711010.37
        },
        {
          "name": "11/3",
          "revenue": 1595098.97
        },
        {
          "name": "11/10",
          "revenue": 0.0
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 1250000,
        "label": "Avg: $1.25M",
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "area_chart",
        "description": "Area chart to emphasize revenue volume"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for weekly comparison"
      },
      {
        "type": "table",
        "description": "View as detailed data table"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped from $1.72M to $0 over four weeks (100% change)",
      "Highest volatility: -35.8% average growth rate over 3-weeks after week 1",
      "Last week shows a critical zero-value revenue"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Verify week ending Nov 10. Check ETL logs, source data, and pipeline health.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$1.6M / week potential loss",
          "deviation": "100%"
        },
        "actions": [
          "Examine ETL logs for missing source data",
          "Validate system connectivity",
          "Contact engineering/data teams for resolution"
        ]
      },
      {
        "category": "Performance Monitoring",
        "text": "Investigate the causes of the 4-week revenue decline, including external trends and internal factors.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 4,
    "column_count": 2,
    "columns": [
      "week",
      "revenue"
    ],
    "chart_reasoning": "Time-series with critical anomaly. Line chart shows trend with reference lines for context.",
    "question_id": null,
    "source": null,
    "total_rows": 4,
    "visualization_rows": 4
  }
}
```

---

#### FAQ_005: Revenue past 3 months
**Status**: ✅ Success
**Duration**: 6.95s
**Rows Returned**: 3
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.196s
- **FAQ Lambda Time**: 1.478s (23.9%)
- **Visualization Time**: 4.717s (76.1%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH last_3_months AS (
SELECT DATE_TRUNC('month', DATEADD(month, -3, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as start_date
FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month,
    SUM(COALESCE(revenue,0)) as revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE COALESCE(be_conversion_created_date,traffic_day) >= (SELECT start_date FROM last_3_months)
AND COALESCE(be_conversion_created_date,traffic_day) < DATEADD(month, 3, (SELECT start_date FROM last_3_months))
GROUP BY 1
ORDER BY 1;
```

**Data Rows:** 3

**Sample Data (first few rows):**
```json
[
  {
    "month": "2025-08-01 00:00:00",
    "revenue": 8617292.089998845
  },
  {
    "month": "2025-09-01 00:00:00",
    "revenue": 7778920.269999882
  },
  {
    "month": "2025-10-01 00:00:00",
    "revenue": 8017423.959999856
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$24.4M",
      "icon": "dollar-sign",
      "trend": "-7.0%"
    },
    {
      "label": "Average Monthly",
      "value": "$8.1M",
      "icon": "calculator",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "month",
      "revenue"
    ],
    "rows": [
      {
        "month": "2025-08-01 00:00:00",
        "revenue": 8617292.089998845
      },
      {
        "month": "2025-09-01 00:00:00",
        "revenue": 7778920.269999882
      },
      {
        "month": "2025-10-01 00:00:00",
        "revenue": 8017423.959999856
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Monthly Revenue Trend (Last 3 Months)",
    "chart_data": {
      "data": [
        {
          "name": "August",
          "revenue": 8617292.089998845
        },
        {
          "name": "September",
          "revenue": 7778920.269999882
        },
        {
          "name": "October",
          "revenue": 8017423.959999856
        }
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "area_chart",
        "description": "Area chart to emphasize volume"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for comparison"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue decreased 7.0% in September before partially recovering in October",
      "Average monthly revenue of $8.1M over the 3-month period",
      "No extreme volatility observed, growth rate decreased at 3.3% average"
    ],
    "recommendations": [
      {
        "category": "Trend Analysis",
        "text": "Investigate the 7% revenue decline in September. Review marketing performance, product demand, and sales pipeline in that period.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 3,
    "column_count": 2,
    "columns": [
      "month",
      "revenue"
    ],
    "chart_reasoning": "Time series data with a decreasing trend - line chart appropriate for showing revenue changes over time",
    "question_id": null,
    "source": null,
    "total_rows": 3,
    "visualization_rows": 3
  }
}
```

---

#### FAQ_006: Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 24.15s
**Rows Returned**: 13
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 23.413s
- **FAQ Lambda Time**: 1.566s (6.7%)
- **Visualization Time**: 21.846s (93.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month, DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) as month, SUM(COALESCE(true_inquiry,0)) as inquiries, SUM(COALESCE(revenue,0)) as revenue, SUM(COALESCE(revenue,0)) / NULLIF(SUM(COALESCE(true_inquiry,0)), 0) as rpi FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range) GROUP BY 1 ORDER BY 1;
```

**Data Rows:** 13

**Sample Data (first few rows):**
```json
[
  {
    "month": "2024-11-01 00:00:00",
    "inquiries": 736714,
    "revenue": 6833259.91000035,
    "rpi": 9.275322458919405
  },
  {
    "month": "2024-12-01 00:00:00",
    "inquiries": 801909,
    "revenue": 8508996.32000119,
    "rpi": 10.610925080029268
  },
  {
    "month": "2025-01-01 00:00:00",
    "inquiries": 791523,
    "revenue": 8953911.220000692,
    "rpi": 11.31225652318466
  },
  {
    "month": "2025-02-01 00:00:00",
    "inquiries": 671814,
    "revenue": 7683618.009999608,
    "rpi": 11.437121003729615
  },
  {
    "month": "2025-03-01 00:00:00",
    "inquiries": 723992,
    "revenue": 8402706.140001122,
    "rpi": 11.606075951117031
  },
  {
    "month": "2025-04-01 00:00:00",
    "inquiries": 773215,
    "revenue": 8409828.560000956,
    "rpi": 10.876442593587756
  },
  {
    "month": "2025-05-01 00:00:00",
    "inquiries": 860254,
    "revenue": 8160728.000000432,
    "rpi": 9.48641680247977
  },
  {
    "month": "2025-06-01 00:00:00",
    "inquiries": 880115,
    "revenue": 8734339.680000383,
    "rpi": 9.92408910199279
  },
  {
    "month": "2025-07-01 00:00:00",
    "inquiries": 960957,
    "revenue": 9239565.41999989,
    "rpi": 9.614962396860514
  },
  {
    "month": "2025-08-01 00:00:00",
    "inquiries": 996940,
    "revenue": 8617292.089998849,
    "rpi": 8.643741940336279
  }
]
```

*... and 3 more rows*

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Inquiries",
      "value": "10.6M",
      "icon": "chart-bar",
      "trend": "-53.4%",
      "status": "critical"
    },
    {
      "label": "Total Revenue",
      "value": "$101.1M",
      "icon": "dollar-sign",
      "trend": "-74.2%",
      "status": "critical"
    },
    {
      "label": "Average RPI",
      "value": "$9.00",
      "icon": "dollar-sign",
      "trend": "-44.6%",
      "status": "warning"
    }
  ],
  "data": {
    "columns": [
      "month",
      "inquiries",
      "revenue",
      "rpi"
    ],
    "rows": [
      {
        "month": "2024-11-01 00:00:00",
        "inquiries": 736714,
        "revenue": 6833259.91000035,
        "rpi": 9.275322458919405
      },
      {
        "month": "2024-12-01 00:00:00",
        "inquiries": 801909,
        "revenue": 8508996.32000119,
        "rpi": 10.610925080029268
      },
      {
        "month": "2025-01-01 00:00:00",
        "inquiries": 791523,
        "revenue": 8953911.220000692,
        "rpi": 11.31225652318466
      },
      {
        "month": "2025-02-01 00:00:00",
        "inquiries": 671814,
        "revenue": 7683618.009999608,
        "rpi": 11.437121003729615
      },
      {
        "month": "2025-03-01 00:00:00",
        "inquiries": 723992,
        "revenue": 8402706.140001122,
        "rpi": 11.606075951117031
      },
      {
        "month": "2025-04-01 00:00:00",
        "inquiries": 773215,
        "revenue": 8409828.560000956,
        "rpi": 10.876442593587756
      },
      {
        "month": "2025-05-01 00:00:00",
        "inquiries": 860254,
        "revenue": 8160728.000000432,
        "rpi": 9.48641680247977
      },
      {
        "month": "2025-06-01 00:00:00",
        "inquiries": 880115,
        "revenue": 8734339.680000383,
        "rpi": 9.92408910199279
      },
      {
        "month": "2025-07-01 00:00:00",
        "inquiries": 960957,
        "revenue": 9239565.41999989,
        "rpi": 9.614962396860514
      },
      {
        "month": "2025-08-01 00:00:00",
        "inquiries": 996940,
        "revenue": 8617292.089998849,
        "rpi": 8.643741940336279
      },
      {
        "month": "2025-09-01 00:00:00",
        "inquiries": 969196,
        "revenue": 7778920.269999868,
        "rpi": 8.026158042335986
      },
      {
        "month": "2025-10-01 00:00:00",
        "inquiries": 1088525,
        "revenue": 8017423.95999982,
        "rpi": 7.365401768447964
      },
      {
        "month": "2025-11-01 00:00:00",
        "inquiries": 343218,
        "revenue": 1763444.93000012,
        "rpi": 5.137973328905011
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Inquiries, Revenue, and RPI by Month",
    "chart_data": {
      "data": [
        {
          "name": "Nov 24",
          "inquiries": 736714,
          "revenue": 6833259.91,
          "rpi": 9.27532
        },
        {
          "name": "Dec 24",
          "inquiries": 801909,
          "revenue": 8508996.32,
          "rpi": 10.61092
        },
        {
          "name": "Jan 25",
          "inquiries": 791523,
          "revenue": 8953911.22,
          "rpi": 11.31225
        },
        {
          "name": "Feb 25",
          "inquiries": 671814,
          "revenue": 7683618.01,
          "rpi": 11.43712
        },
        {
          "name": "Mar 25",
          "inquiries": 723992,
          "revenue": 8402706.14,
          "rpi": 11.60607
        },
        {
          "name": "Apr 25",
          "inquiries": 773215,
          "revenue": 8409828.56,
          "rpi": 10.87644
        },
        {
          "name": "May 25",
          "inquiries": 860254,
          "revenue": 8160728.0,
          "rpi": 9.486416
        },
        {
          "name": "Jun 25",
          "inquiries": 880115,
          "revenue": 8734339.68,
          "rpi": 9.924089
        },
        {
          "name": "Jul 25",
          "inquiries": 960957,
          "revenue": 9239565.42,
          "rpi": 9.614962
        },
        {
          "name": "Aug 25",
          "inquiries": 996940,
          "revenue": 8617292.09,
          "rpi": 8.643741
        },
        {
          "name": "Sep 25",
          "inquiries": 969196,
          "revenue": 7778920.27,
          "rpi": 8.026158
        },
        {
          "name": "Oct 25",
          "inquiries": 1088525,
          "revenue": 8017423.96,
          "rpi": 7.365401
        },
        {
          "name": "Nov 25",
          "inquiries": 343218,
          "revenue": 1763444.93,
          "rpi": 5.137973
        }
      ],
      "dataKeys": [
        {
          "key": "inquiries",
          "name": "Inquiries",
          "stroke": "#a855f7",
          "fill": "rgba(168, 85, 247, 0.2)"
        },
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "rgba(59, 130, 246, 0.2)"
        },
        {
          "key": "rpi",
          "name": "RPI",
        
... (truncated)
```

---

#### FAQ_007: Top 5 clients by Revenue (last 3 months)
**Status**: ✅ Success
**Duration**: 7.83s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 7.087s
- **FAQ Lambda Time**: 1.540s (21.7%)
- **Visualization Time**: 5.546s (78.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (    SELECT      DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month,      DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month    FROM quinsight.bt_pl_summary_13mo_ctas  )  SELECT    CASE       WHEN ld_vendor_name = 'AmOne' THEN be_lead_buyer_name       WHEN ld_vendor_name ILIKE '%Guide%' THEN be_lead_buyer_name       WHEN ld_vendor_name IS NULL OR ld_vendor_key IS NULL THEN be_lead_buyer_name       ELSE ld_vendor_name    END AS vendor_derived,    SUM(COALESCE(revenue,0)) as revenue  FROM quinsight.bt_pl_summary_13mo_ctas  WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN     (SELECT min_month FROM date_range) AND     (SELECT max_month FROM date_range)  GROUP BY 1  HAVING SUM(COALESCE(revenue,0)) > 0  ORDER BY 2 DESC  LIMIT 5;
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "vendor_derived": "JG Wentworth",
    "revenue": 4232569.410000001
  },
  {
    "vendor_derived": "National Debt Relief",
    "revenue": 3546250.1499999976
  },
  {
    "vendor_derived": "Century",
    "revenue": 1160465.6100000003
  },
  {
    "vendor_derived": "SpringLeaf",
    "revenue": 904785.979999999
  },
  {
    "vendor_derived": "Search ROI_PL2",
    "revenue": 726790.1100000994
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$10.6M",
      "icon": "dollar-sign",
      "trend": "-82.8%",
      "status": "critical"
    },
    {
      "label": "Avg Revenue",
      "value": "$2.1M",
      "icon": "calculator"
    },
    {
      "label": "Top Vendor",
      "value": "JG Wentworth",
      "icon": "chart-bar"
    }
  ],
  "data": {
    "columns": [
      "vendor_derived",
      "revenue"
    ],
    "rows": [
      {
        "vendor_derived": "JG Wentworth",
        "revenue": 4232569.410000001
      },
      {
        "vendor_derived": "National Debt Relief",
        "revenue": 3546250.1499999976
      },
      {
        "vendor_derived": "Century",
        "revenue": 1160465.6100000003
      },
      {
        "vendor_derived": "SpringLeaf",
        "revenue": 904785.979999999
      },
      {
        "vendor_derived": "Search ROI_PL2",
        "revenue": 726790.1100000994
      }
    ]
  },
  "visualization": {
    "type": "bar_chart",
    "title": "Vendor Revenue Analysis",
    "chart_data": {
      "data": [
        {
          "name": "JG Wentworth",
          "revenue": 4232569.41
        },
        {
          "name": "National Debt Relief",
          "revenue": 3546250.15
        },
        {
          "name": "Century",
          "revenue": 1160465.61
        },
        {
          "name": "SpringLeaf",
          "revenue": 904785.98
        },
        {
          "name": "Search ROI_PL2",
          "revenue": 726790.11
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Vendor",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bars for better readability"
      },
      {
        "type": "table",
        "description": "View as detailed data table"
      },
      {
        "type": "pie_chart",
        "description": "Pie chart showing vendor share"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "JG Wentworth leads in revenue with $4.23M (39.9% of total)",
      "Top 2 vendors account for $7.78M (73.4% of total revenue)",
      "Revenue highly concentrated: Top 5 represent 100% of available revenue"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Investigate sharp 82.8% revenue decline. Verify historical data consistency across vendors.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$10.6M",
          "deviation": "-82.8%"
        },
        "actions": [
          "Validate source data consistency",
          "Check ETL pipeline for data loss",
          "Compare with historical periods"
        ]
      },
      {
        "category": "Growth Opportunity",
        "text": "Develop strategies for mid-tier vendors (Century, SpringLeaf) to increase market share.",
        "color": "green"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "vendor_derived",
      "revenue"
    ],
    "chart_reasoning": "Categorical comparison - bar chart compares vendor performance",
    "question_id": null,
    "source": null,
    "total_rows": 5,
    "visualization_rows": 5
  }
}
```

---

#### FAQ_008: Top 5 publishers by Media Margin$
**Status**: ✅ Success
**Duration**: 11.00s
**Rows Returned**: 5
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.096s
- **FAQ Lambda Time**: 1.560s (15.5%)
- **Visualization Time**: 8.535s (84.5%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date,traffic_day))) as max_month, DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date,traffic_day)))) as min_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT ld_publisher, SUM(COALESCE(revenue,0)) as revenue, SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_cost, SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) as media_margin FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date,traffic_day)) BETWEEN (SELECT min_month FROM date_range) AND (SELECT max_month FROM date_range) GROUP BY 1 HAVING SUM(COALESCE(revenue,0)) - SUM(COALESCE(ppc_cost,0) + COALESCE(quad_cpc_commission,0) + COALESCE(ld_commission,0)) > 0 ORDER BY 4 DESC LIMIT 5
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "ld_publisher": "prosper_post_AM1_PL",
    "revenue": 2250860.3899999997,
    "media_cost": 1343832.5,
    "media_margin": 907027.8899999997
  },
  {
    "ld_publisher": "Upgrade_AM1_PL",
    "revenue": 901463.4000000046,
    "media_cost": 447023.31,
    "media_margin": 454440.09000000457
  },
  {
    "ld_publisher": "Upstart_AM1_PL",
    "revenue": 1038004.7900000012,
    "media_cost": 715694.9300000491,
    "media_margin": 322309.85999995214
  },
  {
    "ld_publisher": "Leadgroup_PLDP",
    "revenue": 1863313.0100000007,
    "media_cost": 1575444.1,
    "media_margin": 287868.9100000006
  },
  {
    "ld_publisher": "qsppc",
    "revenue": 283235.5799999982,
    "media_cost": 0.0,
    "media_margin": 283235.5799999982
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$6.3M",
      "icon": "dollar-sign",
      "trend": "-87.4%",
      "status": "critical"
    },
    {
      "label": "Total Media Cost",
      "value": "$4.1M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical"
    },
    {
      "label": "Total Media Margin",
      "value": "$2.3M",
      "icon": "chart-bar",
      "trend": "-68.8%",
      "status": "critical"
    },
    {
      "label": "Average Margin",
      "value": "$451K",
      "icon": "calculator",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "ld_publisher",
      "revenue",
      "media_cost",
      "media_margin"
    ],
    "rows": [
      {
        "ld_publisher": "prosper_post_AM1_PL",
        "revenue": 2250860.3899999997,
        "media_cost": 1343832.5,
        "media_margin": 907027.8899999997
      },
      {
        "ld_publisher": "Upgrade_AM1_PL",
        "revenue": 901463.4000000046,
        "media_cost": 447023.31,
        "media_margin": 454440.09000000457
      },
      {
        "ld_publisher": "Upstart_AM1_PL",
        "revenue": 1038004.7900000012,
        "media_cost": 715694.9300000491,
        "media_margin": 322309.85999995214
      },
      {
        "ld_publisher": "Leadgroup_PLDP",
        "revenue": 1863313.0100000007,
        "media_cost": 1575444.1,
        "media_margin": 287868.9100000006
      },
      {
        "ld_publisher": "qsppc",
        "revenue": 283235.5799999982,
        "media_cost": 0.0,
        "media_margin": 283235.5799999982
      }
    ]
  },
  "visualization": {
    "type": "grouped_bar_chart",
    "title": "Publisher Media Margins and Costs",
    "chart_data": {
      "data": [
        {
          "name": "prosper_post_AM1_PL",
          "revenue": 2250860.39,
          "media_cost": 1343832.5,
          "media_margin": 907027.89
        },
        {
          "name": "Upgrade_AM1_PL",
          "revenue": 901463.4,
          "media_cost": 447023.31,
          "media_margin": 454440.09
        },
        {
          "name": "Upstart_AM1_PL",
          "revenue": 1038004.79,
          "media_cost": 715694.93,
          "media_margin": 322309.86
        },
        {
          "name": "Leadgroup_PLDP",
          "revenue": 1863313.01,
          "media_cost": 1575444.1,
          "media_margin": 287868.91
        },
        {
          "name": "qsppc",
          "revenue": 283235.58,
          "media_cost": 0.0,
          "media_margin": 283235.58
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "fill": "#3b82f6",
          "stroke": "#3b82f6"
        },
        {
          "key": "media_cost",
          "name": "Media Cost",
          "fill": "#ef4444",
          "stroke": "#ef4444"
        },
        {
          "key": "media_margin",
          "name": "Media Margin",
          "fill": "#22c55e",
          "stroke": "#22c55e"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Publisher",
      "yAxisLabel": "Amount ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart with revenue only"
      },
      {
        "type": "line_chart",
        "description": "Line chart for all metrics"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Top publisher 'prosper_post_AM1_PL' earns $907K margin after $1.34M media cost",
      "Average margin of $451K per publisher suggests room for improvement",
      "qsppc has no media costs but low revenue ($283K) may limit profitability"
    ],
    "recommendations": [
      {
        "category": "Cost Analysis",
        "text": "Analyze high-cost publishers (prosper_post_AM1_PL, Leadgroup_PLDP) for cost optimization."
... (truncated)
```

---

### Non-FAQ Questions

#### 1. Revenue this month
**Status**: ✅ Success
**Duration**: 6.30s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 5.628s
- **Metadata Time**: 0.971s (17.3%)
- **Query Execution Time**: 2.895s (51.4%)
- **Visualization Time**: 1.761s (31.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH current_month AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month FROM quinsight.bt_pl_summary_13mo_ctas) SELECT SUM(COALESCE(revenue, 0)) AS revenue FROM quinsight.bt_pl_summary_13mo_ctas WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) = (SELECT max_month FROM current_month)
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 1763444.9300001217
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$1.8M",
      "icon": "dollar-sign",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 1763444.9300001217
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Monthly Revenue Summary",
    "chart_data": {
      "headers": [
        "Metric",
        "Value"
      ],
      "rows": [
        [
          "Revenue",
          "$1.8M"
        ]
      ]
    }
  },
  "insights": {
    "key_findings": [
      "Total revenue for the current month is $1.8M"
    ],
    "recommendations": [
      {
        "category": "Data Collection",
        "text": "Add historical comparisons if more data becomes available for better analysis.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "Single metric with one data point. KPI display is appropriate.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 2. Revenue last month
**Status**: ✅ Success
**Duration**: 6.94s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.181s
- **Metadata Time**: 1.000s (16.2%)
- **Query Execution Time**: 2.935s (47.5%)
- **Visualization Time**: 2.245s (36.3%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH data_range AS (    SELECT         DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,        DATE_TRUNC('month', DATEADD(month, -1, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN     (SELECT min_month FROM data_range) AND     (SELECT max_month FROM data_range)
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 9780868.889998302
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Revenue",
      "value": "$9.8M",
      "icon": "dollar-sign"
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 9780868.889998302
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Revenue Summary",
    "chart_data": {
      "data": [
        {
          "value": "Revenue: $9.8M"
        }
      ]
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "kpi",
        "description": "View as KPI highlight"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Single metric summary with total revenue of $9.8M"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Verify if data covers the intended 1-month range between min and max months.",
        "color": "orange"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "Single numerical metric - KPI display is most efficient summary",
    "question_id": null,
    "source": null
  }
}
```

---

#### 3. Revenue this week
**Status**: ✅ Success
**Duration**: 8.97s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 8.209s
- **Metadata Time**: 1.100s (13.4%)
- **Query Execution Time**: 3.197s (38.9%)
- **Visualization Time**: 3.911s (47.6%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_week,
        DATE_TRUNC('week', DATEADD(week, -0, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_week
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS trx_Date,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_week FROM date_range) AND 
    (SELECT max_week FROM date_range)
GROUP BY DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY trx_Date ASC
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "trx_date": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$0",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical"
    }
  ],
  "data": {
    "columns": [
      "trx_date",
      "revenue"
    ],
    "rows": [
      {
        "trx_date": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Revenue Trend - Zero Value Detected",
    "chart_data": {
      "data": [
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for absolute values"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue is $0 for the reported week.",
      "No trend change observed due to a single data point."
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Verify the data source for the week of Nov 10. Check for missing or incorrect revenue entries.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$0/week",
          "deviation": "100%"
        },
        "actions": [
          "Validate raw source data",
          "Contact the revenue team",
          "Verify pipeline integrity"
        ]
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 2,
    "columns": [
      "trx_date",
      "revenue"
    ],
    "chart_reasoning": "Time series with anomaly (zero revenue). Line chart clarifies the data issue.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 4. Revenue past 4 weeks
**Status**: ✅ Success
**Duration**: 10.78s
**Rows Returned**: 4
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.020s
- **Metadata Time**: 0.881s (8.8%)
- **Query Execution Time**: 3.488s (34.8%)
- **Visualization Time**: 5.650s (56.4%)
- **Overhead**: 0.001s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('week', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_week,
        DATE_TRUNC('week', DATEADD(week, -3, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_week
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) AS week,
    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('week', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_week FROM date_range) AND 
    (SELECT max_week FROM date_range)
GROUP BY 1
ORDER BY 1
```

**Data Rows:** 4

**Sample Data (first few rows):**
```json
[
  {
    "week": "2025-10-20 00:00:00",
    "revenue": 1720982.860000033
  },
  {
    "week": "2025-10-27 00:00:00",
    "revenue": 1711010.3700000723
  },
  {
    "week": "2025-11-03 00:00:00",
    "revenue": 1595098.9700000836
  },
  {
    "week": "2025-11-10 00:00:00",
    "revenue": 0.0
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$5.0M",
      "icon": "dollar-sign",
      "trend": "-100.0%",
      "status": "critical",
      "subtitle": "4-week total"
    },
    {
      "label": "Average Weekly",
      "value": "$1.3M",
      "icon": "calculator"
    },
    {
      "label": "Growth Rate",
      "value": "-35.8%",
      "icon": "trending-down"
    }
  ],
  "data": {
    "columns": [
      "week",
      "revenue"
    ],
    "rows": [
      {
        "week": "2025-10-20 00:00:00",
        "revenue": 1720982.860000033
      },
      {
        "week": "2025-10-27 00:00:00",
        "revenue": 1711010.3700000723
      },
      {
        "week": "2025-11-03 00:00:00",
        "revenue": 1595098.9700000836
      },
      {
        "week": "2025-11-10 00:00:00",
        "revenue": 0.0
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Weekly Revenue Trend - Zero Value Alert",
    "chart_data": {
      "data": [
        {
          "name": "Oct 20",
          "revenue": 1720982.86
        },
        {
          "name": "Oct 27",
          "revenue": 1711010.37
        },
        {
          "name": "Nov 3",
          "revenue": 1595098.97
        },
        {
          "name": "Nov 10",
          "revenue": 0.0
        }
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
      "xAxisLabel": "Week",
      "yAxisLabel": "Revenue ($)"
    },
    "referenceLines": [
      {
        "type": "horizontal",
        "value": 1246245.7175,
        "label": "Avg: $1.2M",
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
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "area_chart",
        "description": "Area chart to emphasize volume changes"
      },
      {
        "type": "bar_chart",
        "description": "Bar chart for week-to-week comparison"
      },
      {
        "type": "table",
        "description": "View as data table"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Revenue dropped 100% in final week to $0 from $1.6M in previous week",
      "Three-week high in first week ($1.72M) with consistent decline afterward",
      "High volatility with average weekly change of -35.8% and coefficient of variation 140%"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "URGENT: Investigate zero revenue in Nov 10. Verify ETL pipeline and source data systems.",
        "color": "orange",
        "priority": "high",
        "metrics": {
          "impact": "$1.6M/week",
          "deviation": "100%"
        },
        "actions": [
          "Check ETL log files",
          "Verify source database connectivity",
          "Consult with data engineering team"
        ]
      },
      {
        "category": "Revenue Analysis",
        "text": "Investigate factors behind steady revenue decline, especially in Nov 3-10 transition.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 4,
    "column_count": 2,
    "columns": [
      "week",
      "revenue"
    ],
    "chart_reasoning": "Time series data with critical anomaly. Line chart with reference lines helps identify drop pattern.",
    "question_id": null,
    "source": null
  }
}
```

---

#### 5. Revenue past 3 months
**Status**: ✅ Success
**Duration**: 6.94s
**Rows Returned**: 1
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 6.138s
- **Metadata Time**: 1.006s (16.4%)
- **Query Execution Time**: 2.852s (46.5%)
- **Visualization Time**: 2.278s (37.1%)
- **Overhead**: 0.002s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH data_range AS (    SELECT         DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,        DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month    FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT    SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN     (SELECT min_month FROM data_range) AND     (SELECT max_month FROM data_range)
LIMIT 5000
```

**Data Rows:** 1

**Sample Data (first few rows):**
```json
[
  {
    "revenue": 17559789.159992617
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$17.6M",
      "icon": "dollar-sign",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "revenue"
    ],
    "rows": [
      {
        "revenue": 17559789.159992617
      }
    ]
  },
  "visualization": {
    "type": "table",
    "title": "Revenue Summary",
    "chart_data": {
      "headers": [
        "revenue"
      ],
      "data": [
        [
          17559789.159992617
        ]
      ]
    },
    "config": {
      "width": "100%",
      "height": 400
    },
    "alternative_views": [
      {
        "type": "kpi",
        "description": "Display as KPI"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Total revenue of $17.6M reported in the 3-month period",
      "Single data point makes trend analysis impossible"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Consider running query with time-based filter to analyze revenue trends.",
        "color": "blue",
        "priority": "medium"
      }
    ]
  },
  "metadata": {
    "row_count": 1,
    "column_count": 1,
    "columns": [
      "revenue"
    ],
    "chart_reasoning": "Single numeric summary - table view provides clear value display",
    "question_id": null,
    "source": null
  }
}
```

---

#### 6. Show inquiries, revenue and RPI for past 13 months
**Status**: ✅ Success
**Duration**: 30.73s
**Rows Returned**: 13
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 30.728s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH data_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month,
        DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) AS trx_Date,
    SUM(COALESCE(true_inquiry, 0)) AS inquiries,
    SUM(COALESCE(revenue, 0)) AS revenue,
    SUM(COALESCE(revenue, 0)) / NULLIF(SUM(COALESCE(true_inquiry, 0)), 0) AS RPI
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_month FROM data_range) AND 
    (SELECT max_month FROM data_range)
GROUP BY DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day))
ORDER BY trx_Date ASC
LIMIT 13
```

**Data Rows:** 13

**Sample Data (first few rows):**
```json
[
  {
    "trx_date": "2024-11-01 00:00:00",
    "inquiries": 736714,
    "revenue": 6833259.910000306,
    "rpi": 9.275322458919344
  },
  {
    "trx_date": "2024-12-01 00:00:00",
    "inquiries": 801909,
    "revenue": 8508996.320001416,
    "rpi": 10.61092508002955
  },
  {
    "trx_date": "2025-01-01 00:00:00",
    "inquiries": 791523,
    "revenue": 8953911.220000707,
    "rpi": 11.31225652318468
  },
  {
    "trx_date": "2025-02-01 00:00:00",
    "inquiries": 671814,
    "revenue": 7683618.009999676,
    "rpi": 11.437121003729716
  },
  {
    "trx_date": "2025-03-01 00:00:00",
    "inquiries": 723992,
    "revenue": 8402706.14000121,
    "rpi": 11.606075951117152
  },
  {
    "trx_date": "2025-04-01 00:00:00",
    "inquiries": 773215,
    "revenue": 8409828.560000947,
    "rpi": 10.876442593587743
  },
  {
    "trx_date": "2025-05-01 00:00:00",
    "inquiries": 860254,
    "revenue": 8160728.000000507,
    "rpi": 9.486416802479857
  },
  {
    "trx_date": "2025-06-01 00:00:00",
    "inquiries": 880115,
    "revenue": 8734339.680000503,
    "rpi": 9.924089101992925
  },
  {
    "trx_date": "2025-07-01 00:00:00",
    "inquiries": 960957,
    "revenue": 9239565.419999775,
    "rpi": 9.614962396860395
  },
  {
    "trx_date": "2025-08-01 00:00:00",
    "inquiries": 996940,
    "revenue": 8617292.089998696,
    "rpi": 8.643741940336124
  }
]
```

*... and 3 more rows*

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$101.1M",
      "icon": "dollar-sign",
      "trend": "-74.3%",
      "status": "critical"
    },
    {
      "label": "Total Inquiries",
      "value": "10.6M",
      "icon": "users",
      "trend": "-60.8%"
    },
    {
      "label": "Average RPI",
      "value": "$9.00",
      "icon": "calculator",
      "trend": "-33.9%"
    },
    {
      "label": "Monthly Inquiries",
      "value": "815K",
      "icon": "activity",
      "trend": "-46.1%"
    }
  ],
  "data": {
    "columns": [
      "trx_date",
      "inquiries",
      "revenue",
      "rpi"
    ],
    "rows": [
      {
        "trx_date": "2024-11-01T00:00:00",
        "inquiries": 736714,
        "revenue": 6833259.910000306,
        "rpi": 9.275322458919344
      },
      {
        "trx_date": "2024-12-01T00:00:00",
        "inquiries": 801909,
        "revenue": 8508996.320001416,
        "rpi": 10.61092508002955
      },
      {
        "trx_date": "2025-01-01T00:00:00",
        "inquiries": 791523,
        "revenue": 8953911.220000707,
        "rpi": 11.31225652318468
      },
      {
        "trx_date": "2025-02-01T00:00:00",
        "inquiries": 671814,
        "revenue": 7683618.009999676,
        "rpi": 11.437121003729716
      },
      {
        "trx_date": "2025-03-01T00:00:00",
        "inquiries": 723992,
        "revenue": 8402706.14000121,
        "rpi": 11.606075951117152
      },
      {
        "trx_date": "2025-04-01T00:00:00",
        "inquiries": 773215,
        "revenue": 8409828.560000947,
        "rpi": 10.876442593587743
      },
      {
        "trx_date": "2025-05-01T00:00:00",
        "inquiries": 860254,
        "revenue": 8160728.000000507,
        "rpi": 9.486416802479857
      },
      {
        "trx_date": "2025-06-01T00:00:00",
        "inquiries": 880115,
        "revenue": 8734339.680000503,
        "rpi": 9.924089101992925
      },
      {
        "trx_date": "2025-07-01T00:00:00",
        "inquiries": 960957,
        "revenue": 9239565.419999775,
        "rpi": 9.614962396860395
      },
      {
        "trx_date": "2025-08-01T00:00:00",
        "inquiries": 996940,
        "revenue": 8617292.089998696,
        "rpi": 8.643741940336124
      },
      {
        "trx_date": "2025-09-01T00:00:00",
        "inquiries": 969196,
        "revenue": 7778920.269999851,
        "rpi": 8.026158042335968
      },
      {
        "trx_date": "2025-10-01T00:00:00",
        "inquiries": 1088525,
        "revenue": 8017423.959999832,
        "rpi": 7.365401768447975
      },
      {
        "trx_date": "2025-11-01T00:00:00",
        "inquiries": 343218,
        "revenue": 1763444.9300001063,
        "rpi": 5.137973328904971
      }
    ]
  },
  "visualization": {
    "type": "line_chart",
    "title": "Monthly Inquiries, Revenue, and RPI Trend",
    "chart_data": {
      "data": [
        {
          "name": "NOV-24",
          "inquiries": 736714,
          "revenue": 6833259.910000306,
          "rpi": 9.275322458919344
        },
        {
          "name": "DEC-24",
          "inquiries": 801909,
          "revenue": 8508996.320001416,
          "rpi": 10.61092508002955
        },
        {
          "name": "JAN-25",
          "inquiries": 791523,
          "revenue": 8953911.220000707,
          "rpi": 11.31225652318468
        },
        {
          "name": "FEB-25",
          "inquiries": 671814,
          "revenue": 7683618.009999676,
          "rpi": 11.437121003729716
        },
        {
          "name": "MAR-25",
          "inquiries": 723992,
          "revenue": 8402706.14000121,
          "rpi": 11.606075951117152
        },
        {
          "name": "APR-25",
          "inquiries": 773215,
          "revenue": 8409828.560000947,
          "rpi": 10.876442593587743
        },
        {
          "name": "MAY-25",
          "inquiries": 860254,
          "revenue": 8160728.000000507,
          "rpi": 9.486416802479857
        },
        {
          "name": "JUN-25",
          "inquiries": 880115,
          "revenue": 8734339.680000503,
          "rpi": 9.924089101992925
        },
        {
          "name": "JUL-25",
          "inquiries": 960957,
          "revenue": 9239565.419999775,
          "rpi": 9.614962396860395
        },
        {
          "name": "AUG-25",
          "inquiries": 996940,
          "revenue": 8617292.089998696,
          "rpi": 8.643741940336124
        },
        {
          "name": "SEP-25",
          "inquiries": 969196,
          "revenue": 7778920.269999851,
          "rpi": 8.026158042335968
        },
        {
          "name": "OCT-25",
          "inquiries": 1088525,
          "revenue": 8017423.959999832,
          "rpi": 7.365401768447975
        },
        {
          "name": "NOV-25",
          "inquiries": 343218,
          "revenue": 1763444.9300001063,
          "rpi": 5.137973328904971
        }
      ],
      "dataKeys": [
        {
          "key": "inquiries",
         
... (truncated)
```

---

#### 7. Top 5 clients by Revenue last 3 months
**Status**: ✅ Success
**Duration**: 10.83s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 10.834s
- **Metadata Time**: 0.000s (0.0%)
- **Query Execution Time**: 0.000s (0.0%)
- **Visualization Time**: 0.000s (0.0%)
- **Overhead**: 0.000s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (SELECT DATE_TRUNC('month', MAX(COALESCE(be_conversion_created_date, traffic_day))) AS max_month, DATE_TRUNC('month', DATEADD(month, -2, MAX(COALESCE(be_conversion_created_date, traffic_day)))) AS min_month FROM quinsight.bt_pl_summary_13mo_ctas)
SELECT be_lead_buyer_name, SUM(COALESCE(revenue, 0)) AS revenue
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(be_conversion_created_date, traffic_day)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY be_lead_buyer_name
HAVING SUM(COALESCE(revenue, 0)) > 0
ORDER BY revenue DESC
LIMIT 5
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "be_lead_buyer_name": "JG Wentworth",
    "revenue": 4237955.42
  },
  {
    "be_lead_buyer_name": "National Debt Relief",
    "revenue": 3559760.489999997
  },
  {
    "be_lead_buyer_name": "Century",
    "revenue": 1161053.4200000009
  },
  {
    "be_lead_buyer_name": "SearchROI",
    "revenue": 943641.5500001176
  },
  {
    "be_lead_buyer_name": "SpringLeaf",
    "revenue": 904785.979999999
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$10.8M",
      "icon": "dollar-sign",
      "trend": "-78.7%"
    },
    {
      "label": "Top Performer",
      "value": "JG Wentworth",
      "icon": "chart-bar",
      "trend": null
    },
    {
      "label": "Average Revenue",
      "value": "$2.2M",
      "icon": "calculator",
      "trend": null
    }
  ],
  "data": {
    "columns": [
      "be_lead_buyer_name",
      "revenue"
    ],
    "rows": [
      {
        "be_lead_buyer_name": "JG Wentworth",
        "revenue": 4237955.42
      },
      {
        "be_lead_buyer_name": "National Debt Relief",
        "revenue": 3559760.489999997
      },
      {
        "be_lead_buyer_name": "Century",
        "revenue": 1161053.4200000009
      },
      {
        "be_lead_buyer_name": "SearchROI",
        "revenue": 943641.5500001176
      },
      {
        "be_lead_buyer_name": "SpringLeaf",
        "revenue": 904785.979999999
      }
    ]
  },
  "visualization": {
    "type": "bar_chart",
    "title": "Top Lead Buyers by Revenue in Last 3 Months",
    "chart_data": {
      "data": [
        {
          "name": "JG Wentworth",
          "revenue": 4237955.42
        },
        {
          "name": "National Debt Relief",
          "revenue": 3559760.49
        },
        {
          "name": "Century",
          "revenue": 1161053.42
        },
        {
          "name": "SearchROI",
          "revenue": 943641.55
        },
        {
          "name": "SpringLeaf",
          "revenue": 904786.0
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue ($)",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Lead Buyer",
      "yAxisLabel": "Revenue ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 100
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12,
          "angle": -45,
          "textAnchor": "end"
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bar chart (ideal for long names)"
      },
      {
        "type": "table",
        "description": "Display as data table"
      },
      {
        "type": "pie_chart",
        "description": "Show as revenue pie chart"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "Top performer JG Wentworth drives 39.2% of total revenue ($4.24M)",
      "Top 2 buyers account for 69.9% of total revenue ($7.8M)",
      "Revenue declined 78.7% from previous period; requires investigation"
    ],
    "recommendations": [
      {
        "category": "Data Quality",
        "text": "Analyze revenue drop (78.7%) - check for data completeness and period changes.",
        "color": "orange",
        "priority": "medium",
        "metrics": {
          "impact": "$8.4M/period",
          "deviation": "78.7%"
        },
        "actions": [
          "Verify ETL pipeline integrity",
          "Review data filtering in query",
          "Compare with prior period data"
        ]
      },
      {
        "category": "Revenue Analysis",
        "text": "Focus on maintaining top-performing relationship with JG Wentworth while exploring growth from secondary buyers.",
        "color": "blue"
      }
    ]
  },
  "metadata": {
    "row_count": 5,
    "column_count": 2,
    "columns": [
      "be_lead_buyer_name",
      "revenue"
    ],
    "chart_reasoning": "Categorical comparison - bar chart effectively shows top-performing lead buyers",
    "question_id": null,
    "source": null
  }
}
```

---

#### 8. Top 5 publishers by Media Margin
**Status**: ✅ Success
**Duration**: 14.88s
**Rows Returned**: 5
**Has Query**: True
**Has Visualization**: True

**Module-Level Timings:**

- **Total Time**: 14.162s
- **Metadata Time**: 1.298s (9.2%)
- **Query Execution Time**: 3.327s (23.5%)
- **Visualization Time**: 9.535s (67.3%)
- **Overhead**: 0.002s (0.0%)

**Response Data:**

**SQL Query:**
```sql
WITH date_range AS (
    SELECT 
        DATE_TRUNC('month', MAX(COALESCE(traffic_day, be_conversion_created_date))) AS max_month,
        DATE_TRUNC('month', DATEADD(month, -12, MAX(COALESCE(traffic_day, be_conversion_created_date)))) AS min_month
    FROM quinsight.bt_pl_summary_13mo_ctas
)
SELECT 
    ld_publisher,
    SUM(COALESCE(revenue, 0)) AS revenue,
    SUM(COALESCE(ld_commission, 0)) AS ld_commission,
    SUM(COALESCE(quad_cpc_commission, 0)) AS quad_cpc_commission,
    SUM(COALESCE(revenue, 0)) - (SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0))) AS "Margin $"
FROM quinsight.bt_pl_summary_13mo_ctas
WHERE DATE_TRUNC('month', COALESCE(traffic_day, be_conversion_created_date)) BETWEEN 
    (SELECT min_month FROM date_range) AND 
    (SELECT max_month FROM date_range)
GROUP BY ld_publisher
ORDER BY SUM(COALESCE(revenue, 0)) - (SUM(COALESCE(ld_commission, 0)) + SUM(COALESCE(quad_cpc_commission, 0))) DESC
LIMIT 5
```

**Data Rows:** 5

**Sample Data (first few rows):**
```json
[
  {
    "ld_publisher": "prosper_post_AM1_PL",
    "revenue": 11568296.599999364,
    "ld_commission": 7069058.5,
    "quad_cpc_commission": 0.0,
    "margin $": 4499238.099999364
  },
  {
    "ld_publisher": "Upgrade_AM1_PL",
    "revenue": 4980082.359998661,
    "ld_commission": 2503595.31,
    "quad_cpc_commission": 0.0,
    "margin $": 2476487.049998661
  },
  {
    "ld_publisher": "EPCVIP_subid_PLDP",
    "revenue": 4722186.349999986,
    "ld_commission": 2473933.25,
    "quad_cpc_commission": 0.0,
    "margin $": 2248253.0999999857
  },
  {
    "ld_publisher": "Upstart_AM1_PL",
    "revenue": 5543774.180000069,
    "ld_commission": 3736136.260000039,
    "quad_cpc_commission": 0.0,
    "margin $": 1807637.9200000297
  },
  {
    "ld_publisher": "Leadgroup_PLDP",
    "revenue": 10986647.529999908,
    "ld_commission": 9296173.079999965,
    "quad_cpc_commission": 0.0,
    "margin $": 1690474.4499999434
  }
]
```

**Visualization:**
```json
{
  "status": "complete",
  "kpis": [
    {
      "label": "Total Revenue",
      "value": "$37.8M",
      "icon": "dollar-sign",
      "trend": "-5.0%",
      "status": "critical"
    },
    {
      "label": "Avg Margin",
      "value": "$2.5M",
      "icon": "chart-bar",
      "trend": "-62.4%",
      "status": "critical"
    },
    {
      "label": "Top Publisher",
      "value": "prosper_post_AM1_PL",
      "icon": "chart-bar"
    }
  ],
  "data": {
    "columns": [
      "ld_publisher",
      "revenue",
      "ld_commission",
      "quad_cpc_commission",
      "margin $"
    ],
    "rows": [
      {
        "ld_publisher": "prosper_post_AM1_PL",
        "revenue": 11568296.599999364,
        "ld_commission": 7069058.5,
        "quad_cpc_commission": 0.0,
        "margin $": 4499238.099999364
      },
      {
        "ld_publisher": "Upgrade_AM1_PL",
        "revenue": 4980082.359998661,
        "ld_commission": 2503595.31,
        "quad_cpc_commission": 0.0,
        "margin $": 2476487.049998661
      },
      {
        "ld_publisher": "EPCVIP_subid_PLDP",
        "revenue": 4722186.349999986,
        "ld_commission": 2473933.25,
        "quad_cpc_commission": 0.0,
        "margin $": 2248253.0999999857
      },
      {
        "ld_publisher": "Upstart_AM1_PL",
        "revenue": 5543774.180000069,
        "ld_commission": 3736136.260000039,
        "quad_cpc_commission": 0.0,
        "margin $": 1807637.9200000297
      },
      {
        "ld_publisher": "Leadgroup_PLDP",
        "revenue": 10986647.529999908,
        "ld_commission": 9296173.079999965,
        "quad_cpc_commission": 0.0,
        "margin $": 1690474.4499999434
      }
    ]
  },
  "visualization": {
    "type": "grouped_bar_chart",
    "title": "Top 5 Publishers - Revenue and Margin Breakdown",
    "chart_data": {
      "data": [
        {
          "name": "prosper_post_AM1_PL",
          "revenue": 11568296.6,
          "ld_commission": 7069058.5,
          "margin $": 4499238.1
        },
        {
          "name": "Upgrade_AM1_PL",
          "revenue": 4980082.36,
          "ld_commission": 2503595.31,
          "margin $": 2476487.05
        },
        {
          "name": "EPCVIP_subid_PLDP",
          "revenue": 4722186.35,
          "ld_commission": 2473933.25,
          "margin $": 2248253.1
        },
        {
          "name": "Upstart_AM1_PL",
          "revenue": 5543774.18,
          "ld_commission": 3736136.26,
          "margin $": 1807637.92
        },
        {
          "name": "Leadgroup_PLDP",
          "revenue": 10986647.53,
          "ld_commission": 9296173.08,
          "margin $": 1690474.45
        }
      ],
      "dataKeys": [
        {
          "key": "revenue",
          "name": "Revenue",
          "stroke": "#3b82f6",
          "fill": "#3b82f6"
        },
        {
          "key": "ld_commission",
          "name": "LD Commission",
          "stroke": "#22c55e",
          "fill": "#22c55e"
        },
        {
          "key": "margin $",
          "name": "Margin $",
          "stroke": "#f97316",
          "fill": "#f97316"
        }
      ],
      "xAxisKey": "name",
      "xAxisLabel": "Publisher",
      "yAxisLabel": "Amount ($)"
    },
    "config": {
      "width": "100%",
      "height": 400,
      "margin": {
        "top": 20,
        "right": 30,
        "left": 20,
        "bottom": 5
      },
      "cartesianGrid": {
        "strokeDasharray": "3 3",
        "stroke": "rgba(75, 85, 99, 0.3)",
        "vertical": false
      },
      "xAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        }
      },
      "yAxis": {
        "tick": {
          "fill": "#9CA3AF",
          "fontSize": 12
        },
        "axisLine": {
          "stroke": "#9CA3AF"
        },
        "domain": [
          0,
          "auto"
        ]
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
      "legend": {
        "wrapperStyle": {
          "paddingTop": "20px"
        }
      },
      "responsive": true
    },
    "alternative_views": [
      {
        "type": "table",
        "description": "View as data table"
      },
      {
        "type": "bar_chart",
        "description": "Stacked bar with combined metrics"
      },
      {
        "type": "horizontal_bar_chart",
        "description": "Horizontal bars with publisher names"
      }
    ]
  },
  "insights": {
    "key_findings": [
      "prosper_post_AM1_PL generates 30.6% of total revenue and leads in margin ($4.5M)",
      "Upstart_AM1_PL's margin is significantly lower due to high LD commission ($3.7M)",
      "Leadgroup_PLDP shows a sharp margin drop from $3.1M to $1.7M - investigate reasons"
    ],
    "recommendations": [
     
... (truncated)
```

---
