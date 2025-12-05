#!/usr/bin/env python3
"""
Batch Compare All FAQ Questions

Runs comparison between FAQ and non-FAQ paths for all available FAQ questions.
Compares:
1. SQL queries (structure, similarity)
2. Redshift results (data matching)
3. Visualization details (KPIs, charts, insights)
4. Full JSON response (what React app receives)
"""

import subprocess
import sys
import time

# FAQ questions mapping
FAQ_QUESTIONS = [
    ("faq_001", "Revenue this month"),
    ("faq_002", "Revenue last month"),
    ("faq_003", "Revenue this week"),
    ("faq_004", "Revenue past 4 weeks"),
    ("faq_005", "Revenue past 3 months"),
    ("faq_006", "Show inquiries revenue and RPI past 13 months"),
    ("faq_007", "Top 5 clients by revenue last 3 months"),
    ("faq_008", "Top 5 publishers by Media Margin$"),
]

print("=" * 80)
print("BATCH COMPARISON: ALL FAQ QUESTIONS")
print("=" * 80)
print(f"\nTesting {len(FAQ_QUESTIONS)} FAQ questions\n")

for idx, (faq_id, question) in enumerate(FAQ_QUESTIONS, 1):
    print("\n" + "=" * 80)
    print(f"COMPARISON {idx}/{len(FAQ_QUESTIONS)}: {faq_id}")
    print("=" * 80)
    print(f"Question: {question}\n")
    
    # Run comparison script
    cmd = ["python", "scripts/compare_faq_vs_non_faq.py", faq_id, question]
    
    try:
        result = subprocess.run(cmd, capture_output=False, text=True)
        
        if result.returncode != 0:
            print(f"\n⚠ Comparison exited with code {result.returncode}")
    
    except Exception as e:
        print(f"\n✗ Error running comparison: {e}")
    
    # Add separator between tests
    if idx < len(FAQ_QUESTIONS):
        print("\n" + "=" * 80)
        print(f"Waiting 3 seconds before next comparison...")
        print("=" * 80)
        time.sleep(3)

print("\n" + "=" * 80)
print("=" * 80)
print("✓ ALL COMPARISONS COMPLETE!")
print("=" * 80)
print("=" * 80)

