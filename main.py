"""
Main demo runner showing the agent improving over time.
"""

import random
from typing import List
from orders import CoffeeOrder
from agent import BaristaAgent
from evaluator import RunEvaluator
from memory import MistakeMemory


def create_test_orders() -> List[CoffeeOrder]:
    return [
        # Round 1: Simple orders to expose basic flaws
        CoffeeOrder("espresso", "small"),
        CoffeeOrder("latte", "medium"),
        CoffeeOrder("cappuccino", "large"),  # Unknown to agent initially
        
        # Round 2: Same orders again - should see improvement
        CoffeeOrder("espresso", "medium"),
        CoffeeOrder("latte", "large"),
        
        # Round 3: More complex orders
        CoffeeOrder("latte", "medium", flavor="vanilla"),
        CoffeeOrder("mocha", "large"),
        
        # Round 4: Repeat to show sustained learning
        CoffeeOrder("cappuccino", "medium"),
        CoffeeOrder("espresso", "small", extra_shot=True),
    ]


def run_demo():
    """Run the full demonstration."""
    
    print("\nStarting: SELF-IMPROVING BARISTA AGENT")
    
    # Clear any previous memory for fresh demo
    memory = MistakeMemory("mistake_log.json")
    memory.clear()
    
    # Create agent with moderate confusion (will make mistakes)
    agent = BaristaAgent(memory, confusion_level=0.3)
    evaluator = RunEvaluator()
    
    # Store results for summary
    all_results = []
    
    orders = create_test_orders()
    
    for i, order in enumerate(orders):
        # Process the order
        run_result = agent.process_order(order, verbose=True)
        
        # Evaluate what happened
        evaluation = evaluator.evaluate(
            order,
            run_result["executed_steps"],
            run_result["execution_log"]
        )
        print(f"\nEvaluation Results:")
        print(evaluation["analysis"])
        print(f"Final Score: {evaluation['score']}/100")
        
        # Learn from mistakes
        agent.learn_from_run(run_result, evaluation, verbose=True)
        
        all_results.append({
            "run_id": run_result["run_id"],
            "order": str(order),
            "success": evaluation["success"],
            "score": evaluation["score"],
            "mistakes": len(evaluation["mistakes"])
        })
        
        print("\n" + "." * 10)
        input("Press Enter to continue...")
    
    # Final summary
    print_summary(all_results, agent)


def print_summary(results: List, agent: BaristaAgent):
    """Print summary of all runs showing improvement."""
    
    print("\nImprovement Summary:")
    
    print(f"\n{'Run':<5} {'Order':<30} {'Score':>6} {'Mistakes':>10}")
    
    for r in results:
        print(f"{r['run_id']:<5} {r['order']:<30} {r['score']:>6} {r['mistakes']:>10}")
    
    print()

    first_half = results[:len(results)//2]
    second_half = results[len(results)//2:]
    
    avg_first = sum(r["score"] for r in first_half) / len(first_half)
    avg_second = sum(r["score"] for r in second_half) / len(second_half)
    
    mistakes_first = sum(r["mistakes"] for r in first_half)
    mistakes_second = sum(r["mistakes"] for r in second_half)
    
    print(f"\nFirst half average score:  {avg_first:.1f}")
    print(f"Second half average score: {avg_second:.1f}")
    print(f"Improvement: {avg_second - avg_first:+.1f} points")
    
    print(f"\nFirst half total mistakes:  {mistakes_first}")
    print(f"Second half total mistakes: {mistakes_second}")
    print(f"Reduction: {mistakes_first - mistakes_second} fewer mistakes")
    status = agent.get_status()
    print(f"\nAgent Status:")
    print(f"  Total runs: {status['run_count']}")
    print(f"  Confusion level: {status['confusion_level']:.2%}")
    print(f"  Patterns identified: {status['patterns_identified']}")
    print("\nLearned Patterns (from mistake_log.json):")
    for pattern_id, pattern in agent.memory.patterns.items():
        print(f"  [{pattern.occurrence_count}x] {pattern.mistake_type}: {pattern.correction_hint}")


def run_quick_test():
    """Quick test without interactive pauses."""
    
    print("Quick test mode - running without pauses\n")
    
    memory = MistakeMemory("mistake_log.json")
    memory.clear()
    
    agent = BaristaAgent(memory, confusion_level=0.25)
    evaluator = RunEvaluator()
    
    results = []
    orders = create_test_orders()
    
    for order in orders:
        run_result = agent.process_order(order, verbose=False)
        evaluation = evaluator.evaluate(
            order,
            run_result["executed_steps"],
            run_result["execution_log"]
        )
        agent.learn_from_run(run_result, evaluation, verbose=False)
        
        results.append({
            "run_id": run_result["run_id"],
            "order": str(order),
            "success": evaluation["success"],
            "score": evaluation["score"],
            "mistakes": len(evaluation["mistakes"])
        })
    
    print_summary(results, agent)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        run_quick_test()
    else:
        run_demo()
