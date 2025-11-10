# Quinsight Analytics Workspace - Complete Specifications

## Overview
Quinsight is a single-page analytics workspace application that allows users to ask natural language questions and receive comprehensive data insights through an AI-powered query execution system. The application integrates AWS Bedrock for AI processing and Amazon Redshift for data warehousing.

## Architecture

### Technology Stack
- **Frontend**: React 18 with TypeScript
- **Styling**: Tailwind CSS v4.0 with dark theme
- **UI Components**: Custom components + shadcn/ui library
- **Icons**: Lucide React
- **Charts**: Recharts library
- **AI Processing**: AWS Bedrock (Claude 3, Titan, Jurassic models)
- **Data Warehouse**: Amazon Redshift (ra3.xlplus, 3-node cluster)
- **Storage**: Browser localStorage for saved queries

### Application States
The application operates in four distinct states:
1. **Empty**: Initial welcome state with quick-start cards
2. **Tracing**: AI understanding and processing the query
3. **Running**: Executing query steps (Router → Guardrails → Metadata → SQL → Execution → Results)
4. **Results**: Displaying comprehensive analysis in tabbed interface

## Design System

### Color Palette (Dark Theme)
- **Background**: `#0F1220` to `#111827` (gradient backgrounds)
- **Card Surfaces**: `#1C2333` to `#1F2937`
- **Primary Accent**: `#38BDF8` (cyan)
- **Text**: `#E5E7EB` (primary), `#A7B1C2` (muted)
- **Success**: `#10B981` (green)
- **Warning**: `#F59E0B` (yellow)
- **Error**: `#EF4444` (red)

### Typography
- **Base Font Size**: 14px
- **Headers**: Inter font family with medium weight (500)
- **Body Text**: Inter font family with normal weight (400)
- **Line Height**: 1.5 for all text elements

### Layout Structure
```
┌─────────────────────────────────────────────────────────────────┐
│                        Header (Fixed)                          │
├──────────┬─────────────────────────────────┬────────────────────┤
│          │                                 │                    │
│          │        Query Input Bar          │                    │
│          │         (Fixed Top)             │                    │
│  Left    ├─────────────────────────────────┤   Right Rail       │
│ Sidebar  │                                 │   (Session         │
│  (FAQ,   │      Main Content Area          │    Tracing +       │
│  Saved,  │   (Execution Steps + Results)   │    System          │
│ Recent,  │                                 │    Health)         │
│ Health)  │                                 │                    │
│          │                                 │                    │
└──────────┴─────────────────────────────────┴────────────────────┘
```

## Core Features

### 1. Query Input & Execution
- **Natural Language Input**: Free-text query input with search icon
- **Retry Functionality**: Retry button appears after query execution for failed/incomplete responses
- **Keyboard Shortcuts**: Enter to submit, Shift+Enter for new line
- **Auto-clear**: Input clears after successful submission
- **Disabled State**: Input disabled during processing

### 2. Session Tracing (Right Rail)
Real-time logging of AI processing steps:
1. Understanding the question...
2. Analyzing query intent and extracting key entities...
3. Applying data governance and security guardrails...
4. Finding relevant data sources and schemas...
5. Generating optimized SQL query...
6. Executing query against data warehouse...
7. Processing results and generating insights...
8. Formatting final response...

### 3. Execution Stepper (Main Content)
Visual progress indicator showing:
- **Router**: Query routing and classification
- **Guardrails**: Security and compliance checks
- **Metadata**: Schema and table discovery
- **SQL**: Query generation and optimization
- **Execution**: Database query execution
- **Results**: Data processing and formatting

### 4. Results Display (4-Tab Layout)
Consolidated single section with tabs:

#### Data Tab
- **Summary Statistics**: Key metrics in card format
- **Data Table**: Sortable, filterable table with pagination
- **Row Actions**: Individual row interactions
- **Export Options**: CSV, Excel download capabilities

#### Visualization Tab
- **Chart Types**: Donut charts (preferred over pie), bar charts, line charts, area charts
- **Interactive Features**: Hover tooltips, click actions, zoom/pan
- **Chart Library**: Recharts with custom styling
- **Responsive Design**: Charts adapt to container size

#### Insights Tab
- **AI-Generated Analysis**: Natural language insights
- **Key Findings**: Bullet-pointed discoveries
- **Recommendations**: Actionable suggestions
- **Trend Analysis**: Time-based pattern identification

#### Query Tab
- **SQL Display**: Formatted SQL query with syntax highlighting
- **Query Metadata**: Execution time, rows returned, tables accessed
- **Performance Metrics**: Query optimization suggestions
- **Copy Functionality**: One-click SQL copying

### 5. Sidebar Navigation

#### FAQ Section
Pre-defined queries for quick access:
- Revenue this month
- Revenue last month
- Revenue this week
- Revenue past 4 weeks
- Revenue past 3 months
- Show inquiries, revenue and RPI for past 13 months
- Top 5 clients by Revenue (last 3 months)
- Top 5 publishers by Media Margin$

#### Saved Queries
- **Auto-save**: Successful queries automatically saved
- **Manual Save**: Save button in results section
- **Local Storage**: Persistent across browser sessions
- **No Duplicates**: Prevents saving identical queries
- **Counter Badge**: Shows number of saved queries

#### Recent Queries
Historical queries for quick re-execution:
- Find top 10 negative margin publishers for month of May-25
- How are consumer demographics impacting mm%
- Most profitable states for April 25

#### System Health Dashboard
Real-time monitoring with two sections:

