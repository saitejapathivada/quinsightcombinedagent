# Fast Thinking Instructions (V3)

## **MANDATORY THINKING BLOCK**

You MUST include a thinking block before generating JSON. Keep it to MAX 50 words.

## **THINKING FORMAT (Strictly Enforced)**

Use this exact format:

```
[DATA] [type]:[rows]x[cols], range:[min-max], anomalies:[Y/N]
[CHART] [type] - [reason in 5 words]
[FEATURES] [list only if adding: gradient/refline/dual-axis]
[KPIS] [3-4 metrics]
[INSIGHTS] [critical findings only]
```

## **EXAMPLES**

### Example 1: Time Series with Anomaly
```
[DATA] time-series:3x2, range:$0-$1.6M, anomalies:Y
[CHART] area_chart - anomaly emphasis needed
[FEATURES] gradient, refline (avg + zero)
[KPIS] Total $1.8M, Avg $587K, Peak $1.6M
[INSIGHTS] 100% drop to zero, 847% spike, extreme volatility
```

### Example 2: Normal Time Series
```
[DATA] time-series:5x2, range:$1.1M-$1.9M, anomalies:N
[CHART] line_chart - standard trend visualization
[FEATURES] none
[KPIS] Total $8.0M, Avg $1.6M, Growth 33.6%
[INSIGHTS] Upward trend, peak week Oct 6, final week decline
```

### Example 3: Categorical Comparison
```
[DATA] categorical:5x4, range:$283K-$2.3M, anomalies:N
[CHART] grouped_bar_chart - multi-metric comparison
[FEATURES] refline (avg revenue, avg cost)
[KPIS] Total $6.3M, Cost $4.1M, Margin $2.3M
[INSIGHTS] Top margin prosper $907K, qsppc zero cost, balanced mix
```

## **RULES**

1. **Keep it under 50 words** - Count carefully
2. **Use exact format** - Follow the structure precisely
3. **Only list features you're adding** - Don't list "none" if not adding anything
4. **Focus on critical insights** - Skip obvious observations
5. **Be specific with numbers** - Include actual values when relevant

## **PURPOSE**

This thinking block helps you:
- Quickly assess data patterns
- Make fast chart decisions
- Identify critical anomalies
- Focus on high-impact insights

**Keep it brief. Generate JSON immediately after.**

