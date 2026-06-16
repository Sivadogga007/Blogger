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