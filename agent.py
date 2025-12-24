"""
The barista agent that learns from mistakes.
"""

import random
from typing import List, Dict, Optional
from orders import CoffeeOrder, get_required_steps, DRINK_RECIPES
from tools import ToolExecutor, AVAILABLE_TOOLS, TOOL_DESCRIPTIONS
from memory import MistakeMemory


class BaristaAgent:
    """
    A coffee-making agent that starts naive but learns from mistakes.
    """
    
    def __init__(self, memory: MistakeMemory, confusion_level: float = 0.4):
        self.memory = memory
        self.confusion_level = confusion_level
        self.executor = ToolExecutor()
        self.run_id = 0
        self.base_knowledge = {
            "espresso": ["grind_beans", "pull_espresso_shot", "serve_drink"],
            "americano": ["grind_beans", "pull_espresso_shot", "add_hot_water", "serve_drink"],
            "latte": ["grind_beans", "pull_espresso_shot", "pour_milk", "serve_drink"],
            "mocha": ["grind_beans", "pull_espresso_shot", "add_chocolate", "serve_drink"],
        }
    def process_order(self, order: CoffeeOrder, verbose: bool = True) -> Dict:
        """
        Process a coffee order, potentially making mistakes.
        Returns dict with execution details.
        """
        self.run_id += 1
        self.executor.reset()
        
        if verbose:
            print(f"\nOrder #{self.run_id}: {order}")
        
        # Step 1: Load cautions from memory
        cautions = self.memory.get_cautions_for_order(order.drink_type)
        active_corrections = self._process_cautions(cautions)
        
        if verbose and cautions:
            print("\nLoaded cautions from memory:")
            for c in cautions:
                print(f"  [{c['severity']}] {c['reminder']}")
        
        # Step 2: Plan the steps
        planned_steps = self._plan_steps(order, active_corrections)
        
        if verbose:
            print(f"\nPlanned steps: {planned_steps}")
        
        # Step 3: Execute with potential confusion errors
        executed_steps = []
        for step in planned_steps:
            if self._should_make_random_error():
                error_type = random.choice(["skip", "wrong_step"])
                if error_type == "skip" and len(executed_steps) > 0:
                    if verbose:
                        print(f"  Note: skipping step {step}")
                    continue
                elif error_type == "wrong_step":
                    wrong_step = random.choice([s for s in AVAILABLE_TOOLS if s != step])
                    if verbose:
                        print(f"  Note: swapped {step} with {wrong_step}")
                    step = wrong_step
            
            # Execute the step
            result = self.executor.execute(step)
            executed_steps.append(step)
            
            if verbose:
                status = "done" if result.success else "fail"
                print(f"  {step}: {status}")
        
        return {
            "run_id": self.run_id,
            "order": order,
            "planned_steps": planned_steps,
            "executed_steps": executed_steps,
            "execution_log": self.executor.execution_log,
            "cautions_used": cautions
        }
    
    def _process_cautions(self, cautions: List[Dict]) -> Dict:
        """
        Convert cautions into actionable corrections.
        These will modify the planning process.
        """
        corrections = {
            "add_steps": [],
            "ensure_order": [],
            "avoid_steps": []
        }
        
        for caution in cautions:
            reminder = caution["reminder"].lower()
            
            if "before" in reminder:
                corrections["ensure_order"].append(caution["reminder"])
            
            if "should have called" in reminder or "must complete" in reminder:
                corrections["add_steps"].append(caution["reminder"])
            
            if "should not" in reminder:
                corrections["avoid_steps"].append(caution["reminder"])
        
        return corrections
    
    def _plan_steps(self, order: CoffeeOrder, corrections: Dict) -> List[str]:
        """
        Plan the sequence of steps for an order.
        Incorporates lessons from past mistakes via corrections.
        """
        drink = order.drink_type.lower()
        
        # Start with base knowledge or improvise
        if drink in self.base_knowledge:
            steps = self.base_knowledge[drink].copy()
        else:
            steps = ["grind_beans", "pull_espresso_shot", "serve_drink"]
        
        # Apply corrections from memory dynamically
        for add_instruction in corrections["add_steps"]:
            import re
            match = re.search(r"called '([^']+)'", add_instruction)
            if match:
                missing_tool = match.group(1)
                if missing_tool not in steps:
                    # Smart placement
                    if missing_tool == "warm_espresso_machine":
                        steps.insert(0, missing_tool)
                    elif missing_tool == "serve_drink":
                        steps.append(missing_tool)
                    elif missing_tool == "steam_milk" and "pour_milk" in steps:
                        steps.insert(steps.index("pour_milk"), missing_tool)
                    elif missing_tool == "grind_beans" and "pull_espresso_shot" in steps:
                        steps.insert(steps.index("pull_espresso_shot"), missing_tool)
                    else:
                        if "serve_drink" in steps:
                            steps.insert(steps.index("serve_drink"), missing_tool)
                        else:
                            steps.append(missing_tool)

        # 2. Ensure ordering
        for order_instruction in corrections["ensure_order"]:
            import re
            match = re.search(r"'([^']+)' must come before '([^']+)'", order_instruction)
            if match:
                prereq, target = match.group(1), match.group(2)
                if prereq in steps and target in steps:
                    p_idx = steps.index(prereq)
                    t_idx = steps.index(target)
                    if p_idx > t_idx:
                        steps.pop(p_idx)
                        steps.insert(steps.index(target), prereq)
                elif target in steps and prereq not in steps:
                    steps.insert(steps.index(target), prereq)

        if order.flavor and "add_flavor_syrup" not in steps:
            if "serve_drink" in steps:
                idx = steps.index("serve_drink")
                steps.insert(idx, "add_flavor_syrup")
        
        if order.extra_shot:
            shot_counts = steps.count("pull_espresso_shot")
            if shot_counts < 2 and "pull_espresso_shot" in steps:
                idx = steps.index("pull_espresso_shot")
                steps.insert(idx + 1, "pull_espresso_shot")
        
        # Final safety: always serve last
        if "serve_drink" in steps:
            steps.remove("serve_drink")
            steps.append("serve_drink")
        elif drink != "nothing": # sanity check
            steps.append("serve_drink")

        return steps
    
    def _should_make_random_error(self) -> bool:
        return random.random() < self.confusion_level
    
    def learn_from_run(self, run_result: Dict, evaluation: Dict, verbose: bool = True):
        """
        Learn from a completed run by recording mistakes.
        This updates the memory for future runs.
        """
        if not evaluation["mistakes"]:
            if verbose:
                print("\nNo mistakes to learn from.")
            return
        
        if verbose:
            print(f"\nLearning from {len(evaluation['mistakes'])} mistake(s):")
        
        for mistake in evaluation["mistakes"]:
            # Record each mistake
            self.memory.record_mistake(
                order_type=run_result["order"].drink_type,
                mistake_type=mistake["type"],
                description=mistake["description"],
                step_involved=mistake["step"],
                expected_behavior=mistake["expected"],
                run_id=run_result["run_id"]
            )
            
            if verbose:
                print(f"  Recorded: {mistake['type']} - {mistake['step']}")
        old_confusion = self.confusion_level
        self.confusion_level = max(0.05, self.confusion_level * 0.85)
        
        if verbose:
            print(f"\nConfusion level: {old_confusion:.2f} -> {self.confusion_level:.2f}")
    
    def get_status(self) -> Dict:
        """Get current agent status."""
        summary = self.memory.get_mistake_summary()
        return {
            "run_count": self.run_id,
            "confusion_level": self.confusion_level,
            "mistakes_recorded": summary["total_mistakes"],
            "patterns_identified": summary["patterns"]
        }
