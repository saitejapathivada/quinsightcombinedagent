# Grounding Payload Integration - QueryExec Agent

## Overview

The QueryExec agent has been updated to accept a **grounding payload** from the metadata agent while maintaining **full backward compatibility** with the existing format.

## Grounding Payload Schema

The metadata agent should send a grounding payload with the following structure:

```json
{
  "allowed_tables": [
    {
      "table_name": "vendors",
      "columns": ["vendor_id", "vendor_name", "revenue", "date"],
      "schema": "quinsight"
    }
  ],
  "semantic_context": {
    "date_range": "May 2025",
    "filters": {},
    "hints": {}
  },
  "constraints": {
    "max_rows": 10,
    "timeout": 30,
    "request_id": "req-1234567890"
  }
}
```

### Schema Fields

**allowed_tables** (array, required):
- List of table objects with:
  - `table_name` (string): Name of the table
  - `columns` (array of strings): Allowed columns for this table
  - `schema` (string, optional): Schema name (default: "quinsight")

**semantic_context** (object, optional):
- `date_range` (string): Date range hint (e.g., "May 2025")
- `filters` (object): Additional filter hints
- `hints` (object): Other semantic hints

**constraints** (object, optional):
- `max_rows` (integer): Maximum rows to return (default: 5000)
- `timeout` (integer): Query timeout in seconds (default: 300)
- `request_id` (string): Request identifier for audit trail

## Integration Flow

```
Metadata Agent
  ↓
  Generates grounding payload
  ↓
Supervisor Agent
  ↓
  Receives grounding payload
  ↓
  Calls query_exec_agent_tool(user_question, grounding=grounding_payload)
  ↓
QueryExec Agent
  ↓
  Normalizes grounding payload to internal format
  ↓
  Generates SQL → Authorizes → Executes
```

## Code Changes

### 1. Updated `query_exec_agent_tool` Function

**Location**: `agents/queryexec/tool.py`

**Changes**:
- Added `grounding` parameter (optional)
- Maintains backward compatibility with `metadata_context` and `execution_context`
- If `grounding` is provided, it takes precedence

**Signature**:
```python
@tool
def query_exec_agent_tool(
    user_question: str,
    grounding: Optional[Dict[str, Any]] = None,
    metadata_context: Optional[Dict[str, Any]] = None,
    execution_context: Optional[Dict[str, Any]] = None
) -> str:
```

### 2. Added Normalization Function

**Location**: `agents/queryexec/tool.py`

**Function**: `_normalize_grounding_payload()`

**Purpose**: Converts grounding payload format to internal `metadata_context` and `execution_context` format.

**Mapping**:
- `grounding.allowed_tables` → `metadata_context.allowed_tables`
- `grounding.semantic_context` → `metadata_context.semantic_context`
- `grounding.constraints.max_rows` → `execution_context.max_rows`
- `grounding.constraints.timeout` → `execution_context.timeout`
- `grounding.constraints.request_id` → `execution_context.request_id`

### 3. Updated Supervisor Prompt

**Location**: `prompts/supervisor/system.md`

**Changes**:
- Documented grounding payload format
- Updated examples to show grounding payload usage
- Maintained documentation for legacy format

## Usage Examples

### With Grounding Payload (Preferred)

```python
grounding = {
    "allowed_tables": [
        {"table_name": "vendors", "columns": ["id", "name", "revenue"], "schema": "quinsight"}
    ],
    "semantic_context": {"date_range": "May 2025"},
    "constraints": {"max_rows": 10}
}

result = query_exec_agent_tool(
    user_question="Show me top 10 vendors by revenue",
    grounding=grounding
)
```

### Legacy Format (Still Supported)

```python
result = query_exec_agent_tool(
    user_question="Show me top 10 vendors by revenue",
    metadata_context={
        "allowed_tables": [{"table_name": "vendors", "columns": ["name", "revenue"]}]
    },
    execution_context={"max_rows": 10}
)
```

### Minimal (No Metadata)

```python
result = query_exec_agent_tool(
    user_question="Show me top 10 vendors by revenue"
)
```

## Backward Compatibility

✅ **Fully backward compatible**:
- Existing code using `metadata_context` and `execution_context` continues to work
- No breaking changes to existing integrations
- Grounding payload is optional

## Testing

### Test Cases

1. **Grounding Payload**: Verify normalization works correctly
2. **Legacy Format**: Verify backward compatibility
3. **Mixed Format**: Verify grounding takes precedence over legacy params
4. **Empty Grounding**: Verify fallback to legacy or defaults

### Test Example

```python
# Test normalization
from agents.queryexec.tool import _normalize_grounding_payload

grounding = {
    "allowed_tables": [{"table_name": "vendors", "columns": ["id", "name"]}],
    "constraints": {"max_rows": 10}
}

metadata, execution = _normalize_grounding_payload(grounding=grounding)
assert metadata["allowed_tables"] == grounding["allowed_tables"]
assert execution["max_rows"] == 10
```

## Migration Guide

### For Metadata Agent

Update metadata agent to send grounding payload:

```python
grounding_payload = {
    "allowed_tables": [...],
    "semantic_context": {...},
    "constraints": {...}
}

# Pass to supervisor
supervisor.call_tool("query_exec_agent_tool", 
    user_question=question,
    grounding=grounding_payload
)
```

### For Supervisor Agent

Supervisor agent should pass grounding payload directly:

```python
# If metadata agent provides grounding
if grounding_payload:
    result = query_exec_agent_tool(
        user_question=question,
        grounding=grounding_payload
    )
else:
    # Fallback to legacy or minimal
    result = query_exec_agent_tool(user_question=question)
```

## Notes

- Grounding payload takes precedence over legacy parameters
- All existing functionality remains unchanged
- No changes required to existing code unless you want to use grounding payload
- Internal processing remains the same (normalized to existing format)

