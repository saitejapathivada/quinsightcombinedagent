# Complete Flow Documentation - QueryExec Agent Integration

## End-to-End Flow

```
User Request
  ↓
Metadata Agent
  ↓ (creates grounding payload)
  {
    "allowed_tables": [...],
    "semantic_context": {...},
    "constraints": {...}
  }
  ↓
Supervisor Agent (receives question + grounding)
  ↓
  Calls query_exec_agent_tool(user_question, grounding=grounding_payload)
  ↓
QueryExec Agent
  ↓
  1. Normalizes grounding payload to internal format
  2. Generates SQL query using Claude 3 Sonnet
  3. Validates/authorizes SQL (hybrid: Python + LLM)
  4. Executes query on Redshift (if authorized)
  5. Returns structured results:
     {
       "user_question": "...",
       "query": "SELECT ...",
       "status": "SUCCESS",
       "authorized": true,
       "rows_returned": 10,
       "columns": [...],
       "data": [...],
       "performance": {...},
       "audit_trail": {...}
     }
  ↓
Supervisor Agent (receives query results)
  ↓
  Calls visualization_agent_tool(sql_query, results=data, metadata={...})
  ↓
Visualization Agent
  ↓
  Generates visualizations, KPIs, insights
  ↓
  Returns:
  {
    "query": "...",
    "result": [...],
    "visualization": {
      "status": "complete",
      "kpis": [...],
      "data": {...},
      "visualization": {...},
      "insights": {...},
      "metadata": {...}
    }
  }
  ↓
Supervisor Agent
  ↓
  Returns complete response to user
```

## Request Format

### Input to Supervisor Agent

```json
{
  "question": "Show me top 10 vendors by revenue for May 2025",
  "grounding": {
    "allowed_tables": [
      {
        "table_name": "vendors",
        "columns": ["vendor_id", "vendor_name", "revenue", "date"],
        "schema": "quinsight"
      }
    ],
    "semantic_context": {
      "date_range": "May 2025",
      "filters": {}
    },
    "constraints": {
      "max_rows": 10,
      "timeout": 30,
      "request_id": "req-1234567890"
    }
  }
}
```

## Step-by-Step Process

### Step 1: Metadata Agent → Supervisor Agent

**Metadata Agent** analyzes the user question and creates a grounding payload:
- Identifies relevant tables and columns
- Extracts semantic context (date ranges, filters, etc.)
- Sets execution constraints (max_rows, timeout)

**Sends to Supervisor**:
```json
{
  "question": "Show me top 10 vendors by revenue",
  "grounding": { ... }
}
```

### Step 2: Supervisor Agent → QueryExec Agent

**Supervisor Agent** receives the request and:
1. Extracts `question` and `grounding` from payload
2. Calls `query_exec_agent_tool`:
   ```python
   query_exec_agent_tool(
       user_question="Show me top 10 vendors by revenue",
       grounding=grounding_payload
   )
   ```

### Step 3: QueryExec Agent Processing

**QueryExec Agent**:
1. **Normalizes grounding payload**:
   - `grounding.allowed_tables` → `metadata_context.allowed_tables`
   - `grounding.semantic_context` → `metadata_context.semantic_context`
   - `grounding.constraints` → `execution_context`

2. **Generates SQL**:
   - Uses QueryExec Agent instance (Claude 3 Sonnet)
   - Incorporates allowed tables, columns, and semantic context
   - Returns SQL query

3. **Authorizes SQL**:
   - Python security checks (dangerous keywords, SELECT only)
   - LLM semantic validation (matches user intent)
   - Returns authorization result

4. **Executes on Redshift** (if authorized):
   - Connects to Redshift using environment variables
   - Executes SQL query
   - Returns results as List[Dict]

