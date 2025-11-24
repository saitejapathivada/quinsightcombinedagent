# Visualization Agent (`agents/viz`)

The Visualization Agent generates Recharts-compatible visualizations from SQL query results, including KPIs, insights, and recommendations. It follows the Strands Agents SDK "Agents as Tools" pattern and is used by the Supervisor Agent.

## Overview

The Visualization Agent analyzes SQL query results and produces:
- **Visualizations**: Line charts, bar charts, pie charts, scatter plots, or tables
- **KPIs**: Key Performance Indicators with formatted values and trends
- **Insights**: Key findings and business recommendations
- **Metadata**: Chart reasoning, data statistics, and configuration

The agent uses Claude 3 Sonnet (or Claude 3.5 Sonnet with extended thinking API) to generate visualizations and includes a financial heuristics layer for pre-computed analysis.

## Architecture

```
┌─────────────────┐
│ Supervisor Agent│
└────────┬────────┘
         │
         │ calls visualization_agent_tool()
         │
         ▼
┌─────────────────────────────────────┐
│   visualization_agent_tool()        │  ← Main entry point (tool.py)
│   - Validates inputs                 │
│   - Applies heuristics               │
│   - Invokes Claude                   │
│   - Parses response                  │
│   - Returns JSON                     │
└────────┬────────────────────────────┘
         │
         ├──► FinancialDataHeuristics  ← Pre-computed analysis (heuristics.py)
         │    - Data type detection
         │    - Statistical analysis
         │    - Financial metrics
         │    - Chart recommendations
         │
         ├──► Claude Agent             ← LLM generation (tool.py)
         │    - System prompt
         │    - Thinking instructions
         │    - Few-shot examples
         │
         └──► Response Parser          ← JSON extraction (tool.py)
              - Thinking extraction
              - JSON sanitization
              - Response formatting
```

## Files

### `tool.py` (1,291 lines)
Main implementation file containing the visualization agent tool and all supporting functions.

#### Main Entry Point

**`visualization_agent_tool(sql_query: str, results: List[Dict[str, Any]], metadata: Optional[Dict[str, Any]] = None) -> str`**
- **Purpose**: Main entry point for the visualization agent tool
- **Parameters**:
  - `sql_query`: The SQL query that generated the results
  - `results`: List of dictionaries representing query results
  - `metadata`: Optional metadata dictionary (e.g., `question_id`, `source`)
- **Returns**: JSON string with format:
  ```json
  {
    "query": "<original SQL query>",
    "data": [<query results array>],
    "visualization": {
      "status": "complete",
      "kpis": [...],
      "data": {...},
      "visualization": {...},
      "insights": {...},
      "metadata": {...}
    },
    "agent_thinking": "<truncated thinking content>"
  }
  ```
- **Features**:
  - Validates inputs
  - Applies financial heuristics layer
  - Invokes Claude with system prompt and thinking instructions
  - Extracts thinking content (prompt-based or API-based)
  - Parses and formats response
  - Logs detailed thinking to CloudWatch (full version)
  - Returns truncated thinking in response (max 1000 chars)

#### Agent Management

**`_create_viz_agent() -> Agent`**
- Creates and initializes Strands Agent for visualization generation
- Implements singleton pattern for performance
- Loads system prompt from `prompts/viz/system.md`
- Configures Claude 3 Sonnet or Claude 3.5 Sonnet based on environment variables
- Returns initialized Strands Agent instance

#### File Loading

**`_load_file_from_paths(filename: str, base_paths: List[Path]) -> Optional[str]`**
- Loads files by trying multiple paths (Docker container, local development)
- Used for loading prompts, fewshots, and configuration files
- Returns file content as string if found, None otherwise

**`_load_thinking_instructions() -> Optional[str]`**
- Loads thinking instructions from `prompts/viz/thinking_instructions.md`
- Returns formatted thinking instructions string
- Falls back to inline instructions if file not found

#### Thinking Extraction

**`_extract_thinking_and_json(content: str) -> Tuple[Optional[str], str]`**
- Extracts `[THINKING]...[/THINKING]` and `[JSON]...[/JSON]` sections from Claude response
- Handles case-insensitive matching
- Returns tuple of (thinking_content, json_content)
- Used for prompt-based thinking extraction

**`_truncate_thinking_for_response(thinking_content: Optional[str], max_length: int = 1000) -> Optional[str]`**
- Truncates thinking content for inclusion in API response
- Prevents token limit issues when passed back to supervisor
- Cuts at word boundary and adds truncation indicator
- Default max length: 1000 characters

#### Claude Invocation

**`_invoke_with_extended_thinking_api(enhanced_message: str, system_prompt: str) -> Tuple[Optional[str], str, Dict[str, Any]]`**
- Invokes Claude 3.5 Sonnet via Bedrock with extended thinking enabled
- Uses boto3 directly to enable the `thinking` parameter
- Extracts thinking blocks and text blocks from response
- Returns tuple of (thinking_content, text_content, raw_response_dict)
- Used when `USE_EXTENDED_THINKING_API=true` and model is Claude 3.5 Sonnet

