"""
Financial Data Heuristics Layer

Pre-processes SQL query results with financial-specific analysis to provide
context for visualization generation. Performs data type detection, statistical
analysis, financial metrics calculation, and chart type recommendations.

Uses pandas for efficient vectorized operations on large datasets.
"""

import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from decimal import Decimal

import pandas as pd
import numpy as np
from scipy import stats

logger = logging.getLogger(__name__)

# Try to import pandas-ta for advanced financial indicators
try:
    import pandas_ta as ta
    HAS_PANDAS_TA = True
except ImportError:
    HAS_PANDAS_TA = False
    logger.warning("pandas-ta not available, advanced financial indicators disabled")


class FinancialDataHeuristics:
    """
    Analyzes SQL query results with financial-specific heuristics.
    
    Performs data type detection, statistical analysis, financial metrics
    calculation, time series analysis, and chart type recommendations.
    Uses pandas DataFrame for efficient vectorized operations.
    
    Usage:
        heuristics = FinancialDataHeuristics(rows, sql_query)
        analysis = heuristics.analyze()
        context_string = heuristics.format_for_claude()
    """
    
    def __init__(self, rows: List[Dict[str, Any]], sql_query: str = ""):
        """
        Initialize heuristics analyzer.
        
        Args:
            rows: List of dictionaries representing query results
            sql_query: Original SQL query (for context)
        """
        self.rows = rows
        self.sql_query = sql_query.lower() if sql_query else ""
        
        # Convert to DataFrame immediately for pandas operations
        if rows:
            self.df = pd.DataFrame(rows)
            self.columns = list(self.df.columns)
            self.row_count = len(self.df)
            self.column_count = len(self.df.columns)
        else:
            self.df = pd.DataFrame()
            self.columns = []
            self.row_count = 0
            self.column_count = 0
        
        # Analyzed metadata
        self.column_types: Dict[str, str] = {}
        self.numeric_columns: List[str] = []
        self.date_columns: List[str] = []
        self.categorical_columns: List[str] = []
        self.statistics: Dict[str, Dict[str, Any]] = {}
        self.financial_metrics: Dict[str, Dict[str, Any]] = {}
        self.analysis_granularity: str = "unknown"  # daily, weekly, monthly, etc.
        
    def analyze(self) -> Dict[str, Any]:
        """
        Perform complete financial heuristic analysis.
        
        Returns:
            Dictionary containing all pre-computed analysis
        """
        logger.info(f"Starting financial heuristics for {self.row_count} rows, {self.column_count} columns")
        
        if self.df.empty:
            return self._empty_analysis()
        
        # Step 1: Detect and convert column types
        self._detect_and_convert_types()
        
        # Step 2: Calculate basic statistics
        self._calculate_statistics()
        
        # Step 3: Calculate financial metrics (growth, volatility, trends)
        self._calculate_financial_metrics()
        
        # Step 4: Suggest chart type
        chart_suggestion = self._suggest_chart_type()
        
        # Step 5: Identify potential KPIs
        kpi_suggestions = self._suggest_kpis()
        
        # Step 6: Detect patterns and anomalies
        patterns = self._detect_patterns()
        
        # Step 7: Build analysis result
        analysis = {
            "data_shape": {
                "rows": self.row_count,
                "columns": self.column_count,
                "column_names": self.columns,
                "is_time_series": bool(self.date_columns and self.numeric_columns),
                "granularity": self.analysis_granularity
            },
            "column_types": self.column_types,
            "numeric_columns": self.numeric_columns,
            "date_columns": self.date_columns,
            "categorical_columns": self.categorical_columns,
            "statistics": self.statistics,
            "financial_metrics": self.financial_metrics,
            "chart_suggestion": chart_suggestion,
            "kpi_suggestions": kpi_suggestions,
            "patterns": patterns,
            "query_context": self._extract_query_context()
        }
        
        logger.info(f"Financial heuristics complete: chart={chart_suggestion['type']}, kpis={len(kpi_suggestions)}")
        return analysis
    
    def export_analysis(self) -> Dict[str, Any]:
        """
        Export analysis as structured dictionary (for programmatic use).
        
        This is an alias for analyze() that makes the intent clear when
        using the analysis programmatically (e.g., for APIs, testing).
        
        Returns:
            Dictionary containing complete financial analysis
        """
        return self.analyze()
    
    def _detect_and_convert_types(self):
        """Detect and convert column types using pandas."""
        for col in self.columns:
            # Try to infer better types
            original_dtype = self.df[col].dtype
            
            # Attempt datetime conversion for date columns
            if original_dtype == 'object':
                # Check if it looks like a date
                sample = self.df[col].dropna().iloc[0] if not self.df[col].dropna().empty else None
                if sample and self._looks_like_date(col, sample):
                    try:
                        self.df[col] = pd.to_datetime(self.df[col], errors='coerce')
                        self.column_types[col] = "date"
                        self.date_columns.append(col)
                        continue
                    except:
                        pass
            
            # Classify based on dtype
            if pd.api.types.is_numeric_dtype(self.df[col]):
                self.column_types[col] = "numeric"
                self.numeric_columns.append(col)
            elif pd.api.types.is_datetime64_any_dtype(self.df[col]):
                self.column_types[col] = "date"
                self.date_columns.append(col)
            elif original_dtype == 'object':
                # Check if categorical (limited unique values)
                unique_count = self.df[col].nunique()
                if unique_count <= min(10, self.row_count * 0.5):
                    self.column_types[col] = "categorical"
                    self.categorical_columns.append(col)
                else:
                    self.column_types[col] = "text"
            else:
                self.column_types[col] = "text"
        
        # Infer time series granularity if date column exists
        if self.date_columns and len(self.df) >= 2:
            try:
                date_col = self.date_columns[0]
                sorted_dates = self.df[date_col].sort_values().dropna()
                if len(sorted_dates) >= 2:
                    freq = pd.infer_freq(sorted_dates)
                    if freq:
                        self.analysis_granularity = freq
                    else:
                        # Fallback: calculate average difference
                        diff = sorted_dates.diff().median()
                        if diff:
                            days = diff.days if hasattr(diff, 'days') else 0
                            if days <= 1:
                                self.analysis_granularity = "daily"
                            elif days <= 7:
                                self.analysis_granularity = "weekly"
                            elif days <= 31:
                                self.analysis_granularity = "monthly"
                            else:
                                self.analysis_granularity = "irregular"
            except Exception as e:
                logger.debug(f"Could not infer time series granularity: {e}")
                self.analysis_granularity = "irregular"
    
    def _looks_like_date(self, col_name: str, sample_value: Any) -> bool:
        """Check if column looks like a date based on name and value."""
        date_keywords = ['date', 'time', 'day', 'week', 'month', 'year', 'period', 'timestamp']
        col_lower = col_name.lower()
        
        # Check column name
        if any(keyword in col_lower for keyword in date_keywords):
            return True
        
        # Check sample value format
        if isinstance(sample_value, str):
            # Common date patterns
            import re
            date_patterns = [
                r'\d{4}-\d{2}-\d{2}',  # 2025-11-14
                r'\d{2}/\d{2}/\d{4}',  # 11/14/2025
                r'\d{4}/\d{2}/\d{2}',  # 2025/11/14
            ]
            return any(re.search(pattern, sample_value) for pattern in date_patterns)
        
        return False
    
    def _calculate_statistics(self):
        """Calculate statistics for numeric columns using pandas."""
        if not self.numeric_columns:
            return
        
        # Use pandas describe() for comprehensive stats
        numeric_df = self.df[self.numeric_columns]
        
        for col in self.numeric_columns:
            series = numeric_df[col].dropna()
            
            if len(series) == 0:
                continue
            
            self.statistics[col] = {
                "count": int(series.count()),
                "sum": float(series.sum()),
                "mean": float(series.mean()),
                "median": float(series.median()),
                "std": float(series.std()) if len(series) > 1 else 0.0,
                "min": float(series.min()),
                "max": float(series.max()),
                "range": float(series.max() - series.min()),
                "q25": float(series.quantile(0.25)),
                "q75": float(series.quantile(0.75))
            }
            
            # Calculate basic trend (first to last)
            if len(series) >= 2:
                first_val = float(series.iloc[0])
                last_val = float(series.iloc[-1])
                if first_val != 0:
                    percent_change = ((last_val - first_val) / abs(first_val)) * 100
                    self.statistics[col]["trend"] = f"{percent_change:+.1f}%"
                else:
                    self.statistics[col]["trend"] = None
    
    def _calculate_financial_metrics(self):
        """Calculate financial-specific metrics: growth rates, volatility, moving averages."""
        if not self.numeric_columns:
            return
        
        # Sort by date if available for time series analysis
        df_sorted = self.df.copy()
        if self.date_columns:
            df_sorted = df_sorted.sort_values(by=self.date_columns[0])
        
        for col in self.numeric_columns:
            series = df_sorted[col].dropna()
            
            if len(series) < 2:
                continue
            
            metrics = {}
            
            # Growth rate (period over period)
            pct_change = series.pct_change() * 100
            metrics["avg_growth_rate"] = float(pct_change.mean()) if not pct_change.empty else 0.0
            metrics["growth_volatility"] = float(pct_change.std()) if len(pct_change) > 1 else 0.0
            
            # Moving averages (if enough data points)
            if len(series) >= 3:
                metrics["ma_3"] = float(series.rolling(window=3, min_periods=1).mean().iloc[-1])
            if len(series) >= 7:
                metrics["ma_7"] = float(series.rolling(window=7, min_periods=1).mean().iloc[-1])
            
            # Volatility (coefficient of variation)
            mean_val = series.mean()
            if mean_val != 0:
                cv = (series.std() / abs(mean_val)) * 100
                metrics["volatility_cv"] = float(cv)
                metrics["volatility_level"] = self._classify_volatility(cv)
            
            # Trend detection
            if len(series) >= 3:
                # Simple linear trend using numpy polyfit
                x = np.arange(len(series))
                y = series.values
                try:
                    slope, _ = np.polyfit(x, y, 1)
                    metrics["trend_direction"] = "INCREASING" if slope > 0 else "DECREASING" if slope < 0 else "FLAT"
                    metrics["trend_slope"] = float(slope)
                except:
                    metrics["trend_direction"] = "UNKNOWN"
            
            # Anomaly detection using z-scores
            if len(series) >= 3:
                z_scores = np.abs(stats.zscore(series))
                anomaly_indices = np.where(z_scores > 2)[0]
                metrics["anomaly_count"] = int(len(anomaly_indices))
                metrics["has_anomalies"] = len(anomaly_indices) > 0
            
            self.financial_metrics[col] = metrics
    
    def _classify_volatility(self, cv: float) -> str:
        """Classify volatility level based on coefficient of variation."""
        if cv < 10:
            return "LOW"
        elif cv < 30:
            return "MODERATE"
        else:
            return "HIGH"
    
    def _suggest_chart_type(self) -> Dict[str, Any]:
        """
        Suggest a chart type based on data structure analysis.
        
        These are suggestions based on common patterns - the agent should use
        judgment to determine the best visualization for the specific data and use case.
        """
        # Suggestion 1: Time series data often benefits from line/area charts
        if self.date_columns and self.numeric_columns:
            return {
                "type": "line",
                "reasoning": f"Time series data detected with date column ({self.date_columns[0]}) and {len(self.numeric_columns)} metric(s). Line chart often effective for showing trends over time, but consider area chart for volume emphasis or other types based on specific goals.",
                "xKey": self.date_columns[0],
                "yKeys": self.numeric_columns[:3],  # Top 3 numeric columns
                "confidence": "high"
            }
        
        # Suggestion 2: Categorical data often works well with bar charts
        if self.categorical_columns and self.numeric_columns:
            return {
                "type": "bar",
                "reasoning": f"Categorical data detected with {self.categorical_columns[0]} and {len(self.numeric_columns)} metric(s). Bar chart often effective for comparisons, but consider horizontal bars for long labels, pie chart for proportions, or other types based on visualization goals.",
                "xKey": self.categorical_columns[0],
                "yKeys": self.numeric_columns[:3],
                "confidence": "high"
            }
        
        # Suggestion 3: Multiple metrics may benefit from grouped or multi-series charts
        if len(self.numeric_columns) >= 2:
            return {
                "type": "line",
                "reasoning": f"Multiple metrics detected ({len(self.numeric_columns)}). Consider line chart for trends, grouped bar for side-by-side comparison, or other types based on relationships and visualization goals.",
                "xKey": self.columns[0],
                "yKeys": self.numeric_columns,
                "confidence": "medium"
            }
        
        # Suggestion 4: Single data point might be best as KPI or simple chart
        if len(self.numeric_columns) == 1 and self.row_count == 1:
            return {
                "type": "kpi",
                "reasoning": "Single metric with one data point detected. KPI display often appropriate, but consider if a simple chart would add value based on context.",
                "xKey": None,
                "yKeys": self.numeric_columns,
                "confidence": "high"
            }
        
        # Default suggestion: Bar chart as general-purpose option
        return {
            "type": "bar",
            "reasoning": "General data structure detected. Bar chart suggested as general-purpose option, but analyze data characteristics and visualization goals to determine the best chart type.",
            "xKey": self.columns[0] if self.columns else None,
            "yKeys": self.numeric_columns[:3] if self.numeric_columns else [],
            "confidence": "low"
        }
    
    def _suggest_kpis(self) -> List[Dict[str, Any]]:
        """Suggest potential KPIs based on financial data."""
        kpis = []
        
        for col in self.numeric_columns[:4]:  # Max 4 KPIs
            stats_data = self.statistics.get(col, {})
            financial_data = self.financial_metrics.get(col, {})
            
            if not stats_data:
                continue
            
            # Determine icon based on column name
            icon = self._suggest_icon(col)
            
            # Choose appropriate value (sum for revenue/cost, mean for rates/percentages)
            col_lower = col.lower()
            if any(word in col_lower for word in ['revenue', 'sales', 'cost', 'income', 'amount']):
                value = stats_data["sum"]
            else:
                value = stats_data["mean"]
            
            # Format value
            formatted_value = self._format_financial_number(value, col)
            
            kpi = {
                "column": col,
                "label": col.replace('_', ' ').title(),
                "value": formatted_value,
                "raw_value": value,
                "icon": icon,
                "trend": stats_data.get("trend"),
                "volatility": financial_data.get("volatility_level", "UNKNOWN"),
                "semantic_role": self._infer_semantic_role(col)
            }
            kpis.append(kpi)
        
        return kpis
    
    def _suggest_icon(self, column_name: str) -> str:
        """Suggest an appropriate icon based on column name."""
        col_lower = column_name.lower()
        
        if any(word in col_lower for word in ['revenue', 'sales', 'income', 'amount', 'cost', 'price', 'payment']):
            return "dollar-sign"
        elif any(word in col_lower for word in ['user', 'customer', 'client', 'account', 'subscriber']):
            return "users"
        elif any(word in col_lower for word in ['percent', 'rate', '%', 'ratio']):
            return "percent"
        elif any(word in col_lower for word in ['count', 'total', 'number', 'quantity']):
            return "chart-bar"
        elif any(word in col_lower for word in ['growth', 'increase', 'gain']):
            return "trending-up"
        elif any(word in col_lower for word in ['decline', 'decrease', 'loss']):
            return "trending-down"
        else:
            return "chart-bar"
    
    def _infer_semantic_role(self, column_name: str) -> str:
        """
        Infer the semantic role of a financial column.
        
        Returns: revenue, cost, margin, user_volume, or general
        """
        col_lower = column_name.lower()
        
        if any(word in col_lower for word in ['revenue', 'sales', 'income', 'proceeds']):
            return "revenue"
        elif any(word in col_lower for word in ['cost', 'expense', 'spend', 'expenditure']):
            return "cost"
        elif any(word in col_lower for word in ['margin', 'profit', 'earnings', 'ebitda']):
            return "margin"
        elif any(word in col_lower for word in ['user', 'customer', 'signup', 'subscriber', 'account']):
            return "user_volume"
        elif any(word in col_lower for word in ['transaction', 'order', 'purchase']):
            return "transaction_volume"
        else:
            return "general"
    
    def _format_financial_number(self, value: float, column_name: str = "") -> str:
        """Format number with appropriate suffix (K/M/B) and currency symbol."""
        abs_value = abs(value)
        col_lower = column_name.lower() if column_name else ""
        
        # Check if it's a percentage/rate
        is_percentage = any(word in col_lower for word in ['percent', 'rate', 'ratio', '%'])
        
        # Check if it's currency
        is_currency = any(word in col_lower for word in ['revenue', 'sales', 'cost', 'income', 'price', 'amount', 'payment'])
        
        if is_percentage:
            return f"{value:.1f}%"
        
        prefix = "$" if is_currency else ""
        
        if abs_value >= 1_000_000_000:
            return f"{prefix}{value / 1_000_000_000:.1f}B"
        elif abs_value >= 1_000_000:
            return f"{prefix}{value / 1_000_000:.1f}M"
        elif abs_value >= 1_000:
            return f"{prefix}{value / 1_000:.1f}K"
        else:
            return f"{prefix}{value:.0f}"
    
    def _detect_patterns(self) -> Dict[str, Any]:
        """Detect patterns in financial data."""
        patterns = {
            "has_time_series": bool(self.date_columns and self.numeric_columns),
            "has_multiple_metrics": len(self.numeric_columns) > 1,
            "anomalies": [],
            "trends": {}
        }
        
        # Detect anomalies using z-scores
        for col in self.numeric_columns:
            series = self.df[col].dropna()
            
            if len(series) < 3:
                continue
            
            try:
                z_scores = np.abs(stats.zscore(series))
                anomaly_mask = z_scores > 2
                
                if anomaly_mask.any():
                    anomaly_indices = np.where(anomaly_mask)[0]
                    for idx in anomaly_indices:
                        anomaly = {
                            "column": col,
                            "row": int(idx),
                            "value": float(series.iloc[idx]),
                            "z_score": float(z_scores[idx]),
                            "deviation_percent": float((z_scores[idx] * series.std() / series.mean()) * 100) if series.mean() != 0 else 0
                        }
                        # Add date if available
                        if self.date_columns and len(self.df) > idx:
                            try:
                                date_value = self.df[self.date_columns[0]].iloc[idx]
                                anomaly["date"] = str(date_value)[:10]  # Format: YYYY-MM-DD
                            except:
                                pass
                        patterns["anomalies"].append(anomaly)
            except:
                pass
            
            # Add trend info
            if col in self.financial_metrics:
                patterns["trends"][col] = self.financial_metrics[col].get("trend_direction", "UNKNOWN")
        
        return patterns
    
    def _extract_query_context(self) -> Dict[str, Any]:
        """Extract context from SQL query."""
        context = {
            "has_aggregation": any(word in self.sql_query for word in ['sum', 'count', 'avg', 'max', 'min']),
            "has_grouping": 'group by' in self.sql_query,
            "has_time_filter": any(word in self.sql_query for word in ['date', 'week', 'month', 'year']),
            "has_join": 'join' in self.sql_query,
            "query_type": self._infer_query_type()
        }
        return context
    
    def _infer_query_type(self) -> str:
        """Infer the type of financial query."""
        if 'revenue' in self.sql_query or 'sales' in self.sql_query:
            return "revenue_analysis"
        elif 'cost' in self.sql_query or 'expense' in self.sql_query:
            return "cost_analysis"
        elif 'profit' in self.sql_query or 'margin' in self.sql_query:
            return "profitability_analysis"
        elif 'customer' in self.sql_query or 'user' in self.sql_query:
            return "customer_analysis"
        elif 'transaction' in self.sql_query or 'payment' in self.sql_query:
            return "transaction_analysis"
        else:
            return "general_analysis"
    
    def _empty_analysis(self) -> Dict[str, Any]:
        """Return empty analysis structure."""
        return {
            "data_shape": {"rows": 0, "columns": 0, "column_names": [], "is_time_series": False, "granularity": "unknown"},
            "column_types": {},
            "numeric_columns": [],
            "date_columns": [],
            "categorical_columns": [],
            "statistics": {},
            "financial_metrics": {},
            "chart_suggestion": {"type": "kpi", "reasoning": "No data", "xKey": None, "yKeys": [], "confidence": "none"},
            "kpi_suggestions": [],
            "patterns": {"has_time_series": False, "has_multiple_metrics": False, "anomalies": [], "trends": {}},
            "query_context": {}
        }
    
    def format_for_claude(self) -> str:
        """
        Format financial heuristics analysis into a text block for Claude.
        
        Returns:
            Formatted string to append to user message
        """
        analysis = self.analyze()
        
        lines = []
        lines.append("\n=== Pre-Computed Financial Analysis (Heuristics Layer) ===")
        
        # Data shape
        data_shape = analysis['data_shape']
        lines.append(f"\nData Shape: {data_shape['rows']} rows × {data_shape['columns']} columns")
        if data_shape['is_time_series']:
            granularity = data_shape.get('granularity', 'unknown')
            lines.append(f"Type: TIME SERIES (financial, granularity: {granularity})")
        lines.append(f"Columns: {', '.join(data_shape['column_names'])}")
        
        # Column types
        lines.append("\nColumn Classification:")
        for col, col_type in analysis['column_types'].items():
            lines.append(f"  • {col}: {col_type}")
        
        # Financial metrics (key insights)
        if analysis['financial_metrics']:
            lines.append("\nFinancial Metrics:")
            for col, metrics in analysis['financial_metrics'].items():
                lines.append(f"\n  {col.replace('_', ' ').title()}:")
                
                # Add statistics
                if col in analysis['statistics']:
                    stats_data = analysis['statistics'][col]
                    formatted_sum = self._format_financial_number(stats_data['sum'], col)
                    formatted_mean = self._format_financial_number(stats_data['mean'], col)
                    lines.append(f"    Total: {formatted_sum} | Average: {formatted_mean}")
                    
                    if stats_data.get('trend'):
                        lines.append(f"    Period Change: {stats_data['trend']}")
                
                # Add financial metrics
                if 'avg_growth_rate' in metrics:
                    lines.append(f"    Avg Growth Rate: {metrics['avg_growth_rate']:.1f}%")
                
                if 'volatility_level' in metrics:
                    lines.append(f"    Volatility: {metrics['volatility_level']}")
                
                if 'trend_direction' in metrics:
                    lines.append(f"    Trend: {metrics['trend_direction']}")
                
                if 'ma_7' in metrics:
                    formatted_ma = self._format_financial_number(metrics['ma_7'], col)
                    lines.append(f"    7-Period Moving Avg: {formatted_ma}")
        
        # Chart recommendation
        chart = analysis['chart_suggestion']
        lines.append(f"\nRecommended Chart: {chart['type'].upper()} (confidence: {chart.get('confidence', 'medium')})")
        lines.append(f"Reasoning: {chart['reasoning']}")
        if chart.get('xKey'):
            lines.append(f"Axes: X={chart['xKey']}, Y={', '.join(chart.get('yKeys', []))}")
        
        # KPI suggestions
        if analysis['kpi_suggestions']:
            lines.append("\nSuggested KPIs:")
            for kpi in analysis['kpi_suggestions']:
                trend_str = f" ({kpi['trend']})" if kpi.get('trend') else ""
                vol_str = f" | Volatility: {kpi.get('volatility', 'N/A')}"
                role_str = f" | Role: {kpi.get('semantic_role', 'general')}"
                lines.append(f"  • {kpi['label']}: {kpi['value']}{trend_str}{vol_str}{role_str} [icon: {kpi['icon']}]")
        
        # Patterns and anomalies
        patterns = analysis['patterns']
        if patterns['anomalies']:
            lines.append(f"\nAnomalies Detected: {len(patterns['anomalies'])} unusual data point(s)")
            for anomaly in patterns['anomalies'][:3]:  # Show top 3
                date_str = f" on {anomaly['date']}" if 'date' in anomaly else ""
                lines.append(f"  ⚠ {anomaly['column']} at row {anomaly['row']}{date_str}: {self._format_financial_number(anomaly['value'], anomaly['column'])} (z-score: {anomaly['z_score']:.1f})")
        
        if patterns['trends']:
            lines.append("\nTrend Analysis:")
            for col, trend in patterns['trends'].items():
                lines.append(f"  • {col}: {trend}")
        
        # Query context
        query_ctx = analysis['query_context']
        if query_ctx.get('query_type'):
            lines.append(f"\nQuery Type: {query_ctx['query_type'].replace('_', ' ').title()}")
        
        lines.append("\n=== End Financial Heuristics ===\n")
        
        return '\n'.join(lines)


def analyze_data(rows: List[Dict[str, Any]], sql_query: str = "") -> str:
    """
    Convenience function to analyze financial data and return formatted context.
    
    Args:
        rows: Query results as list of dictionaries
        sql_query: Original SQL query
        
    Returns:
        Formatted financial heuristics context string
    """
    heuristics = FinancialDataHeuristics(rows, sql_query)
    return heuristics.format_for_claude()
