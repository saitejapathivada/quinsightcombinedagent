import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, ComposedChart, Line, AreaChart, Area, LabelList, LineChart, ScatterChart, Scatter, ZAxis, Legend } from "recharts";
import { formatCurrency, formatNumber, createCurrencyAxisFormatter, createNumberAxisFormatter } from "./utils/formatters";

interface ConversationVisualizationProps {
  query: string;
  data: any;
}

// Color scheme matching the reference image - using CSS variables
// Available for future use when API doesn't provide colors
// @ts-expect-error - This constant is kept for future use
const CHART_COLORS = [
  '#8B5CF6',  // Purple - Primary color from reference
  '#22D3EE',  // Cyan - Secondary color from reference
  '#3B82F6',  // Blue 
  '#EC4899',  // Pink
  '#10B981',  // Green
];

// Area chart specific colors for timeseries
const AREA_COLORS = {
  primary: '#3B82F6',    // Beautiful blue for timeseries
  secondary: '#F59E0B',  // Warm orange for timeseries  
  tertiary: '#10B981',   // Green for timeseries
  purple: '#8B5CF6',     // Purple for timeseries
  cyan: '#22D3EE',       // Cyan for timeseries
};

// Combo chart color palettes for different chart combinations
const COMBO_COLORS = {
  // Palette 1: Blue area + Orange line (for Inquiries + RPI)
  palette1: {
    area: '#3B82F6',      // Blue
    line: '#F59E0B',      // Orange
    areaGradient: 'url(#areaBlueCombo1)',
    lineStroke: '#F59E0B'
  },
  // Palette 2: Green area + Purple line (for Revenue + RPI)
  palette2: {
    area: '#10B981',      // Green
    line: '#8B5CF6',      // Purple  
    areaGradient: 'url(#areaGreenCombo2)',
    lineStroke: '#8B5CF6'
  }
};

// Gradient definitions for charts
const CHART_GRADIENT_DEFINITIONS = (
  <defs>
    {/* Area chart gradients for timeseries */}
    <linearGradient id="areaBlue" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={AREA_COLORS.primary} stopOpacity={0.3} />
      <stop offset="100%" stopColor={AREA_COLORS.primary} stopOpacity={0.05} />
    </linearGradient>
    
    <linearGradient id="areaOrange" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={AREA_COLORS.secondary} stopOpacity={0.3} />
      <stop offset="100%" stopColor={AREA_COLORS.secondary} stopOpacity={0.05} />
    </linearGradient>
    
    <linearGradient id="areaGreen" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={AREA_COLORS.tertiary} stopOpacity={0.3} />
      <stop offset="100%" stopColor={AREA_COLORS.tertiary} stopOpacity={0.05} />
    </linearGradient>
    
    <linearGradient id="areaPurple" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={AREA_COLORS.purple} stopOpacity={0.3} />
      <stop offset="100%" stopColor={AREA_COLORS.purple} stopOpacity={0.05} />
    </linearGradient>
    
    <linearGradient id="areaCyan" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={AREA_COLORS.cyan} stopOpacity={0.3} />
      <stop offset="100%" stopColor={AREA_COLORS.cyan} stopOpacity={0.05} />
    </linearGradient>

    {/* Combo chart gradients for different palettes */}
    <linearGradient id="areaBlueCombo1" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={COMBO_COLORS.palette1.area} stopOpacity={0.4} />
      <stop offset="100%" stopColor={COMBO_COLORS.palette1.area} stopOpacity={0.06} />
    </linearGradient>
    
    <linearGradient id="areaGreenCombo2" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stopColor={COMBO_COLORS.palette2.area} stopOpacity={0.4} />
      <stop offset="100%" stopColor={COMBO_COLORS.palette2.area} stopOpacity={0.06} />
    </linearGradient>

    {/* Vertical bar chart gradients - enhanced with transparency like area charts */}
    <linearGradient id="purpleBarGradient" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stopColor="#8B5CF6" stopOpacity={0.6} />
      <stop offset="50%" stopColor="#A78BFA" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#C4B5FD" stopOpacity={0.9} />
    </linearGradient>
    <linearGradient id="cyanBarGradient" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stopColor="#22D3EE" stopOpacity={0.6} />
      <stop offset="50%" stopColor="#67E8F9" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#A5F3FC" stopOpacity={0.9} />
    </linearGradient>
    <linearGradient id="blueBarGradient" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stopColor="#3B82F6" stopOpacity={0.6} />
      <stop offset="50%" stopColor="#60A5FA" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#93C5FD" stopOpacity={0.9} />
    </linearGradient>
    <linearGradient id="pinkBarGradient" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stopColor="#EC4899" stopOpacity={0.6} />
      <stop offset="50%" stopColor="#F472B6" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#F9A8D4" stopOpacity={0.9} />
    </linearGradient>
    <linearGradient id="greenBarGradient" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0%" stopColor="#10B981" stopOpacity={0.6} />
      <stop offset="50%" stopColor="#34D399" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#6EE7B7" stopOpacity={0.9} />
    </linearGradient>

    {/* Donut chart gradients - radial gradients for segments */}
    <radialGradient id="donutPurple" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stopColor="#C4B5FD" stopOpacity={0.9} />
      <stop offset="70%" stopColor="#A78BFA" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#8B5CF6" stopOpacity={0.7} />
    </radialGradient>
    <radialGradient id="donutCyan" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stopColor="#A5F3FC" stopOpacity={0.9} />
      <stop offset="70%" stopColor="#67E8F9" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#22D3EE" stopOpacity={0.7} />
    </radialGradient>
    <radialGradient id="donutBlue" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stopColor="#93C5FD" stopOpacity={0.9} />
      <stop offset="70%" stopColor="#60A5FA" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#3B82F6" stopOpacity={0.7} />
    </radialGradient>
    <radialGradient id="donutPink" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stopColor="#F9A8D4" stopOpacity={0.9} />
      <stop offset="70%" stopColor="#F472B6" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#EC4899" stopOpacity={0.7} />
    </radialGradient>
    <radialGradient id="donutGreen" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stopColor="#6EE7B7" stopOpacity={0.9} />
      <stop offset="70%" stopColor="#34D399" stopOpacity={0.8} />
      <stop offset="100%" stopColor="#10B981" stopOpacity={0.7} />
    </radialGradient>
  </defs>
);

