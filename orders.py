"""
Coffee order definitions and validation rules.
"""

from dataclasses import dataclass
from typing import List, Dict, Optional


@dataclass
class CoffeeOrder:
    """Represents a customer coffee order."""
    drink_type: str
    size: str  # small, medium, large
    flavor: Optional[str] = None  # vanilla, caramel, hazelnut, etc.
    extra_shot: bool = False
    
    def __str__(self):
        parts = [self.size, self.drink_type]
        if self.flavor:
            parts.insert(1, self.flavor)
        if self.extra_shot:
            parts.append("with extra shot")
        return " ".join(parts)

DRINK_RECIPES = {
    "espresso": [
        "warm_espresso_machine",
        "grind_beans",
        "pull_espresso_shot",
        "serve_drink"
    ],
    "americano": [
        "warm_espresso_machine",
        "grind_beans",
        "pull_espresso_shot",
        "add_hot_water",
        "serve_drink"
    ],
    "latte": [
        "warm_espresso_machine",
        "grind_beans",
        "pull_espresso_shot",
        "steam_milk",
        "pour_milk",
        "serve_drink"
    ],
    "cappuccino": [
        "warm_espresso_machine",
        "grind_beans", 
        "pull_espresso_shot",
        "steam_milk",
        "pour_milk",
        "serve_drink"
    ],
    "flat_white": [
        "warm_espresso_machine",
        "grind_beans",
        "pull_espresso_shot",
        "steam_milk",
        "pour_milk",
        "serve_drink"
    ],
    "mocha": [
        "warm_espresso_machine",
        "grind_beans",
        "pull_espresso_shot",
        "add_chocolate",
        "steam_milk",
        "pour_milk",
        "serve_drink"
    ]
}

# Which steps must come before which other steps (hard constraints)
ORDERING_RULES = {
    "warm_espresso_machine": [],
    "grind_beans": ["warm_espresso_machine"],
    "pull_espresso_shot": ["grind_beans"],
    "steam_milk": ["warm_espresso_machine"],
    "pour_milk": ["steam_milk", "pull_espresso_shot"],
    "add_hot_water": ["pull_espresso_shot"],
    "add_chocolate": ["pull_espresso_shot"],
    "add_flavor_syrup": [],
    "serve_drink": ["pull_espresso_shot"]
}


def get_required_steps(order: CoffeeOrder) -> List[str]:
    base_steps = DRINK_RECIPES.get(order.drink_type.lower(), []).copy()

    if order.flavor and "add_flavor_syrup" not in base_steps:
        serve_idx = base_steps.index("serve_drink") if "serve_drink" in base_steps else len(base_steps)
        base_steps.insert(serve_idx, "add_flavor_syrup")

    if order.extra_shot:
        shot_idx = base_steps.index("pull_espresso_shot") if "pull_espresso_shot" in base_steps else -1
        if shot_idx >= 0:
            base_steps.insert(shot_idx + 1, "pull_espresso_shot")
    
    return base_steps


def validate_step_order(executed_steps: List[str]) -> List[Dict]:
    violations = []
    
    for i, step in enumerate(executed_steps):
        required_before = ORDERING_RULES.get(step, [])
        steps_so_far = executed_steps[:i]
        
        for prereq in required_before:
            if prereq not in steps_so_far:
                violations.append({
                    "type": "wrong_order",
                    "step": step,
                    "missing_prereq": prereq,
                    "position": i
                })
    
    return violations


def check_missing_steps(order: CoffeeOrder, executed_steps: List[str]) -> List[str]:
    required = get_required_steps(order)
    required_counts = {}
    for step in required:
        required_counts[step] = required_counts.get(step, 0) + 1
    
    executed_counts = {}
    for step in executed_steps:
        executed_counts[step] = executed_counts.get(step, 0) + 1
    
    missing = []
    for step, count in required_counts.items():
        executed_count = executed_counts.get(step, 0)
        if executed_count < count:
            for _ in range(count - executed_count):
                missing.append(step)
    
    return missing


def check_unnecessary_steps(order: CoffeeOrder, executed_steps: List[str]) -> List[str]:
    """Find steps that were executed but not needed."""
    required = set(get_required_steps(order))
    return [s for s in executed_steps if s not in required]
