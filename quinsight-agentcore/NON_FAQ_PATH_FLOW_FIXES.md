# Non-FAQ Path Flow - Gaps Identified and Fixed

## Flow Overview
**Complete Flow:** Supervisor → Metadata → Supervisor → QueryExec → Supervisor → Viz → Supervisor

## Gaps Identified and Fixed

### 1. ✅ Parameter Name Mismatch
**Issue:** Supervisor prompt used `metadata_agent_tool(user_question=...)` but actual tool signature is `metadata_agent_tool(question=...)`

**Fix:** Updated supervisor prompt to use correct parameter name `question=`

### 2. ✅ Metadata Agent Response Format Documentation
**Issue:** Supervisor prompt described wrong format (`{allowed_tables, semantic_context, constraints}`) instead of Harsha's actual format

**Fix:** Updated prompt to document Harsha's actual format:
```json
{
  "tables": ["table1", "table2"],
  "columns": ["col1", "col2"],
  "joins": [...],
  "filters": [...],
  "group_by": [...],
  "aggregations": [...],
  "formulas": [...],
  "order_by": [...],
  "limit": 10,
  "having": [...],
  "question": "..."
}
```

### 3. ✅ JSON String Parsing Instructions
**Issue:** Supervisor agent wasn't clearly instructed to parse JSON string responses from tools

**Fix:** Added explicit instructions:
- All tools return JSON strings - must parse using `json.loads()` to extract objects
- Parse metadata_agent_tool response to get grounding payload object
- Parse query_exec_agent_tool response to get query, data, status, columns
- Parse visualization_agent_tool response to get visualization object

### 4. ✅ Error Handling Instructions
**Issue:** Supervisor agent wasn't instructed on error handling at each step

**Fix:** Added error handling instructions:
- Check for "error" field in metadata_agent_tool response
- Check status field in query_exec_agent_tool response (must be "SUCCESS")
- Stop flow and return error if any step fails

### 5. ✅ Grounding Payload Conversion
**Issue:** Need to convert Harsha's format to QueryExec format

**Fix:** Added `_convert_metadata_agent_grounding()` function in QueryExec tool that:
- Detects Harsha's format (has "tables" and "columns" keys)
- Converts to QueryExec expected format automatically
- Handles all field mappings (tables → allowed_tables, filters/joins/aggregations → semantic_context, limit → constraints.max_rows)

### 6. ✅ Supervisor Handler Message
**Issue:** Handler message didn't emphasize JSON parsing requirements

**Fix:** Updated handler message to explicitly mention:
- Parse JSON strings from all tool responses
- Extract objects before passing to next tool
- Check for errors at each step

## Complete Flow Steps (After Fixes)

1. **Supervisor receives question** (no question_id)
   - Handler builds message instructing supervisor agent to follow Non-FAQ path

2. **Supervisor calls metadata_agent_tool(question=question)**
   - Returns JSON string with Harsha's grounding format
   - Supervisor agent parses JSON string to extract grounding payload object
   - Checks for "error" field - if present, returns error and stops

3. **Supervisor calls query_exec_agent_tool(user_question=question, grounding=grounding_payload_object)**
   - QueryExec tool detects Harsha's format and converts automatically
   - Generates SQL, validates, executes on Redshift
   - Returns JSON string with query results
   - Supervisor agent parses JSON string to extract response object
   - Checks status field - if not "SUCCESS", returns error and stops

4. **Supervisor calls visualization_agent_tool(sql_query=query, results=data, metadata={...})**
   - Generates KPIs, charts, insights
   - Returns JSON string with visualization object
   - Supervisor agent parses JSON string to extract visualization

5. **Supervisor returns complete response**
   - Combines query, data, and visualization into final JSON response
   - Handler yields the result

## Key Components

### Metadata Agent Tool
- **File:** `agents/metadata/tool.py`
- **Signature:** `metadata_agent_tool(question: str, instructions_type: str = "default") -> str`
- **Returns:** JSON string with Harsha's grounding format

### QueryExec Agent Tool
- **File:** `agents/queryexec/tool.py`
- **Signature:** `query_exec_agent_tool(user_question: str, grounding: Optional[Dict] = None, ...) -> str`
- **Handles:** Automatic format conversion from Harsha's format to internal format
- **Returns:** JSON string with query execution results

### Visualization Agent Tool
- **File:** `agents/viz/tool.py`
- **Signature:** `visualization_agent_tool(sql_query: str, results: List[Dict], metadata: Optional[Dict] = None) -> str`
- **Returns:** JSON string with visualization object

### Supervisor Agent
- **File:** `agents/supervisor/strands_agent.py`
- **Orchestrates:** Complete flow by calling tools in sequence
- **Parses:** All JSON string responses from tools
- **Handles:** Errors at each step

## Testing Checklist

- [ ] Metadata agent returns valid grounding payload
- [ ] Supervisor agent parses metadata response correctly
- [ ] QueryExec agent converts Harsha's format correctly
- [ ] QueryExec agent generates and executes SQL successfully
- [ ] Supervisor agent parses QueryExec response correctly
- [ ] Visualization agent generates visualizations successfully
- [ ] Supervisor agent combines all results into final response
- [ ] Error handling works at each step
- [ ] Final response has correct structure: {query, data, visualization}

