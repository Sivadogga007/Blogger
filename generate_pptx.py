import collections 
import collections.abc
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

# Initialize Presentation
prs = Presentation()
# Set widescreen 16:9 dimensions
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

def add_list_items(tf, items, font_size_base=15):
    for i, item in enumerate(items):
        if isinstance(item, tuple) or isinstance(item, list):
            main_text, sub_items = item
            if i == 0 and len(tf.paragraphs[0].text) == 0:
                p = tf.paragraphs[0]
            else:
                p = tf.add_paragraph()
            p.text = main_text
            p.level = 0
            p.font.name = 'Arial'
            p.font.size = Pt(font_size_base)
            p.font.bold = True
            p.font.color.rgb = RGBColor(0, 0, 0)
            p.space_after = Pt(6)
            
            for sub in sub_items:
                p_sub = tf.add_paragraph()
                p_sub.text = sub
                p_sub.level = 1
                p_sub.font.name = 'Arial'
                p_sub.font.size = Pt(font_size_base - 2)
                p_sub.font.color.rgb = RGBColor(70, 70, 70)
                p_sub.space_after = Pt(4)
        else:
            if i == 0 and len(tf.paragraphs[0].text) == 0:
                p = tf.paragraphs[0]
            else:
                p = tf.add_paragraph()
            p.text = item
            p.level = 0
            p.font.name = 'Arial'
            p.font.size = Pt(font_size_base)
            p.font.color.rgb = RGBColor(30, 30, 30)
            p.space_after = Pt(8)

