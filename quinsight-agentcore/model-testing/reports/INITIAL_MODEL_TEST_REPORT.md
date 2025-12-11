# Comprehensive Bedrock Model Test Report

**Generated**: 2025-12-10 14:26:34
**Test Date**: 2025-12-10T14:24:40.352477
**Region**: us-west-2
**Use Cases Tested**: supervisor
**Total Tests**: 10

## Executive Summary

- **Total Models Tested**: 10
- **Successful Models**: 5
- **Failed Models**: 2
- **Models Requiring Inference Profile**: 3
- **Overall Success Rate**: 50.0%

## Results by Provider

| Provider | Successful | Failed | Requires Profile | Total | Success Rate |
|----------|------------|--------|------------------|-------|--------------|
| Amazon | 0 | 1 | 1 | 2 | 0.0% |
| Anthropic | 0 | 0 | 2 | 2 | 0.0% |
| MiniMax | 1 | 0 | 0 | 1 | 100.0% |
| Mistral AI | 0 | 1 | 0 | 1 | 0.0% |
| NVIDIA | 1 | 0 | 0 | 1 | 100.0% |
| OpenAI | 1 | 0 | 0 | 1 | 100.0% |
| Qwen | 2 | 0 | 0 | 2 | 100.0% |

## ✅ Successful Models

These models successfully responded to test prompts:

| Model ID | Provider | Use Cases Working | Avg Response Time |
|----------|----------|-------------------|-------------------|
| `minimax.minimax-m2` | MiniMax | 1/1 | 6.56s |
| `nvidia.nemotron-nano-12b-v2` | NVIDIA | 1/1 | 1.48s |
| `openai.gpt-oss-120b-1:0` | OpenAI | 1/1 | 0.64s |
| `qwen.qwen3-235b-a22b-2507-v1:0` | Qwen | 1/1 | 0.68s |
| `qwen.qwen3-next-80b-a3b` | Qwen | 1/1 | 3.99s |

### Detailed Results - Successful Models

#### minimax.minimax-m2

**Provider**: MiniMax

**Supervisor Routing** (6.56s):
```
<reasoning>Alright, so here's what I need to do. The user is asking me to check if a given input is an FAQ request or a natural language question. The input is a JSON object, and it seems like it cont
```

**API Endpoint**: `bedrock-runtime.invoke_model`

**Request Payload**:
```json
{
  "messages": [
    {
      "role": "user",
      "content": "You are a supervisor agent. Given this input, determine if it's an FAQ request (has question_id) or a natural language question (has question).\n\nInput: {\"question\": \"Show me top 10 vendors by revenue for May 2025\"}\n\nRespond with JSON: {\"type\": \"nl_question\", \"reason\": \"brief explanation\"}"
    }
  ],
  "max_tokens": 500,
  "temperature": 0.7
}
```

---

#### nvidia.nemotron-nano-12b-v2

**Provider**: NVIDIA

**Supervisor Routing** (1.48s):
```
```json
{
  "type": "nl_question",
  "reason": "The input contains a natural language question asking for the top 10 vendors by revenue for May 2025, without a specific question_id."
}
```

```

**API Endpoint**: `bedrock-runtime.invoke_model`

**Request Payload**:
```json
{
  "messages": [
    {
      "role": "user",
      "content": "You are a supervisor agent. Given this input, determine if it's an FAQ request (has question_id) or a natural language question (has question).\n\nInput: {\"question\": \"Show me top 10 vendors by revenue for May 2025\"}\n\nRespond with JSON: {\"type\": \"nl_question\", \"reason\": \"brief explanation\"}"
    }
  ],
  "max_tokens": 500,
  "temperature": 0.7
}
```

---

#### openai.gpt-oss-120b-1:0

**Provider**: OpenAI

**Supervisor Routing** (0.64s):
```
<reasoning>The user wants the supervisor agent to determine if input is FAQ request (has question_id) or natural language question (has question). The input JSON has "question": "...". So it's natural
```

**API Endpoint**: `bedrock-runtime.invoke_model`

**Request Payload**:
```json
{
  "messages": [
    {
      "role": "user",
      "content": "You are a supervisor agent. Given this input, determine if it's an FAQ request (has question_id) or a natural language question (has question).\n\nInput: {\"question\": \"Show me top 10 vendors by revenue for May 2025\"}\n\nRespond with JSON: {\"type\": \"nl_question\", \"reason\": \"brief explanation\"}"
    }
  ],
  "max_tokens": 500,
  "temperature": 0.7
}
```

---

#### qwen.qwen3-235b-a22b-2507-v1:0

**Provider**: Qwen

**Supervisor Routing** (0.68s):
```
{"type": "nl_question", "reason": "The input contains a 'question' field with a natural language query requesting top vendors by revenue, rather than a 'question_id' indicating an FAQ lookup."}
```

**API Endpoint**: `bedrock-runtime.invoke_model`

**Request Payload**:
```json
{
  "messages": [
    {
      "role": "user",
      "content": "You are a supervisor agent. Given this input, determine if it's an FAQ request (has question_id) or a natural language question (has question).\n\nInput: {\"question\": \"Show me top 10 vendors by revenue for May 2025\"}\n\nRespond with JSON: {\"type\": \"nl_question\", \"reason\": \"brief explanation\"}"
    }
  ],
  "max_tokens": 500,
  "temperature": 0.7
}
```

---

#### qwen.qwen3-next-80b-a3b

**Provider**: Qwen

**Supervisor Routing** (3.99s):
```
{"type": "nl_question", "reason": "The input contains a natural language question asking for a specific data insight without a question_id."}
```

**API Endpoint**: `bedrock-runtime.invoke_model`

**Request Payload**:
```json
{
  "messages": [
    {
      "role": "user",
      "content": "You are a supervisor agent. Given this input, determine if it's an FAQ request (has question_id) or a natural language question (has question).\n\nInput: {\"question\": \"Show me top 10 vendors by revenue for May 2025\"}\n\nRespond with JSON: {\"type\": \"nl_question\", \"reason\": \"brief explanation\"}"
    }
  ],
  "max_tokens": 500,
  "temperature": 0.7
}
```

---

## ⚠️ Models Requiring Inference Profile

These models require an inference profile and cannot be invoked directly:

- `amazon.nova-pro-v1:0` (Amazon)
- `anthropic.claude-haiku-4-5-20251001-v1:0` (Anthropic)
- `anthropic.claude-sonnet-4-20250514-v1:0` (Anthropic)

## ❌ Failed Models

These models failed to respond or returned errors:

### ValidationException: Malformed input request: #: extraneous key [textGenerationConfig] is not permitted, reformat your in

- `amazon.nova-2-lite-v1:0` (Amazon) - Supervisor Routing

### ValidationException: {"code":"validation_error","message":"Failed to deserialize the JSON body into the target type: unkn

- `mistral.voxtral-mini-3b-2507` (Mistral AI) - Supervisor Routing

## Recommendations

### Models Ready for Production Use

- ✅ `minimax.minimax-m2` (MiniMax) - All use cases working
- ✅ `nvidia.nemotron-nano-12b-v2` (NVIDIA) - All use cases working
- ✅ `openai.gpt-oss-120b-1:0` (OpenAI) - All use cases working
- ✅ `qwen.qwen3-235b-a22b-2507-v1:0` (Qwen) - All use cases working
- ✅ `qwen.qwen3-next-80b-a3b` (Qwen) - All use cases working

### Next Steps

1. Review successful models for your use cases
2. Test successful models with real application workloads
3. For models requiring inference profiles, set up inference profiles if needed
4. Monitor performance and costs for selected models
