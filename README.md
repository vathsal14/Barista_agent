# Self-Improving Coffee Barista Agent
An AI agent that learns from its mistakes while fulfilling coffee orders.

# Concept
This agent simulates a barista that takes coffee orders and must execute the correct 
sequence of actions to prepare each drink.

# Running the Demo
python main.py

## Output 
present in `output.txt`

### What the agent is expected to do
The agent acts as an AI Barista. Its goal is to fulfill coffee orders by executing the correct sequence of technical steps. It starts with no knowledge and a high "confusion level" making random skips/swaps, but it learns from the feedback of an Evaluator to achieve a 100/100 success rate over repeated runs.

### Tools Available
The agent has access to 9 specialized tools:
`warm_espresso_machine`
`grind_beans`
`pull_espresso_shot`
`steam_milk`
`pour_milk`
`add_hot_water`
`add_chocolate`
`add_flavor_syrup`
`serve_drink`

### Tool Usage: Required vs Optional
Required: Defined by the `DRINK_RECIPES` (e.g., you cannot serve an Espresso without grinding beans and pulling a shot).
Conditional: `add_flavor_syrup` is only used if the order specifies a flavor (e.g., Vanilla). Extra `pull_espresso_shot` is used only if "extra shot" is requested.
Constraints: Some tools are mandatory but must follow a specific sequence (e.g., `steam_milk` MUST happen before `pour_milk`).

### Types of Mistakes Handled
`missing_step`: Forgetting a core part of the recipe.(-20 pts)
`wrong_order`: Performing steps in an invalid sequence.(-25 pts)
`unnecessary_step`: Adding ingredients not requested.(-15 pts)
`early_serve`: Serving the cup before it is ready.(-10 pts)
`suboptimal_execution`: Using a tool correctly but at the wrong time.(-5 pts)

### Demonstration Results
Early Run (Run #1): Typically fails with 5-8 mistakes (e.g., skipping the shot, serving early, machine cold). Score: 0/100.
Later Run (Run #8): Typically succeeds with 0 mistakes. Score: 100/100.
What changed?
1. Memory: The agent recorded mistakes in `mistake_log.json`. On future runs, it loaded "cautions" from this memory to pre-plan the missing steps.
2. Confusion: The random error rate dropped by 15% after every failure, making the agent more "deliberate" and less prone to random skips.

### Technical Approach
This project uses a Mistake-Driven Feedback Loop:
1. Planning: Agent uses Base Recipes + Memory Cautions.
2. Execution: Agent performs actions (with random confusion errors).
3. Evaluation: A separate `RunEvaluator` (Ground Truth) compares actions against strict recipes.
4. Learning: Agent logs mistakes and lowers its confusion.

Language: Python 3.x
Framework: Vanilla Python (Standard Libraries + Dataclasses)

