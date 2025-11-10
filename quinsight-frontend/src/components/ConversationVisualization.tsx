import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, ComposedChart, Line, AreaChart, Area, LabelList } from "recharts";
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

export function ConversationVisualization({ data }: ConversationVisualizationProps) {
  // Use API data from props - no mock data fallback
  // Data should come from API response with structure: { type, chartData, description }
  if (!data || !data.chartData || (Array.isArray(data.chartData) && data.chartData.length === 0)) {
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
  
  // Determine visualization type based on query content
  const renderVisualization = () => {
    // NEW: Combo charts for inquiries, revenue and RPI
    if (type === 'inquiries_revenue_rpi_combo') {
      return (
        <div className="space-y-6">
          {/* Chart 1: Inquiries (Area) + RPI (Line) */}
          <div>
            <h4 className="text-sm font-medium mb-2 text-primary">Inquiries & RPI Trend</h4>
            <ResponsiveContainer width="100%" height={220}>
              <ComposedChart data={chartData}>
                {CHART_GRADIENT_DEFINITIONS}
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
                <XAxis 
                  dataKey="month" 
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                />
                <YAxis 
                  yAxisId="left"
                  orientation="left"
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createNumberAxisFormatter()}
                />
                <YAxis 
                  yAxisId="right"
                  orientation="right"
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createCurrencyAxisFormatter()}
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
            <ResponsiveContainer width="100%" height={220}>
              <ComposedChart data={chartData}>
                {CHART_GRADIENT_DEFINITIONS}
                <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
                <XAxis 
                  dataKey="month" 
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                />
                <YAxis 
                  yAxisId="left"
                  orientation="left"
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createCurrencyAxisFormatter()}
                />
                <YAxis 
                  yAxisId="right"
                  orientation="right"
                  stroke="#9CA3AF"
                  fontSize={11}
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={createCurrencyAxisFormatter()}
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

    if (type === 'revenue_timeseries') {
      return (
        <ResponsiveContainer width="100%" height={200}>
          <AreaChart data={chartData}>
            {CHART_GRADIENT_DEFINITIONS}
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
            <XAxis 
              dataKey="name" 
              stroke="#9CA3AF"
              fontSize={12}
              tickLine={false}
              axisLine={false}
            />
            <YAxis 
              stroke="#9CA3AF"
              fontSize={12}
              tickLine={false}
              axisLine={false}
              tickFormatter={createCurrencyAxisFormatter()}
            />
            <Tooltip 
              formatter={(value) => [formatCurrency(value as number), 'Revenue']}
              labelStyle={{ color: '#E5E7EB' }}
              contentStyle={{ 
                backgroundColor: '#1F2937', 
                border: '1px solid #374151',
                borderRadius: '8px'
              }}
            />
            <Area 
              type="monotone" 
              dataKey="value" 
              stroke={AREA_COLORS.primary}
              fill="url(#areaBlue)"
              strokeWidth={2}
            />
          </AreaChart>
        </ResponsiveContainer>
      );
    }
    
    if (type === 'publisher_donut') {
      return (
        <ResponsiveContainer width="100%" height={200}>
          <PieChart>
            {CHART_GRADIENT_DEFINITIONS}
            <Pie
              data={chartData}
              cx="50%"
              cy="50%"
              innerRadius={40}
              outerRadius={80}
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
      );
    }
    
    if (type === 'client_bar' || type === 'default_bar') {
      return (
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={chartData}>
            {CHART_GRADIENT_DEFINITIONS}
            <CartesianGrid strokeDasharray="3 3" stroke="#374151" opacity={0.3} />
            <XAxis 
              dataKey="name" 
              stroke="#9CA3AF"
              fontSize={10}
              tickLine={false}
              axisLine={false}
              angle={-45}
              textAnchor="end"
              height={60}
            />
            <YAxis 
              stroke="#9CA3AF"
              fontSize={12}
              tickLine={false}
              axisLine={false}
              tickFormatter={type === 'client_bar' ? createCurrencyAxisFormatter() : createNumberAxisFormatter()}
            />
            <Tooltip 
              formatter={(value) => [
                type === 'client_bar' ? formatCurrency(value as number) : formatNumber(value as number), 
                type === 'client_bar' ? 'Revenue' : 'Value'
              ]}
              labelStyle={{ color: '#E5E7EB' }}
              contentStyle={{ 
                backgroundColor: '#1F2937', 
                border: '1px solid #374151',
                borderRadius: '8px'
              }}
            />
            <Bar 
              dataKey="value" 
              fill={VERTICAL_BAR_GRADIENTS[0]}
              radius={[4, 4, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      );
    }
    
    return null;
  };

  return (
    <div className="w-full">
      {renderVisualization()}
    </div>
  );
}