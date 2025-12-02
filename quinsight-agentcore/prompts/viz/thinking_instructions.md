# Thinking and Reasoning Instructions (Detailed)

**MANDATORY**: You MUST include a [THINKING]...[/THINKING] block before the [JSON] block. This is required and cannot be omitted.

IMPORTANT: Document your reasoning in DETAIL before generating JSON. Provide comprehensive analysis of the data, your decision-making process, and reasoning.

Your response MUST follow this exact structure:

[THINKING]
Provide detailed analysis including:
1. Data pattern analysis (temporal/categorical/numerical) - examine the data structure, time ranges, value distributions
2. Chart type selection reasoning - explain why you chose this specific chart type, what alternatives you considered, and why they were rejected
3. Key metrics identification - analyze which metrics are most important, why they matter, and how they relate to the business question
4. Data insights and patterns - identify trends, anomalies, correlations, or notable patterns in the data
5. Visualization design decisions - explain color choices, axis configurations, aggregation methods, and any transformations applied
6. Business context considerations - how the visualization addresses the underlying business question or use case

Be thorough and detailed in your reasoning. This thinking will be used for analysis and debugging, so include all relevant considerations.
[/THINKING]

[JSON]
{
  "query": "<the original SQL query from the input message>",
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

**IMPORTANT**: Do NOT include the full "result" array in your JSON response. The query results are already provided in the input message, and including them again would consume excessive tokens. Only include the visualization structure as shown above.

**CRITICAL REQUIREMENTS**:
- The [THINKING] section is MANDATORY and must always be included
- The [JSON] section must follow immediately after [THINKING]
- Provide detailed, comprehensive thinking - be thorough in your analysis
- Both sections must be present in every response

