"""
Visualization Agent - Generates visualization specifications and insights.

This agent analyzes query results and produces:
1. Recommended chart type (via heuristics)
2. Data formatted for frontend charting libraries
3. AI-generated insights (via Claude)
4. Alternative visualization options
"""
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

import boto3

from . import heuristics

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

# Initialize Bedrock client
_bedrock_runtime = None


def _get_bedrock_client():
    """Lazy initialization of Bedrock Runtime client."""
    global _bedrock_runtime
    if _bedrock_runtime is None:
        _bedrock_runtime = boto3.client('bedrock-runtime', region_name='us-west-2')
    return _bedrock_runtime


def generate_visualization(
    query: str,
    result: List[Dict[str, Any]],
    metadata: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Generate a complete visualization specification from query results.
    
    Args:
        query: SQL query that generated the results
        result: List of row dictionaries
        metadata: Optional metadata (columns, question, etc.)
        
    Returns:
        Complete visualization specification including:
        - chart_type
        - title
        - data (formatted for charts)
        - config (axis labels, colors, etc.)
        - insights (AI-generated)
        - alternative_views
    """
    try:
        logger.info("Generating visualization for %d rows", len(result))
        
        # Handle empty results
        if not result:
            return _empty_visualization_response()
        
        # Step 1: Select chart type using heuristics
        chart_selection = heuristics.select_chart_type(query, result)
        chart_type = chart_selection["chart_type"]
        
        logger.info("Selected chart type: %s (%s)", chart_type, chart_selection.get("reasoning"))
        
        # Step 2: Format data for the selected chart type
        formatted_data = _format_data_for_chart(result, chart_selection)
        
        # Step 3: Generate title
        title = _generate_title(query, result, chart_selection)
        
        # Step 4: Generate insights using Claude
        insights = _generate_insights_with_claude(query, result, chart_type)
        
        # Step 5: Suggest alternative views
        alternatives = heuristics.suggest_alternative_views(
            chart_type,
            len(result),
            len(result[0].keys())
        )
        
        # Step 6: Generate KPIs
        kpis = _generate_kpis(result, chart_selection)
        
        # Step 7: Generate structured insights (Key Findings + Recommendations)
        structured_insights = _structure_insights_for_ui(insights, result, chart_type)
        
        # Step 8: Assemble complete response for React UI
        return {
            "status": "complete",
            "kpis": kpis,
            "data": {
                "columns": list(result[0].keys()) if result else [],
                "rows": result
            },
            "visualization": {
                "type": chart_type,
                "title": title,
                "chart_data": formatted_data,
                "config": _generate_chart_config(chart_selection, result),
                "alternative_views": alternatives
            },
            "insights": structured_insights,
            "metadata": {
                "row_count": len(result),
                "column_count": len(result[0].keys()),
                "columns": list(result[0].keys()),
                "chart_reasoning": chart_selection.get("reasoning"),
                **(metadata or {})
            }
        }
        
    except Exception as e:
        logger.exception("Error generating visualization")
        return {
            "visualization_type": "error",
            "error": str(e),
            "fallback": _table_visualization(result)
        }


def _empty_visualization_response() -> Dict[str, Any]:
    """Return a response for empty results."""
    return {
        "visualization_type": "empty",
        "title": "No Data Available",
        "data": {},
        "config": {},
        "insights": ["No data returned from the query"],
        "alternative_views": [],
        "metadata": {"row_count": 0}
    }


def _format_data_for_chart(
    result: List[Dict[str, Any]],
    chart_selection: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Format data according to the selected chart type.
    
    Returns data in a structure compatible with Chart.js and similar libraries.
    """
    chart_type = chart_selection["chart_type"]
    
    if chart_type == "bar_chart":
        return _format_bar_chart_data(result, chart_selection)
    elif chart_type == "pie_chart":
        return _format_pie_chart_data(result, chart_selection)
    elif chart_type == "line_chart":
        return _format_line_chart_data(result, chart_selection)
    elif chart_type == "grouped_bar_chart":
        return _format_grouped_bar_data(result, chart_selection)
    elif chart_type == "scatter_plot":
        return _format_scatter_data(result, chart_selection)
    elif chart_type == "table":
        return _format_table_data(result)
    else:
        # Default to table format
        return _format_table_data(result)


def _format_bar_chart_data(
    result: List[Dict[str, Any]],
    chart_selection: Dict[str, Any]
) -> Dict[str, Any]:
    """Format data for bar chart (Chart.js compatible)."""
    x_axis = chart_selection.get("x_axis")
    y_axis = chart_selection.get("y_axis")
    
    # Extract labels and values
    labels = [str(row[x_axis]) for row in result]
    values = [float(row[y_axis]) if row[y_axis] is not None else 0 for row in result]
    
    return {
        "labels": labels,
        "datasets": [{
            "label": y_axis.replace('_', ' ').title(),
            "data": values,
            "backgroundColor": _generate_colors(len(values)),
            "borderWidth": 1
        }]
    }


def _format_pie_chart_data(
    result: List[Dict[str, Any]],
    chart_selection: Dict[str, Any]
) -> Dict[str, Any]:
    """Format data for pie chart."""
    category_field = chart_selection.get("category_field")
    value_field = chart_selection.get("value_field")
    
    labels = [str(row[category_field]) for row in result]
    values = [float(row[value_field]) if row[value_field] is not None else 0 for row in result]
    
    return {
        "labels": labels,
        "datasets": [{
            "data": values,
            "backgroundColor": _generate_colors(len(values)),
            "borderWidth": 1
        }]
    }


def _format_line_chart_data(
    result: List[Dict[str, Any]],
    chart_selection: Dict[str, Any]
) -> Dict[str, Any]:
    """Format data for line chart (time series) with area fill."""
    x_axis = chart_selection.get("x_axis")
    y_axis = chart_selection.get("y_axis")
    
    labels = [str(row[x_axis]) for row in result]
    values = [float(row[y_axis]) if row[y_axis] is not None else 0 for row in result]
    
    return {
        "labels": labels,
        "datasets": [{
            "label": y_axis.replace('_', ' ').title(),
            "data": values,
            "borderColor": "rgb(59, 130, 246)",  # Blue color matching screenshot
            "backgroundColor": "rgba(59, 130, 246, 0.2)",  # Filled area
            "fill": True,
            "tension": 0.4,  # Smooth curved line
            "pointRadius": 4,
            "pointHoverRadius": 6,
            "pointBackgroundColor": "rgb(59, 130, 246)",
            "pointBorderColor": "#fff",
            "pointBorderWidth": 2
        }]
    }


def _format_grouped_bar_data(
    result: List[Dict[str, Any]],
    chart_selection: Dict[str, Any]
) -> Dict[str, Any]:
    """Format data for grouped bar chart (multiple metrics)."""
    category_field = chart_selection.get("category_field")
    value_fields = chart_selection.get("value_fields", [])
    
    labels = [str(row[category_field]) for row in result]
    
    datasets = []
    colors = _generate_colors(len(value_fields))
    
    for idx, field in enumerate(value_fields):
        datasets.append({
            "label": field.replace('_', ' ').title(),
            "data": [float(row[field]) if row[field] is not None else 0 for row in result],
            "backgroundColor": colors[idx],
            "borderWidth": 1
        })
    
    return {
        "labels": labels,
        "datasets": datasets
    }


def _format_scatter_data(
    result: List[Dict[str, Any]],
    chart_selection: Dict[str, Any]
) -> Dict[str, Any]:
    """Format data for scatter plot."""
    x_axis = chart_selection.get("x_axis")
    y_axis = chart_selection.get("y_axis")
    
    data_points = [
        {"x": float(row[x_axis]), "y": float(row[y_axis])}
        for row in result
        if row[x_axis] is not None and row[y_axis] is not None
    ]
    
    return {
        "datasets": [{
            "label": f"{y_axis} vs {x_axis}",
            "data": data_points,
            "backgroundColor": "rgba(54, 162, 235, 0.6)",
            "borderColor": "rgba(54, 162, 235, 1)",
            "borderWidth": 1
        }]
    }


def _format_table_data(result: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Format data for table display."""
    if not result:
        return {"columns": [], "rows": []}
    
    columns = list(result[0].keys())
    return {
        "columns": columns,
        "rows": result
    }


def _generate_chart_config(
    chart_selection: Dict[str, Any],
    result: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Generate chart configuration (axis labels, styling, etc.) with dark theme support."""
    chart_type = chart_selection["chart_type"]
    
    config = {
        "responsive": True,
        "maintainAspectRatio": False,
        "interaction": {
            "mode": "index",
            "intersect": False
        }
    }
    
    if chart_type in ["bar_chart", "line_chart", "grouped_bar_chart"]:
        x_axis = chart_selection.get("x_axis", "")
        y_axis = chart_selection.get("y_axis", "")
        
        config["scales"] = {
            "x": {
                "title": {
                    "display": True,
                    "text": x_axis.replace('_', ' ').title(),
                    "color": "#9CA3AF"  # Light gray for dark theme
                },
                "grid": {
                    "color": "rgba(75, 85, 99, 0.3)",  # Subtle grid lines
                    "borderDash": [5, 5]
                },
                "ticks": {
                    "color": "#9CA3AF"
                }
            },
            "y": {
                "title": {
                    "display": True,
                    "text": y_axis.replace('_', ' ').title(),
                    "color": "#9CA3AF"
                },
                "beginAtZero": True,
                "grid": {
                    "color": "rgba(75, 85, 99, 0.3)",
                    "borderDash": [5, 5]
                },
                "ticks": {
                    "color": "#9CA3AF",
                    "callback": "function(value) { return '$' + (value/1000).toFixed(0) + 'K'; }"  # Format as currency
                }
            }
        }
        
        config["plugins"] = {
            "legend": {
                "display": True,
                "labels": {
                    "color": "#9CA3AF"
                }
            },
            "tooltip": {
                "backgroundColor": "rgba(17, 24, 39, 0.9)",
                "titleColor": "#fff",
                "bodyColor": "#fff",
                "borderColor": "rgba(75, 85, 99, 0.5)",
                "borderWidth": 1
            }
        }
    
    elif chart_type == "pie_chart":
        config["plugins"] = {
            "legend": {
                "position": "right",
                "labels": {
                    "color": "#9CA3AF"
                }
            },
            "tooltip": {
                "backgroundColor": "rgba(17, 24, 39, 0.9)",
                "titleColor": "#fff",
                "bodyColor": "#fff",
                "callbacks": {
                    "label": "function(context) { return context.label + ': ' + context.parsed + '%'; }"
                }
            }
        }
    
    return config


def _generate_title(
    query: str,
    result: List[Dict[str, Any]],
    chart_selection: Dict[str, Any]
) -> str:
    """Generate a descriptive title for the visualization."""
    chart_type = chart_selection["chart_type"]
    
    # Extract key information from query
    if "top" in query.lower() and "limit" in query.lower():
        # Try to extract LIMIT number
        import re
        limit_match = re.search(r'limit\s+(\d+)', query.lower())
        if limit_match:
            top_n = limit_match.group(1)
            
            # Get the metric name (y-axis or value field)
            metric = chart_selection.get("y_axis") or chart_selection.get("value_field", "")
            metric_label = metric.replace('_', ' ').title()
            
            return f"Top {top_n} by {metric_label}"
    
    # Default titles based on chart type
    if chart_type == "bar_chart":
        y_axis = chart_selection.get("y_axis", "Value")
        return f"{y_axis.replace('_', ' ').title()} Comparison"
    elif chart_type == "pie_chart":
        return "Distribution Breakdown"
    elif chart_type == "line_chart":
        return "Trend Over Time"
    elif chart_type == "table":
        return "Data Table"
    else:
        return "Query Results"


def _generate_insights_with_claude(
    query: str,
    result: List[Dict[str, Any]],
    chart_type: str
) -> List[str]:
    """
    Generate insights using Claude (Bedrock).
    
    Args:
        query: SQL query
        result: Query results
        chart_type: Selected chart type
        
    Returns:
        List of insight strings
    """
    try:
        # Load system prompt
        prompt_path = Path(__file__).parent.parent.parent / 'prompts' / 'viz' / 'system.md'
        
        if not prompt_path.exists():
            logger.warning("Viz prompt not found, using fallback insights")
            return _generate_fallback_insights(result, chart_type)
        
        with open(prompt_path, 'r') as f:
            system_prompt = f.read()
        
        # Prepare data summary for Claude (limit size)
        data_summary = _prepare_data_summary(result, chart_type)
        
        # Construct user message
        user_message = f"""Analyze this query result and provide 3-5 actionable insights.

SQL Query:
{query[:500]}  

Data Summary:
{json.dumps(data_summary, indent=2)}

Chart Type: {chart_type}

Provide insights as a JSON array of strings. Focus on:
1. Key findings (top performers, trends)
2. Comparisons and patterns
3. Business implications
4. Outliers or notable data points

Format: ["insight 1", "insight 2", "insight 3"]"""

        # Call Claude via Bedrock
        bedrock = _get_bedrock_client()
        
        response = bedrock.invoke_model(
            modelId='anthropic.claude-3-sonnet-20240229-v1:0',
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1000,
                "temperature": 0.7,
                "system": system_prompt,
                "messages": [{
                    "role": "user",
                    "content": user_message
                }]
            })
        )
        
        response_body = json.loads(response['body'].read())
        content = response_body['content'][0]['text']
        
        # Parse insights from response
        insights = _parse_insights_from_response(content)
        
        if insights:
            logger.info("Generated %d insights with Claude", len(insights))
            return insights
        else:
            logger.warning("Failed to parse Claude response, using fallback")
            return _generate_fallback_insights(result, chart_type)
        
    except Exception as e:
        logger.exception("Error generating insights with Claude")
        return _generate_fallback_insights(result, chart_type)