**`_invoke_with_prompt_thinking(enhanced_message: str, system_prompt: str) -> Tuple[Optional[str], str, Any]`**
- Invokes Claude using Strands Agent with prompt-based thinking
- Appends thinking instructions to message
- Extracts thinking from `[THINKING]` tags in response
- Returns tuple of (thinking_content, text_content, raw_response)
- Used when `USE_EXTENDED_THINKING_API=false` or model doesn't support extended thinking

#### Response Parsing

**`_parse_agent_response_with_thinking(text_content: str, thinking_content: Optional[str], sql_query: str, results: List[Dict[str, Any]], metadata: Optional[Dict[str, Any]] = None) -> str`**
- Parses and formats agent response into standardized JSON format
- Handles various response formats and ensures output matches expected schema
- Includes truncated thinking content in response (max 1000 chars)
- Full detailed thinking is logged separately
- Returns JSON string with format: `{query, data, visualization, agent_thinking}`

**`_sanitize_json_control_chars(json_str: str) -> str`**
- Sanitizes JSON string by escaping control characters inside string values
- Processes JSON character-by-character to properly escape control characters (ord < 32)
- Preserves JSON structure while fixing encoding issues
- Returns sanitized JSON string

**`_extract_content_from_response(response: Any) -> str`**
- Extracts text content from various response formats (Agent response, dict, string)
- Handles different Strands Agent response structures
- Returns extracted text content as string

#### Logging

The tool implements comprehensive logging:
- **`VIZ_AGENT_REQUEST`**: Logs request details (SQL query length, result count, metadata)
- **`VIZ_AGENT_RESPONSE`**: Logs response details (has_thinking, text_length, thinking_length)
- **`VIZ_AGENT_THINKING`**: Logs full detailed thinking content (up to 20,000 chars) for analysis
- All logs are JSON-formatted for easy parsing

### `heuristics.py` (681 lines)
Financial data heuristics layer that pre-processes SQL query results.

#### Main Class

**`FinancialDataHeuristics`**
- Analyzes SQL query results with financial-specific heuristics
- Performs data type detection, statistical analysis, financial metrics calculation
- Uses pandas DataFrame for efficient vectorized operations

**Methods:**
- **`__init__(rows: List[Dict[str, Any]], sql_query: str = "")`**: Initialize heuristics analyzer
- **`analyze() -> Dict[str, Any]`**: Perform complete financial heuristic analysis
- **`export_analysis() -> Dict[str, Any]`**: Export analysis as structured dictionary (alias for analyze())
- **`format_for_claude() -> str`**: Format analysis into text block for Claude prompt

**Internal Methods:**
- **`_detect_and_convert_types()`**: Detect and convert column types using pandas
- **`_calculate_statistics()`**: Calculate statistics for numeric columns (mean, median, std, etc.)
- **`_calculate_financial_metrics()`**: Calculate financial-specific metrics (growth rates, volatility, moving averages)
- **`_suggest_chart_type() -> Dict[str, Any]`**: Suggest best chart type based on data structure
- **`_suggest_kpis() -> List[Dict[str, Any]]`**: Suggest potential KPIs based on financial data
- **`_detect_patterns() -> Dict[str, Any]`**: Detect patterns and anomalies in financial data
- **`_extract_query_context() -> Dict[str, Any]`**: Extract context from SQL query
- **`_looks_like_date(col_name: str, sample_value: Any) -> bool`**: Check if column looks like a date
- **`_classify_volatility(cv: float) -> str`**: Classify volatility level (LOW/MODERATE/HIGH)
- **`_suggest_icon(column_name: str) -> str`**: Suggest appropriate icon based on column name
- **`_infer_semantic_role(column_name: str) -> str`**: Infer semantic role (revenue/cost/margin/user_volume)
- **`_format_financial_number(value: float, column_name: str = "") -> str`**: Format number with suffix (K/M/B) and currency
- **`_infer_query_type() -> str`**: Infer type of financial query (revenue_analysis, cost_analysis, etc.)
- **`_empty_analysis() -> Dict[str, Any]`**: Return empty analysis structure

#### Convenience Function

**`analyze_data(rows: List[Dict[str, Any]], sql_query: str = "") -> str`**
- Convenience function to analyze financial data and return formatted context
- Creates `FinancialDataHeuristics` instance and calls `format_for_claude()`
- Returns formatted financial heuristics context string

### `schema.py` (103 lines)
Pydantic schema definitions for visualization output validation.

#### Models

**`KPI`**: Individual KPI card
- `label: str`
- `value: str`
- `icon: str`
- `trend: Optional[str]`

**`AlternativeView`**: Alternative visualization option
- `type: str`
- `description: str`

**`Visualization`**: Visualization specification
- `type: str` (line_chart, bar_chart, pie_chart, scatter_plot, table)
- `title: str`
- `chart_data: Dict[str, Any]`
- `config: Dict[str, Any]`
- `alternative_views: List[AlternativeView]`

