# API Specification for Quinsight Frontend

**Document Version:** 1.0  
**Last Updated:** December 2024  
**Frontend Repository:** Quinsight-Frontend

---

## Table of Contents

1. [Overview](#overview)
2. [Authentication](#authentication)
3. [CORS Configuration](#cors-configuration)
4. [API Endpoints](#api-endpoints)
5. [Priority Levels](#priority-levels)
6. [Testing](#testing)

---

## Overview

This document specifies all API endpoints required by the Quinsight frontend application. All endpoints must support Azure AD bearer token authentication and proper CORS configuration.

### Base URLs

- **API Gateway Base URL:** `https://f4q273rej2.execute-api.us-west-2.amazonaws.com/prod`
- **Bedrock AgentCore Endpoint:** `https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/arn%3Aaws%3Abedrock-agentcore%3Aus-west-2%3A635442761850%3Aruntime%2Fquinstreet_supervisor-CsMGXK5qRI/invocations?qualifier=DEFAULT`

---

## Authentication

All API endpoints (except Bedrock direct calls) require:

### Headers
```
Authorization: Bearer <Azure AD Access Token>
Content-Type: application/json
```

### Token Validation
- Backend must validate Azure AD bearer tokens
- Return `401 Unauthorized` if token is invalid or expired
- Return `403 Forbidden` if user lacks required permissions

---

## CORS Configuration

**CRITICAL:** All endpoints must include the following CORS headers:

### Required CORS Headers
```
Access-Control-Allow-Origin: http://localhost:3000,https://<production-domain>
Access-Control-Allow-Headers: Authorization,Content-Type
Access-Control-Allow-Methods: GET,POST,OPTIONS
Access-Control-Allow-Credentials: true
```

### Preflight Requests
- Handle `OPTIONS` requests for all endpoints
- Return appropriate CORS headers in preflight response

### Allowed Origins
- Development: `http://localhost:3000`
- Production: (To be configured based on Amplify deployment)

---

## API Endpoints

### 1. Get FAQ Questions ⭐ **HIGH PRIORITY**

**Status:** ✅ Working (CORS fixed)

**Endpoint:** `GET /questions?activeRole={role}`

**Description:** Returns list of FAQ questions filtered by business unit role.

**Query Parameters:**
- `activeRole` (required, URL-encoded): Business unit role name
  - Examples: `activeRole=Credit` or `activeRole=Personal%20Loans`

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Example:**
```http
GET /questions?activeRole=Personal%20Loans HTTP/1.1
Host: f4q273rej2.execute-api.us-west-2.amazonaws.com
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
Content-Type: application/json
```

**Response (200 OK):**
```json
{
  "queries": [
    {
      "id": "faq_001",
      "question": "Revenue this month"
    },
    {
      "id": "faq_002",
      "question": "Revenue last month"
    }
  ],
  "activeRole": "Personal Loans",
  "count": 7
}
```

**Error Responses:**
- `400 Bad Request`: Invalid or missing `activeRole` parameter
- `401 Unauthorized`: Invalid or expired token
- `403 Forbidden`: User doesn't have access to the role

---

### 2. Execute Bedrock Query ⭐ **HIGH PRIORITY**

**Status:** ⚠️ Needs Update (add `activeRole` to request body)

**Endpoint:** `POST {BEDROCK_AGENTCORE_ENDPOINT}`

**Description:** Executes a natural language query using Bedrock AgentCore.

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
Accept: text/event-stream
```

**Request Body:**
```json
{
  "question_id": null,
  "question": "revenue for last month",
  "activeRole": "personal_loans"
}
```

**Note:** Currently sending `X-Active-Role` header, but backend should read from request body instead.

**Response:** Server-Sent Events (SSE) stream
```
Content-Type: text/event-stream

data: {"query": "SELECT ...", "data": [...], "visualization": {...}}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or expired token
- `400 Bad Request`: Invalid request body
- `500 Internal Server Error`: Backend processing error

---

### 3. Execute FAQ Query by ID ⭐ **HIGH PRIORITY**

**Status:** ⚠️ Needs Update (add `activeRole` to request body)

**Endpoint:** `POST {BEDROCK_AGENTCORE_ENDPOINT}`

**Description:** Executes a predefined FAQ question by ID.

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
Accept: text/event-stream
```

**Request Body:**
```json
{
  "question_id": "faq_001",
  "question": null,
  "activeRole": "personal_loans"
}
```

**Response:** Server-Sent Events (SSE) stream (same format as Execute Bedrock Query)

---

### 4. Create Session ⚠️ **MEDIUM PRIORITY**

**Status:** ❌ CORS Error (handled gracefully, but needs fixing)

**Endpoint:** `POST /session/create`

**Description:** Creates a new user session for tracking queries and metrics.

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "activeRole": "personal_loans"
}
```

**Response (200 OK):**
```json
{
  "sessionId": "session-abc123-def456-ghi789"
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or expired token
- `500 Internal Server Error`: Session creation failed

**Note:** Frontend generates local session ID if this endpoint fails, but backend session tracking is preferred.

---

### 5. Get Session Metrics ⚠️ **MEDIUM PRIORITY**

**Status:** ❌ CORS Error (handled gracefully, but needs fixing)

**Endpoint:** `GET /session/metrics/{sessionId}`

**Description:** Returns metrics for a specific session.

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response (200 OK):**
```json
{
  "questionsAsked": 5,
  "inputTokens": 1500,
  "outputTokens": 3000,
  "cost": {
    "bedrock": 0.05,
    "llm": 0.02,
    "redshift": 0.01,
    "infrastructure": 0.01,
    "total": 0.09
  }
}
```

**Error Responses:**
- `401 Unauthorized`: Invalid or expired token
- `404 Not Found`: Session not found

---

### 6. Get Recent Queries ⚠️ **LOW PRIORITY**

**Status:** ❌ CORS Error (optional feature)

**Endpoint:** `GET /queries/recent?activeRole={role}`

**Description:** Returns list of recently executed queries for the authenticated user. Queries are user-specific (identified by Azure AD token), with optional filtering by business unit role.

**Query Parameters:**
- `activeRole` (optional): Filter queries by business unit role. If not provided, returns all recent queries for the user across all roles.

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response (200 OK):**
```json
{
  "queries": [
    "revenue for last month",
    "top 5 clients by revenue",
    "show inquiries past 3 months"
  ]
}
```

**Implementation Notes:**
- User is identified from the Azure AD bearer token
- Backend should filter by authenticated user first, then by `activeRole` if provided
- **Important:** Users can be members of multiple roles, but when they select a role and access the dashboard, they are in that role's context
- When `activeRole` is provided, return only queries executed in that specific role context
- If `activeRole` is not provided, return all queries for the user across all roles (for backward compatibility)

**Note:** Frontend continues without this data if endpoint fails.

---

### 7. Get Saved Queries ⚠️ **LOW PRIORITY**

**Status:** ❌ CORS Error (optional feature)

**Endpoint:** `GET /queries/saved?activeRole={role}`

**Description:** Returns list of saved queries for the authenticated user. Queries are user-specific (identified by Azure AD token), with optional filtering by business unit role.

**Query Parameters:**
- `activeRole` (optional): Filter queries by business unit role. If not provided, returns all saved queries for the user across all roles.

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response (200 OK):**
```json
{
  "queries": [
    "revenue for last month",
    "top 5 clients by revenue"
  ]
}
```

**Implementation Notes:**
- User is identified from the Azure AD bearer token
- Backend should filter by authenticated user first, then by `activeRole` if provided
- **Important:** Users can be members of multiple roles, but when they select a role and access the dashboard, they are in that role's context
- When `activeRole` is provided, return only queries saved in that specific role context
- If `activeRole` is not provided, return all saved queries for the user across all roles (for backward compatibility)

---

### 8. Save Query ⚠️ **LOW PRIORITY**

**Status:** ❓ Unknown (not tested)

**Endpoint:** `POST /queries/save`

**Description:** Saves a query for the authenticated user. The query is associated with the user (identified by Azure AD token) and optionally tagged with a role.

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Request Body:**
```json
{
  "query": "revenue for last month",
  "activeRole": "personal_loans"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "id": "saved_query_123"
}
```

**Implementation Notes:**
- User is identified from the Azure AD bearer token
- Query is saved under the authenticated user's account
- **Important:** `activeRole` must be stored with the query to associate it with the role context in which it was saved
- When a user selects a role and saves a query, that query is tied to both the user AND the selected role
- Backend should associate the saved query with: user ID (from token) + activeRole (from request body)
- This allows users with multiple roles to have separate query lists per role

---

### 9. Get Infrastructure Spend ⚠️ **LOW PRIORITY**

**Status:** ❌ CORS Error (optional feature)

**Endpoint:** `GET /infrastructure/spend?activeRole={role}`

**Description:** Returns infrastructure spending metrics.

**Query Parameters:**
- `activeRole` (optional): Filter by business unit role

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response (200 OK):**
```json
{
  "last30Days": {
    "total": 1250.50,
    "dailyAvg": 41.68,
    "changePercent": 5.2,
    "breakdown": {
      "compute": 800.00,
      "storage": 300.00,
      "network": 150.50
    }
  },
  "sinceInception": {
    "total": 50000.00,
    "avgPerQuery": 0.25,
    "memberSince": "2024-01-15",
    "totalQueries": 200000,
    "mostExpensiveQuery": {
      "query": "complex aggregation query",
      "cost": 2.50
    }
  }
}
```

---

### 10. Get System Metrics ⚠️ **LOW PRIORITY**

**Status:** ❌ CORS Error (optional feature)

**Endpoint:** `GET /system/metrics?activeRole={role}`

**Description:** Returns system health and performance metrics.

**Query Parameters:**
- `activeRole` (optional): Filter by business unit role

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response (200 OK):**
```json
{
  "system": [
    {
      "id": "cpu",
      "label": "CPU Usage",
      "value": "45%",
      "status": "healthy",
      "description": "Current CPU utilization"
    }
  ],
  "database": [
    {
      "id": "redshift",
      "label": "Redshift",
      "value": "Active",
      "status": "healthy",
      "description": "Database connection status"
    }
  ]
}
```

---

### 11. Get System Health ⚠️ **LOW PRIORITY**

**Status:** ❓ Unknown (not tested)

**Endpoint:** `GET /health`

**Description:** Returns overall system health status.

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response (200 OK):**
```json
{
  "status": "healthy",
  "services": {
    "bedrock": true,
    "redshift": true,
    "llm": true
  },
  "message": "All systems operational"
}
```

---

### 12. Get Pipeline Status ⚠️ **LOW PRIORITY**

**Status:** ❓ Unknown (not tested)

**Endpoint:** `GET /query/pipeline/{sessionId}`

**Description:** Returns execution pipeline status for a query.

**Headers:**
```
Authorization: Bearer <token>
Content-Type: application/json
```

**Response (200 OK):**
```json
{
  "steps": [
    {
      "id": "parse",
      "label": "Parse Query",
      "status": "completed",
      "message": "Query parsed successfully"
    },
    {
      "id": "execute",
      "label": "Execute Query",
      "status": "running",
      "message": "Executing SQL query..."
    }
  ],
  "query": "revenue for last month",
  "sessionId": "session-abc123"
}
```

---

## Priority Levels

### ⭐ **HIGH PRIORITY** (Must Have)
1. ✅ **Get FAQ Questions** - Working, no changes needed
2. ⚠️ **Execute Bedrock Query** - Add `activeRole` to request body
3. ⚠️ **Execute FAQ Query by ID** - Add `activeRole` to request body
4. ⚠️ **CORS Configuration** - Fix CORS for all endpoints

### ⚠️ **MEDIUM PRIORITY** (Should Have)
5. **Create Session** - Fix CORS, add `activeRole` support
6. **Get Session Metrics** - Fix CORS

### ⚠️ **LOW PRIORITY** (Nice to Have)
7. **Get Recent Queries** - Fix CORS, add `activeRole` filtering
8. **Get Saved Queries** - Fix CORS, add `activeRole` filtering
9. **Save Query** - Implement if feature is needed
10. **Get Infrastructure Spend** - Fix CORS, add `activeRole` filtering
11. **Get System Metrics** - Fix CORS, add `activeRole` filtering
12. **Get System Health** - Implement if needed
13. **Get Pipeline Status** - Implement if pipeline feature is needed

---

## User Identification & Role-Based Filtering

### User Identification
- **All endpoints identify users via Azure AD bearer token**
- User ID/email is extracted from the token claims
- User-specific data (saved queries, recent queries) is filtered by authenticated user first

### Role Values
- `personal_loans` - Personal Loans business unit
- `credit` - Credit business unit
- (Additional roles as configured)

### Role-Based Filtering Implementation
- Role can be passed as:
  - **Query parameter:** `?activeRole=Personal%20Loans` (for GET requests)
  - **Request body field:** `"activeRole": "personal_loans"` (for POST requests)
- **For user-specific endpoints** (saved queries, recent queries):
  - Backend should filter by authenticated user first
  - **Critical:** Users can belong to multiple roles, but when they select a role in the frontend, they operate in that role's context
  - When `activeRole` is provided, return only queries associated with that specific role context
  - Queries should be stored with both user ID and role ID to enable proper filtering
  - If `activeRole` is not provided, return all data for that user across all roles (for backward compatibility)
- **For data endpoints** (FAQ questions, infrastructure spend, etc.):
  - Backend should filter data based on user's role membership
  - `activeRole` parameter indicates which role context the user is currently using
  - If role is not provided, backend may return all accessible data or return an error

---

## Testing

### Postman Collection
All endpoints can be tested using Postman with the following setup:

1. **Authorization:**
   - Type: Bearer Token
   - Token: Azure AD access token

2. **Headers:**
   - `Content-Type: application/json`

3. **Test Endpoints:**
   - FAQ Questions: `GET /questions?activeRole=Personal%20Loans`
   - Bedrock Query: `POST {BEDROCK_ENDPOINT}` with body containing `activeRole`

### cURL Examples

**Get FAQ Questions:**
```bash
curl -X GET "https://f4q273rej2.execute-api.us-west-2.amazonaws.com/prod/questions?activeRole=Personal%20Loans" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json"
```

**Execute Bedrock Query:**
```bash
curl -X POST "https://bedrock-agentcore.us-west-2.amazonaws.com/runtimes/..." \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream" \
  -d '{
    "question_id": null,
    "question": "revenue for last month",
    "activeRole": "personal_loans"
  }'
```

---

## Implementation Checklist

### Backend Team Action Items

- [ ] **CORS Configuration**
  - [ ] Add CORS headers to all endpoints
  - [ ] Handle OPTIONS preflight requests
  - [ ] Configure allowed origins (localhost + production)

- [ ] **Bedrock Endpoints**
  - [ ] Accept `activeRole` in request body
  - [ ] Remove dependency on `X-Active-Role` header (if currently used)
  - [ ] Filter responses based on `activeRole`

- [ ] **Session Management**
  - [ ] Accept `activeRole` in `/session/create` request body
  - [ ] Filter session metrics by role if needed

- [ ] **Optional Endpoints** (if features are needed)
  - [ ] Implement role-based filtering for all data endpoints
  - [ ] Add `activeRole` query parameter support

---

## Contact & Support

For questions or clarifications about this API specification, please contact the frontend development team.

**Frontend Repository:** Quinsight-Frontend  
**API Service File:** `src/services/api.ts`

---

## Changelog

### Version 1.0 (December 2024)
- Initial API specification
- Documented all 12 endpoints
- Added CORS requirements
- Added role-based filtering requirements
- Prioritized endpoints by importance