const VERTICAL_BAR_GRADIENTS = [
  "url(#purpleBarGradient)",
  "url(#cyanBarGradient)", 
  "url(#blueBarGradient)",
  "url(#pinkBarGradient)",
  "url(#greenBarGradient)"
];

// Enhanced donut chart gradients with transparency and depth
const DONUT_GRADIENTS = [
  "url(#donutPurple)",
  "url(#donutCyan)",
  "url(#donutBlue)",
  "url(#donutPink)",
  "url(#donutGreen)"
];

// REMOVED: All mock data generation functions
// All data now comes from backend API via the data prop

// Helper function to calculate optimal x-axis angle based on data count
const getXAxisAngle = (dataCount: number): number => {
  if (dataCount <= 5) return 0;      // Horizontal for few items
  if (dataCount <= 10) return -30;   // Slight angle for medium count
  if (dataCount <= 15) return -45;   // More angle for more items
  return -60;                        // Maximum angle for many items
};

// Helper function to calculate x-axis height based on angle and label length
const getXAxisHeight = (dataCount: number, maxLabelLength: number = 10): number => {
  const angle = Math.abs(getXAxisAngle(dataCount));
  if (angle === 0) return 30;
  if (angle === 30) return 50;
  if (angle === 45) return 60;
  // For -60 degrees with long labels, need more height
  return Math.min(80, 60 + (maxLabelLength > 15 ? 20 : 0));
};

// Helper function to truncate long labels
const truncateLabel = (label: string, maxLength: number = 15): string => {
  if (!label || label.length <= maxLength) return label;
  return label.substring(0, maxLength - 2) + '...';
};

