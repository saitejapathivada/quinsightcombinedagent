#!/usr/bin/env python3
"""
Langfuse Latency Extractor Script

Fetches traces and observations from Langfuse to extract latency information.
Only exports: latency, trace_id, observation_id, and names.

Usage:
    python fetch_langfuse_traces.py --session-id <session_id>
    python fetch_langfuse_traces.py --trace-id <trace_id>
    python fetch_langfuse_traces.py --limit 10
"""

import os
import sys
import json
import argparse
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from pathlib import Path
import requests
from requests.auth import HTTPBasicAuth

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))


class LangfuseLatencyExtractor:
    """Extracts latency information from Langfuse traces and observations."""
    
    def __init__(self):
        """Initialize Langfuse API credentials from config file or environment."""
        # Try to load from env/dev.json first (like CDK stacks do)
        config_path = Path(__file__).parent.parent / "env" / "dev.json"
        
        public_key = None
        secret_key = None
        base_url = "https://cloud.langfuse.com"
        
        if config_path.exists():
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    langfuse_config = config.get("langfuse", {})
                    public_key = langfuse_config.get("public_key")
                    secret_key = langfuse_config.get("secret_key")
                    base_url = langfuse_config.get("base_url", base_url)
            except Exception as e:
                print(f"Warning: Failed to load config from {config_path}: {e}", file=sys.stderr)
        
        # Fall back to environment variables if not found in config file
        self.public_key = public_key or os.environ.get("LANGFUSE_PUBLIC_KEY", "")
        self.secret_key = secret_key or os.environ.get("LANGFUSE_SECRET_KEY", "")
        self.base_url = os.environ.get("LANGFUSE_BASE_URL", base_url)
        
        if not self.public_key or not self.secret_key:
            raise ValueError(
                "Langfuse credentials not configured. Set LANGFUSE_PUBLIC_KEY, "
                "LANGFUSE_SECRET_KEY, and optionally LANGFUSE_BASE_URL environment variables, "
                f"or ensure they are in {config_path}"
            )
        
        self.auth = HTTPBasicAuth(self.public_key, self.secret_key)
    
    def _make_api_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        """Make a direct API request to Langfuse."""
        url = f"{self.base_url}/api/public/{endpoint}"
        response = requests.get(url, auth=self.auth, params=params or {})
        response.raise_for_status()
        return response.json()
    
    def fetch_traces(
        self,
        session_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        limit: int = 50,
        user_id: Optional[str] = None,
        tags: Optional[List[str]] = None,
        from_timestamp: Optional[datetime] = None,
        to_timestamp: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """Fetch traces from Langfuse."""
        if trace_id:
            try:
                response = self._make_api_request(f"traces/{trace_id}")
                return [response] if response else []
            except Exception as e:
                raise Exception(f"Failed to fetch trace {trace_id}: {e}")
        
        params = {"limit": limit}
        if session_id:
            params["session_id"] = session_id
        if user_id:
            params["user_id"] = user_id
        if tags:
            params["tags"] = tags
        if from_timestamp:
            params["from_timestamp"] = from_timestamp.isoformat()
        if to_timestamp:
            params["to_timestamp"] = to_timestamp.isoformat()
        
        try:
            response = self._make_api_request("traces", params=params)
            # Handle different response formats
            if isinstance(response, list):
                return response
            elif isinstance(response, dict):
                return response.get("data", response.get("traces", []))
            return []
        except Exception as e:
            raise Exception(f"Failed to fetch traces: {e}")
    
    def fetch_observations_for_trace(
        self,
        trace_id: str,
        limit: int = 1000,
    ) -> List[Dict[str, Any]]:
        """Fetch all observations (spans) for a given trace."""
        try:
            params = {
                "trace_id": trace_id,
                "limit": limit,
            }
            response = self._make_api_request("observations", params=params)
            # Handle different response formats
            if isinstance(response, list):
                return response
            elif isinstance(response, dict):
                return response.get("data", response.get("observations", []))
            return []
        except Exception as e:
            raise Exception(f"Failed to fetch observations for trace {trace_id}: {e}")
    
    def get_latency_ms(self, item: Dict[str, Any]) -> Optional[float]:
        """Extract latency in milliseconds from a trace or observation."""
        # Try various field names for latency
        latency = (
            item.get("latency_ms") or
            item.get("duration_ms") or
            item.get("latency") or
            item.get("duration")
        )
        
        if latency is not None:
            if isinstance(latency, (int, float)):
                return float(latency)
            if isinstance(latency, str) and latency.endswith('s'):
                return float(latency[:-1]) * 1000
        
        # Calculate from start/end times if available
        start_time = item.get("start_time") or item.get("timestamp") or item.get("created_at")
        end_time = item.get("end_time") or item.get("completed_at")
        
        if start_time and end_time:
            try:
                if isinstance(start_time, str):
                    start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                else:
                    start_dt = start_time
                
                if isinstance(end_time, str):
                    end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
                else:
                    end_dt = end_time
                
                delta = (end_dt - start_dt).total_seconds() * 1000
                return delta
            except Exception:
                pass
        
        return None
    
    def extract_latency_data(
        self,
        trace: Dict[str, Any],
        observations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Extract only latency, IDs, and names."""
        trace_id = trace.get("id") or trace.get("trace_id", "unknown")
        trace_name = trace.get("name", "N/A")
        trace_latency = self.get_latency_ms(trace)
        
        # Extract observation data
        observation_data = []
        for obs in observations:
            obs_id = obs.get("id", "unknown")
            obs_name = obs.get("name", "N/A")
            obs_latency = self.get_latency_ms(obs)
            
            observation_data.append({
                "observation_id": obs_id,
                "observation_name": obs_name,
                "latency_ms": obs_latency
            })
        
        return {
            "trace_id": trace_id,
            "trace_name": trace_name,
            "trace_latency_ms": trace_latency,
            "observations": observation_data
        }


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Extract latency data from Langfuse traces",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Extract latency for traces in a session
  python fetch_langfuse_traces.py --session-id "test-session-123"
  
  # Extract latency for a specific trace
  python fetch_langfuse_traces.py --trace-id "trace-abc123"
  
  # Extract last 10 traces
  python fetch_langfuse_traces.py --limit 10
        """
    )
    
    parser.add_argument(
        "--session-id",
        type=str,
        help="Filter traces by session ID"
    )
    parser.add_argument(
        "--trace-id",
        type=str,
        help="Fetch specific trace by ID"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=50,
        help="Maximum number of traces to fetch (default: 50)"
    )
    parser.add_argument(
        "--hours",
        type=int,
        help="Fetch traces from last N hours"
    )
    parser.add_argument(
        "--user-id",
        type=str,
        help="Filter traces by user ID"
    )
    parser.add_argument(
        "--tags",
        type=str,
        nargs="+",
        help="Filter traces by tags (space-separated)"
    )
    
    args = parser.parse_args()
    
    try:
        extractor = LangfuseLatencyExtractor()
        
        # Calculate timestamp range if hours specified
        from_timestamp = None
        to_timestamp = None
        if args.hours:
            to_timestamp = datetime.now()
            from_timestamp = to_timestamp - timedelta(hours=args.hours)
        
        # Fetch traces
        print(f"🔍 Fetching traces...", file=sys.stderr)
        traces = extractor.fetch_traces(
            session_id=args.session_id,
            trace_id=args.trace_id,
            limit=args.limit,
            from_timestamp=from_timestamp,
            to_timestamp=to_timestamp,
            user_id=args.user_id,
            tags=args.tags,
        )
        
        if not traces:
            print("No traces found matching the criteria.")
            return
        
        print(f"✅ Found {len(traces)} trace(s)\n", file=sys.stderr)
        
        # Extract latency data for each trace
        results = []
        for i, trace in enumerate(traces, 1):
            trace_id = trace.get("id") or trace.get("trace_id")
            
            if not trace_id:
                print(f"⚠️  Trace {i} has no ID, skipping...", file=sys.stderr)
                continue
            
            # Fetch observations for this trace
            try:
                print(f"📊 Fetching observations for trace {i}/{len(traces)}...", file=sys.stderr)
                observations = extractor.fetch_observations_for_trace(trace_id)
            except Exception as e:
                print(f"⚠️  Error fetching observations for trace {trace_id}: {e}", file=sys.stderr)
                observations = []
            
            # Extract only latency, IDs, and names
            latency_data = extractor.extract_latency_data(trace, observations)
            results.append(latency_data)
        
        # Output as JSON
        print(json.dumps(results, indent=2, default=str))
    
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()