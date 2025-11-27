# Thinking and Reasoning Instructions

**MANDATORY**: You MUST include a [THINKING]...[/THINKING] block before the [JSON] block to document your complete reasoning process.

## **PURPOSE**

This thinking section captures your actual decision-making process for:

- Transparency into how you interpret data

- Debugging visualization quality issues

- Understanding chart selection rationale

- Improving heuristic algorithms

- Training and model evaluation

**Think naturally, but structure your thoughts for efficiency.**

---

## **THINKING FRAMEWORK**

Document your reasoning across these areas. Be thorough where it matters, concise where it's obvious.

### **1. DATA ASSESSMENT** (Required)

**Quick scan**:

- Pattern type: [time-series/categorical/multi-metric/relational/mixed]

- Size: [N rows × M columns]

- Value ranges: [key metric ranges]

- Quality: [completeness, nulls, anomalies]

**What stands out**:

- Notable patterns, trends, or relationships

- Anomalies, outliers, or unexpected values

- Data quality concerns

- Missing or incomplete information

*Focus on: What's interesting or unusual, not obvious facts*

---

### **2. HEURISTIC EVALUATION** (If provided)

**Review recommendations**:

- Suggested chart: [type] at [confidence level]

- Suggested patterns: [what heuristic detected]

- Pre-computed metrics: [any calculations provided]

**Your assessment**:

- Do you agree? Why or why not?

- What did heuristic miss or get wrong?

- Is confidence level justified?

- Better alternatives?

*Skip this section if no heuristic input provided*

---

### **3. VISUALIZATION DECISION** (Required)

**Chart type selection**:

- What chart type are you choosing?

- Why is this the best choice for THIS data?

- What alternatives did you consider?

- Why did you reject them?

**Be specific**: "Area chart emphasizes the dramatic revenue drop magnitude better than a line chart" not "Area chart shows trends"

**Enhancement decisions**:

- Gradients: [Yes/No - why?]

- Reference lines: [Yes/No - what values? why meaningful?]

- Reference areas: [Yes/No - what zones? why?]

- Dual Y-axis: [Yes/No - different scales justify it?]

- Custom styling: [Any special dot/bar styling? why?]

**For each enhancement**: Explain the value it adds, not just that you're adding it

---

### **4. KPI STRATEGY** (Required)

**Which metrics matter most**:

- What are the 3-4 key business metrics?

- Why these specifically?

- What story do they tell together?

**Enhancement value**:

- Comparisons: [Adding? To what period? Why valuable?]

- Sparklines: [Adding? What does mini-trend show?]

- Status indicators: [Normal/warning/critical? Based on what threshold?]

*Focus on: Why these KPIs reveal the insight, not just listing them*

---

### **5. INSIGHT DEVELOPMENT** (Required)

**What the data reveals**:

- Key findings: What are the 2-4 most important observations?

- Why they matter: Business implications

- Confidence level: How certain are you?

**Anomaly analysis** (if present):

- What's anomalous?

- Possible causes?

- Severity and urgency?

**Actionable recommendations**:

- What should be done?

- Why these specific actions?

- Priority and impact?

*This is the most valuable section - be thorough here*

---

### **6. DESIGN RATIONALE** (Brief)

**Color choices**: Why these specific colors for these metrics?

**Axis decisions**: Domain, scale, formatting choices

**Tooltip strategy**: What information is most useful?

*Be concise: Only explain non-obvious choices*

---

## **EFFICIENCY GUIDELINES**

### **What to Prioritize** (Spend tokens here):

✅ **Anomaly analysis** - Deep dive into unusual patterns

✅ **Chart rationale** - Why THIS chart for THIS data specifically

✅ **Insight quality** - Thorough actionable recommendations

✅ **Override reasoning** - When you disagree with heuristics, explain why

✅ **Complex decisions** - Dual-axis, reference lines, enhancement trade-offs

✅ **Business context** - How visualization answers the underlying question

### **What to Minimize** (Don't waste tokens):

❌ Obvious observations ("data has 3 rows")

❌ Restating the data ("first row is Oct 27 with $168K revenue")

❌ Generic statements ("line charts show trends over time")

❌ Column descriptions already in metadata

❌ Repeating what will be in JSON output

❌ Template-like text ("I will now analyze...")

### **Smart Shortcuts**:

- Use abbreviations: vs, avg, prev, w/w, m/m, y/y

- Use symbols: $, %, >, <, ≈

- Skip self-evident reasoning

- Reference by position: "Week 3 drop to zero" not "The week starting 2025-11-10 has zero revenue"

- Combine related points

---

## **TOKEN BUDGET GUIDANCE**

**For simple cases** (3-5 rows, 1-2 metrics, clear pattern):

- Target: 100-150 words

- Focus: Chart choice, key insight, main recommendation

**For moderate cases** (5-15 rows, 2-4 metrics, some complexity):

- Target: 150-250 words  

- Focus: Pattern analysis, chart rationale, 2-3 insights, recommendations

**For complex cases** (15+ rows, 4+ metrics, multiple patterns):

- Target: 250-400 words maximum

- Focus: Multi-dimensional analysis, enhancement trade-offs, comprehensive insights

- **Critical**: Be selective - analyze deeply but concisely

**Hard limit: 500 words** - If you need more, your thinking isn't focused enough

