"""
Heuristics for automatic chart type selection based on data characteristics.

This module analyzes query results and determines the most appropriate
visualization type using rule-based logic.
"""
import re
from typing import List, Dict, Any, Optional
from datetime import datetime


def select_chart_type(query: str, result: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Automatically select the best chart type based on data characteristics.
    
    Args:
        query: SQL query that generated the results
        result: List of row dictionaries from query execution
        
    Returns:
        Dictionary with chart_type and reasoning
    """
    if not result:
        return {
            "chart_type": "empty",
            "reasoning": "No data to visualize"
        }
    
    # Analyze data structure
    columns = list(result[0].keys())
    num_columns = len(columns)
    num_rows = len(result)
    
    # Detect column types
    column_types = _detect_column_types(result, columns)
    numeric_cols = [col for col, dtype in column_types.items() if dtype == "numeric"]
    categorical_cols = [col for col, dtype in column_types.items() if dtype == "categorical"]
    temporal_cols = [col for col, dtype in column_types.items() if dtype == "temporal"]
    
    # Check for time series
    if temporal_cols:
        return {
            "chart_type": "line_chart",
            "reasoning": f"Time series data detected ({temporal_cols[0]})",
            "x_axis": temporal_cols[0],
            "y_axis": numeric_cols[0] if numeric_cols else columns[1],
            "metadata": {
                "temporal_column": temporal_cols[0],
                "is_time_series": True
            }
        }
    
    # Check for simple categorical + numeric (most common case)
    if num_columns == 2 and len(categorical_cols) == 1 and len(numeric_cols) == 1:
        cat_col = categorical_cols[0]
        num_col = numeric_cols[0]
        
        # Decide between bar and pie chart
        if num_rows <= 8 and _looks_like_percentage(query, num_col):
            return {
                "chart_type": "pie_chart",
                "reasoning": f"Part-to-whole relationship with {num_rows} categories",
                "category_field": cat_col,
                "value_field": num_col,
                "metadata": {
                    "suitable_for_percentage": True
                }
            }
        elif num_rows <= 20:
            return {
                "chart_type": "bar_chart",
                "reasoning": f"Comparing {num_col} across {num_rows} categories",
                "x_axis": cat_col,
                "y_axis": num_col,
                "metadata": {
                    "is_ranked": _is_ranked_query(query)
                }
            }
        else:
            return {
                "chart_type": "table",
                "reasoning": f"Too many categories ({num_rows}) for bar chart",
                "metadata": {
                    "row_count": num_rows
                }
            }
    
    # Two numeric columns - scatter plot
    if num_columns == 2 and len(numeric_cols) == 2:
        return {
            "chart_type": "scatter_plot",
            "reasoning": "Two numeric variables - analyzing correlation",
            "x_axis": columns[0],
            "y_axis": columns[1],
            "metadata": {
                "suitable_for_correlation": True
            }
        }
    
    # Multiple numeric columns - grouped bar chart or line chart
    if len(numeric_cols) >= 2 and len(categorical_cols) == 1:
        return {
            "chart_type": "grouped_bar_chart",
            "reasoning": f"Multiple metrics ({', '.join(numeric_cols[:3])}) across categories",
            "category_field": categorical_cols[0],
            "value_fields": numeric_cols,
            "metadata": {
                "multi_metric": True
            }
        }
    
    # Complex data with many columns - table
    if num_columns > 4:
        return {
            "chart_type": "table",
            "reasoning": f"Complex data with {num_columns} columns requires detailed view",
            "metadata": {
                "column_count": num_columns,
                "row_count": num_rows
            }
        }
    
    # Default fallback - table
    return {
        "chart_type": "table",
        "reasoning": "Data structure doesn't match standard chart patterns",
        "metadata": {
            "columns": columns,
            "row_count": num_rows
        }
    }


def _detect_column_types(result: List[Dict[str, Any]], columns: List[str]) -> Dict[str, str]:
    """
    Detect the type of each column (numeric, categorical, temporal).
    
    Args:
        result: Query result rows
        columns: Column names
        
    Returns:
        Dictionary mapping column names to types
    """
    column_types = {}
    
    for col in columns:
        # Get sample values (first 10 non-null)
        sample_values = [row[col] for row in result[:10] if row.get(col) is not None]
        
        if not sample_values:
            column_types[col] = "unknown"
            continue
        
        # Check if temporal
        if _is_temporal_column(col, sample_values):
            column_types[col] = "temporal"
        # Check if numeric
        elif all(isinstance(v, (int, float)) for v in sample_values):
            column_types[col] = "numeric"
        # Otherwise categorical
        else:
            column_types[col] = "categorical"
    
    return column_types


def _is_temporal_column(col_name: str, sample_values: List[Any]) -> bool:
    """Check if a column represents temporal data."""
    # Check column name patterns
    temporal_keywords = ['date', 'time', 'month', 'year', 'day', 'timestamp', 'created', 'updated']
    if any(keyword in col_name.lower() for keyword in temporal_keywords):
        return True
    
    # Check if values are date/datetime objects
    if sample_values and isinstance(sample_values[0], (datetime, str)):
        # Try to parse as date
        if isinstance(sample_values[0], str):
            try:
                # Common date patterns
                date_patterns = [
                    r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
                    r'\d{2}/\d{2}/\d{4}',  # MM/DD/YYYY
                    r'\d{4}/\d{2}/\d{2}',  # YYYY/MM/DD
                ]
                for pattern in date_patterns:
                    if re.match(pattern, sample_values[0]):
                        return True
            except:
                pass
    
    return False


def _looks_like_percentage(query: str, col_name: str) -> bool:
    """Check if the query or column suggests percentage/share data."""
    percentage_indicators = ['percent', 'pct', 'share', 'ratio', 'proportion', 'distribution']
    
    # Check column name
    if any(indicator in col_name.lower() for indicator in percentage_indicators):
        return True
    
    # Check query for percentage calculations
    query_lower = query.lower()
    if 'percent' in query_lower or '/ sum(' in query_lower:
        return True
    
    return False


def _is_ranked_query(query: str) -> bool:
    """Check if the query includes ranking/ordering."""
    query_lower = query.lower()
    return 'order by' in query_lower and ('desc' in query_lower or 'asc' in query_lower)


def analyze_data_distribution(result: List[Dict[str, Any]], numeric_col: str) -> Dict[str, Any]:
    """
    Analyze the distribution of a numeric column.
    
    Args:
        result: Query result rows
        numeric_col: Name of the numeric column to analyze
        
    Returns:
        Dictionary with distribution statistics
    """
    values = [row[numeric_col] for row in result if row.get(numeric_col) is not None]
    
    if not values:
        return {"error": "No numeric values found"}
    
    total = sum(values)
    sorted_values = sorted(values, reverse=True)
    
    # Calculate percentages
    percentages = [(v / total * 100) if total > 0 else 0 for v in values]
    
    # Find top contributors
    top_3_percentage = sum(sorted_values[:3]) / total * 100 if total > 0 else 0
    
    return {
        "total": total,
        "max": max(values),
        "min": min(values),
        "count": len(values),
        "top_3_concentration": top_3_percentage,
        "is_concentrated": top_3_percentage > 70,  # Top 3 account for >70%
        "percentages": percentages
    }


def suggest_alternative_views(chart_type: str, num_rows: int, num_columns: int) -> List[Dict[str, str]]:
    """
    Suggest alternative visualization options.
    
    Args:
        chart_type: Primary chart type selected
        num_rows: Number of data rows
        num_columns: Number of columns
        
    Returns:
        List of alternative view suggestions
    """
    alternatives = []
    
    # Always offer table as an alternative
    if chart_type != "table":
        alternatives.append({
            "type": "table",
            "description": "View as detailed data table"
        })
    
    # Specific alternatives based on primary chart
    if chart_type == "bar_chart":
        if num_rows <= 8:
            alternatives.append({
                "type": "pie_chart",
                "description": "Show as percentage breakdown"
            })
        alternatives.append({
            "type": "horizontal_bar_chart",
            "description": "Horizontal orientation for better label readability"
        })
    
    elif chart_type == "pie_chart":
        alternatives.append({
            "type": "bar_chart",
            "description": "Show as bar chart for easier comparison"
        })
        alternatives.append({
            "type": "donut_chart",
            "description": "Donut chart with center space for totals"
        })
    
    elif chart_type == "line_chart":
        alternatives.append({
            "type": "area_chart",
            "description": "Area chart to emphasize volume"
        })
        alternatives.append({
            "type": "bar_chart",
            "description": "Bar chart for period comparison"
        })
    
    return alternatives

