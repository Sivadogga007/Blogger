# Mini Operations Research (OR) Solver Agent

A stateful, self-correcting multi-agent optimization solver system built with **LangChain**, **LangGraph**, and **Ollama**.

The system accepts a raw business optimization problem description in natural language and outputs:
1. A structured **LaTeX/Markdown mathematical formulation** (variables, objective function, and constraints).
2. A complete, syntactically verified **Python solver script** using Pyomo/PuLP.

---

## System Architecture

The agent architecture uses two nested self-correcting loop sub-graphs orchestrated by a root agent:

![Operations Research Multi-Agent System Architecture](or_agent_architecture_flow.png)

### Core Components

1. **OR Formulator**: Translates natural language optimization descriptions into formal mathematical models (LaTeX/Markdown).
2. **Formulation Validator**: Inspects the mathematical model. If it lacks bounds, variables, or objective logic, it triggers the formulator loop to self-correct (up to 3 retries).
3. **OR Coder**: Translates the approved mathematical formulation into Pyomo/PuLP python solver code.
4. **Code Validator**: Operates on two levels:
   - **Static Syntax Check**: Employs Python's native `ast.parse` to statically verify the code is syntactically sound. If syntax errors exist, it routes immediately back to the coder with error details.
   - **Semantic Logic Check**: Invokes the LLM to verify that variables, bounds, objectives, and constraints map correctly to the mathematical formulation.
5. **OR Solver Root Agent**: Coordinates the tools, executing the formulator loop first, then the coder loop, and outputting the formatted solution.

---

## Setup & Configuration

### Prerequisites
- Python 3.8+ (Statically verifies code syntax using python standard library)
- Ollama running locally at `http://localhost:11434`

### 1. Pull the Default LLM
Pull the default reasoning/thinking model:
```bash
ollama pull qwen3:30b-a3b
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and configure your local Ollama port:
```bash
cp .env.example .env
```

---

## Running the Solver

### 1. Run Unit Tests
Verify the graph configurations, nodes, and tools:
```bash
python3 test_agent.py
```

### 2. Execute the CLI
To solve a problem, run `main.py` with the `--problem` argument:
```bash
python3 main.py --problem "A farmer wants to maximize crop revenue on 100 acres. Corn yields $500/acre and requires 2 hours of labor/acre. Wheat yields $300/acre and requires 1 hour of labor/acre. Total labor available is 150 hours. Formulate and solve."
```
If you run without arguments, the CLI will solve a classic factory product production planning LP:
```bash
python3 main.py
```

### 3. Generated Outputs
- **`or_solver_output.md`**: Combined LaTeX mathematical formulation and Python solver code.
- **`solve_model.py`**: Clean, extracted, executable Python script containing the solver execution code.