**`Recommendation`**: Business recommendation
- `category: str`
- `text: str`
- `color: str`

**`Insights`**: Business insights
- `key_findings: List[str]`
- `recommendations: List[Recommendation]`

**`DataInfo`**: Data information
- `columns: List[str]`
- `rows: List[Dict[str, Any]]`

**`VisualizationOutput`**: Complete visualization output structure (root model)
- `status: str` (default: "complete")
- `kpis: List[KPI]`
- `data: DataInfo`
- `visualization: Visualization`
- `insights: Insights`
- `metadata: Dict[str, Any]`

### `__init__.py` (15 lines)
Module initialization file that exports the main tool function.

**Exports:**
- `visualization_agent_tool`: Main entry point function

## Configuration

### Environment Variables

- **`USE_EXTENDED_THINKING_API`**: Enable extended thinking API (default: `false`)
  - `true`: Use API-based thinking with Claude 3.5 Sonnet
  - `false`: Use prompt-based thinking with Claude 3 Sonnet
- **`CLAUDE_MODEL_ID`**: Claude model ID (default: `anthropic.claude-3-sonnet-20240229-v1:0`)
- **`BEDROCK_REGION`**: AWS Bedrock region (default: `us-west-2`)

### Constants

- **`MAX_THINKING_LENGTH_RESPONSE`**: Max length for thinking in API response (1000 chars)
- **`MAX_LOG_RESPONSE_LENGTH`**: Max length for raw response in logs (50,000 chars)
- **`MAX_ERROR_PREVIEW_LENGTH`**: Max length for error response previews (2,000 chars)

## Prompt Files

The agent uses prompt files from `prompts/viz/`:

- **`system.md`**: System prompt defining the agent's role and capabilities
- **`thinking_instructions.md`**: Instructions for detailed thinking generation
- **`fewshots.md`**: Few-shot examples for visualization generation

## Thinking Content Handling

The agent implements two versions of thinking content:

1. **Short Version (Response)**: Truncated to max 1000 characters, included in `agent_thinking` field
   - Prevents token limit issues when passed back to supervisor
   - Includes truncation indicator: `"... [truncated for response - see logs for full thinking]"`

2. **Detailed Version (Logs)**: Full thinking content logged to CloudWatch
   - Logged via `VIZ_AGENT_THINKING` event
   - Up to 20,000 characters (truncated if longer)
   - Includes full analysis, reasoning, and decision-making process

## Usage Example

```python
from agents.viz import visualization_agent_tool

# SQL query results
sql_query = "SELECT week_start, SUM(revenue) as revenue FROM ..."
results = [
    {"week_start": "2025-09-29", "revenue": 1155059.85},
    {"week_start": "2025-10-06", "revenue": 1888644.40},
    # ...
]

# Generate visualization
response_json = visualization_agent_tool(
    sql_query=sql_query,
    results=results,
    metadata={"question_id": "faq_002", "source": "faq_path"}
)

# Parse response
import json
response = json.loads(response_json)
visualization = response["visualization"]
agent_thinking = response["agent_thinking"]  # Truncated version
```

## Dependencies

- **strands-agents**: Strands Agents SDK for agent management
- **pandas**: Data analysis and manipulation
- **numpy**: Numerical operations
- **scipy**: Statistical functions (z-score for anomaly detection)
- **pydantic**: Data validation and schema definition
- **boto3**: AWS SDK for Bedrock API calls (extended thinking)

## Error Handling

The tool includes comprehensive error handling:
- Input validation (missing parameters, wrong types)
- Heuristics layer failures (continues without heuristics)
- JSON parsing errors (multiple fallback strategies)
- Claude invocation errors (returns error response)
- Logging errors (non-fatal, continues execution)

## Performance Optimizations

- **Singleton Agent**: Agent instance is cached and reused
- **Heuristics Layer**: Pre-computes analysis to reduce Claude token usage
- **Efficient Parsing**: Multiple JSON extraction strategies for robustness
- **Truncated Thinking**: Reduces token usage in supervisor responses

## Testing

The agent can be tested using the FAQ HTTP test script:
```bash
python3 scripts/test_faq_http.py faq_002
```

This tests the full pipeline from FAQ lookup → SQL execution → Visualization generation.

## Logging

All logs are written to CloudWatch Logs under:
```
/aws/bedrock-agentcore/runtimes/{runtime_name}-DEFAULT
```

Key log events:
- `VIZ_AGENT_REQUEST`: Request details
- `VIZ_AGENT_RESPONSE`: Response summary
- `VIZ_AGENT_THINKING`: Full detailed thinking content

## Future Enhancements

- Support for Claude 3.5 Sonnet extended thinking API
- Additional chart types (heatmaps, treemaps, etc.)
- Custom visualization templates
- Multi-metric comparison visualizations
- Real-time data streaming visualizations