5. **Returns structured response**:
   ```json
   {
     "user_question": "Show me top 10 vendors by revenue",
     "query": "SELECT vendor_name, revenue FROM vendors ORDER BY revenue DESC LIMIT 10",
     "tables_used": ["vendors"],
     "status": "SUCCESS",
     "authorized": true,
     "authorization_message": "Query authorized",
     "rows_returned": 10,
     "columns": ["vendor_name", "revenue"],
     "data": [
       {"vendor_name": "Vendor A", "revenue": 100000},
       {"vendor_name": "Vendor B", "revenue": 95000}
     ],
     "performance": {
       "sql_generation_ms": 1234.56,
       "authorization_ms": 234.56,
       "query_execution_ms": 567.89,
       "total_ms": 2037.01
     },
     "audit_trail": {
       "tables_accessed": ["vendors"],
       "columns_accessed": ["vendor_name", "revenue"],
       "request_id": "req-1234567890",
       "authorized": true
     }
   }
   ```

### Step 4: Supervisor Agent → Visualization Agent

**Supervisor Agent** receives query results and:
1. Extracts SQL query, columns, and data
2. Calls `visualization_agent_tool`:
   ```python
   visualization_agent_tool(
       sql_query=query_exec_result["query"],
       results=query_exec_result["data"],
       metadata={"source": "queryexec", "columns": query_exec_result["columns"]}
   )
   ```

### Step 5: Visualization Agent Processing

**Visualization Agent**:
1. Analyzes data using heuristics
2. Generates KPIs (up to 4)
3. Creates visualization configuration (Recharts format)
4. Generates insights and recommendations
5. Returns complete visualization payload

### Step 6: Supervisor Agent → User

**Supervisor Agent** combines results and returns:
```json
{
  "query": "SELECT ...",
  "data": [...],
  "visualization": {
    "status": "complete",
    "kpis": [...],
    "data": {...},
    "visualization": {...},
    "insights": {...},
    "metadata": {...}
  }
}
```

## Code Implementation

### Supervisor Handler Updates

**File**: `agents/supervisor/strands_agent.py`

**Changes**:
1. Extracts `grounding` from payload
2. Includes grounding in message to supervisor agent
3. Supervisor agent (LLM) automatically calls tools based on prompt

### QueryExec Agent Updates

**File**: `agents/queryexec/tool.py`

**Changes**:
1. Added `grounding` parameter
2. Added `_normalize_grounding_payload()` function
3. Maintains backward compatibility

### Supervisor Prompt Updates

**File**: `prompts/supervisor/system.md`

**Changes**:
1. Documents grounding payload format
2. Clear workflow: QueryExec → Visualization
3. Instructions to always call visualization after successful query

## Error Handling

### QueryExec Agent Errors

- **UNAUTHORIZED**: SQL generated but failed authorization
  - Supervisor should explain to user, do NOT call visualization
- **FAILED**: SQL execution failed
  - Supervisor should explain error, do NOT call visualization
- **ERROR**: Processing error
  - Supervisor should explain error, do NOT call visualization

### Visualization Agent Errors

- If visualization fails, supervisor should return query results without visualization
- Never fail the entire request if visualization fails

## Testing

### Test Case 1: Full Flow with Grounding

```json
{
  "question": "Show me top 10 vendors by revenue",
  "grounding": {
    "allowed_tables": [{"table_name": "vendors", "columns": ["id", "name", "revenue"]}],
    "constraints": {"max_rows": 10}
  }
}
```

**Expected**:
1. QueryExec generates SQL
2. QueryExec executes on Redshift
3. Visualization agent generates KPIs and charts
4. Complete response returned

### Test Case 2: Without Grounding

```json
{
  "question": "Show me top 10 vendors by revenue"
}
```

**Expected**:
1. QueryExec attempts to infer tables
2. May fail authorization if tables not allowed
3. Returns appropriate error message

## Notes

- Grounding payload is optional but recommended
- Supervisor agent automatically orchestrates the flow
- Visualization is always called after successful query execution
- All errors are handled gracefully with user-friendly messages

