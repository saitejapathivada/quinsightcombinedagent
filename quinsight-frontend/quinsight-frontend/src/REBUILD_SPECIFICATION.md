# Quinsight Workspace Application - Complete Rebuild Specification

## Project Overview

**Quinsight** is a single-page analytics workspace application that allows users to ask questions about financial data and receive intelligent insights with visualizations. The application provides a ChatGPT-like experience but for business intelligence, with a focus on financial metrics and performance analysis.

### Core Value Proposition
- **Smarter Insights | Better Decisions**
- Natural language querying of financial data
- Real-time execution visualization with progress tracking
- Professional dashboard-style results with charts and data tables
- Session-based workspace with query history and saved queries

## Technical Stack & Requirements

### Core Technologies
- **React 18** with TypeScript
- **Tailwind CSS v4** with custom design system
- **Recharts** for data visualizations
- **Lucide React** for icons
- **Shadcn/ui** component library
- **Local Storage** for persistence

### Key Dependencies
```json
{
  "react": "^18",
  "typescript": "^5",
  "tailwindcss": "^4",
  "recharts": "^2",
  "lucide-react": "latest",
  "motion/react": "latest"
}
```

## Design System & Visual Identity

### Color Palette (Dark Theme Primary)
- **Background**: `#0F1220` (primary), `#111827` (secondary)
- **Card Surfaces**: `#1C2333` (primary), `#1F2937` (secondary)
- **Primary Accent**: `#38BDF8` (cyan)
- **Chart Colors**: `#8B5CF6` (purple), `#22D3EE` (cyan), `#3B82F6` (blue), `#EC4899` (pink), `#10B981` (green)
- **Text**: `#E5E7EB` (primary), `#A7B1C2` (muted)

### Typography
- **Base Font Size**: 14px
- **Font Weights**: 400 (normal), 500 (medium)
- **Line Height**: 1.5 for all text elements

### Visual Characteristics
- **Modern dark theme** with subtle gradients and transparency
- **Professional dashboard aesthetics** with clean lines and organized layouts
- **Prominent watermark logo** with opacity-based visibility states
- **Consistent spacing** using Tailwind's spacing scale
- **Rounded corners** at 10px (0.625rem) radius
- **Semi-transparent overlays** for depth and layering

## Application Architecture

### Core State Management
```typescript
type AppState = 'empty' | 'tracing' | 'running' | 'results';

interface ApplicationState {
  appState: AppState;
  query: string;
  currentQuery: string;
  steps: ExecutionStep[];
  questionsAsked: number;
  isAnimating: boolean;
  savedQueries: string[];
}
```

### Component Hierarchy
```
App.tsx (main container)
├── Header (role display, logo)
├── Sidebar (FAQ, saved queries, recent queries)
├── Main Content Area
│   ├── QueryInput (search interface)
│   ├── ExecutionStepper (progress visualization)
│   ├── ResultsStack (analysis results)
│   └── Empty State (welcome screen)
└── RightRail (session tracing, activity feed)
```

### Data Flow Pattern
1. **Query Input** → State update → Animation start
2. **Tracing Phase** → Log streaming → Progress indication
3. **Execution Phase** → Step-by-step processing → Visual feedback
4. **Results Phase** → Data presentation → Save capability

## Layout Structure

### Main Layout (CSS Grid/Flexbox)
```
┌─────────────────────────────────────────────────────────┐
│                        Header                           │
├─────────┬─────────────────────────────┬─────────────────┤
│         │                             │                 │
│ Sidebar │        Main Content         │   Right Rail    │
│ (280px) │        (flex-1)             │    (320px)      │
│         │                             │                 │
│ - FAQ   │ - Query Input               │ - Session       │
│ - Saved │ - Execution Stepper         │   Tracing       │
│ - Recent│ - Results Stack             │ - Activity      │
│         │ - Empty State               │   Feed          │
│         │                             │                 │
└─────────┴─────────────────────────────┴─────────────────┘
```

### Responsive Behavior
- **Desktop First**: Optimized for 1440px+ screens
- **Sidebar**: Collapsible on smaller screens
- **Right Rail**: Hidden on tablets/mobile
- **Main Content**: Full-width responsiveness with max-width constraints

## Core Components Specifications

### 1. Header Component
```typescript
interface HeaderProps {
  role: string; // RBAC role display
}
```
- **Logo**: Prominent Quinsight branding
- **Role Display**: Plain text, no color coding
- **Background**: Semi-transparent with backdrop blur
- **Height**: 64px fixed

### 2. Sidebar Component
```typescript
interface SidebarProps {
  onFaqClick: (query: string) => void;
  savedQueries: string[];
}
```
- **FAQ Section**: Pre-defined queries with click handlers
- **Saved Queries**: User-saved queries with persistence
- **Recent Queries**: Automatically tracked query history
- **Styling**: Dark theme with subtle hover effects

