# In-Depth Model Test Analysis

**Generated**: 2025-12-10 17:02:38

## Executive Summary

- **Total Tests**: 510
- **Successful**: 173 (33.9%)
- **Failed**: 337
- **Require Inference Profile**: 110

## Results by Provider

| Provider | Successful | Failed | Profile Required | Total | Success Rate |
|----------|------------|--------|------------------|-------|--------------|
| Amazon | 13 | 47 | 15 | 75 | 17.3% |
| Anthropic | 25 | 95 | 35 | 155 | 16.1% |
| Cohere | 0 | 15 | 0 | 15 | 0.0% |
| DeepSeek | 5 | 0 | 5 | 10 | 50.0% |
| Google | 15 | 0 | 0 | 15 | 100.0% |
| Meta | 0 | 60 | 35 | 95 | 0.0% |
| MiniMax | 5 | 0 | 0 | 5 | 100.0% |
| Mistral AI | 45 | 10 | 5 | 60 | 75.0% |
| Moonshot AI | 5 | 0 | 0 | 5 | 100.0% |
| NVIDIA | 10 | 0 | 0 | 10 | 100.0% |
| OpenAI | 20 | 0 | 0 | 20 | 100.0% |
| Qwen | 30 | 0 | 0 | 30 | 100.0% |
| TwelveLabs | 0 | 0 | 5 | 5 | 0.0% |
| Writer | 0 | 0 | 10 | 10 | 0.0% |

## Results by Use Case

| Use Case | Successful | Failed | Total | Success Rate |
|----------|------------|--------|-------|--------------|
| metadata | 35 | 67 | 102 | 34.3% |
| sql_authorization | 35 | 67 | 102 | 34.3% |
| sql_generation | 34 | 68 | 102 | 33.3% |
| supervisor | 34 | 68 | 102 | 33.3% |
| visualization | 35 | 67 | 102 | 34.3% |

## ⚠️ Parsing Issues Identified

Found 2 cases where response exists but text extraction failed:

- **amazon.titan-text-lite-v1** (Amazon) - supervisor
  - Response keys: inputTextTokenCount, results
  - Error: No text extracted from response - response structure unknown
- **amazon.titan-text-lite-v1** (Amazon) - sql_generation
  - Response keys: inputTextTokenCount, results
  - Error: No text extracted from response - response structure unknown

## Response Format Analysis

### amazon_results
Used by 13 models

- `amazon.titan-tg1-large` (Amazon)
- `amazon.titan-tg1-large` (Amazon)
- `amazon.titan-tg1-large` (Amazon)
- `amazon.titan-tg1-large` (Amazon)
- `amazon.titan-tg1-large` (Amazon)
- `amazon.titan-text-lite-v1` (Amazon)
- `amazon.titan-text-lite-v1` (Amazon)
- `amazon.titan-text-lite-v1` (Amazon)
- `amazon.titan-text-express-v1` (Amazon)
- `amazon.titan-text-express-v1` (Amazon)

### anthropic_list
Used by 25 models

- `anthropic.claude-3-5-sonnet-20241022-v2:0` (Anthropic)
- `anthropic.claude-3-5-sonnet-20241022-v2:0` (Anthropic)
- `anthropic.claude-3-5-sonnet-20241022-v2:0` (Anthropic)
- `anthropic.claude-3-5-sonnet-20241022-v2:0` (Anthropic)
- `anthropic.claude-3-5-sonnet-20241022-v2:0` (Anthropic)
- `anthropic.claude-3-5-haiku-20241022-v1:0` (Anthropic)
- `anthropic.claude-3-5-haiku-20241022-v1:0` (Anthropic)
- `anthropic.claude-3-5-haiku-20241022-v1:0` (Anthropic)
- `anthropic.claude-3-5-haiku-20241022-v1:0` (Anthropic)
- `anthropic.claude-3-5-haiku-20241022-v1:0` (Anthropic)

### chat_completion
Used by 125 models

