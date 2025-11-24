"""
Pydantic Schema for Visualization Output

Defines the structured output schema for the Visualization Agent using Pydantic
models. Ensures type safety and validation of agent responses. The schema
matches the JSON format expected by the React frontend.
"""
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


class KPI(BaseModel):
    """
    Individual KPI (Key Performance Indicator) card.
    
    Represents a single metric displayed as a KPI card in the UI.
    """
    label: str
    value: str
    icon: str
    trend: Optional[str] = None


class ChartDataset(BaseModel):
    """Chart.js dataset"""
    label: str
    data: List[float]
    borderColor: Optional[str] = None
    backgroundColor: Optional[str] = None
    fill: Optional[bool] = None
    tension: Optional[float] = None
    pointRadius: Optional[int] = None
    pointHoverRadius: Optional[int] = None
    pointBackgroundColor: Optional[str] = None
    pointBorderColor: Optional[str] = None
    pointBorderWidth: Optional[int] = None


class ChartData(BaseModel):
    """Chart.js data structure"""
    labels: List[str]
    datasets: List[Dict[str, Any]]  # Flexible for different chart types


class ChartConfig(BaseModel):
    """Chart.js configuration"""
    responsive: bool = True
    maintainAspectRatio: bool = False
    interaction: Optional[Dict[str, Any]] = None
    scales: Optional[Dict[str, Any]] = None
    plugins: Optional[Dict[str, Any]] = None


class AlternativeView(BaseModel):
    """Alternative visualization option"""
    type: str
    description: str


class Visualization(BaseModel):
    """Visualization specification"""
    type: str = Field(description="Chart type: line_chart, bar_chart, pie_chart, scatter_plot, or table")
    title: str
    chart_data: Dict[str, Any]
    config: Dict[str, Any]
    alternative_views: List[AlternativeView] = []


class Recommendation(BaseModel):
    """Business recommendation"""
    category: str
    text: str
    color: str


class Insights(BaseModel):
    """Business insights"""
    key_findings: List[str]
    recommendations: List[Recommendation]


class DataInfo(BaseModel):
    """Data information"""
    columns: List[str]
    rows: List[Dict[str, Any]]


class VisualizationOutput(BaseModel):
    """
    Complete visualization output structure.
    
    Root model for all visualization responses. Contains status, KPIs,
    original data, visualization specification, insights, and metadata.
    Matches the JSON format expected by the React frontend.
    """
    status: str = "complete"
    kpis: List[KPI]
    data: DataInfo
    visualization: Visualization
    insights: Insights
    metadata: Dict[str, Any]

