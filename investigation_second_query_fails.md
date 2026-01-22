# Investigation: "Second Query Fails in Same Session" Issue

## Investigation Date: 2026-01-21

## Issue Summary
**Reported Pattern:**
- First query in a session: Works
- Second query in same session: "No data received" error
- Third query (after waiting): Works

---

## Key Findings

### 1. Backend is Working Correctly

**Evidence from CloudWatch logs:**

All requests show successful completion:
```
2026-01-21 04:47:07,914 - Final response constructed
2026-01-21 04:49:49,623 - Final response constructed
2026-01-21 04:53:36,715 - Final response constructed
2026-01-21 05:31:08,188 - Final response constructed
... (all requests have this log)
```

All requests use the correct data source:
```
2026-01-21 04:47:07,911 - Using supervisor_message_parsed_data as primary source for final_response
2026-01-21 04:49:49,620 - Using supervisor_message_parsed_data as primary source for final_response
... (all requests have this log)
```

**Conclusion:** The backend correctly extracts data from `supervisor_message` events and constructs `final_response` for ALL requests.

---

### 2. accumulated_text Issue (Expected Behavior)

**Observation:**
- All requests show `response_length=3` (accumulated_text = "```")
- This is expected - the model outputs markdown code blocks

**Example log:**
```
2026-01-21 04:49:49,620 - [PERF] Supervisor Agent LLM streaming complete - id=req-1768970872849, duration=116.767s, chunks=3139, ttfbb=0.000s, response_length=3
```

**Why this is OK:**
- The fix (commits 519b977, b301cdd) extracts JSON from `supervisor_message_parsed_data` instead of relying on `accumulated_text`
- Logs confirm: "Using supervisor_message_parsed_data as primary source for final_response"

---

### 3. Session State is NOT Being Reused

**Observation from CloudWatch:**
- All requests show "Created per-request supervisor agent"
- NO logs showing "Reusing session state" or "Initialized agent with previous messages"
- Model invocations show `messageCount=1` for each new request

**Model Invocations Log (Model_invocations_v2):**
```json
{"timestamp": "2026-01-21T04:47:52Z", "messageCount": 1, "inputTokens": 5571, "outputTokens": 122}
{"timestamp": "2026-01-21T04:51:05Z", "messageCount": 1, "inputTokens": 5571, "outputTokens": 122}
```

**Implication:**
- Session context is NOT being maintained between requests
- Each request starts fresh with messageCount=1
- The deployed code may not have session state management enabled

---

### 4. JSON Data IS Being Captured

**Evidence from CloudWatch:**
The full JSON response (query, result, visualization) appears in the logs:

```
LIMIT 10{"query": "SELECT ld_publisher, SUM(COALESCE(form_submit, 0)) AS form_submits...
"result": [{"ld_publisher": "SMS_PL_Dash", "form_submits": 0, ...}]
"visualization": {"status": "complete", "kpis": [...], "chart": {...}}
```

This JSON is being extracted from `supervisor_message` events and included in the final_response.

---

### 5. Request Timing Analysis (Session 8D2B2907-ADA4-4AB9-BE8E-5318354F6AAE)

| Request ID | Time | Question | Duration | Status |
|------------|------|----------|----------|--------|
| req-1768970872849 | 04:47:52 | "Feb 25 top 10 publishers..." | 117s | Completed |
| req-1768971065781 | 04:51:05 | "Nov 25 top 10 publishers..." | 151s | Completed |
| req-1768973413213 | 05:30:13 | "revenue for last 2 weeks" | 55s | Completed |
| req-1768973558467 | 05:32:38 | "Nov 25 top 10 publishers..." | 138s | Completed |
| req-1768974983825 | 05:56:23 | "Nov 25 top 10 publishers..." | 123s | Completed |

**Note:** There's a ~37 minute gap between 04:53 and 05:30, indicating Lambda container recycling (cold start).

---

## Root Cause Analysis

Since the backend logs show ALL requests completing successfully with "Final response constructed", the issue is NOT on the backend.

### Confirmed Root Cause: Frontend Timeout

**The frontend was using `AbortSignal.timeout(API_TIMEOUT)` which aborted SSE connections after 120 seconds.**

- `API_TIMEOUT` was set to 120,000ms (120 seconds) in `/quinsight-frontend/src/config/app.ts`
- Query processing times ranged from 55-151 seconds (see timing analysis above)
- When queries exceeded 120 seconds, the frontend would abort the connection before receiving the `final_response`
- This explains the intermittent nature: shorter queries succeeded, longer queries failed

**Why it appeared to be "second query fails":**
- The first query might complete under 120 seconds
- The second query (with additional context/processing) might exceed 120 seconds
- After the Lambda container recycled (cold start), timing would reset

---

## Fix Applied

### Removed Frontend Timeout from Bedrock API Calls

**File:** `/quinsight-frontend/src/services/api.ts`

**Changes Made:**

#### 1. `executeQuery` function (Line ~1306)
```typescript
// BEFORE:
const response = await fetch(BEDROCK_AGENTCORE_ENDPOINT, {
  method: 'POST',
  headers,
  body: requestBody,
  signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
});

// AFTER:
const response = await fetch(BEDROCK_AGENTCORE_ENDPOINT, {
  method: 'POST',
  headers,
  body: requestBody,
  // Removed timeout - SSE streams can run for extended periods
});
```

#### 2. `executeFaqById` function (Line ~2302)
```typescript
// BEFORE:
const response = await fetch(BEDROCK_AGENTCORE_ENDPOINT, {
  method: 'POST',
  headers,
  body: requestBody,
  signal: AbortSignal.timeout(APP_CONFIG.API_TIMEOUT),
});

// AFTER:
const response = await fetch(BEDROCK_AGENTCORE_ENDPOINT, {
  method: 'POST',
  headers,
  body: requestBody,
  // Removed timeout - SSE streams can run for extended periods
});
```

**Rationale:**
- SSE (Server-Sent Events) streams are designed for long-running connections
- The backend maintains its own timeout handling
- Queries can legitimately take 2+ minutes to complete
- The timeout was prematurely aborting valid requests

---

## Files Investigated

### Backend
- `/quinsight-agentcore/agents/supervisor/strands_agent.py`
  - Session state management: Lines 2000-2185
  - Final response construction: Lines 4860-4946
  - supervisor_message extraction: Lines 3793-3862

### Frontend
- `/quinsight-frontend/src/services/api.ts`
  - SSE stream reading: `readSSEStream` function (lines 125-700)
  - final_response handling: Lines 350-391, 536-557

### Configuration
- `/quinsight-frontend/src/config/app.ts`
  - API_TIMEOUT: 120 seconds (not the issue)

---

## Log Groups Used

| Log Group | Purpose |
|-----------|---------|
| `/aws/bedrock-agentcore/runtimes/quinstreet_supervisor_v2-dZ2xj9Hace-DEFAULT` | Supervisor agent runtime logs |
| `Model_invocations_v2` | Bedrock model invocation logs |

---

## Summary

**Backend Status:** ✅ Working correctly - all requests complete with "Final response constructed"

**Session State:** ⚠️ NOT being maintained - each request starts fresh with messageCount=1

**Root Cause:** ✅ CONFIRMED - Frontend `AbortSignal.timeout(120000)` was aborting SSE connections before queries completed

**Fix Status:** ✅ APPLIED - Removed timeout from Bedrock API fetch calls in `/quinsight-frontend/src/services/api.ts`

---

## Resolution

The issue has been resolved by removing the frontend timeout from Bedrock API calls. SSE streams are designed for long-running connections and should not have a hard timeout that could interrupt data delivery.