- `nvidia.nemotron-nano-12b-v2` (NVIDIA)
- `nvidia.nemotron-nano-12b-v2` (NVIDIA)
- `nvidia.nemotron-nano-12b-v2` (NVIDIA)
- `nvidia.nemotron-nano-12b-v2` (NVIDIA)
- `nvidia.nemotron-nano-12b-v2` (NVIDIA)
- `qwen.qwen3-235b-a22b-2507-v1:0` (Qwen)
- `qwen.qwen3-235b-a22b-2507-v1:0` (Qwen)
- `qwen.qwen3-235b-a22b-2507-v1:0` (Qwen)
- `qwen.qwen3-235b-a22b-2507-v1:0` (Qwen)
- `qwen.qwen3-235b-a22b-2507-v1:0` (Qwen)

### mistral_outputs
Used by 10 models

- `mistral.mistral-7b-instruct-v0:2` (Mistral AI)
- `mistral.mistral-7b-instruct-v0:2` (Mistral AI)
- `mistral.mistral-7b-instruct-v0:2` (Mistral AI)
- `mistral.mistral-7b-instruct-v0:2` (Mistral AI)
- `mistral.mistral-7b-instruct-v0:2` (Mistral AI)
- `mistral.mixtral-8x7b-instruct-v0:1` (Mistral AI)
- `mistral.mixtral-8x7b-instruct-v0:1` (Mistral AI)
- `mistral.mixtral-8x7b-instruct-v0:1` (Mistral AI)
- `mistral.mixtral-8x7b-instruct-v0:1` (Mistral AI)
- `mistral.mixtral-8x7b-instruct-v0:1` (Mistral AI)

## Recommendations

### Fully Working Models (34 models)

- ✅ `amazon.titan-text-express-v1`
- ✅ `amazon.titan-tg1-large`
- ✅ `anthropic.claude-3-5-haiku-20241022-v1:0`
- ✅ `anthropic.claude-3-5-sonnet-20240620-v1:0`
- ✅ `anthropic.claude-3-5-sonnet-20241022-v2:0`
- ✅ `anthropic.claude-3-haiku-20240307-v1:0`
- ✅ `anthropic.claude-3-sonnet-20240229-v1:0`
- ✅ `deepseek.v3-v1:0`
- ✅ `google.gemma-3-12b-it`
- ✅ `google.gemma-3-27b-it`
- ✅ `google.gemma-3-4b-it`
- ✅ `minimax.minimax-m2`
- ✅ `mistral.magistral-small-2509`
- ✅ `mistral.ministral-3-14b-instruct`
- ✅ `mistral.ministral-3-3b-instruct`
- ✅ `mistral.ministral-3-8b-instruct`
- ✅ `mistral.mistral-7b-instruct-v0:2`
- ✅ `mistral.mistral-large-2402-v1:0`
- ✅ `mistral.mistral-large-2407-v1:0`
- ✅ `mistral.mistral-large-3-675b-instruct`
- ✅ `mistral.mixtral-8x7b-instruct-v0:1`
- ✅ `moonshot.kimi-k2-thinking`
- ✅ `nvidia.nemotron-nano-12b-v2`
- ✅ `nvidia.nemotron-nano-9b-v2`
- ✅ `openai.gpt-oss-120b-1:0`
- ✅ `openai.gpt-oss-20b-1:0`
- ✅ `openai.gpt-oss-safeguard-120b`
- ✅ `openai.gpt-oss-safeguard-20b`
- ✅ `qwen.qwen3-235b-a22b-2507-v1:0`
- ✅ `qwen.qwen3-32b-v1:0`
- ✅ `qwen.qwen3-coder-30b-a3b-v1:0`
- ✅ `qwen.qwen3-coder-480b-a35b-v1:0`
- ✅ `qwen.qwen3-next-80b-a3b`
- ✅ `qwen.qwen3-vl-235b-a22b`

### Parsing Improvements Needed
- 2 models have responses but failed parsing
- Review response formats and update extraction logic