**AWS Bedrock Metrics:**
- Bedrock API availability (99.8%)
- Active Users (127 users)
- Model Invocations (2.4K/hr)
- Inference Latency (1.8s)
- Token Usage (45K/100K per hour)
- Guardrails Status (Active)
- Foundation Models Available (3/3: Claude 3, Titan, Jurassic)

**Amazon Redshift Metrics:**
- Cluster Health (Available - ra3.xlplus, 3 nodes)
- Active Queries (7 executing)
- Long-Running Queries (1 query >5min)
- Query Queue (2 queued, Auto WLM)
- Storage Usage (847GB/2TB, 42%)
- Compute Utilization (34% average CPU)
- Connections (23/500 active)
- Query Performance (3.2s average)

### 6. Currency & Number Formatting
- **Currency Display**: USD with $ symbol
- **Thousand Separators**: Commas for values ≥ $1,000
- **K Notation**: Values ≥ $10,000 display as K (e.g., $15K)
- **Decimal Precision**: 2 decimal places for currency, 1 for percentages

### 7. Data Model Structure
Expected table structure with columns:
- **Date**: Date field for time-based analysis
- **client**: Client/customer identifier
- **publisher**: Publisher/partner identifier
- **product**: Product/service identifier
- **passed_to_crm**: Boolean/status field
- **inquiry**: Inquiry/lead identifier
- **shipped_lead**: Boolean/status field
- **revenue**: Monetary value field
- **conversion**: Rate/percentage field
- **credit**: Credit score/rating field
- **income**: Income level field
- **own_home**: Boolean field
- **loan_approved**: Boolean field
- **debt_amount**: Monetary debt field

## Technical Implementation

### State Management
```typescript
type AppState = 'empty' | 'tracing' | 'running' | 'results';

// Key state variables
- appState: AppState
- query: string (current input)
- currentQuery: string (executing query)
- steps: ExecutionStep[]
- questionsAsked: number
- isAnimating: boolean
- savedQueries: string[]
- sessionKey: number (for component reset)
```

### Component Architecture

#### Core Components
- **App.tsx**: Main application container and state management
- **Header.tsx**: Top navigation with logo and role display
- **Sidebar.tsx**: Left navigation with FAQ, saved queries, health dashboard
- **QueryInput.tsx**: Query input with retry functionality
- **SessionTracing.tsx**: Real-time processing logs
- **ExecutionStepper.tsx**: Visual progress indicator
- **ResultsStack.tsx**: Tabbed results display
- **RightRail.tsx**: Right sidebar with session info
- **SystemHealthDashboard.tsx**: AWS/Redshift monitoring

#### Utility Components
- **formatters.ts**: Currency and number formatting utilities
- **ImageWithFallback.tsx**: Image component with error handling

### Animation & Timing
- **Session Tracing**: 1.2s - 3.2s per step (realistic timing)
- **Execution Steps**: 800ms intervals, 600ms completion delay
- **State Transitions**: 300ms opacity transitions
- **Loading States**: Skeleton animations with 1.5s initial load

### Local Storage Integration
```typescript
// Saved queries persistence
localStorage.getItem('quinsight-saved-queries')
localStorage.setItem('quinsight-saved-queries', JSON.stringify(savedQueries))
```

### Error Handling & Retry Logic
- **Automatic Cleanup**: Timer cleanup on component unmount
- **Retry Mechanism**: Complete state reset and re-execution
- **Session Reset**: Force component remount with sessionKey increment
- **Loading States**: Graceful fallbacks for all async operations

## Responsive Design
- **Desktop First**: Optimized for 1440px+ screens
- **Tablet Support**: Responsive grid layouts
- **Mobile Considerations**: Sidebar collapse on smaller screens
- **Flexible Layouts**: Flexbox and CSS Grid for adaptability

## Performance Optimizations
- **Lazy Loading**: Component-level code splitting
- **Memoization**: React.memo for expensive components
- **Efficient Re-renders**: Proper key props and state isolation
- **Timer Management**: Comprehensive cleanup to prevent memory leaks

## Accessibility Features
- **Keyboard Navigation**: Full keyboard support
- **Screen Reader Support**: ARIA labels and semantic HTML
- **High Contrast**: Dark theme with sufficient color contrast
- **Focus Management**: Visible focus indicators
- **Error Announcements**: Screen reader feedback for state changes

## Security Considerations
- **Input Sanitization**: Query input validation
- **XSS Prevention**: Proper content escaping
- **Local Storage Limits**: Reasonable data size constraints
- **AWS Integration**: Secure token management (placeholder implementation)

## Future Enhancement Opportunities
- **Real Supabase Integration**: Backend API connection
- **User Authentication**: Login/logout functionality
- **Query History Export**: Download query history as JSON/CSV
- **Advanced Filtering**: Multi-column table filters
- **Dashboard Customization**: User-configurable layouts
- **Real-time Collaboration**: Multi-user query sharing
- **Advanced Analytics**: ML-powered query suggestions
- **Mobile App**: React Native companion application

## Development Guidelines
- **TypeScript Strict Mode**: Full type safety enforcement
- **Component Isolation**: Single responsibility principle
- **Consistent Naming**: PascalCase for components, camelCase for variables
- **CSS Custom Properties**: Use design tokens from globals.css
- **Error Boundaries**: Graceful error handling at component level
- **Testing Strategy**: Unit tests for utilities, integration tests for flows

## Deployment Specifications
- **Build Tool**: Vite/Create React App
- **Bundle Size**: Optimize for <2MB total bundle
- **Browser Support**: Modern browsers (ES2020+)
- **CDN Deployment**: Static assets via CloudFront
- **Environment Variables**: Separate configs for dev/staging/prod

---

*Last Updated: December 2024*
*Version: 1.0.0*
*Status: Production Ready*