def add_slide(title, items, code=None):
    blank_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(blank_layout)
    
    # 1. Add Title
    title_box = slide.shapes.add_textbox(Inches(0.75), Inches(0.5), Inches(11.833), Inches(0.8))
    tf_title = title_box.text_frame
    tf_title.word_wrap = True
    p_title = tf_title.paragraphs[0]
    p_title.text = title
    p_title.font.name = 'Arial'
    p_title.font.size = Pt(28)
    p_title.font.bold = True
    p_title.font.color.rgb = RGBColor(0, 0, 0)
    
    # 2. Add Content
    if code:
        # Left column: Bullets
        text_box = slide.shapes.add_textbox(Inches(0.75), Inches(1.5), Inches(5.5), Inches(5.2))
        tf_body = text_box.text_frame
        tf_body.word_wrap = True
        add_list_items(tf_body, items, font_size_base=15)
        
        # Right column: Code Block
        shape = slide.shapes.add_shape(
            1, # Rectangle
            Inches(6.5), Inches(1.5), Inches(6.0), Inches(5.2)
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor(246, 248, 250)
        shape.line.color.rgb = RGBColor(225, 228, 232)
        
        code_box = slide.shapes.add_textbox(Inches(6.5), Inches(1.5), Inches(6.0), Inches(5.2))
        tf_code = code_box.text_frame
        tf_code.word_wrap = True
        tf_code.margin_left = Inches(0.15)
        tf_code.margin_top = Inches(0.15)
        p_code = tf_code.paragraphs[0]
        p_code.text = code
        p_code.font.name = 'Courier New'
        p_code.font.size = Pt(9.5)
        p_code.font.color.rgb = RGBColor(36, 41, 46)
    else:
        # Full width bullet points
        text_box = slide.shapes.add_textbox(Inches(0.75), Inches(1.5), Inches(11.833), Inches(5.2))
        tf_body = text_box.text_frame
        tf_body.word_wrap = True
        add_list_items(tf_body, items, font_size_base=17)

# Slide 1: Title Slide
title_layout = prs.slide_layouts[6]
slide = prs.slides.add_slide(title_layout)
title_box = slide.shapes.add_textbox(Inches(0.75), Inches(2.2), Inches(11.833), Inches(3.0))
tf = title_box.text_frame
tf.word_wrap = True

p_main = tf.paragraphs[0]
p_main.text = "Building Stateful, Self-Correcting OR Agents"
p_main.font.name = 'Arial'
p_main.font.size = Pt(38)
p_main.font.bold = True
p_main.font.color.rgb = RGBColor(0, 0, 0)
p_main.space_after = Pt(14)

p_sub = tf.add_paragraph()
p_sub.text = "A Code-First Developer's Reference Guide"
p_sub.font.name = 'Arial'
p_sub.font.size = Pt(22)
p_sub.font.color.rgb = RGBColor(70, 70, 70)
p_sub.space_after = Pt(24)

p_author = tf.add_paragraph()
p_author.text = "Operations Research Pipeline Architecture • June 2026"
p_author.font.name = 'Arial'
p_author.font.size = Pt(14)
p_author.font.color.rgb = RGBColor(120, 120, 120)

# Slide 2: Ollama Install 1
add_slide(
    "Ollama Installation: Stable Local Binary Setup",
    [
        "To bypass broken latest-redirect links, download a known stable release binary (v0.11.4).",
        "Ensure the archive is a full binary (hundreds of MB, not a 9-byte redirect file)."
    ],
    code="""# 1. Download stable AMD64 tgz archive to /tmp
cd /tmp
wget -O ollama.tgz \\
https://github.com/ollama/ollama/releases/download/v0.11.4/ollama-linux-amd64.tgz

# 2. Extract and move to local user bin directory
tar -xzf ollama.tgz
mkdir -p $HOME/.local/bin
mv bin/ollama $HOME/.local/bin/
chmod +x $HOME/.local/bin/ollama"""
)

# Slide 3: Ollama Install 2
add_slide(
    "Ollama PATH & Daemon Service Setup",
    [
        "Configure the shell environment to make the binary accessible globally.",
        "Verify the executable is resolved and start the service.",
        "Firewall Fallback: If network blocks GitHub, switch immediately to llama.cpp with GGUF files and grammar-constrained decoding."
    ],
    code="""# Add local bin to PATH (e.g. in ~/.bashrc or ~/.zshrc)
echo 'export PATH=$HOME/.local/bin:$PATH' >> ~/.bashrc
source ~/.bashrc

# Verify the executable is resolved
ollama --version

# Start the local daemon service background task
ollama serve"""
)

# Slide 4: Ollama Install 3
add_slide(
    "Ollama Performance Tuning (GPU & VRAM)",
    [
        "Use environment overrides to optimize VRAM, parallelism, and context limits in your shell profile.",
        "CUDA_VISIBLE_DEVICES: Restricts execution to specific GPU IDs.",
        "OLLAMA_KEEP_ALIVE: Retains model in VRAM (e.g., 120m or 2 hours) to avoid offloading lag.",
        "OLLAMA_NUM_PARALLEL=1: Allocates complete compute capacity to a single active query.",
        "OLLAMA_CONTEXT_LENGTH: Allocates token memory budget (e.g. 32768) for long inputs."
    ],
    code="""# Example: Restart Ollama with 32K context and 2h keep-alive
alias ollama-restart-32k='pkill -f "ollama serve"; \\
sleep 2; \\
nohup env \\
  CUDA_VISIBLE_DEVICES=0,1 \\
  OLLAMA_FLASH_ATTENTION=1 \\
  OLLAMA_CONTEXT_LENGTH=32768 \\
  OLLAMA_NUM_PARALLEL=1 \\
  OLLAMA_MAX_LOADED_MODELS=1 \\
  OLLAMA_KEEP_ALIVE=120m \\
  OLLAMA_DEBUG=1 \\
  $HOME/.local/bin/ollama serve > ~/ollama.log 2>&1 & \\
echo "Ollama restarted (ctx=32768)"'"""
)

# Slide 5: Pipeline Overview
add_slide(
    "The Multi-Agent OR Pipeline Overview",
    [
        "A stateful self-correcting Operations Research (OR) pipeline consists of 6 core stages:",
        ("1. State Definition", ["Centralized shared memory database acting as the loop scratchpad."]),
        ("2. Validation Schemas", ["Pydantic schemas enforcing checker responses."]),
        ("3. Formulator Node", ["Translates natural language descriptions into LaTeX mathematical formulations."]),
        ("4. Coder Node", ["Translates formulations into executable Pyomo solver scripts."]),
        ("5. Validator Nodes", ["Applies static syntax analysis (AST) and LLM logic checker loops."]),
        ("6. Loop Routers & Tools", ["Directs transition flows and wraps graphs into tools."])
    ]
)

# Slide 6: Stage 1 State Schemas
add_slide(
    "Stage 1: State Schemas (Shared Loop Memory)",
    [
        "LangGraph states act as key-value stores shared by loop nodes.",
        "Each node returns dictionary updates which merge into the shared state.",
        "Feedback lists allow subsequent loops to address specific issues."
    ],
    code="""from typing import TypedDict, Optional, List

class FormulationState(TypedDict):
    problem_description: str
    math_formulation: Optional[str]
    feedback: Optional[List[str]]
    retry_count: int

class CodingState(TypedDict):
    math_formulation: str
    solver_code: Optional[str]
    feedback: Optional[List[str]]
    retry_count: int"""
)

# Slide 7: Stage 2 Validation Schemas
add_slide(
    "Stage 2: Validation Schemas (Pydantic)",
    [
        "Pydantic structures are used to retrieve strict JSON validation metrics from Ollama.",
        "Literal['ok', 'retry'] restricts the validator response options.",
        "feedback list documents specific issues to be resolved."
    ],
    code="""from pydantic import BaseModel, Field
from typing import Literal, List

class FormulationValidation(BaseModel):
    status: Literal["ok", "retry"] = Field(
        description="Formulation status ('ok' or 'retry')"
    )
    feedback: List[str] = Field(
        default=[],
        description="Feedback list if status is 'retry'"
    )"""
)

# Slide 8: Stage 3 Formulator Node
add_slide(
    "Stage 3: OR Formulator Node Implementation",
    [
        "Formulator node reads problem description, constructs prompts, and saves mathematical LaTeX updates.",
        "If feedback is present, it automatically appends correction instructions."
    ],
    code="""def formulator_node(state: FormulationState) -> dict:
    problem_description = state["problem_description"]
    feedback = state.get("feedback")
    
    if feedback:
        feedback_section = "Previous formulation failed. Address feedback:\\n" + "\\n".join(f"- {f}" for f in feedback)
    else:
        feedback_section = ""
        
    prompt = FORMULATOR_PROMPT.format(
        problem_description=problem_description,
        feedback_section=feedback_section
    )
    response = llm.invoke(prompt)
    return {"math_formulation": response.content}"""
)

# Slide 9: Stage 4 Coder Node
add_slide(
    "Stage 4: OR Coder Node Implementation",
    [
        "Coder node reads mathematical model and writes a complete Pyomo solver script.",
        "If feedback is present, it automatically appends execution errors."
    ],
    code="""def coder_node(state: CodingState) -> dict:
    math_formulation = state["math_formulation"]
    feedback = state.get("feedback")
    
    if feedback:
        feedback_section = "Previous code failed. Address errors:\\n" + "\\n".join(f"- {f}" for f in feedback)
    else:
        feedback_section = ""
        
    prompt = CODER_PROMPT.format(
        math_formulation=math_formulation,
        feedback_section=feedback_section
    )
    response = llm.invoke(prompt)
    return {"solver_code": response.content}"""
)

# Slide 10: Stage 5 Code Validator
add_slide(
    "Stage 5: Code Validator Node",
    [
        "The code validator statically verifies Python code syntax first (using ast.parse).",
        "If syntax checks fail, it routes immediately back to the Coder Node, bypassing the LLM.",
        "If syntax checks pass, it runs the LLM logic checker."
    ],
    code="""def check_python_syntax(code: str) -> Optional[str]:
    try:
        cleaned_code = extract_raw_code(code)
        ast.parse(cleaned_code)
        return None
    except SyntaxError as e:
        return f"Syntax Error: {e.msg} on line {e.lineno}"

def coder_validator_node(state: CodingState) -> dict:
    code = state["solver_code"]
    syntax_error = check_python_syntax(code)
    if syntax_error:
        return {"feedback": [syntax_error], "retry_count": state.get("retry_count", 0) + 1}
    # Otherwise run LLM logical reviewer..."""
)

# Slide 11: Stage 6 Loop Routers
add_slide(
    "Stage 6: Loop Routers (Conditional Edges)",
    [
        "State graphs use router functions to direct control flow.",
        "Checks feedback presence and retry count limits.",
        "If validation passes or retry count >= 3, routes to Graph END."
    ],
    code="""def formulator_router(state: FormulationState) -> str:
    feedback = state.get("feedback")
    retry_count = state.get("retry_count", 0)
    
    if not feedback or retry_count >= 3:
        return "end"     # Route to END
    else:
        return "retry"   # Route back to Formulator

# Graph Wiring
formulator_builder.add_conditional_edges(
    "validator",
    formulator_router,
    {"end": END, "retry": "formulator"}
)"""
)

# Slide 12: Stage 7 Tool Wrapping
add_slide(
    "Stage 7: Exposing Loops as Tools",
    [
        "AgentTool class inherits from BaseTool to package compiled sub-graphs.",
        "Enables orchestrator agent to call complex self-correcting graphs as a tool."
    ],
    code="""class AgentTool(BaseTool):
    _func: Callable = PrivateAttr()

    def __init__(self, name, description, args_schema, func, **kwargs):
        super().__init__(name=name, description=description, args_schema=args_schema, **kwargs)
        self._func = func

    def _run(self, *args, **kwargs) -> str:
        return self._func(*args, **kwargs)

formulator_tool = AgentTool(
    name="formulator_tool",
    description="Generates mathematical model.",
    args_schema=FormulationInput,
    func=lambda problem: robust_or_formulator.invoke(
        {"problem_description": problem, "retry_count": 0}
    ).get("math_formulation", "")
)"""
)

# Slide 13: Stage 8 Tool-Calling Parser Override
add_slide(
    "Stage 8: Tool-Calling Parser Override (Ollama)",
    [
        "Local models format tool commands as text rather than API metadata.",
        "OllamaToolCallingWrapper intercepts LLM messages.",
        "Parses raw JSON strings and populates standard tool_calls fields."
    ],
    code="""class OllamaToolCallingWrapper:
    def __init__(self, model):
        self.model = model

    def bind_tools(self, tools, **kwargs):
        bound_model = self.model.bind_tools(
            tools, **kwargs
        )
        # Bind custom output message parser
        return bound_model | parse_ollama_tool_calls

    def __getattr__(self, name):
        return getattr(self.model, name)"""
)

# Slide 14: Stage 9 Root Agent Orchestration
add_slide(
    "Stage 9: Root Agent Orchestration",
    [
        "Root agent uses tools to execute the sub-graphs in sequence.",
        "Configured with OllamaToolCallingWrapper to enable local tool-calling."
    ],
    code="""system_prompt = (
    "You are a professional Operations Research assistant named OR_Solver.\\n"
    "1. Call formulator_tool to generate mathematical model.\\n"
    "2. Call coder_tool to write Python solver code."
)

blogger_agent = create_react_agent(
    model=OllamaToolCallingWrapper(llm),
    tools=[formulator_tool, coder_tool],
    prompt=system_prompt
)"""
)

# Slide 15: Flow Chart Slide (with centered picture)
blank_layout = prs.slide_layouts[6]
slide = prs.slides.add_slide(blank_layout)
title_box = slide.shapes.add_textbox(Inches(0.75), Inches(0.5), Inches(11.833), Inches(0.8))
tf_title = title_box.text_frame
tf_title.word_wrap = True
p_title = tf_title.paragraphs[0]
p_title.text = "Operations Research Multi-Agent Pipeline Flow"
p_title.font.name = 'Arial'
p_title.font.size = Pt(28)
p_title.font.bold = True
p_title.font.color.rgb = RGBColor(0, 0, 0)

# Add picture centered: width=6.5, center=(13.333-6.5)/2 = 3.416
slide.shapes.add_picture(
    "or_agent_architecture_flow.png",
    Inches(3.416), Inches(1.3), Inches(6.5), Inches(5.6)
)

# Slide 16: Summary: Key Takeaways
add_slide(
    "Summary: Customizing OR Agent Workflows",
    [
        "Use LangGraph for stateful memory and loop transitions.",
        "Apply Pydantic validation schemas to force model correction criteria.",
        "Encapsulate sub-graphs as Tools using AgentTool wrappers to keep orchestrator prompt context clean.",
        "Handle local model quirks via output wrappers like OllamaToolCallingWrapper."
    ]
)

# Save presentation
prs.save("presentation.pptx")
print("PowerPoint presentation generated successfully!")
