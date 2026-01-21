/**
 * Universal visualization transformer
 * Converts various backend visualization formats to a canonical format for frontend consumption
 */

export interface TransformedVisualization {
  chartType: string;
  chartData: any[];
  dataKeys: Array<{ key: string; name: string; stroke?: string; fill?: string; strokeWidth?: number }>;
  title: string;
  config: any;
  xAxisLabel?: string;
  yAxisLabel?: string;
  referenceLines?: Array<{
    type: 'horizontal' | 'vertical';
    value: number;
    label?: string;
    stroke?: string;
    strokeDasharray?: string;
    strokeWidth?: number;
  }>;
  gradients?: Array<{
    id: string;
    type: 'linear' | 'radial';
    x1?: string;
    y1?: string;
    x2?: string;
    y2?: string;
    stops: Array<{
      offset: string;
      stopColor: string;
      stopOpacity: number;
    }>;
  }>;
  alternativeViews?: Array<{
    type: string;
    description: string;
  }>;
}

/**
 * Transforms visualization data from backend format to canonical frontend format
 * Handles multiple backend formats:
 * - Supervisor message format: visualization.chart.chart_data
 * - v2 format: visualization.visualization.chart_data
 * - v1 format: visualization.chart_data
 * - Legacy format: visualization.data
 */
export function transformVisualization(viz: any): TransformedVisualization {
  if (!viz) {
    return {
      chartType: 'default_bar',
      chartData: [],
      dataKeys: [],
      title: '',
      config: {}
    };
  }

  // Extract chart data from various possible locations
  let chartData: any[] = [];
  let chartType = 'default_bar';
  let title = '';
  let dataKeys: Array<{ key: string; name: string; stroke?: string; fill?: string; strokeWidth?: number }> = [];
  let config: any = {};
  let xAxisLabel: string | undefined;
  let yAxisLabel: string | undefined;
  let referenceLines: any[] | undefined;
  let gradients: any[] | undefined;
  let alternativeViews: any[] | undefined;

  // Try format: visualization.chart.chart_data (from supervisor_message events)
  if (viz.chart?.chart_data) {
    const chartDataObj = viz.chart.chart_data;
    chartType = viz.chart.type || chartType;
    title = viz.chart.title || title;
    chartData = chartDataObj.data || [];
    dataKeys = chartDataObj.dataKeys || [];
    config = viz.chart.config || {};
    xAxisLabel = chartDataObj.xAxisLabel;
    yAxisLabel = chartDataObj.yAxisLabel;
    referenceLines = viz.chart.referenceLines;
    gradients = viz.chart.gradients;
    alternativeViews = viz.chart.alternative_views;
  }
  // Try v2 format: visualization.visualization.chart_data
  else if (viz.visualization?.chart_data) {
    const chartDataObj = viz.visualization.chart_data;
    chartType = viz.visualization.type || chartType;
    title = viz.visualization.title || title;
    chartData = chartDataObj.data || [];
    dataKeys = chartDataObj.dataKeys || [];
    config = viz.visualization.config || {};
    xAxisLabel = chartDataObj.xAxisLabel;
    yAxisLabel = chartDataObj.yAxisLabel;
    referenceLines = viz.visualization.referenceLines;
    gradients = viz.visualization.gradients;
    alternativeViews = viz.visualization.alternative_views;
  }
  // Try direct chart_data
  else if (viz.chart_data) {
    chartData = viz.chart_data.data || [];
    dataKeys = viz.chart_data.dataKeys || [];
    chartType = viz.type || chartType;
    title = viz.title || title;
    config = viz.config || {};
    xAxisLabel = viz.chart_data.xAxisLabel;
    yAxisLabel = viz.chart_data.yAxisLabel;
    referenceLines = viz.referenceLines;
    gradients = viz.gradients;
    alternativeViews = viz.alternative_views;
  }
  // Try legacy format: data property
  else if (viz.data) {
    chartData = Array.isArray(viz.data) ? viz.data : [];
    chartType = viz.type || chartType;
    title = viz.title || title;
    config = viz.config || {};
    
    // Try to extract dataKeys from first data item
    if (chartData.length > 0 && chartData[0]) {
      dataKeys = Object.keys(chartData[0])
        .filter(key => key !== 'name' && typeof chartData[0][key] === 'number')
        .map((key) => ({
          key,
          name: key.charAt(0).toUpperCase() + key.slice(1).replace(/_/g, ' ')
        }));
    }
  }

  return {
    chartType,
    chartData,
    dataKeys,
    title,
    config,
    xAxisLabel,
    yAxisLabel,
    referenceLines,
    gradients,
    alternativeViews
  };
}