### 3. QueryInput Component
```typescript
interface QueryInputProps {
  value: string;
  onChange: (value: string) => void;
  onSubmit: (query: string) => void;
  disabled: boolean;
}
```
- **Input Field**: Large, prominent search interface
- **Submit Button**: Primary action button with loading states
- **Placeholder**: Contextual hints for query types
- **Disabled State**: During execution phases

### 4. ExecutionStepper Component
```typescript
interface ExecutionStep {
  id: string;
  label: string;
  status: 'pending' | 'running' | 'completed';
}

interface ExecutionStepperProps {
  steps: ExecutionStep[];
  isVisible: boolean;
  isCompleted: boolean;
}
```
- **Steps**: Router → Guardrails → Metadata → SQL → Execution → Results
- **Animation**: Sequential progression with timing intervals
- **Visual States**: Pending (gray), Running (spinning), Completed (green)
- **Progress Indicator**: Linear progression bar

### 5. ResultsStack Component
```typescript
interface ResultsStackProps {
  isVisible: boolean;
  query: string;
  onSaveQuery: (query: string) => void;
}
```
- **Summary Section**: Key insights and analysis
- **Data Table**: Formatted financial data with proper currency display
- **Visualizations**: Chart selection based on data type
- **Actions**: Save query, export options

### 6. SessionTracing Component
```typescript
interface SessionTracingProps {
  isVisible: boolean;
  query: string;
  onLogsComplete: () => void;
  shouldStop: boolean;
}
```
- **Log Streaming**: Simulated real-time processing logs
- **Progress Indication**: Visual feedback during tracing
- **Completion Callback**: Triggers next phase
- **Auto-scroll**: Maintains visibility of latest logs

## Data Visualization Requirements

### Chart Selection Logic
- **Timeseries Data**: Area charts with gradients and transparency
- **Non-Timeseries Data**: Vertical bar charts with gradient fills
- **Distribution Data**: Donut charts with radial gradients
- **Comparison Data**: Horizontal bar charts for rankings

### Currency Formatting Rules
```typescript
// Currency formatting specifications
- Values < $1,000: $XXX.XX
- Values ≥ $1,000: $X,XXX (comma separators)
- Values ≥ $10,000: $XXK (K notation with commas in K values like $3,560K)
- Negative values: Proper negative formatting with red color indicators
```

### Chart Styling Standards
- **Area Charts**: Semi-transparent gradients, smooth curves
- **Bar Charts**: Gradient fills, rounded corners, subtle borders
- **Donut Charts**: Inner radius 60px, outer radius 100px, radial gradients
- **Color Consistency**: Use defined chart color palette
- **Responsive**: Automatic sizing based on container

## Animation & Interaction Patterns

### Execution Flow Animation
1. **Query Submission**: Instant state transition
2. **Tracing Phase**: Log streaming with typewriter effect
3. **Execution Steps**: Sequential step completion (800ms intervals)
4. **Results Reveal**: Smooth transition to results display

### State Transitions
```typescript
empty → tracing → running → results
```

### Loading States
- **Spinners**: Lucide Loader2 with spin animation
- **Progress Bars**: Linear progress indication
- **Skeleton Loading**: For data tables and charts
- **Disabled States**: Form inputs during processing

## Persistence & Storage

### LocalStorage Schema
```typescript
interface StoredData {
  'quinsight-saved-queries': string[]; // Saved queries array
  'quinsight-recent-queries': string[]; // Recent query history
  'quinsight-user-preferences': UserPreferences; // App preferences
}
```

### Data Management
- **Automatic Saving**: Queries saved on successful execution
- **Deduplication**: Prevent duplicate saved queries
- **History Limit**: Maximum 50 recent queries
- **Export Options**: JSON export for saved queries

## Mock Data Specifications

### Sample Queries & Responses
1. **"What's my revenue this month?"**
   - Response: Monthly revenue analysis with timeseries chart
   - Data: Revenue progression over time periods

2. **"Top 5 publishers by Media Margin$"**
   - Response: Publisher performance ranking
   - Data: Publisher names with margin values

3. **"How are consumer demographics impacting mm%?"**
   - Response: Demographic analysis with breakdown
   - Data: Age groups, geographic regions, margin impacts

### Financial Metrics Mock Data
```typescript
interface FinancialData {
  revenue: number;        // Currency formatted
  cost: number;          // Currency formatted
  mediaMargin: number;   // Currency formatted ($)
  marginPercent: number; // Percentage (%)
  rpi: number;          // Revenue per impression
  cpi: number;          // Cost per impression
  rpl: number;          // Revenue per lead
  cpl: number;          // Cost per lead
  volume: number;       // Count/quantity
  date?: string;        // For timeseries
}
```

## Error Handling & Edge Cases

### Error States
- **Network Failures**: Graceful degradation with retry options
- **Invalid Queries**: User-friendly error messages
- **Data Loading Errors**: Skeleton states with retry mechanisms
- **Storage Errors**: Fallback to session-only storage

### Loading States
- **Progressive Loading**: Show data as it becomes available
- **Timeout Handling**: Maximum execution time limits
- **Cancellation**: Allow users to cancel long-running queries

