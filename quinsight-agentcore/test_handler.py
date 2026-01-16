"""
Quick test script to test the handler directly (bypasses HTTP server)

Usage:
    python test_handler.py
    python test_handler.py "show me revenue for last month"
"""

import asyncio
import sys
import json
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from agents.supervisor.strands_agent import handler

async def test_handler(question: str = None, faq_id: str = None):
    """Test the handler directly."""
    
    if faq_id:
        payload = {
            "question_id": faq_id,
            "headers": "{}"
        }
        test_type = f"FAQ: {faq_id}"
    elif question:
        payload = {
            "question": question,
            "headers": "{}"
        }
        test_type = f"Question: {question}"
    else:
        payload = {
            "question": "show me revenue for January 1, 2025 to January 23, 2025",
            "headers": "{}"
        }
        test_type = "Default question"
    
    print("=" * 80)
    print(f"Testing Handler - {test_type}")
    print("=" * 80)
    print(f"Payload: {json.dumps(payload, indent=2)}")
    print("\n🔄 Calling handler...\n")
    
    pipeline_events = []
    final_response = None
    
    try:
        event_count = 0
        async for event in handler(payload, None):
            event_count += 1
            event_type = event.get('type', 'unknown')
            
            if event_type == 'pipeline_progress':
                pipeline_events.append(event)
                stage = event.get('stage', 'unknown')
                status = event.get('status', 'unknown')
                print(f"📊 [{event_count}] Pipeline Progress: {stage} - {status}")
                if event.get('message'):
                    print(f"   Message: {event.get('message')}")
            
            elif event_type == 'final_response':
                final_response = event
                print(f"\n✅ [{event_count}] Final Response Received!")
                print(f"   Query: {event.get('query', 'N/A')[:100]}...")
                print(f"   Data rows: {len(event.get('data', []))}")
                print(f"   Has visualization: {bool(event.get('visualization'))}")
            
            else:
                print(f"📦 [{event_count}] Event: {event_type}")
        
        print("\n" + "=" * 80)
        print("Summary")
        print("=" * 80)
        print(f"Total events: {event_count}")
        print(f"Pipeline events: {len(pipeline_events)}")
        print(f"Final response: {'✅ Yes' if final_response else '❌ No'}")
        
        if final_response:
            print("\n✅ Test completed successfully!")
            print(f"   Query: {final_response.get('query', 'N/A')[:150]}...")
            print(f"   Data: {len(final_response.get('data', []))} rows")
        else:
            print("\n⚠️  No final response received")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Test the Supervisor Agent handler directly')
    parser.add_argument('question', nargs='?', help='Question to ask')
    parser.add_argument('--faq-id', help='FAQ ID to test')
    
    args = parser.parse_args()
    
    asyncio.run(test_handler(question=args.question, faq_id=args.faq_id))

