### Mathematical Formulation

#### Decision Variables:
- \( x_A \): Number of units of Product A to produce.
- \( x_B \): Number of units of Product B to produce.

#### Objective Function:
Maximize total profit, which can be expressed as:
\[ \text{Maximize } Z = 40x_A + 50x_B \]

#### Constraints:

1. **Assembly Time Constraint:**
   The total assembly time for both products must not exceed the available capacity of 120 hours.
   \[ 2x_A + 3x_B \leq 120 \]

2. **Market Demand Constraint for Product A:**
   The production of Product A should not exceed market demand of 30 units.
   \[ x_A \leq 30 \]

3. **Non-negativity Constraints:**
   The number of units produced cannot be negative.
   \[ x_A \geq 0 \]
   \[ x_B \geq 0 \]

### Python Solver Script

```python
import pulp

# Create the problem instance (maximization)
problem = pulp.LpProblem("Maximize_Profit", pulp.LpMaximize)

# Define decision variables
x_A = pulp.LpVariable('x_A', lowBound=0, cat='Continuous')
x_B = pulp.LpVariable('x_B', lowBound=0, cat='Continuous')

# Define the objective function
problem += 40 * x_A + 50 * x_B, "Total_Profit"

# Add constraints
problem += 2 * x_A + 3 * x_B <= 120, "Assembly_Time_Constraint"
problem += x_A <= 30, "Market_Demand_Constraint_for_Product_A"

# Solve the problem using the default solver (CBC)
problem.solve()

# Print the results
print(f"Status: {pulp.LpStatus[problem.status]}")
print(f"Optimal Objective Value (Total Profit): {pulp.value(problem.objective)}")
print(f"Number of units of Product A to produce (x_A): {x_A.varValue}")
print(f"Number of units of Product B to produce (x_B): {x_B.varValue}")
```

### Explanation:
1. **Problem Definition**: The problem is defined as a maximization problem.
2. **Decision Variables**: `x_A` and `x_B` are defined with non-negativity constraints.
3. **Objective Function**: The objective function to maximize total profit is added to the problem.
4. **Constraints**: Assembly time constraint and market demand constraint for Product A are added.
5. **Solver**: The problem is solved using PuLP's default solver (CBC).
6. **Results**: The status of the solution, optimal objective value, and values of decision variables are printed.

You can run this script in a Python environment with PuLP installed to see the results. If you don't have PuLP installed, you can install it using `pip install pulp`.