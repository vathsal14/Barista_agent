"""
Evaluator that analyzes agent runs and identifies mistakes.
"""

from typing import List, Dict, Tuple
from orders import (
    CoffeeOrder, 
    get_required_steps, 
    validate_step_order,
    check_missing_steps,
    check_unnecessary_steps,
    ORDERING_RULES
)


class RunEvaluator:
    """
    Evaluates a completed run and identifies all mistakes.
    """
    
    def __init__(self):
        pass
    
    def evaluate(self, 
                 order: CoffeeOrder, 
                 executed_steps: List[str],
                 execution_log: List[Dict]) -> Dict:   
        mistakes = []
        
        # Check 1: Missing required steps
        missing = check_missing_steps(order, executed_steps)
        for step in missing:
            mistakes.append({
                "type": "missing_step",
                "step": step,
                "description": f"Required step '{step}' was not executed",
                "expected": f"Should have called '{step}' for {order.drink_type}"
            })
        
        # Check 2: Steps in wrong order
        order_violations = validate_step_order(executed_steps)
        for violation in order_violations:
            mistakes.append({
                "type": "wrong_order",
                "step": violation["step"],
                "description": f"'{violation['step']}' called before '{violation['missing_prereq']}'",
                "expected": f"'{violation['missing_prereq']}' must come before '{violation['step']}'"
            })
        
        # Check 3: Unnecessary steps
        unnecessary = check_unnecessary_steps(order, executed_steps)
        for step in unnecessary:
            mistakes.append({
                "type": "unnecessary_step",
                "step": step,
                "description": f"Step '{step}' was not needed for {order.drink_type}",
                "expected": f"Should not call '{step}' for {order.drink_type}"
            })
        
        # Check 4: Early serving (serving before all required steps)
        if "serve_drink" in executed_steps:
            serve_idx = executed_steps.index("serve_drink")
            steps_before_serve = executed_steps[:serve_idx]
            required = get_required_steps(order)
            required_before_serve = [s for s in required if s != "serve_drink"]
            
            for req in required_before_serve:
                if req not in steps_before_serve:
                    mistakes.append({
                        "type": "early_serve",
                        "step": "serve_drink",
                        "description": f"Served drink before completing '{req}'",
                        "expected": f"Complete all preparation before serving"
                    })
        
        # Check 5: Tool warnings from execution
        for log_entry in execution_log:
            if "warning" in log_entry.get("side_effects", {}):
                warning = log_entry["side_effects"]["warning"]
                mistakes.append({
                    "type": "suboptimal_execution",
                    "step": log_entry["tool"],
                    "description": f"Tool executed with warning: {warning}",
                    "expected": "Execute with all preconditions satisfied"
                })
            if "error" in log_entry.get("side_effects", {}):
                error = log_entry["side_effects"]["error"]
                mistakes.append({
                    "type": "execution_error",
                    "step": log_entry["tool"],
                    "description": f"Tool error: {error}",
                    "expected": "Ensure preconditions are met before tool call"
                })
        
        # Calculate score
        required_steps = get_required_steps(order)
        base_score = 100
        
        # Deductions
        base_score -= len([m for m in mistakes if m["type"] == "missing_step"]) * 20
        base_score -= len([m for m in mistakes if m["type"] == "wrong_order"]) * 15
        base_score -= len([m for m in mistakes if m["type"] == "unnecessary_step"]) * 10
        base_score -= len([m for m in mistakes if m["type"] == "early_serve"]) * 25
        base_score -= len([m for m in mistakes if m["type"] == "suboptimal_execution"]) * 5
        
        score = max(0, base_score)
        success = score >= 80 and len([m for m in mistakes if m["type"] in ["missing_step", "early_serve"]]) == 0
        
        # Generate analysis
        analysis = self._generate_analysis(order, executed_steps, mistakes, success)
        
        return {
            "success": success,
            "score": score,
            "mistakes": mistakes,
            "analysis": analysis,
            "executed_steps": executed_steps,
            "required_steps": required_steps
        }
    
    def _generate_analysis(self, 
                          order: CoffeeOrder,
                          executed_steps: List[str],
                          mistakes: List[Dict],
                          success: bool) -> str:
        """Generate human-readable analysis of the run."""
        
        lines = []
        lines.append(f"Order: {order}")
        lines.append(f"Steps taken: {' -> '.join(executed_steps)}")
        lines.append("")
        
        if success:
            lines.append("Result: SUCCESS")
            if mistakes:
                lines.append(f"Minor issues: {len(mistakes)}")
        else:
            lines.append("Result: FAILURE")
            lines.append(f"Mistakes found: {len(mistakes)}")
        
        if mistakes:
            lines.append("")
            lines.append("Breakdown:")
            
            # Group by type
            by_type = {}
            for m in mistakes:
                t = m["type"]
                if t not in by_type:
                    by_type[t] = []
                by_type[t].append(m)
            
            for mtype, items in by_type.items():
                for item in items:
                    lines.append(f"{item['description']}")
                    lines.append(f"(Fix: {item['expected']})")
        
        return "\n".join(lines)


def quick_evaluate(order: CoffeeOrder, steps: List[str]) -> Tuple[bool, List[Dict]]:
    """Convenience function for quick evaluation."""
    evaluator = RunEvaluator()
    result = evaluator.evaluate(order, steps, [])
    return result["success"], result["mistakes"]
