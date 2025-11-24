# Thinking and Reasoning Instructions (Concise)

**MANDATORY**: You MUST include a [THINKING]...[/THINKING] block before the [JSON] block. This is required and cannot be omitted.

IMPORTANT: Document your reasoning briefly before generating JSON. Keep thinking concise to avoid token limits.

Your response MUST follow this exact structure:

[THINKING]
Briefly note:
1. Data pattern (temporal/categorical/numerical)
2. Chart type choice and why
3. Key metrics to highlight

Keep this section under 200 words and be concise.
[/THINKING]

[JSON]
{
  "query": "<the original SQL query from the input message>",
  "result": [<the original query results array from the input message>],
  "visualization": {
    "status": "complete",
    "kpis": [...],
    "data": {...},
    "visualization": {...},
    "insights": {...},
    "metadata": {...}
  }
}
[/JSON]

**CRITICAL REQUIREMENTS**:
- The [THINKING] section is MANDATORY and must always be included
- The [JSON] section must follow immediately after [THINKING]
- Keep thinking under 200 words
- Both sections must be present in every response

