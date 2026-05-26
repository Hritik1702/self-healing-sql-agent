"""
tests.py
--------
Test suite for the Self-Healing Text-to-SQL Agent.
Tests 10 queries ranging from simple to complex.
Logs success rate, retry count, and latency per query.

Run with: py tests.py
"""

import time
import json
from agent.graph import run_agent

# ── test questions ─────────────────────────────────────────────────────
# Each tuple: (question, description, expected_keyword)
TEST_CASES = [
    # simple single-table queries
    (
        "How many customers do we have?",
        "Simple COUNT",
        "99441"
    ),
    (
        "How many orders are in the database?",
        "Simple COUNT on orders",
        "99441"
    ),
    (
        "How many sellers are there?",
        "Simple COUNT on sellers",
        "3095"
    ),

    # medium — aggregation
    (
        "What is the average payment value per order?",
        "AVG aggregation on payments",
        None
    ),
    (
        "What is the average review score?",
        "AVG aggregation on reviews",
        None
    ),
    (
        "How many orders have review score of 5?",
        "COUNT with WHERE filter",
        None
    ),

    # complex — multi-table JOINs
    (
        "What are the top 5 product categories by number of orders?",
        "JOIN + GROUP BY + ORDER BY",
        None
    ),
    (
        "Which sellers have the most orders? Show top 3",
        "JOIN sellers and order_items",
        None
    ),

    # self-healing triggers — intentional mistakes
    (
        "Show revenue by prod_category",
        "SELF-HEAL: wrong column name",
        None
    ),
    (
        "Show me all custumers from Sao Paulo",
        "SELF-HEAL: typo in question",
        None
    ),
]


def run_tests():
    print("=" * 65)
    print("   SELF-HEALING SQL AGENT — TEST SUITE")
    print("=" * 65)
    print(f"   Running {len(TEST_CASES)} tests on Olist dataset\n")

    results = []
    total_start = time.time()

    for i, (question, description, expected) in enumerate(TEST_CASES, 1):
        print(f"[TEST {i:02d}] {description}")
        print(f"         Q: {question}")

        start = time.time()
        try:
            state = run_agent(question)
            elapsed = round(time.time() - start, 2)

            attempts    = state.get("attempts", [])
            n_attempts  = len(attempts)
            final_answer = state.get("final_answer", "")
            error       = state.get("error_message", "")
            healed      = n_attempts > 1 and not error

            # check if expected keyword in answer
            if expected:
                passed = expected in final_answer or expected in state.get("sql_result", "")
            else:
                passed = bool(final_answer) and "unable" not in final_answer.lower()

            status = "✅ PASS" if passed else "❌ FAIL"
            heal   = f" ⚡ self-healed in {n_attempts} attempts" if healed else f" ({n_attempts} attempt)"

            print(f"         {status}{heal} — {elapsed}s")
            print(f"         A: {final_answer[:100]}...")
            print()

            results.append({
                "test": i,
                "description": description,
                "question": question,
                "status": "pass" if passed else "fail",
                "attempts": n_attempts,
                "healed": healed,
                "latency_sec": elapsed,
                "answer_preview": final_answer[:100]
            })

        except Exception as e:
            elapsed = round(time.time() - start, 2)
            print(f"         ❌ ERROR — {str(e)[:80]}")
            print()
            results.append({
                "test": i,
                "description": description,
                "question": question,
                "status": "error",
                "attempts": 0,
                "healed": False,
                "latency_sec": elapsed,
                "answer_preview": str(e)[:100]
            })

    total_elapsed = round(time.time() - total_start, 2)

    # ── summary ────────────────────────────────────────────────────
    passed     = sum(1 for r in results if r["status"] == "pass")
    failed     = sum(1 for r in results if r["status"] == "fail")
    errors     = sum(1 for r in results if r["status"] == "error")
    healed     = sum(1 for r in results if r["healed"])
    avg_attempts = round(sum(r["attempts"] for r in results) / len(results), 2)
    avg_latency  = round(sum(r["latency_sec"] for r in results) / len(results), 2)
    success_rate = round((passed / len(results)) * 100, 1)

    print("=" * 65)
    print("   RESULTS SUMMARY")
    print("=" * 65)
    print(f"   Total tests     : {len(TEST_CASES)}")
    print(f"   Passed          : {passed} ✅")
    print(f"   Failed          : {failed} ❌")
    print(f"   Errors          : {errors} 🔴")
    print(f"   Success rate    : {success_rate}%")
    print(f"   Self-healed     : {healed} queries ⚡")
    print(f"   Avg attempts    : {avg_attempts}")
    print(f"   Avg latency     : {avg_latency}s per query")
    print(f"   Total time      : {total_elapsed}s")
    print("=" * 65)

    # ── save results to JSON ───────────────────────────────────────
    with open("test_results.json", "w") as f:
        json.dump({
            "summary": {
                "total": len(TEST_CASES),
                "passed": passed,
                "failed": failed,
                "errors": errors,
                "success_rate_pct": success_rate,
                "self_healed": healed,
                "avg_attempts": avg_attempts,
                "avg_latency_sec": avg_latency,
                "total_time_sec": total_elapsed
            },
            "tests": results
        }, f, indent=2)

    print(f"\n   Results saved to test_results.json")
    print(f"   Quote in interviews: '{success_rate}% success rate, avg {avg_latency}s per query'")


if __name__ == "__main__":
    run_tests()