## Accessibility Requirements

### WCAG Compliance
- **Keyboard Navigation**: Full keyboard accessibility
- **Screen Reader Support**: Proper ARIA labels and roles
- **Color Contrast**: Minimum 4.5:1 contrast ratios
- **Focus Management**: Clear focus indicators

### Interaction Patterns
- **Skip Links**: Navigate to main content
- **Landmark Roles**: Proper semantic structure
- **Alternative Text**: All images and icons described
- **Status Updates**: Screen reader announcements for state changes

## Performance Requirements

### Core Metrics
- **First Contentful Paint**: < 1.5s
- **Largest Contentful Paint**: < 2.5s
- **Cumulative Layout Shift**: < 0.1
- **Time to Interactive**: < 3s

### Optimization Strategies
- **Code Splitting**: Component-level splitting
- **Lazy Loading**: Charts and heavy components
- **Memoization**: Expensive calculations and renders
- **Asset Optimization**: Images and SVGs optimized

## Browser Support

### Minimum Requirements
- **Chrome**: 90+
- **Firefox**: 88+
- **Safari**: 14+
- **Edge**: 90+

### Progressive Enhancement
- **CSS Grid**: Fallback to flexbox
- **Custom Properties**: Fallback values
- **Modern JS**: Babel transpilation for older browsers

## Development Guidelines

### Code Organization
```
/components
  /ui (shadcn components)
  /figma (protected components)
  /utils (helper functions)
/styles (global CSS)
/types (TypeScript definitions)
```

### Best Practices
- **Component Composition**: Prefer composition over inheritance
- **Custom Hooks**: Extract stateful logic
- **Type Safety**: Comprehensive TypeScript coverage
- **Error Boundaries**: Graceful error handling

### Testing Strategy
- **Unit Tests**: Component functionality
- **Integration Tests**: User workflows
- **E2E Tests**: Critical user paths
- **Accessibility Tests**: WCAG compliance

## Deployment Considerations

### Build Configuration
- **Production Build**: Optimized bundle sizes
- **Environment Variables**: Configuration management
- **Asset Optimization**: Image compression and CDN
- **Bundle Analysis**: Size monitoring

### Monitoring
- **Performance Metrics**: Real user monitoring
- **Error Tracking**: Client-side error reporting
- **Usage Analytics**: User interaction tracking
- **A/B Testing**: Feature flag support

## Implementation Checklist

### Phase 1: Core Structure
- [ ] Set up project with TypeScript and Tailwind v4
- [ ] Implement basic layout structure
- [ ] Create Header component with logo and role display
- [ ] Build Sidebar with FAQ and saved queries
- [ ] Set up Right Rail for session tracing

### Phase 2: Query System
- [ ] Implement QueryInput component
- [ ] Create ExecutionStepper with animations
- [ ] Build SessionTracing with log streaming
- [ ] Set up state management for query flow

### Phase 3: Results & Visualization
- [ ] Create ResultsStack component
- [ ] Implement chart selection logic
- [ ] Add currency formatting utilities
- [ ] Build data table with proper formatting

### Phase 4: Persistence & Polish
- [ ] Add localStorage for saved queries
- [ ] Implement query history tracking
- [ ] Add proper error handling
- [ ] Complete responsive design

### Phase 5: Testing & Optimization
- [ ] Add unit tests for components
- [ ] Implement accessibility features
- [ ] Optimize performance metrics
- [ ] Complete browser testing

## File Structure Template

```
quinsight-workspace/
├── src/
│   ├── App.tsx
│   ├── components/
│   │   ├── Header.tsx
│   │   ├── Sidebar.tsx
│   │   ├── QueryInput.tsx
│   │   ├── ExecutionStepper.tsx
│   │   ├── SessionTracing.tsx
│   │   ├── ResultsStack.tsx
│   │   ├── RightRail.tsx
│   │   ├── ui/ (shadcn components)
│   │   ├── figma/ (protected components)
│   │   └── utils/
│   │       └── formatters.ts
│   ├── styles/
│   │   └── globals.css
│   ├── types/
│   │   └── index.ts
│   └── assets/
│       └── logo.png
├── public/
├── package.json
├── tailwind.config.js
├── tsconfig.json
└── README.md
```

---

## Quick Start Implementation

To rebuild this application, follow these steps:

1. **Initialize Project**: Create React + TypeScript + Tailwind v4 project
2. **Install Dependencies**: Add Recharts, Lucide React, Motion React
3. **Copy Design System**: Use the provided globals.css with custom properties
4. **Implement Layout**: Build the main layout structure with Header, Sidebar, Main, RightRail
5. **Add State Management**: Implement the core app state and execution flow
6. **Build Components**: Create each component following the specifications above
7. **Add Visualizations**: Implement chart logic with proper formatting
8. **Test Integration**: Verify the complete user flow from query to results

This specification provides everything needed to recreate the Quinsight workspace application with all its features, styling, and functionality.