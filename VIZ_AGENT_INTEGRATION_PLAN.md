# Plan: Add Viz Agent to Harsha's Branch (`feature/faq-with-supervisor`)

## Overview
Extend Harsha's branch with Viz Agent integration as a local tool (no CDK changes needed).

---

## 📋 Files to Add/Update

### **1. Viz Agent Files (Add to `agents/viz/`)**

#### **Files to Add:**
- ✅ `agents/viz/tool.py` - Main tool implementation (local tool, not runtime)
- ✅ `agents/viz/app.py` - Local testing entrypoint (optional, for dev)

#### **Files to Update:**
- ✅ `agents/viz/__init__.py` - Export `visualization_agent_tool`
- ⚠️ `agents/viz/heuristics.py` - Check if same or needs update
- ⚠️ `agents/viz/schema.py` - Check if same or needs update
- ✅ `prompts/viz/system.md` - Update with our detailed version (260 lines vs 96 lines)
- ✅ `prompts/viz/fewshots.md` - Update if needed (currently empty in both)

#### **Files to Remove (if present):**
- ❌ `agents/viz/Dockerfile` - Not needed (tool only, no separate runtime)
- ❌ `agents/viz/server.py` - Not needed (A2A server, we use local tool)
- ❌ `agents/viz/agent_graph.py` - Not needed (runtime-specific)
- ❌ `config/agents/viz.yaml` - Not needed (runtime config)

---

### **2. Supervisor Agent Updates**

#### **File to Update:**
- ✅ `agents/supervisor/strands_agent.py`

#### **Changes Needed:**
1. **Import Viz Tool** (after line ~32):
   ```python
   # Import visualization agent tool
   try:
       from agents.viz import visualization_agent_tool
   except ImportError as e:
       logging.warning(f"Failed to import visualization_agent_tool: {e}")
       visualization_agent_tool = None
   ```

2. **Add to Tools List** (after `_tools = [fetch_faq_data]`):
   ```python
   if visualization_agent_tool:
       _tools.append(visualization_agent_tool)
       logger.info("Visualization agent tool added to supervisor tools")
   else:
       logger.warning("Visualization agent tool not available")
   ```

3. **Update System Prompt** (in default prompt, add viz tool description):
   ```python
   2. visualization_agent_tool: Generate visualizations, charts, KPIs, and insights from query results
      - Use when: You have SQL query results that need visualization
      - Parameters: sql_query (str), results (List[Dict]), metadata (Optional[Dict])
      - Returns: JSON string with visualization, KPIs, insights, and recommendations
   ```

4. **Extend FAQ Path** (in `handler` function, after `fetch_faq_data`):
   ```python
   # After getting faq_result successfully:
   if results and visualization_agent_tool:
       try:
           logger.info(f"Generating visualization: id={request_id}, rows={row_count}")
           viz_start = time.time()
           
           metadata = {"question_id": question_id, "source": "faq_path"}
           viz_response_str = visualization_agent_tool(
               sql_query=sql_query,
               results=results,
               metadata=metadata
           )
           
           viz_duration = time.time() - viz_start
           logger.info(f"Visualization generated: id={request_id}, duration={viz_duration:.2f}s")
           
           # Parse visualization response
           try:
               viz_response = json.loads(viz_response_str)
               viz_obj = viz_response.get("visualization", {})
               result = {
                   "query": viz_response.get("query", sql_query),
                   "data": viz_response.get("result", results),
                   "visualization": viz_obj
               }
           except json.JSONDecodeError as e:
               logger.error(f"Failed to parse visualization response: {e}")
               result = {
                   "query": sql_query,
                   "data": results
               }
       except Exception as e:
           logger.error(f"Visualization generation failed: {e}", exc_info=True)
           result = {
               "query": sql_query,
               "data": results
           }
   else:
       result = {
           "query": sql_query,
           "data": results
       }
   ```

---

### **3. Dependencies**

#### **File to Check:**
- ⚠️ `requirements.txt` - Ensure `pydantic>=2.0.0` is present (for schema validation)

---

### **4. Dockerfile**

#### **Status:**
- ✅ **No changes needed** - Already copies `agents/` and `prompts/` directories
- ✅ Viz Agent code will be automatically included

---

## 🔄 Integration Flow

### **Current Flow (Harsha's Branch):**
```
User → Supervisor Runtime
  ↓
Supervisor receives question_id
  ↓
Supervisor calls fetch_faq_data(question_id)
  ↓
FAQ Lambda → DynamoDB → Redshift
  ↓
Returns {query, data}
```

### **Extended Flow (With Viz Agent):**
```
User → Supervisor Runtime
  ↓
Supervisor receives question_id
  ↓
Supervisor calls fetch_faq_data(question_id)
  ↓
FAQ Lambda → DynamoDB → Redshift
  ↓
Returns {query, data}
  ↓
Supervisor calls visualization_agent_tool(sql_query, results, metadata)
  ↓
Viz Agent generates:
  - Chart.js configurations
  - KPIs
  - Insights
  - Recommendations
  ↓
Returns {query, data, visualization: {...}}
```

---

## ✅ Checklist

### **Files to Add:**
- [ ] `agents/viz/tool.py` (copy from current branch)
- [ ] `agents/viz/app.py` (copy from current branch, optional)

### **Files to Update:**
- [ ] `agents/viz/__init__.py` (export visualization_agent_tool)
- [ ] `agents/supervisor/strands_agent.py` (add viz tool integration)
- [ ] `prompts/viz/system.md` (update with detailed version - 260 lines)
- [ ] `prompts/viz/fewshots.md` (update if needed)
- [ ] `requirements.txt` (verify pydantic>=2.0.0)

### **Files to Remove (if present):**
- [ ] `agents/viz/Dockerfile`
- [ ] `agents/viz/server.py`
- [ ] `agents/viz/agent_graph.py`
- [ ] `config/agents/viz.yaml`

### **Files to Check/Compare:**
- [ ] `agents/viz/heuristics.py` (check if same, may need update)
- [ ] `agents/viz/schema.py` (check if same, may need update)
- [x] `agents/supervisor/Dockerfile` (already copies agents/ and prompts/, no changes needed)

---

## 📝 Summary

**Total Files to Add:** 2 (`tool.py`, `app.py`)  
**Total Files to Update:** 5 (`__init__.py`, `strands_agent.py`, `system.md`, `fewshots.md`, `requirements.txt`)  
**Total Files to Remove:** 4 (if present: Dockerfile, server.py, agent_graph.py, viz.yaml)  
**CDK Changes:** ❌ None needed  
**Dockerfile Changes:** ❌ None needed  

---

## 🚀 Steps to Implement

1. Check out Harsha's branch: `git checkout feature/faq-with-supervisor`
2. Create new branch: `git checkout -b feature/faq-with-supervisor-viz-integration`
3. Copy `tool.py` and `app.py` from current branch
4. Update `__init__.py` to export tool
5. Update `prompts/viz/system.md` with our detailed version (260 lines)
6. Update `prompts/viz/fewshots.md` if needed
7. Update `strands_agent.py` with viz integration
8. Verify `requirements.txt` has pydantic
9. Check/update `heuristics.py` and `schema.py` if different
10. Remove runtime-specific files (Dockerfile, server.py, etc.)
11. Test locally
12. Commit and push

---

**Estimated Effort:** ~30 minutes  
**Complexity:** Low (mostly file copying and small code additions)

