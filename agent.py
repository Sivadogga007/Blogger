import os
import json
import uuid
import ast
import re
from typing import TypedDict, Optional, List, Literal, Type, Callable
from pydantic import BaseModel, Field, PrivateAttr
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from langchain_ollama import ChatOllama
from langchain_core.tools import BaseTool
from langchain_core.messages import AIMessage, BaseMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import create_react_agent

# Initialize Ollama LLM (Default model is qwen3:30b-a3b)
OLLAMA_MODEL_GENERATOR = os.getenv("OLLAMA_MODEL_GENERATOR", "qwen3:14b")
OLLAMA_MODEL_VALIDATOR = os.getenv("OLLAMA_MODEL_VALIDATOR", "qwen2.5:14b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

print(f"Connecting to Ollama Generator Model '{OLLAMA_MODEL_GENERATOR}'...")
llm = ChatOllama(
    model=OLLAMA_MODEL_GENERATOR,
    base_url=OLLAMA_BASE_URL,
    temperature=0.3
)

print(f"Connecting to Ollama Validator Model '{OLLAMA_MODEL_VALIDATOR}'...")
llm_validator = ChatOllama(
    model=OLLAMA_MODEL_VALIDATOR,
    base_url=OLLAMA_BASE_URL,
    temperature=0.0
)

# ==========================================
# Tool Calling Parser & Wrapper for Ollama
# ==========================================

def parse_ollama_tool_calls(message: BaseMessage) -> BaseMessage:
    if not isinstance(message, AIMessage):
        return message
        
    content = message.content.strip()
    if not content:
        return message
        
    # 1. Try to parse the whole content as JSON first
    try:
        data = json.loads(content)
        if isinstance(data, dict) and "name" in data and "arguments" in data:
            tool_call = {
                "name": data["name"],
                "args": data["arguments"],
                "id": f"call_{uuid.uuid4().hex[:8]}",
                "type": "tool_call"
            }
            return AIMessage(
                content="",
                tool_calls=[tool_call],
                id=message.id,
                additional_kwargs=message.additional_kwargs,
                response_metadata=message.response_metadata
            )
    except Exception:
        pass
        
    # 2. Try to find a JSON block in markdown backticks
    json_blocks = re.findall(r"```json\s*(.*?)\s*```", content, re.DOTALL)
    for block in json_blocks:
        try:
            data = json.loads(block.strip())
            if isinstance(data, dict) and "name" in data and "arguments" in data:
                tool_call = {
                    "name": data["name"],
                    "args": data["arguments"],
                    "id": f"call_{uuid.uuid4().hex[:8]}",
                    "type": "tool_call"
                }
                return AIMessage(
                    content="",
                    tool_calls=[tool_call],
                    id=message.id,
                    additional_kwargs=message.additional_kwargs,
                    response_metadata=message.response_metadata
                )
        except Exception:
            pass

    # 3. Find the first balanced curly-brace string and check if it parses as a tool call
    brace_count = 0
    start_idx = -1
    for i, char in enumerate(content):
        if char == '{':
            if brace_count == 0:
                start_idx = i
            brace_count += 1
        elif char == '}':
            brace_count -= 1
            if brace_count == 0 and start_idx != -1:
                potential_json = content[start_idx:i+1]
                try:
                    data = json.loads(potential_json)
                    if isinstance(data, dict) and "name" in data and "arguments" in data:
                        tool_call = {
                            "name": data["name"],
                            "args": data["arguments"],
                            "id": f"call_{uuid.uuid4().hex[:8]}",
                            "type": "tool_call"
                        }
                        return AIMessage(
                            content="",
                            tool_calls=[tool_call],
                            id=message.id,
                            additional_kwargs=message.additional_kwargs,
                            response_metadata=message.response_metadata
                        )
                except Exception:
                    pass

    return message

class OllamaToolCallingWrapper:
    def __init__(self, model):
        self.model = model

    def bind_tools(self, tools, **kwargs):
        bound_model = self.model.bind_tools(tools, **kwargs)
        return bound_model | parse_ollama_tool_calls

    def __getattr__(self, name):
        return getattr(self.model, name)

# ==========================================
# 1. State Definitions & Pydantic Schemas
# ==========================================

class FormulationState(TypedDict):
    problem_description: str
    math_formulation: Optional[str]
    feedback: Optional[List[str]]
    retry_count: int

class CodingState(TypedDict):
    math_formulation: str
    solver_code: Optional[str]
    feedback: Optional[List[str]]
    retry_count: int

class FormulationValidation(BaseModel):
    status: Literal["ok", "retry"] = Field(
        description="Whether the mathematical formulation is valid ('ok') or needs revision ('retry')"
    )
    feedback: List[str] = Field(
        default=[],
        description="Detailed feedback list of missing, unclear, or mathematically incorrect elements if status is 'retry'"
    )

class CodeValidation(BaseModel):
    status: Literal["ok", "retry"] = Field(
        description="Whether the solver code is valid ('ok') or needs revision ('retry')"
    )
    feedback: List[str] = Field(
        default=[],
        description="Detailed feedback list of syntax, structural, or logic mapping errors if status is 'retry'"
    )

# ==========================================
# 2. Prompts
# ==========================================

FORMULATOR_PROMPT = """You are a professional Operations Research (OR) specialist. Your job is to translate a raw business optimization problem description into a clean mathematical formulation.

The formulation must be written in clear LaTeX/Markdown and include:
1. Decision Variables: Clear definitions of variables (with indices if any).
2. Objective Function: Maximize or Minimize expression with definition.
3. Constraints: All bounds, logical constraints, and capacity limits expressed mathematically.

{feedback_section}

Problem Description:
{problem_description}

Generate the mathematical formulation in Markdown:"""

FORMULATION_CHECKER_PROMPT = """You are an Operations Research reviewer. Your job is to validate a mathematical optimization formulation.

Review the formulation against these criteria:
1. Are decision variables clearly defined?
2. Is the objective function mathematically complete (maximizing or minimizing)?
3. Are constraints logically mapped from the problem description?
4. Are bounds (like non-negativity) explicitly stated?

If it meets all the criteria, set status to "ok" and feedback list to empty.
If it fails any criteria, set status to "retry" and provide a detailed list of what is missing or needs improvement.

Formulation to review:
---
{math_formulation}
---
"""

CODER_PROMPT = """You are an expert Operations Research coder. Your job is to write a complete, executable Python script using PuLP (preferred for light execution) or Pyomo to model and solve the provided mathematical formulation.

Guidelines:
1. Translate the formulation decision variables, objective, and constraints exactly into the code components.
2. Use standard solver libraries. For PuLP, you can use the default solver. For Pyomo, choose 'glpk' or 'cbc'.
3. Write complete, executable Python code. Do not use placeholders or stub blocks.
4. The script must define the model, solve it, and print the results (optimal objective value and decision variables).

{feedback_section}

Mathematical Formulation:
{math_formulation}

Write the complete Python script:"""

CODE_CHECKER_PROMPT = """You are a code QA reviewer. Your job is to validate a generated Python optimization script.

Review the code against these criteria:
1. Does the code match the mathematical variables, objective, and constraints?
2. Is the syntax valid?
3. Are packages (like pulp, pyomo) imported correctly?
4. Does the script print the final optimized values?

If it meets all criteria, set status to "ok" and feedback list to empty.
If it fails any criteria, set status to "retry" and provide a detailed list of code defects or logic errors.

Original Formulation:
{math_formulation}

Python Code to review:
---
{solver_code}
---
"""

# ==========================================
# 3. Robust Formulator Loop
# ==========================================

def formulator_node(state: FormulationState) -> dict:
    problem_description = state["problem_description"]
    feedback = state.get("feedback")
    
    if feedback:
        feedback_section = "Previous formulation failed validation. Please address the following feedback:\n" + "\n".join(f"- {f}" for f in feedback)
        print(f"\n[Formulator] Retrying formulation. Feedback to address:\n{feedback_section}")
    else:
        feedback_section = ""
        print(f"\n[Formulator] Generating mathematical formulation for problem...")
        
    prompt = FORMULATOR_PROMPT.format(problem_description=problem_description, feedback_section=feedback_section)
    response = llm.invoke(prompt)
    math_formulation = response.content
    
    return {
        "math_formulation": math_formulation
    }

def formulator_validator_node(state: FormulationState) -> dict:
    math_formulation = state["math_formulation"]
    retry_count = state.get("retry_count", 0)
    
    print("\n[Formulator Validator] Reviewing mathematical formulation...")
    prompt = FORMULATION_CHECKER_PROMPT.format(math_formulation=math_formulation)
    
    status = "ok"
    feedback = []
    
    try:
        structured_llm = llm_validator.with_structured_output(FormulationValidation)
        validation = structured_llm.invoke(prompt)
        status = validation.status
        feedback = validation.feedback
    except Exception as e:
        print(f"[Formulator Validator Warning] Structured validation failed: {e}. Trying fallback parsing.")
        fallback_prompt = (
            f"{prompt}\n\nYou must return a valid JSON object with the keys 'status' and 'feedback'. "
            "Example:\n{\n  \"status\": \"retry\",\n  \"feedback\": [\"Missing variable non-negativity bounds\"]\n}\n"
            "Do not output anything other than raw JSON."
        )
        try:
            response = llm_validator.invoke(fallback_prompt)
            content = response.content.strip()
            if content.startswith("```json"):
                content = content[7:]
            if content.endswith("```"):
                content = content[:-3]
            content = content.strip()
            
            data = json.loads(content)
            status = data.get("status", "ok")
            feedback = data.get("feedback", [])
            if status not in ["ok", "retry"]:
                status = "ok"
            if not isinstance(feedback, list):
                feedback = [str(feedback)]
        except Exception as e2:
            print(f"[Formulator Validator Warning] Fallback parsing failed: {e2}. Assuming OK.")
            status = "ok"
            feedback = []

    print(f"[Formulator Validator] Status: {status.upper()}")
    if feedback:
        print(f"[Formulator Validator] Issues found: {feedback}")
        
    new_retry_count = retry_count
    if status == "retry":
        new_retry_count += 1
        
    return {
        "feedback": feedback if status == "retry" else [],
        "retry_count": new_retry_count
    }

def formulator_router(state: FormulationState) -> str:
    feedback = state.get("feedback")
    retry_count = state.get("retry_count", 0)
    
    if not feedback or retry_count >= 3:
        if retry_count >= 3:
            print(f"[Formulator Router] Max retries reached. Proceeding with current formulation.")
        else:
            print("[Formulator Router] Validation passed! Proceeding.")
        return "end"
    else:
        print(f"[Formulator Router] Validation failed (Attempt {retry_count}/3). Retrying.")
        return "retry"

formulator_builder = StateGraph(FormulationState)
formulator_builder.add_node("formulator", formulator_node)
formulator_builder.add_node("validator", formulator_validator_node)

formulator_builder.set_entry_point("formulator")
formulator_builder.add_edge("formulator", "validator")
formulator_builder.add_conditional_edges(
    "validator",
    formulator_router,
    {
        "end": END,
        "retry": "formulator"
    }
)
robust_or_formulator = formulator_builder.compile()

# ==========================================
# 4. Robust Code Writer Loop
# ==========================================

def check_python_syntax(code: str) -> Optional[str]:
    try:
        # Clean markdown code blocks if the model wrapped it
        cleaned_code = code
        if "```python" in cleaned_code:
            cleaned_code = cleaned_code.split("```python")[1].split("```")[0]
        elif "```" in cleaned_code:
            cleaned_code = cleaned_code.split("```")[1].split("```")[0]
        cleaned_code = cleaned_code.strip()
        
        ast.parse(cleaned_code)
        return None
    except SyntaxError as e:
        return f"Syntax Error: {e.msg} on line {e.lineno}"

def coder_node(state: CodingState) -> dict:
    math_formulation = state["math_formulation"]
    feedback = state.get("feedback")
    
    if feedback:
        feedback_section = "Previous code failed validation. Please address the following errors:\n" + "\n".join(f"- {f}" for f in feedback)
        print(f"\n[Coder] Retrying Python solver code. Feedback to address:\n{feedback_section}")
    else:
        feedback_section = ""
        print("\n[Coder] Generating Python solver code from formulation...")
        
    prompt = CODER_PROMPT.format(math_formulation=math_formulation, feedback_section=feedback_section)
    response = llm.invoke(prompt)
    code = response.content
    
    return {
        "solver_code": code
    }

def coder_validator_node(state: CodingState) -> dict:
    math_formulation = state["math_formulation"]
    code = state["solver_code"]
    retry_count = state.get("retry_count", 0)
    
    print("\n[Coder Validator] Reviewing code syntax and structure...")
    
    status = "ok"
    feedback = []
    
    # 1. Run static analysis syntax check
    syntax_error = check_python_syntax(code)
    if syntax_error:
        print(f"[Coder Validator] Static syntax analysis failed: {syntax_error}")
        status = "retry"
        feedback.append(syntax_error)
    else:
        # 2. Run LLM logic validation
        prompt = CODE_CHECKER_PROMPT.format(math_formulation=math_formulation, solver_code=code)
        try:
            structured_llm = llm_validator.with_structured_output(CodeValidation)
            validation = structured_llm.invoke(prompt)
            status = validation.status
            feedback = validation.feedback
        except Exception as e:
            print(f"[Coder Validator Warning] Structured validation failed: {e}. Trying fallback parsing.")
            fallback_prompt = (
                f"{prompt}\n\nYou must return a valid JSON object with the keys 'status' and 'feedback'. "
                "Example:\n{\n  \"status\": \"retry\",\n  \"feedback\": [\"Missing call to model.solve()\"]\n}\n"
                "Do not output anything other than raw JSON."
            )
            try:
                response = llm_validator.invoke(fallback_prompt)
                content = response.content.strip()
                if content.startswith("```json"):
                    content = content[7:]
                if content.endswith("```"):
                    content = content[:-3]
                content = content.strip()
                
                data = json.loads(content)
                status = data.get("status", "ok")
                feedback = data.get("feedback", [])
                if status not in ["ok", "retry"]:
                    status = "ok"
                if not isinstance(feedback, list):
                    feedback = [str(feedback)]
            except Exception as e2:
                print(f"[Coder Validator Warning] Fallback parsing failed: {e2}. Assuming OK.")
                status = "ok"
                feedback = []

    print(f"[Coder Validator] Status: {status.upper()}")
    if feedback:
        print(f"[Coder Validator] Issues found: {feedback}")
        
    new_retry_count = retry_count
    if status == "retry":
        new_retry_count += 1
        
    return {
        "feedback": feedback if status == "retry" else [],
        "retry_count": new_retry_count
    }

def coder_router(state: CodingState) -> str:
    feedback = state.get("feedback")
    retry_count = state.get("retry_count", 0)
    
    if not feedback or retry_count >= 3:
        if retry_count >= 3:
            print(f"[Coder Router] Max retries reached. Proceeding with current code.")
        else:
            print("[Coder Router] Validation passed! Proceeding.")
        return "end"
    else:
        print(f"[Coder Router] Validation failed (Attempt {retry_count}/3). Retrying.")
        return "retry"

coder_builder = StateGraph(CodingState)
coder_builder.add_node("coder", coder_node)
coder_builder.add_node("validator", coder_validator_node)

coder_builder.set_entry_point("coder")
coder_builder.add_edge("coder", "validator")
coder_builder.add_conditional_edges(
    "validator",
    coder_router,
    {
        "end": END,
        "retry": "coder"
    }
)
robust_or_coder = coder_builder.compile()

# ==========================================
# 5. AgentTool Wrapper
# ==========================================

class FormulationInput(BaseModel):
    problem_description: str = Field(description="The word optimization problem description to formulate")

class CoderInput(BaseModel):
    math_formulation: str = Field(description="The LaTeX/Markdown mathematical formulation to code")

class AgentTool(BaseTool):
    _func: Callable = PrivateAttr()

    def __init__(self, name: str, description: str, args_schema: Type[BaseModel], func: Callable, **kwargs):
        super().__init__(name=name, description=description, args_schema=args_schema, **kwargs)
        self._func = func

    def _run(self, *args, **kwargs) -> str:
        if kwargs:
            return self._func(**kwargs)
        if len(args) == 1:
            return self._func(args[0])
        return self._func(*args, **kwargs)

# Instantiate tools
formulator_tool = AgentTool(
    name="formulator_tool",
    description="Generates a structured, validated LaTeX/Markdown mathematical model from an optimization problem description. Input is the problem string. Returns the formulation.",
    args_schema=FormulationInput,
    func=lambda problem_description: robust_or_formulator.invoke({
        "problem_description": problem_description,
        "math_formulation": None,
        "feedback": None,
        "retry_count": 0
    }).get("math_formulation", "")
)

coder_tool = AgentTool(
    name="coder_tool",
    description="Generates an executable Python script using PuLP/Pyomo from a mathematical formulation. Input is the formulation string. Returns the Python code.",
    args_schema=CoderInput,
    func=lambda math_formulation: robust_or_coder.invoke({
        "math_formulation": math_formulation,
        "solver_code": None,
        "feedback": None,
        "retry_count": 0
    }).get("solver_code", "")
)

# ==========================================
# 6. OR Orchestrator Agent
# ==========================================

system_prompt = (
    "You are a professional Operations Research assistant named OR_Solver.\n"
    "Your ONLY job is to orchestrate the formulation and coding process using the provided tools.\n"
    "You must follow these instructions strictly:\n"
    "1. First, call `formulator_tool` with the problem description to generate a structured and validated mathematical formulation.\n"
    "2. Once you receive the formulation from `formulator_tool`, you MUST call `coder_tool` to generate a complete Python solver script.\n"
    "   Do NOT write any Python code yourself, and do NOT attempt to present the final response yet.\n"
    "3. After you receive the Python solver script from `coder_tool`, present both the mathematical formulation and the Python script in a clean, professional Markdown format.\n"
    "Remember: You must call the tools sequentially. Do not generate code yourself."
)

blogger_agent = create_react_agent(
    model=OllamaToolCallingWrapper(llm),
    tools=[formulator_tool, coder_tool],
    prompt=system_prompt
)