def _prepare_data_summary(result: List[Dict[str, Any]], chart_type: str) -> Dict[str, Any]:
    """Prepare a concise summary of data for Claude."""
    if not result:
        return {"row_count": 0}
    
    # Include first 10 rows and last 2 rows
    sample_rows = result[:10] + (result[-2:] if len(result) > 10 else [])
    
    # Calculate totals for numeric columns
    columns = list(result[0].keys())
    numeric_cols = [
        col for col in columns
        if all(isinstance(row[col], (int, float)) for row in result[:5] if row[col] is not None)
    ]
    
    totals = {}
    for col in numeric_cols:
        values = [row[col] for row in result if row[col] is not None]
        if values:
            totals[col] = {
                "sum": sum(values),
                "max": max(values),
                "min": min(values),
                "avg": sum(values) / len(values)
            }
    
    return {
        "row_count": len(result),
        "columns": columns,
        "sample_data": sample_rows,
        "statistics": totals
    }


def _parse_insights_from_response(content: str) -> List[str]:
    """Parse insights array from Claude's response."""
    try:
        # Try to parse as JSON array
        import re
        
        # Find JSON array in response
        json_match = re.search(r'\[.*\]', content, re.DOTALL)
        if json_match:
            insights_array = json.loads(json_match.group(0))
            if isinstance(insights_array, list):
                return [str(insight) for insight in insights_array]
        
        # Fallback: split by newlines and filter
        lines = content.strip().split('\n')
        insights = [
            line.strip().lstrip('•-*123456789. ')
            for line in lines
            if line.strip() and len(line.strip()) > 20
        ]
        return insights[:5]  # Max 5 insights
        
    except Exception as e:
        logger.exception("Error parsing insights")
        return []


