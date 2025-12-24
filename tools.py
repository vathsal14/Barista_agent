"""
Tool definitions for the barista agent.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Callable, Any
import random


@dataclass
class ToolResult:
    """Result of executing a tool."""
    success: bool
    message: str
    side_effects: Dict[str, Any] = field(default_factory=dict)


@dataclass 
class WorldState:
    """
    Tracks the current state of the coffee preparation.
    """
    machine_warm: bool = False
    beans_ground: bool = False
    shot_pulled: bool = False
    shot_count: int = 0
    milk_steamed: bool = False
    milk_poured: bool = False
    water_added: bool = False
    chocolate_added: bool = False
    syrup_added: bool = False
    drink_served: bool = False
    
    def reset(self):
        """Reset state for new order."""
        self.machine_warm = False
        self.beans_ground = False
        self.shot_pulled = False
        self.shot_count = 0
        self.milk_steamed = False
        self.milk_poured = False
        self.water_added = False
        self.chocolate_added = False
        self.syrup_added = False
        self.drink_served = False


class ToolExecutor:
    """
    Handles execution of tools and tracks world state.
    """
    
    def __init__(self):
        self.state = WorldState()
        self.execution_log: List[Dict] = []
        
    def reset(self):
        self.state.reset()
        self.execution_log = []
    
    def execute(self, tool_name: str) -> ToolResult:
        
        tool_fn = getattr(self, f"_tool_{tool_name}", None)
        if tool_fn is None:
            result = ToolResult(
                success=False,
                message=f"Unknown tool: {tool_name}"
            )
        else:
            result = tool_fn()
        
        # Log the execution
        self.execution_log.append({
            "tool": tool_name,
            "success": result.success,
            "message": result.message,
            "state_snapshot": self._get_state_snapshot()
        })
        
        return result
    
    def _get_state_snapshot(self) -> Dict:
        return {
            "machine_warm": self.state.machine_warm,
            "beans_ground": self.state.beans_ground,
            "shot_pulled": self.state.shot_pulled,
            "shot_count": self.state.shot_count,
            "milk_steamed": self.state.milk_steamed,
            "milk_poured": self.state.milk_poured,
            "drink_served": self.state.drink_served
        }
    
    # === Tool implementations ===
    
    def _tool_warm_espresso_machine(self) -> ToolResult:
        if self.state.machine_warm:
            return ToolResult(True, "Machine already warm")
        
        self.state.machine_warm = True
        return ToolResult(True, "Espresso machine warmed up and ready")
    
    def _tool_grind_beans(self) -> ToolResult:
        if not self.state.machine_warm:
            self.state.beans_ground = True
            return ToolResult(
                True, 
                "Beans ground (warning: machine not warmed)",
                {"warning": "machine_cold"}
            )
        
        self.state.beans_ground = True
        return ToolResult(True, "Fresh beans ground to perfection")
    
    def _tool_pull_espresso_shot(self) -> ToolResult:
        if not self.state.beans_ground:
            return ToolResult(False, "Cannot pull shot - no ground beans!")
        
        if not self.state.machine_warm:
            self.state.shot_pulled = True
            self.state.shot_count += 1
            return ToolResult(
                True,
                "Shot pulled (warning: machine cold, shot may be weak)",
                {"warning": "cold_shot"}
            )
        
        self.state.shot_pulled = True
        self.state.shot_count += 1
        return ToolResult(True, f"Perfect shot pulled (total: {self.state.shot_count})")
    
    def _tool_steam_milk(self) -> ToolResult:
        if not self.state.machine_warm:
            return ToolResult(
                True,
                "Milk steamed (warning: steam wand not at optimal temp)",
                {"warning": "suboptimal_steam"}
            )
        
        self.state.milk_steamed = True
        return ToolResult(True, "Milk steamed to silky microfoam")
    
    def _tool_pour_milk(self) -> ToolResult:
        if not self.state.milk_steamed:
            self.state.milk_poured = True
            return ToolResult(
                True,
                "Milk poured (error: milk was not steamed!)",
                {"error": "cold_milk"}
            )
        
        if not self.state.shot_pulled:
            self.state.milk_poured = True
            return ToolResult(
                True,
                "Milk poured (error: no espresso in cup!)",
                {"error": "no_espresso"}
            )
        
        self.state.milk_poured = True
        return ToolResult(True, "Milk poured with nice latte art")
    
    def _tool_add_hot_water(self) -> ToolResult:
        if not self.state.shot_pulled:
            return ToolResult(False, "No espresso to dilute!")
        
        self.state.water_added = True
        return ToolResult(True, "Hot water added for americano")
    
    def _tool_add_chocolate(self) -> ToolResult:
        self.state.chocolate_added = True
        return ToolResult(True, "Rich chocolate added")
    
    def _tool_add_flavor_syrup(self) -> ToolResult:
        self.state.syrup_added = True
        return ToolResult(True, "Flavor syrup added")
    
    def _tool_serve_drink(self) -> ToolResult:
        issues = []
        
        if not self.state.shot_pulled:
            issues.append("no espresso")
        if not self.state.machine_warm:
            issues.append("machine was cold")
        
        self.state.drink_served = True
        
        if issues:
            return ToolResult(
                True,
                f"Drink served with issues: {', '.join(issues)}",
                {"issues": issues}
            )
        
        return ToolResult(True, "Drink served to happy customer!")

AVAILABLE_TOOLS = [
    "warm_espresso_machine",
    "grind_beans", 
    "pull_espresso_shot",
    "steam_milk",
    "pour_milk",
    "add_hot_water",
    "add_chocolate",
    "add_flavor_syrup",
    "serve_drink"
]

TOOL_DESCRIPTIONS = {
    "warm_espresso_machine": "Warm up the espresso machine. Should be done first.",
    "grind_beans": "Grind fresh coffee beans. Needs machine to be warm.",
    "pull_espresso_shot": "Extract espresso from ground beans.",
    "steam_milk": "Steam milk for milk-based drinks like lattes.",
    "pour_milk": "Pour steamed milk into the cup. Needs milk to be steamed first.",
    "add_hot_water": "Add hot water for americano.",
    "add_chocolate": "Add chocolate syrup for mocha.",
    "add_flavor_syrup": "Add flavor syrup (vanilla, caramel, etc).",
    "serve_drink": "Serve the completed drink to customer."
}
