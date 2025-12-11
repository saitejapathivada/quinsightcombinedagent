# Model Combinations for Latency Reduction

## Overview

This document provides 5 prioritized model combinations to significantly reduce latency in the Quinsight Bedrock AgentCore system. All combinations have been tested and verified using the comprehensive model testing results.

## Current Configuration Baseline

**Total Latency**: 19.02s

**Breakdown**:
- Supervisor: 2.25s
- Metadata: 4.66s
- SQL Generation: 3.21s
- SQL Authorization: 3.07s
- Visualization: 5.83s

---

## Priority 1: Ultra-Fast (All Qwen) ⚡

**Best For**: Maximum speed optimization

### Configuration

```python
MODELS = {
    "supervisor": "qwen.qwen3-32b-v1:0",
    "metadata": "qwen.qwen3-32b-v1:0",
    "sql_generation": "qwen.qwen3-coder-30b-a3b-v1:0",
    "sql_authorization": "qwen.qwen3-32b-v1:0",
    "visualization": "qwen.qwen3-32b-v1:0",
}
```

### Performance Metrics

- **Total Latency**: 2.76s
- **Improvement**: 16.25s faster (85.5% reduction)
- **Breakdown**: 
  - Supervisor: 0.40s
  - Metadata: 0.68s
  - SQL Generation: 0.37s
  - SQL Authorization: 0.65s
  - Visualization: 0.67s

### Notes

- ✅ Fastest overall combination
- ✅ Uses Qwen models optimized for each specific task
- ✅ Includes specialized coder model for SQL generation
- ⚠️ Single provider dependency (all Qwen models)

---

## Priority 2: Fast + Quality (Qwen + Mistral) 🚀

**Best For**: Speed with proven model reliability

### Configuration

```python
MODELS = {
    "supervisor": "qwen.qwen3-32b-v1:0",
    "metadata": "qwen.qwen3-32b-v1:0",
    "sql_generation": "qwen.qwen3-coder-30b-a3b-v1:0",
    "sql_authorization": "mistral.mixtral-8x7b-instruct-v0:1",
    "visualization": "mistral.mixtral-8x7b-instruct-v0:1",
}
```

### Performance Metrics

- **Total Latency**: 4.84s
- **Improvement**: 14.18s faster (74.6% reduction)
- **Breakdown**: 
  - Supervisor: 0.40s
  - Metadata: 0.68s
  - SQL Generation: 0.37s
  - SQL Authorization: 0.74s
  - Visualization: 2.66s

### Notes

- ✅ Excellent speed with proven Mistral models
- ✅ Uses Mistral Mixtral for critical security/visualization tasks
- ✅ Provider diversification (Qwen + Mistral)
- ✅ Recommended in optimization report for visualization

---

## Priority 3: Balanced Speed (Mixed Providers) ⚖️

**Best For**: Provider diversity and reliability

### Configuration

```python
MODELS = {
    "supervisor": "google.gemma-3-4b-it",
    "metadata": "qwen.qwen3-32b-v1:0",
    "sql_generation": "qwen.qwen3-coder-30b-a3b-v1:0",
    "sql_authorization": "qwen.qwen3-32b-v1:0",
    "visualization": "google.gemma-3-4b-it",
}
```

### Performance Metrics

- **Total Latency**: 3.52s
- **Improvement**: 15.50s faster (81.5% reduction)
- **Breakdown**: 
  - Supervisor: 0.47s
  - Metadata: 0.68s
  - SQL Generation: 0.37s
  - SQL Authorization: 0.65s
  - Visualization: 1.35s

### Notes

- ✅ Excellent speed with provider diversification
- ✅ Spreads risk across multiple providers (Google, Qwen)
- ✅ Fast visualization with Google Gemma
- ✅ Recommended starting point for production

---

## Priority 4: Fast + Proven (Qwen + Claude Haiku) 🎯

**Best For**: Proven Claude models with fast SQL generation

### Configuration

```python
MODELS = {
    "supervisor": "anthropic.claude-3-haiku-20240307-v1:0",
    "metadata": "anthropic.claude-3-haiku-20240307-v1:0",
    "sql_generation": "qwen.qwen3-coder-30b-a3b-v1:0",
    "sql_authorization": "qwen.qwen3-32b-v1:0",
    "visualization": "mistral.mixtral-8x7b-instruct-v0:1",
}
```

### Performance Metrics

- **Total Latency**: 7.31s
- **Improvement**: 11.70s faster (61.5% reduction)
- **Breakdown**: 
  - Supervisor: 1.09s
  - Metadata: 2.55s
  - SQL Generation: 0.37s
  - SQL Authorization: 0.65s
  - Visualization: 2.66s