def _generate_fallback_insights(result: List[Dict[str, Any]], chart_type: str) -> List[str]:
    """Generate basic insights when Claude is unavailable."""
    if not result:
        return ["No data available for analysis"]
    
    insights = []
    columns = list(result[0].keys())
    
    # Insight 1: Data size
    insights.append(f"Analysis includes {len(result)} records across {len(columns)} columns")
    
    # Insight 2: Top performer (if applicable)
    if len(columns) >= 2:
        value_col = columns[1]  # Assume second column is the metric
        if isinstance(result[0][value_col], (int, float)):
            top_item = result[0]
            category_col = columns[0]
            insights.append(
                f"{top_item[category_col]} leads with {top_item[value_col]:,.0f} {value_col.replace('_', ' ')}"
            )
    
    # Insight 3: Distribution (top N concentration)
    if len(result) >= 3 and len(columns) >= 2:
        value_col = columns[1]
        if isinstance(result[0][value_col], (int, float)):
            values = [row[value_col] for row in result if row[value_col] is not None]
            total = sum(values)
            top_3 = sum(values[:3])
            if total > 0:
                percentage = (top_3 / total) * 100
                insights.append(f"Top 3 entries account for {percentage:.1f}% of total")
    
    return insights


def _generate_colors(count: int) -> List[str]:
    """Generate a list of distinct colors for charts."""
    base_colors = [
        "#4CAF50",  # Green
        "#2196F3",  # Blue
        "#FF9800",  # Orange
        "#F44336",  # Red
        "#9C27B0",  # Purple
        "#00BCD4",  # Cyan
        "#FFEB3B",  # Yellow
        "#795548",  # Brown
        "#607D8B",  # Blue Grey
        "#E91E63",  # Pink
    ]
    
    # Repeat colors if needed
    return (base_colors * ((count // len(base_colors)) + 1))[:count]


def _table_visualization(result: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Fallback table visualization."""
    return {
        "visualization_type": "table",
        "title": "Query Results",
        "data": _format_table_data(result),
        "config": {},
        "insights": [f"Displaying {len(result)} rows"],
        "alternative_views": []
    }


def _generate_kpis(result: List[Dict[str, Any]], chart_selection: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Generate dynamic KPIs based on the data.
    
    Returns KPIs in the format expected by React UI:
    [
        {"label": "Total Revenue", "value": "$2,750K", "icon": "dollar"},
        {"label": "Growth", "value": "18.5%", "icon": "trending-up"},
        ...
    ]
    """
    if not result:
        return []
    
    kpis = []
    columns = list(result[0].keys())
    
    # Identify numeric columns
    numeric_cols = []
    for col in columns:
        sample_values = [row[col] for row in result[:5] if row.get(col) is not None]
        if sample_values and all(isinstance(v, (int, float)) for v in sample_values):
            numeric_cols.append(col)
    
    # KPI 1: Primary metric (usually the main value column)
    if len(numeric_cols) > 0:
        primary_col = numeric_cols[0]
        total = sum(row[primary_col] for row in result if row.get(primary_col) is not None)
        
        # Format based on magnitude
        if total >= 1_000_000:
            value_str = f"${total / 1_000_000:.1f}M"
        elif total >= 1_000:
            value_str = f"${total / 1_000:.0f}K"
        else:
            value_str = f"${total:,.0f}"
        
        kpis.append({
            "label": primary_col.replace('_', ' ').title(),
            "value": value_str,
            "icon": "dollar-sign",
            "trend": None
        })
    
    # KPI 2: Growth (if time series or ordered data)
    if len(result) >= 2 and len(numeric_cols) > 0:
        primary_col = numeric_cols[0]
        first_value = result[0].get(primary_col, 0) or 0
        last_value = result[-1].get(primary_col, 0) or 0
        
        if first_value > 0:
            growth = ((last_value - first_value) / first_value) * 100
            kpis.append({
                "label": "Growth",
                "value": f"{growth:+.1f}%",
                "icon": "trending-up" if growth >= 0 else "trending-down",
                "trend": "up" if growth >= 0 else "down"
            })
    
    # KPI 3: Count/Volume
    row_count = len(result)
    count_label = "Total Records"
    
    # Try to infer better label from categorical column
    if len(columns) > 1:
        first_col = columns[0]
        if any(keyword in first_col.lower() for keyword in ['vendor', 'product', 'customer', 'client']):
            count_label = f"Total {first_col.replace('_', ' ').title()}s"
    
    kpis.append({
        "label": count_label,
        "value": f"{row_count:,}",
        "icon": "hash",
        "trend": None
    })
    
    # KPI 4: Average (if applicable)
    if len(numeric_cols) > 0 and len(result) > 1:
        primary_col = numeric_cols[0]
        values = [row[primary_col] for row in result if row.get(primary_col) is not None]
        if values:
            avg = sum(values) / len(values)
            
            # Format based on magnitude
            if avg >= 1_000:
                avg_str = f"${avg / 1_000:.0f}K"
            else:
                avg_str = f"${avg:,.0f}"
            
            kpis.append({
                "label": f"Avg {primary_col.replace('_', ' ').title()}",
                "value": avg_str,
                "icon": "bar-chart-2",
                "trend": None
            })
    
    return kpis[:4]  # Return max 4 KPIs for clean UI


def _structure_insights_for_ui(
    insights: List[str],
    result: List[Dict[str, Any]],
    chart_type: str
) -> Dict[str, Any]:
    """
    Structure insights into Key Findings and Recommendations for React UI.
    
    Returns:
    {
        "key_findings": ["finding 1", "finding 2", ...],
        "recommendations": [
            {
                "category": "Trend Analysis",
                "text": "...",
                "color": "blue"
            },
            ...
        ]
    }
    """
    # Split insights into findings (first 3) and recommendations (rest)
    key_findings = insights[:3] if len(insights) >= 3 else insights
    
    # Generate recommendations based on data patterns
    recommendations = _generate_recommendations(result, chart_type, insights)
    
    return {
        "key_findings": key_findings,
        "recommendations": recommendations
    }


def _generate_recommendations(
    result: List[Dict[str, Any]],
    chart_type: str,
    insights: List[str]
) -> List[Dict[str, str]]:
    """Generate actionable recommendations with color-coded categories."""
    if not result:
        return []
    
    recommendations = []
    columns = list(result[0].keys())
    
    # Identify numeric columns for analysis
    numeric_cols = []
    for col in columns:
        sample_values = [row[col] for row in result[:5] if row.get(col) is not None]
        if sample_values and all(isinstance(v, (int, float)) for v in sample_values):
            numeric_cols.append(col)
    
    # Recommendation 1: Trend Analysis (blue)
    if chart_type == "line_chart":
        recommendations.append({
            "category": "Trend Analysis",
            "text": "The data shows time-based patterns with variations across periods. Monitor peak performance periods and investigate factors contributing to high-performing timeframes for replication.",
            "color": "blue"
        })
    elif chart_type == "bar_chart" and len(result) <= 10:
        recommendations.append({
            "category": "Performance Analysis",
            "text": "Clear performance hierarchy identified. Focus resources on top performers while analyzing success factors for potential application to lower-performing segments.",
            "color": "blue"
        })
    else:
        recommendations.append({
            "category": "Data Insights",
            "text": f"Analysis of {len(result)} records reveals distinct patterns. Consider segmentation strategies to better understand and leverage these variations.",
            "color": "blue"
        })
    
    # Recommendation 2: Risk Assessment (orange)
    if len(result) >= 3 and len(numeric_cols) > 0:
        primary_col = numeric_cols[0]
        values = [row[primary_col] for row in result if row.get(primary_col) is not None]
        
        if values:
            sorted_values = sorted(values, reverse=True)
            top_3_total = sum(sorted_values[:3])
            total = sum(values)
            concentration = (top_3_total / total * 100) if total > 0 else 0
            
            if concentration > 70:
                recommendations.append({
                    "category": "Risk Assessment",
                    "text": f"High concentration detected: top 3 entries represent {concentration:.1f}% of total. Consider diversification strategies to reduce dependency on key performers.",
                    "color": "orange"
                })
            else:
                recommendations.append({
                    "category": "Portfolio Balance",
                    "text": "Relatively balanced distribution observed. Continue monitoring performance metrics to maintain this equilibrium and identify emerging opportunities.",
                    "color": "orange"
                })
    else:
        recommendations.append({
            "category": "Data Quality",
            "text": "Ensure data completeness and consistency for more comprehensive analysis. Regular validation and monitoring recommended.",
            "color": "orange"
        })
    
    # Recommendation 3: Growth Opportunities (green)
    if len(result) >= 2 and len(numeric_cols) > 0:
        primary_col = numeric_cols[0]
        values = [row[primary_col] for row in result if row.get(primary_col) is not None]
        
        if len(values) >= 2:
            top_performer = max(values)
            median = sorted(values)[len(values) // 2]
            potential = ((top_performer - median) / median * 100) if median > 0 else 0
            
            if potential > 30:
                recommendations.append({
                    "category": "Growth Opportunities",
                    "text": f"Significant growth potential identified: gap between top and median performers suggests {potential:.0f}% improvement opportunity. Analyze best practices from top performers for broader implementation.",
                    "color": "green"
                })
            else:
                recommendations.append({
                    "category": "Optimization Focus",
                    "text": "Performance levels are relatively consistent. Focus on incremental improvements and efficiency gains across all segments for sustained growth.",
                    "color": "green"
                })
    else:
        recommendations.append({
            "category": "Strategic Planning",
            "text": "Establish baseline metrics and track progress over time. Set measurable goals and regularly review performance against targets.",
            "color": "green"
        })
    
    return recommendations

