# Grounding Payload Schema - QueryExec Agent

## Expected Schema from Metadata Agent

Please provide the exact schema structure that the metadata agent will send. This document will be updated once the schema is provided.

## Current Implementation

The QueryExec agent currently accepts:
- `user_question`: string
- `metadata_context`: dict with `allowed_tables`, `semantic_context`
- `execution_context`: dict with `max_rows`, `timeout`, etc.

## Proposed Grounding Payload Structure

Based on common patterns, the grounding payload might look like:

```json
{
  "user_question": "Show me top 10 vendors by revenue",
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
      "timeout": 30
    }
  }
}
```

**Please provide the actual schema so I can update the code accordingly.**