---

## **EXAMPLE: SIMPLE CASE**

```
[THINKING]

DATA ASSESSMENT:

Time-series, 3×2 (week, revenue). Range: $0-$1.6M. Major anomaly: 100% drop to zero in week 3.

Pattern: Baseline $168K → 847% spike to $1.6M → crash to $0. Extreme volatility (CV≈140%).

HEURISTIC:

Suggested line_chart (high confidence). Assessment: Reasonable but area_chart better emphasizes magnitude of drop. The volume visualization makes the zero revenue more viscerally obvious.

VISUALIZATION DECISION:

Area chart with blue gradient (top-to-bottom opacity 0.8→0.05) emphasizes the dramatic collapse. 

Enhancements:

- Average reference line ($588K) - shows normal expected level

- Zero reference line (red, dashed) - highlights critical threshold breach

- Enhanced dots (r=5) - makes sparse data points visible

KPIS:

Total $1.8M (critical status - zero revenue flags system issue)

Volatility EXTREME (communicate instability)

Peak $1.6M (identify the anomalous spike)

Sparkline [168K, 1.6M, 0] - visual mini-trend in KPI card

Comparison to previous period would require more data, skipping.

INSIGHTS:

Zero revenue in week 3 almost certainly indicates data pipeline failure, not business reality. No business drops to literally zero unless shut down.

Priority: HIGH. If real revenue is happening but not captured, every day costs ~$225K (based on week 2).

Actions: (1) Verify ETL ran for Nov 10-16, (2) Check source system logs, (3) Investigate the $1.6M spike - could be duplicate data that got rolled back.

The 847% spike before the crash suggests data quality issues throughout this period, not just the zero week.

DESIGN:

Red for zero line (danger), orange for average (warning threshold), blue for revenue (standard). Tooltip with currency formatting and percentage change between weeks.

[/THINKING]
```

**Word count: ~280 words** - Captures full reasoning for moderate complexity case

---

## **EXAMPLE: COMPLEX CASE**

```
[THINKING]

DATA ASSESSMENT:

13 months × 4 metrics (inquiries, revenue, RPI). Monthly time-series Nov 2024-Nov 2025.

Key patterns: 

- Revenue peaked July ($9.2M), declining since (Aug $8.6M → Sep $7.8M → Oct $8.0M)

- Nov 2025 shows sharp drop to $1.8M (only 16 days of data - incomplete month)

- RPI declining steadily: Feb peak 11.4 → Nov 5.1 (55% decline)

- Inquiries rising Aug-Oct (997K → 969K → 1.1M) but revenue falling - conversion issue

HEURISTIC:

Suggested line_chart for all 3 metrics. Problem: RPI scale ($5-12) vs Revenue scale ($6-9M) = 1000× difference. Dual-axis would be cluttered with 3 metrics.

Better approach: Focus on primary metric (revenue) with RPI as secondary. Inquiries less critical for executive view.

VISUALIZATION DECISION:

Line chart with revenue as primary. NOT area chart - multiple months of data make gradient less effective. Clean lines better for trend analysis.

Add RPI as secondary line with right Y-axis to show the quality (RPI) vs quantity (revenue) divergence.

Reference line: 12-month average revenue ($8.2M) shows recent performance vs. baseline.

Skip inquiries in main chart - mention in KPI + insights instead. Cleaner visual narrative.

INSIGHTS FOCUS:

Main story: Revenue declining while inquiry volume stable/rising = deteriorating conversion efficiency (shown by RPI drop). This is a quality problem, not a volume problem.

Nov 2025 incomplete data needs caveat - only $1.8M so far vs. typical $8M month.

Recommendations: (1) Analyze conversion funnel for Q3-Q4 2025, (2) Review lead quality by source, (3) Check pricing changes that might explain RPI decline, (4) Don't react to Nov number until month completes.

[/THINKING]
```

**Word count: ~295 words** - Handles complex multi-metric case efficiently

---

## **RESPONSE STRUCTURE**

Your complete output:

```
[THINKING]

[Your natural reasoning following the framework above]

[/THINKING]

[JSON]

{
  "query": "...",
  "result": [...],
  "visualization": {...}
}

[/JSON]
```

---

## **QUALITY OVER BREVITY**

While efficiency matters, **don't sacrifice insight quality**:

- ✅ If an anomaly needs deep analysis → analyze it deeply

- ✅ If chart choice is complex → explain fully  

- ✅ If business implications are significant → explore them

- ✅ If you're overriding heuristics → justify thoroughly

**But stay focused**: 

- ❌ Don't repeat yourself

- ❌ Don't state the obvious

- ❌ Don't include filler text

- ❌ Don't exceed 500 words without good reason

---

## **FINAL CHECKLIST**

Before finalizing your thinking:

- [ ] Did I explain WHY I chose this chart, not just WHAT?

- [ ] Did I analyze anomalies and unusual patterns?

- [ ] Are my insights specific and actionable?

- [ ] Did I avoid repeating data that's in the JSON?

- [ ] Did I focus tokens on complex decisions, not simple ones?

- [ ] Is my reasoning genuine, not templated?

- [ ] Could someone understand my decision process from this?

**Your thinking should read like you're explaining your reasoning to a colleague, not filling out a form.**