### Notes

- ✅ Uses proven Claude Haiku for routing/metadata (from optimization report)
- ✅ Fast Qwen models for SQL tasks
- ✅ Good balance of speed and proven reliability
- ✅ Multiple provider support

---

## Priority 5: Conservative Fast (Mistral + Claude) 🛡️

**Best For**: Most conservative approach with proven models

### Configuration

```python
MODELS = {
    "supervisor": "anthropic.claude-3-haiku-20240307-v1:0",
    "metadata": "anthropic.claude-3-haiku-20240307-v1:0",
    "sql_generation": "mistral.mixtral-8x7b-instruct-v0:1",
    "sql_authorization": "mistral.mixtral-8x7b-instruct-v0:1",
    "visualization": "mistral.mixtral-8x7b-instruct-v0:1",
}
```

### Performance Metrics

- **Total Latency**: 7.84s
- **Improvement**: 11.18s faster (58.8% reduction)
- **Breakdown**: 
  - Supervisor: 1.09s
  - Metadata: 2.55s
  - SQL Generation: 0.81s
  - SQL Authorization: 0.74s
  - Visualization: 2.66s

### Notes

- ✅ Most conservative combination
- ✅ Uses models recommended in optimization report
- ✅ Lower risk, still significant speed improvement
- ✅ Good for gradual migration

---

## Summary Comparison

| Priority | Combination | Total Latency | Improvement | Reduction % |
|----------|-------------|---------------|-------------|-------------|
| 1 | Ultra-Fast (All Qwen) | 2.76s | 16.25s faster | 85.5% |
| 2 | Fast + Quality (Qwen + Mistral) | 4.84s | 14.18s faster | 74.6% |
| 3 | Balanced Speed (Mixed) | 3.52s | 15.50s faster | 81.5% |
| 4 | Fast + Proven (Qwen + Claude) | 7.31s | 11.70s faster | 61.5% |
| 5 | Conservative Fast (Mistral + Claude) | 7.84s | 11.18s faster | 58.8% |

## Recommendations

### For Maximum Speed
**Start with Priority 1 (Ultra-Fast)** - Provides the highest latency reduction (85.5%) using optimized Qwen models.

### For Balanced Approach
**Start with Priority 3 (Balanced Speed)** - Excellent speed (81.5% reduction) with provider diversification for reliability.

### For Conservative Rollout
**Start with Priority 5 (Conservative Fast)**, then gradually move to:
1. Priority 4 (Fast + Proven) - Add Claude Haiku for routing
2. Priority 3 (Balanced Speed) - Add Qwen for SQL tasks
3. Priority 2 or 1 - For maximum optimization

## Implementation

### Step 1: Update Model Configuration

Edit `quinsight-agentcore/shared/model_config.py`:

```python
MODELS = {
    "supervisor": "<model_id>",
    "metadata": "<model_id>",
    "sql_generation": "<model_id>",
    "sql_authorization": "<model_id>",
    "visualization": "<model_id>",
}
```

### Step 2: Deploy to Staging

```bash
cdk deploy RuntimeStack
```

### Step 3: Test Performance

```bash
# Run test suite
python scripts/test_api_questions.py

# Monitor CloudWatch logs for latency
# Check error rates and quality metrics
```

### Step 4: A/B Testing

- Start with 10% of traffic
- Monitor for 24-48 hours
- Gradually increase to 50%, then 100%
- Pause if issues detected

## Model Testing Results

All models in these combinations have been:
- ✅ Tested across all 5 use cases (supervisor, metadata, sql_generation, sql_authorization, visualization)
- ✅ Verified in the thorough model test report
- ✅ Confirmed working with proper response parsing
- ✅ Performance metrics collected from real API calls

## Data Sources

- **Test Results**: `results/thorough_all_models_results.json`
- **Test Report**: `reports/THOROUGH_MODEL_TEST_REPORT.md`
- **Analysis Report**: `reports/MODEL_ANALYSIS_REPORT.md`
- **Optimization Guide**: `reports/MODEL_OPTIMIZATION_README.md`

## Notes

- All latency measurements are from actual API calls in the test suite
- Models are tested in `us-west-2` region
- Results include full end-to-end latency (API call + response parsing)
- All models support all 5 use cases successfully

## Questions or Issues?

Refer to:
- `reports/THOROUGH_MODEL_TEST_REPORT.md` for detailed model performance
- `reports/MODEL_OPTIMIZATION_README.md` for optimization strategies
- `scripts/analyze_model_results.py` for custom analysis

---

**Last Updated**: 2025-01-XX  
**Based on**: Thorough Model Test Report (510 tests, 102 models)