export function ConversationVisualization({ data }: ConversationVisualizationProps) {
  // Use API data from props - no mock data fallback
  // Data should come from API response with structure: { type, chartData, description }
  console.log('ConversationVisualization - Received data:', data);
  
  if (!data || !data.chartData || (Array.isArray(data.chartData) && data.chartData.length === 0)) {
    console.log('ConversationVisualization - No chart data available');
    return (
      <div className="bg-slate-900/50 border border-slate-700 rounded-lg p-6">
        <div className="text-center text-slate-400">
          No visualization data available. Waiting for API response...
        </div>
      </div>
    );
  }

  const type = data.type || 'default_bar';
  const chartData = data.chartData || [];
  const config = data.config || {};
  
  // Extract axis labels from config (new format: config.xAxis.label.value)
  const getXAxisLabel = () => {
    // Try new format first: config.xAxis.label.value
    if (config?.xAxis?.label?.value) {
      return config.xAxis.label.value;
    }
    // Fallback to old format: config.scales.x.title.text
    if (config?.scales?.x?.title?.text) {
      return config.scales.x.title.text;
    }
    return '';
  };
  
  const getYAxisLabel = () => {
    // Try new format first: config.yAxis.label.value
    if (config?.yAxis?.label?.value) {
      return config.yAxis.label.value;
    }
    // Fallback to old format: config.scales.y.title.text
    if (config?.scales?.y?.title?.text) {
      return config.scales.y.title.text;
    }
    return '';
  };
  
  // For combo charts with multiple Y-axes
  const getYAxisLabels = () => {
    // Check if we have left/right Y-axis labels
    if (config?.yAxis?.left?.label?.value || config?.yAxis?.right?.label?.value) {
      return {
        left: config.yAxis.left?.label?.value || '',
        right: config.yAxis.right?.label?.value || ''
      };
    }
    // Single Y-axis
    const yLabel = getYAxisLabel();
    return yLabel || '';
  };
  
  console.log('ConversationVisualization - Type:', type);
  console.log('ConversationVisualization - Chart data length:', chartData.length);
  console.log('ConversationVisualization - First data point:', chartData[0]);
  console.log('ConversationVisualization - Config:', config);
  console.log('ConversationVisualization - X-axis label:', getXAxisLabel());
  console.log('ConversationVisualization - Y-axis label:', getYAxisLabel());
  
  // Helper function to determine if a field should be formatted as currency
  const isCurrencyField = (fieldName: string): boolean => {
    const currencyFields = ['revenue', 'rpi', 'mediaMargin', 'cost', 'price', 'amount', 'total', 'value'];
    return currencyFields.some(field => fieldName.toLowerCase().includes(field));
  };
  
  // Determine visualization type based on query content
  const renderVisualization = () => {
    console.log('renderVisualization called - type:', type);
    // Handle line_chart and timeseries - render as area chart
    if (type === 'line_chart' || type === 'line' || type === 'timeseries' || type === 'revenue_timeseries' || type === 'area_chart' || type === 'area') {
      // Get the first data key (excluding 'name' and 'label')
      const dataKeys = chartData.length > 0 ? Object.keys(chartData[0]).filter(key => key !== 'name' && key !== 'label') : [];
      const firstDataKey = dataKeys[0] || 'value';
      
      console.log('Line chart rendering - Type:', type);
      console.log('Line chart rendering - Chart data:', chartData);
      console.log('Line chart rendering - Data keys:', dataKeys);
      console.log('Line chart rendering - First data key:', firstDataKey);
      
      // Determine if we should use currency or number formatter
      const useCurrency = isCurrencyField(firstDataKey) || type === 'revenue_timeseries' || firstDataKey.toLowerCase().includes('revenue');
      const tickFormatter = useCurrency ? createCurrencyAxisFormatter() : createNumberAxisFormatter();
      const tooltipFormatter = useCurrency 
        ? (value: any) => [formatCurrency(value as number), firstDataKey]
        : (value: any) => [formatNumber(value as number), firstDataKey];
      
      console.log('Rendering AreaChart with dataKey:', firstDataKey);
      console.log('Sample data point:', chartData[0]);
      
      return (
        <div className="w-full flex justify-center" style={{ minHeight: '150px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <AreaChart 
              data={chartData} 
              margin={{ top: 10, right: 15, left: 5, bottom: 10 }}
            >
              {CHART_GRADIENT_DEFINITIONS}
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
              <XAxis
                dataKey="name"
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                angle={getXAxisAngle(chartData.length)}
                textAnchor={getXAxisAngle(chartData.length) === 0 ? "middle" : "end"}
                height={getXAxisHeight(chartData.length)}
                interval={0}
                tickFormatter={(value) => truncateLabel(String(value))}
                label={{
                  value: getXAxisLabel(),
                  position: 'insideBottom',
                  offset: -5,
                  style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                }}
              />
              <YAxis 
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={tickFormatter}
                width={60}
                label={{ 
                  value: getYAxisLabel(), 
                  angle: -90, 
                  position: 'insideLeft',
                  style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                }}
              />
              <Tooltip 
                formatter={tooltipFormatter}
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ 
                  backgroundColor: '#1F2937', 
                  border: '1px solid #374151',
                  borderRadius: '8px'
                }}
              />
              <Area 
                type="monotone" 
                dataKey={firstDataKey}
                stroke={AREA_COLORS.primary}
                fill="url(#areaBlue)"
                strokeWidth={2}
                dot={{ r: 4, fill: AREA_COLORS.primary, strokeWidth: 2, stroke: '#fff' }}
                activeDot={{ r: 6, stroke: AREA_COLORS.primary, strokeWidth: 2 }}
                connectNulls={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      );
    }
    
    // NEW: Combo charts for inquiries, revenue and RPI
    if (type === 'inquiries_revenue_rpi_combo') {
      return (
        <div className="space-y-6">
          {/* Chart 1: Inquiries (Area) + RPI (Line) */}
          <div>
            <h4 className="text-sm font-medium mb-2 text-primary">Inquiries & RPI Trend</h4>
            <ResponsiveContainer width="100%" height={250}>
              <ComposedChart data={chartData}>
                {CHART_GRADIENT_DEFINITIONS}
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
                <XAxis 
                  dataKey="month" 
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  label={{ 
                    value: getXAxisLabel(), 
                    position: 'insideBottom', 
                    offset: -5,
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <YAxis 
                  yAxisId="left"
                  orientation="left"
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createNumberAxisFormatter()}
                  label={{ 
                    value: typeof getYAxisLabels() === 'object' 
                      ? getYAxisLabels().left || '' 
                      : getYAxisLabel(), 
                    angle: -90, 
                    position: 'insideLeft',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <YAxis 
                  yAxisId="right"
                  orientation="right"
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createCurrencyAxisFormatter()}
                  label={{ 
                    value: typeof getYAxisLabels() === 'object' 
                      ? getYAxisLabels().right || '' 
                      : getYAxisLabel(), 
                    angle: 90, 
                    position: 'insideRight',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <Tooltip 
                  formatter={(value, name) => {
                    if (name === 'Inquiries') {
                      return [formatNumber(value as number), 'Inquiries'];
                    }
                    if (name === 'RPI') {
                      return [formatCurrency(value as number), 'RPI'];
                    }
                    return [value, name];
                  }}
                  labelStyle={{ color: '#E5E7EB' }}
                  contentStyle={{ 
                    backgroundColor: '#1F2937', 
                    border: '1px solid #374151',
                    borderRadius: '8px'
                  }}
                />
                <Area 
                  yAxisId="left"
                  type="monotone" 
                  dataKey="inquiries" 
                  stroke={COMBO_COLORS.palette1.area}
                  fill={COMBO_COLORS.palette1.areaGradient}
                  strokeWidth={2}
                  name="Inquiries"
                />
                <Line 
                  yAxisId="right"
                  type="monotone" 
                  dataKey="rpi" 
                  stroke={COMBO_COLORS.palette1.lineStroke}
                  strokeWidth={3}
                  dot={{ fill: COMBO_COLORS.palette1.lineStroke, strokeWidth: 2, r: 4 }}
                  activeDot={{ r: 6, stroke: COMBO_COLORS.palette1.lineStroke, strokeWidth: 2 }}
                  name="RPI"
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>

          {/* Chart 2: Revenue (Area) + RPI (Line) */}
          <div>
            <h4 className="text-sm font-medium mb-2 text-primary">Revenue & RPI Trend</h4>
            <ResponsiveContainer width="100%" height={250}>
              <ComposedChart data={chartData}>
                {CHART_GRADIENT_DEFINITIONS}
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
                <XAxis 
                  dataKey="month" 
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  label={{ 
                    value: getXAxisLabel(), 
                    position: 'insideBottom', 
                    offset: -5,
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <YAxis 
                  yAxisId="left"
                  orientation="left"
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createCurrencyAxisFormatter()}
                  label={{ 
                    value: typeof getYAxisLabels() === 'object' 
                      ? getYAxisLabels().left || '' 
                      : getYAxisLabel(), 
                    angle: -90, 
                    position: 'insideLeft',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <YAxis 
                  yAxisId="right"
                  orientation="right"
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createCurrencyAxisFormatter()}
                  label={{ 
                    value: typeof getYAxisLabels() === 'object' 
                      ? getYAxisLabels().right || '' 
                      : getYAxisLabel(), 
                    angle: 90, 
                    position: 'insideRight',
                    style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                  }}
                />
                <Tooltip 
                  formatter={(value, name) => {
                    if (name === 'Revenue') {
                      return [formatCurrency(value as number), 'Revenue'];
                    }
                    if (name === 'RPI') {
                      return [formatCurrency(value as number), 'RPI'];
                    }
                    return [value, name];
                  }}
                  labelStyle={{ color: '#E5E7EB' }}
                  contentStyle={{ 
                    backgroundColor: '#1F2937', 
                    border: '1px solid #374151',
                    borderRadius: '8px'
                  }}
                />
                <Area 
                  yAxisId="left"
                  type="monotone" 
                  dataKey="revenue" 
                  stroke={COMBO_COLORS.palette2.area}
                  fill={COMBO_COLORS.palette2.areaGradient}
                  strokeWidth={2}
                  name="Revenue"
                />
                <Line 
                  yAxisId="right"
                  type="monotone" 
                  dataKey="rpi" 
                  stroke={COMBO_COLORS.palette2.lineStroke}
                  strokeWidth={3}
                  dot={{ fill: COMBO_COLORS.palette2.lineStroke, strokeWidth: 2, r: 4 }}
                  activeDot={{ r: 6, stroke: COMBO_COLORS.palette2.lineStroke, strokeWidth: 2 }}
                  name="RPI"
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>
      );
    }

    
    if (type === 'publisher_donut') {
      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
          <PieChart>
            {CHART_GRADIENT_DEFINITIONS}
            <Pie
              data={chartData}
              cx="50%"
              cy="50%"
                innerRadius={50}
                outerRadius={100}
              paddingAngle={2}
              dataKey="value"
            >
              {chartData.map((_entry: any, index: number) => (
                <Cell key={`cell-${index}`} fill={DONUT_GRADIENTS[index % DONUT_GRADIENTS.length]} />
              ))}
              <LabelList 
                dataKey="name" 
                position="outside"
                fontSize={10}
                fill="#E5E7EB"
              />
            </Pie>
            <Tooltip 
              formatter={(value) => [formatCurrency(value as number), 'Media Margin']}
              labelStyle={{ color: '#E5E7EB' }}
              contentStyle={{ 
                backgroundColor: '#1F2937', 
                border: '1px solid #374151',
                borderRadius: '8px'
              }}
            />
          </PieChart>
        </ResponsiveContainer>
        </div>
      );
    }
    
    if (type === 'client_bar' || type === 'default_bar' || type === 'bar' || type === 'bar_chart') {
      // Determine if we should use currency or number formatter based on data
      const firstDataPoint = chartData.length > 0 ? chartData[0] : null;
      const valueKey = firstDataPoint && 'value' in firstDataPoint ? 'value' : Object.keys(firstDataPoint || {}).find(key => key !== 'name' && key !== 'label') || 'value';
      const sampleValue = firstDataPoint?.[valueKey];
      const useCurrency = type === 'client_bar' || (typeof sampleValue === 'number' && sampleValue > 100);
      
      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={chartData} margin={{ top: 10, right: 15, left: 5, bottom: 10 }}>
            {CHART_GRADIENT_DEFINITIONS}
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
            <XAxis
              dataKey="name"
              stroke="#9CA3AF"
              fontSize={11}
              tickLine={false}
              axisLine={false}
              angle={getXAxisAngle(chartData.length)}
              textAnchor={getXAxisAngle(chartData.length) === 0 ? "middle" : "end"}
              height={getXAxisHeight(chartData.length)}
              interval={0}
              tickFormatter={(value) => truncateLabel(String(value))}
              label={{
                value: getXAxisLabel(),
                position: 'insideBottom',
                offset: -5,
                style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
              }}
            />
            <YAxis 
              stroke="#9CA3AF"
                fontSize={11}
              tickLine={false}
              axisLine={false}
                tickFormatter={useCurrency ? createCurrencyAxisFormatter() : createNumberAxisFormatter()}
                width={60}
                label={{ 
                  value: getYAxisLabel(), 
                  angle: -90, 
                  position: 'insideLeft',
                  style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                }}
            />
            <Tooltip 
              formatter={(value) => [
                  useCurrency ? formatCurrency(value as number) : formatNumber(value as number), 
                  'Value'
              ]}
              labelStyle={{ color: '#E5E7EB' }}
              contentStyle={{ 
                backgroundColor: '#1F2937', 
                border: '1px solid #374151',
                borderRadius: '8px'
              }}
            />
            <Bar 
                dataKey={valueKey} 
                fill={VERTICAL_BAR_GRADIENTS[0]}
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      );
    }
    
    // Handle multi_line_chart - multiple metrics over time
    if (type === 'multi_line_chart') {
      const dataKeys = chartData.length > 0 ? Object.keys(chartData[0]).filter(key => key !== 'name' && key !== 'label') : [];
      const colors = [AREA_COLORS.primary, AREA_COLORS.secondary, AREA_COLORS.tertiary, AREA_COLORS.purple, AREA_COLORS.cyan];

      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={chartData} margin={{ top: 10, right: 15, left: 5, bottom: 10 }}>
              {CHART_GRADIENT_DEFINITIONS}
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
              <XAxis
                dataKey="name"
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                angle={getXAxisAngle(chartData.length)}
                textAnchor={getXAxisAngle(chartData.length) === 0 ? "middle" : "end"}
                height={getXAxisHeight(chartData.length)}
                interval={0}
                tickFormatter={(value) => truncateLabel(String(value))}
                label={{ value: getXAxisLabel(), position: 'insideBottom', offset: -5, style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <YAxis
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={createNumberAxisFormatter()}
                width={60}
                label={{ value: getYAxisLabel(), angle: -90, position: 'insideLeft', style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <Tooltip
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: '8px' }}
              />
              <Legend />
              {dataKeys.map((key, index) => (
                <Line
                  key={key}
                  type="monotone"
                  dataKey={key}
                  stroke={colors[index % colors.length]}
                  strokeWidth={2}
                  dot={{ r: 4, fill: colors[index % colors.length] }}
                  activeDot={{ r: 6 }}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      );
    }

    // Handle stacked_bar_chart - categorical data with multiple stacked metrics
    if (type === 'stacked_bar_chart') {
      const dataKeys = chartData.length > 0 ? Object.keys(chartData[0]).filter(key => key !== 'name' && key !== 'label') : [];

      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={chartData} margin={{ top: 10, right: 15, left: 5, bottom: 10 }}>
              {CHART_GRADIENT_DEFINITIONS}
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
              <XAxis
                dataKey="name"
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                angle={getXAxisAngle(chartData.length)}
                textAnchor={getXAxisAngle(chartData.length) === 0 ? "middle" : "end"}
                height={getXAxisHeight(chartData.length)}
                interval={0}
                tickFormatter={(value) => truncateLabel(String(value))}
                label={{ value: getXAxisLabel(), position: 'insideBottom', offset: -5, style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <YAxis
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={createNumberAxisFormatter()}
                width={60}
                label={{ value: getYAxisLabel(), angle: -90, position: 'insideLeft', style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <Tooltip
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: '8px' }}
              />
              <Legend />
              {dataKeys.map((key, index) => (
                <Bar
                  key={key}
                  dataKey={key}
                  stackId="stack"
                  fill={VERTICAL_BAR_GRADIENTS[index % VERTICAL_BAR_GRADIENTS.length]}
                  radius={index === dataKeys.length - 1 ? [4, 4, 0, 0] : [0, 0, 0, 0]}
                />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>
      );
    }

    // Handle grouped_bar_chart - side-by-side bars for comparison
    if (type === 'grouped_bar_chart') {
      const dataKeys = chartData.length > 0 ? Object.keys(chartData[0]).filter(key => key !== 'name' && key !== 'label') : [];

      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={chartData} margin={{ top: 10, right: 15, left: 5, bottom: 10 }}>
              {CHART_GRADIENT_DEFINITIONS}
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
              <XAxis
                dataKey="name"
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                angle={getXAxisAngle(chartData.length)}
                textAnchor={getXAxisAngle(chartData.length) === 0 ? "middle" : "end"}
                height={getXAxisHeight(chartData.length)}
                interval={0}
                tickFormatter={(value) => truncateLabel(String(value))}
                label={{ value: getXAxisLabel(), position: 'insideBottom', offset: -5, style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <YAxis
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={createNumberAxisFormatter()}
                width={60}
                label={{ value: getYAxisLabel(), angle: -90, position: 'insideLeft', style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <Tooltip
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: '8px' }}
              />
              <Legend />
              {dataKeys.map((key, index) => (
                <Bar
                  key={key}
                  dataKey={key}
                  fill={VERTICAL_BAR_GRADIENTS[index % VERTICAL_BAR_GRADIENTS.length]}
                  radius={[4, 4, 0, 0]}
                />
              ))}
            </BarChart>
          </ResponsiveContainer>
        </div>
      );
    }

    // Handle horizontal_bar_chart - horizontal bars for long category labels
    if (type === 'horizontal_bar_chart') {
      const dataKeys = chartData.length > 0 ? Object.keys(chartData[0]).filter(key => key !== 'name' && key !== 'label') : [];
      const valueKey = dataKeys[0] || 'value';

      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={chartData} layout="vertical" margin={{ top: 10, right: 15, left: 80, bottom: 10 }}>
              {CHART_GRADIENT_DEFINITIONS}
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
              <XAxis
                type="number"
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={createNumberAxisFormatter()}
              />
              <YAxis
                type="category"
                dataKey="name"
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                width={75}
              />
              <Tooltip
                formatter={(value) => [formatNumber(value as number), valueKey]}
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: '8px' }}
              />
              <Bar
                dataKey={valueKey}
                fill={VERTICAL_BAR_GRADIENTS[0]}
                radius={[0, 4, 4, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      );
    }

    // Handle stacked_area_chart - cumulative totals over time
    if (type === 'stacked_area_chart') {
      const dataKeys = chartData.length > 0 ? Object.keys(chartData[0]).filter(key => key !== 'name' && key !== 'label') : [];
      const colors = [AREA_COLORS.primary, AREA_COLORS.secondary, AREA_COLORS.tertiary, AREA_COLORS.purple, AREA_COLORS.cyan];

      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <AreaChart data={chartData} margin={{ top: 10, right: 15, left: 5, bottom: 10 }}>
              {CHART_GRADIENT_DEFINITIONS}
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
              <XAxis
                dataKey="name"
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                angle={getXAxisAngle(chartData.length)}
                textAnchor={getXAxisAngle(chartData.length) === 0 ? "middle" : "end"}
                height={getXAxisHeight(chartData.length)}
                interval={0}
                tickFormatter={(value) => truncateLabel(String(value))}
                label={{ value: getXAxisLabel(), position: 'insideBottom', offset: -5, style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <YAxis
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={createNumberAxisFormatter()}
                width={60}
                label={{ value: getYAxisLabel(), angle: -90, position: 'insideLeft', style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <Tooltip
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: '8px' }}
              />
              <Legend />
              {dataKeys.map((key, index) => (
                <Area
                  key={key}
                  type="monotone"
                  dataKey={key}
                  stackId="stack"
                  stroke={colors[index % colors.length]}
                  fill={colors[index % colors.length]}
                  fillOpacity={0.6}
                />
              ))}
            </AreaChart>
          </ResponsiveContainer>
        </div>
      );
    }

    // Handle step_line - discrete step changes
    if (type === 'step_line') {
      const dataKeys = chartData.length > 0 ? Object.keys(chartData[0]).filter(key => key !== 'name' && key !== 'label') : [];
      const firstDataKey = dataKeys[0] || 'value';

      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={chartData} margin={{ top: 10, right: 15, left: 5, bottom: 10 }}>
              {CHART_GRADIENT_DEFINITIONS}
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
              <XAxis
                dataKey="name"
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                angle={getXAxisAngle(chartData.length)}
                textAnchor={getXAxisAngle(chartData.length) === 0 ? "middle" : "end"}
                height={getXAxisHeight(chartData.length)}
                interval={0}
                tickFormatter={(value) => truncateLabel(String(value))}
                label={{ value: getXAxisLabel(), position: 'insideBottom', offset: -5, style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <YAxis
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={createNumberAxisFormatter()}
                width={60}
                label={{ value: getYAxisLabel(), angle: -90, position: 'insideLeft', style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <Tooltip
                formatter={(value) => [formatNumber(value as number), firstDataKey]}
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: '8px' }}
              />
              <Line
                type="stepAfter"
                dataKey={firstDataKey}
                stroke={AREA_COLORS.primary}
                strokeWidth={2}
                dot={{ r: 4, fill: AREA_COLORS.primary }}
                activeDot={{ r: 6 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      );
    }

    // Handle step_area - step line with fill
    if (type === 'step_area') {
      const dataKeys = chartData.length > 0 ? Object.keys(chartData[0]).filter(key => key !== 'name' && key !== 'label') : [];
      const firstDataKey = dataKeys[0] || 'value';

      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <AreaChart data={chartData} margin={{ top: 10, right: 15, left: 5, bottom: 10 }}>
              {CHART_GRADIENT_DEFINITIONS}
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
              <XAxis
                dataKey="name"
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                angle={getXAxisAngle(chartData.length)}
                textAnchor={getXAxisAngle(chartData.length) === 0 ? "middle" : "end"}
                height={getXAxisHeight(chartData.length)}
                interval={0}
                tickFormatter={(value) => truncateLabel(String(value))}
                label={{ value: getXAxisLabel(), position: 'insideBottom', offset: -5, style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <YAxis
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={createNumberAxisFormatter()}
                width={60}
                label={{ value: getYAxisLabel(), angle: -90, position: 'insideLeft', style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <Tooltip
                formatter={(value) => [formatNumber(value as number), firstDataKey]}
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: '8px' }}
              />
              <Area
                type="stepAfter"
                dataKey={firstDataKey}
                stroke={AREA_COLORS.primary}
                fill="url(#areaBlue)"
                strokeWidth={2}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      );
    }

    // Handle scatter - correlation between two numeric metrics
    if (type === 'scatter') {
      const dataKeys = chartData.length > 0 ? Object.keys(chartData[0]).filter(key => key !== 'name' && key !== 'label') : [];
      const xKey = dataKeys[0] || 'x';
      const yKey = dataKeys[1] || 'y';

      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <ScatterChart margin={{ top: 10, right: 15, left: 5, bottom: 10 }}>
              {CHART_GRADIENT_DEFINITIONS}
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
              <XAxis
                type="number"
                dataKey={xKey}
                name={xKey}
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={createNumberAxisFormatter()}
                label={{ value: xKey, position: 'insideBottom', offset: -5, style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <YAxis
                type="number"
                dataKey={yKey}
                name={yKey}
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={createNumberAxisFormatter()}
                width={60}
                label={{ value: yKey, angle: -90, position: 'insideLeft', style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <ZAxis range={[60, 200]} />
              <Tooltip
                cursor={{ strokeDasharray: '3 3' }}
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: '8px' }}
              />
              <Scatter
                name="Data"
                data={chartData}
                fill={AREA_COLORS.primary}
              />
            </ScatterChart>
          </ResponsiveContainer>
        </div>
      );
    }

    // Handle composed_chart - mixed bar, line, area
    if (type === 'composed_chart') {
      const dataKeys = chartData.length > 0 ? Object.keys(chartData[0]).filter(key => key !== 'name' && key !== 'label') : [];
      const colors = [AREA_COLORS.primary, AREA_COLORS.secondary, AREA_COLORS.tertiary];

      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <ComposedChart data={chartData} margin={{ top: 10, right: 15, left: 5, bottom: 10 }}>
              {CHART_GRADIENT_DEFINITIONS}
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
              <XAxis
                dataKey="name"
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                angle={getXAxisAngle(chartData.length)}
                textAnchor={getXAxisAngle(chartData.length) === 0 ? "middle" : "end"}
                height={getXAxisHeight(chartData.length)}
                interval={0}
                tickFormatter={(value) => truncateLabel(String(value))}
                label={{ value: getXAxisLabel(), position: 'insideBottom', offset: -5, style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <YAxis
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={createNumberAxisFormatter()}
                width={60}
                label={{ value: getYAxisLabel(), angle: -90, position: 'insideLeft', style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 } }}
              />
              <Tooltip
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: '8px' }}
              />
              <Legend />
              {dataKeys.map((key, index) => {
                // Alternate between bar, line, and area for visual variety
                if (index % 3 === 0) {
                  return <Bar key={key} dataKey={key} fill={VERTICAL_BAR_GRADIENTS[index % VERTICAL_BAR_GRADIENTS.length]} radius={[4, 4, 0, 0]} />;
                } else if (index % 3 === 1) {
                  return <Line key={key} type="monotone" dataKey={key} stroke={colors[index % colors.length]} strokeWidth={2} dot={{ r: 4 }} />;
                } else {
                  return <Area key={key} type="monotone" dataKey={key} fill={colors[index % colors.length]} stroke={colors[index % colors.length]} fillOpacity={0.3} />;
                }
              })}
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      );
    }

    // Handle pie_chart and donut_chart (backend naming)
    if (type === 'pie_chart' || type === 'donut_chart') {
      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <PieChart>
              {CHART_GRADIENT_DEFINITIONS}
              <Pie
                data={chartData}
                cx="50%"
                cy="50%"
                innerRadius={type === 'donut_chart' ? 50 : 0}
                outerRadius={100}
                paddingAngle={2}
                dataKey="value"
              >
                {chartData.map((_entry: any, index: number) => (
                  <Cell key={`cell-${index}`} fill={DONUT_GRADIENTS[index % DONUT_GRADIENTS.length]} />
                ))}
                <LabelList
                  dataKey="name"
                  position="outside"
                  fontSize={10}
                  fill="#E5E7EB"
                />
              </Pie>
              <Tooltip
                formatter={(value) => [formatNumber(value as number), 'Value']}
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ backgroundColor: '#1F2937', border: '1px solid #374151', borderRadius: '8px' }}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>
      );
    }

    // Handle pie charts
    if (type === 'pie' || type === 'donut') {
      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <PieChart>
              {CHART_GRADIENT_DEFINITIONS}
              <Pie
                data={chartData}
                cx="50%"
                cy="50%"
                innerRadius={type === 'donut' ? 50 : 0}
                outerRadius={100}
                paddingAngle={2}
              dataKey="value" 
              >
                {chartData.map((_entry: any, index: number) => (
                  <Cell key={`cell-${index}`} fill={DONUT_GRADIENTS[index % DONUT_GRADIENTS.length]} />
                ))}
                <LabelList 
                  dataKey="name" 
                  position="outside"
                  fontSize={10}
                  fill="#E5E7EB"
                />
              </Pie>
              <Tooltip 
                formatter={(value) => [formatNumber(value as number), 'Value']}
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ 
                  backgroundColor: '#1F2937', 
                  border: '1px solid #374151',
                  borderRadius: '8px'
                }}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>
      );
    }
    
    // Fallback: Try to render as bar chart if we have data
    if (chartData.length > 0 && chartData[0]) {
      const firstDataPoint = chartData[0];
      const dataKeys = Object.keys(firstDataPoint).filter(key => key !== 'name' && key !== 'label');
      const valueKey = dataKeys[0] || 'value';
      
      return (
        <div className="w-full flex justify-center" style={{ minHeight: '200px', width: '100%' }}>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={chartData} margin={{ top: 10, right: 15, left: 5, bottom: 35 }}>
              {CHART_GRADIENT_DEFINITIONS}
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
              <XAxis
                dataKey="name"
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                angle={getXAxisAngle(chartData.length)}
                textAnchor={getXAxisAngle(chartData.length) === 0 ? "middle" : "end"}
                height={getXAxisHeight(chartData.length)}
                interval={0}
                tickFormatter={(value) => truncateLabel(String(value))}
                label={{
                  value: getXAxisLabel(),
                  position: 'insideBottom',
                  offset: -5,
                  style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                }}
              />
              <YAxis 
                stroke="#9CA3AF"
                fontSize={11}
                tickLine={false}
                axisLine={false}
                tickFormatter={createNumberAxisFormatter()}
                width={60}
                label={{ 
                  value: getYAxisLabel(), 
                  angle: -90, 
                  position: 'insideLeft',
                  style: { textAnchor: 'middle', fill: '#9CA3AF', fontSize: 12 }
                }}
              />
              <Tooltip 
                formatter={(value) => [formatNumber(value as number), valueKey]}
                labelStyle={{ color: '#E5E7EB' }}
                contentStyle={{ 
                  backgroundColor: '#1F2937', 
                  border: '1px solid #374151',
                  borderRadius: '8px'
                }}
              />
              <Bar 
                dataKey={valueKey} 
              fill={VERTICAL_BAR_GRADIENTS[0]}
              radius={[4, 4, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
        </div>
      );
    }
    
    return (
      <div className="bg-slate-900/50 border border-slate-700 rounded-lg p-6">
        <div className="text-center text-slate-400">
          Chart type "{type}" not supported or no data available.
        </div>
      </div>
    );
  };

  const renderedChart = renderVisualization();
  console.log('ConversationVisualization - Rendered chart:', renderedChart);
  
  if (!renderedChart) {
    console.warn('ConversationVisualization - renderVisualization returned null/undefined');
    return (
      <div className="bg-slate-900/50 border border-slate-700 rounded-lg p-6">
        <div className="text-center text-slate-400">
          Chart type "{type}" not supported or renderVisualization returned null.
        </div>
      </div>
    );
  }

  return (
    <div className="w-full">
      {renderedChart}
    </div>
  );
}