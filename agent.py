import os
import json
import uuid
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

# Initialize Ollama LLM
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:32b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

print(f"Connecting to Ollama model '{OLLAMA_MODEL}' at {OLLAMA_BASE_URL}...")
llm = ChatOllama(
    model=OLLAMA_MODEL,
    base_url=OLLAMA_BASE_URL,
    temperature=0.7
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
        
    try:
        cleaned_content = content
        if cleaned_content.startswith("```json"):
            cleaned_content = cleaned_content[7:]
        if cleaned_content.endswith("```"):
            cleaned_content = cleaned_content[:-3]
        cleaned_content = cleaned_content.strip()
        
        data = json.loads(cleaned_content)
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

class PlannerState(TypedDict):
    topic: str
    blog_outline: Optional[str]
    feedback: Optional[List[str]]
    retry_count: int

class WriterState(TypedDict):
    blog_outline: str
    blog_post: Optional[str]
    feedback: Optional[List[str]]
    retry_count: int

class OutlineValidation(BaseModel):
    status: Literal["ok", "retry"] = Field(
        description="Whether the outline is valid ('ok') or needs revision ('retry')"
    )
    feedback: List[str] = Field(
        default=[],
        description="List of issues or missing elements if status is 'retry'"
    )

class BlogPostValidation(BaseModel):
    status: Literal["ok", "retry"] = Field(
        description="Whether the blog post is valid ('ok') or needs revision ('retry')"
    )
    feedback: List[str] = Field(
        default=[],
        description="List of issues or missing elements if status is 'retry'"
    )

# ==========================================
# 2. Prompts
# ==========================================

PLANNER_PROMPT = """You are a professional content planner. Your job is to create a structured blog post outline in Markdown for the given topic.

Adapt the style and target audience dynamically based on the topic:
- If the topic is technical (e.g. software, coding, databases, operations research), tailor the outline for software engineers and technical professionals.
- If the topic is general (e.g. nature, beauty, general knowledge, philosophy), tailor it for a broad audience. Do not introduce forced code blocks or artificial technical jargon.

The outline must include:
- A title
- An introduction
- 4 to 6 main sections (detailed with sub-points if necessary)
- A conclusion

{feedback_section}

Topic: {topic}

Generate the outline in Markdown:"""

OUTLINE_CHECKER_PROMPT = """You are a quality assurance editor. Your job is to validate a generated blog post outline in Markdown.

Review the outline against these criteria:
1. Does it have a title?
2. Does it have an introduction?
3. Does it have between 4 and 6 main sections?
4. Does it have a conclusion?

If it meets all the criteria, set status to "ok" and feedback list to empty.
If it fails any criteria, set status to "retry" and provide a detailed list of what is missing or needs improvement.

Outline to review:
---
{blog_outline}
---
"""

WRITER_PROMPT = """You are a senior content writer. Your job is to write a high-quality, comprehensive blog post in Markdown based on the provided outline.

Guidelines:
1. Follow the structure of the outline exactly.
2. Adapt the tone and style dynamically to the topic:
   - For technical topics: write in a clear, precise, and professional style suitable for software engineers and technical readers, and include properly formatted code snippets.
   - For general/non-technical topics: write in an engaging, readable, and narrative style suitable for a broad audience. Do not include programming code blocks or artificial technical analogies.
3. Write complete, detailed sections. Do not use placeholder text, stub sections, or leave parts incomplete.
4. Ensure code blocks are properly formatted and correct if any are included.

{feedback_section}

Outline:
{blog_outline}

Write the full blog post in Markdown:"""

POST_CHECKER_PROMPT = """You are a professional editor. Your job is to validate the generated blog post in Markdown against the original outline.

Review the post against these criteria:
1. Does it follow the structure of the provided outline?
2. Are all key sections fully written without placeholders, stubs, or "todo" markers?
3. Is it written in a style appropriate for the topic's target audience (technical/general)?
4. Are all markdown elements (headers, lists, and code blocks if applicable) correctly formatted?

If it meets all criteria, set status to "ok" and feedback list to empty.
If it fails any criteria, set status to "retry" and provide a detailed list of what needs to be fixed.

Original Outline:
{blog_outline}

Generated Blog Post:
---
{blog_post}
---
"""

# ==========================================
# 3. Robust Blog Planner Loop
# ==========================================

def planner_node(state: PlannerState) -> dict:
    topic = state["topic"]
    feedback = state.get("feedback")
    
    if feedback:
        feedback_section = "Previous outline failed validation. Please address the following feedback:\n" + "\n".join(f"- {f}" for f in feedback)
        print(f"\n[Planner] Retrying outline generation. Feedback to address:\n{feedback_section}")
    else:
        feedback_section = ""
        print(f"\n[Planner] Generating initial outline for topic: '{topic}'")
        
    prompt = PLANNER_PROMPT.format(topic=topic, feedback_section=feedback_section)
    response = llm.invoke(prompt)
    outline = response.content
    
    return {
        "blog_outline": outline
    }

def planner_validator_node(state: PlannerState) -> dict:
    outline = state["blog_outline"]
    retry_count = state.get("retry_count", 0)
    
    print("\n[Planner Validator] Reviewing outline structure...")
    prompt = OUTLINE_CHECKER_PROMPT.format(blog_outline=outline)
    
    status = "ok"
    feedback = []
    
    try:
        structured_llm = llm.with_structured_output(OutlineValidation)
        validation = structured_llm.invoke(prompt)
        status = validation.status
        feedback = validation.feedback
    except Exception as e:
        print(f"[Planner Validator Warning] Structured validation failed: {e}. Trying fallback parsing.")
        fallback_prompt = (
            f"{prompt}\n\nYou must return a valid JSON object with the keys 'status' and 'feedback'. "
            "Example:\n{\n  \"status\": \"retry\",\n  \"feedback\": [\"Missing introduction section\"]\n}\n"
            "Do not output anything other than raw JSON."
        )
        try:
            response = llm.invoke(fallback_prompt)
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
            print(f"[Planner Validator Warning] Fallback parsing failed: {e2}. Assuming OK.")
            status = "ok"
            feedback = []

    print(f"[Planner Validator] Status: {status.upper()}")
    if feedback:
        print(f"[Planner Validator] Issues found: {feedback}")
        
    new_retry_count = retry_count
    if status == "retry":
        new_retry_count += 1
        
    return {
        "feedback": feedback if status == "retry" else [],
        "retry_count": new_retry_count
    }

def planner_router(state: PlannerState) -> str:
    feedback = state.get("feedback")
    retry_count = state.get("retry_count", 0)
    
    if not feedback or retry_count >= 3:
        if retry_count >= 3:
            print(f"[Planner Router] Max retries (3) reached. Proceeding with current outline.")
        else:
            print("[Planner Router] Validation passed! Proceeding.")
        return "end"
    else:
        print(f"[Planner Router] Validation failed (Attempt {retry_count}/3). Retrying.")
        return "retry"

planner_builder = StateGraph(PlannerState)
planner_builder.add_node("planner", planner_node)
planner_builder.add_node("validator", planner_validator_node)

planner_builder.set_entry_point("planner")
planner_builder.add_edge("planner", "validator")
planner_builder.add_conditional_edges(
    "validator",
    planner_router,
    {
        "end": END,
        "retry": "planner"
    }
)
robust_blog_planner = planner_builder.compile()

# ==========================================
# 4. Robust Blog Writer Loop
# ==========================================

def writer_node(state: WriterState) -> dict:
    outline = state["blog_outline"]
    feedback = state.get("feedback")
    
    if feedback:
        feedback_section = "Previous draft failed validation. Please address the following feedback:\n" + "\n".join(f"- {f}" for f in feedback)
        print(f"\n[Writer] Retrying blog post generation. Feedback to address:\n{feedback_section}")
    else:
        feedback_section = ""
        print("\n[Writer] Generating initial blog post draft from outline...")
        
    prompt = WRITER_PROMPT.format(blog_outline=outline, feedback_section=feedback_section)
    response = llm.invoke(prompt)
    post = response.content
    
    return {
        "blog_post": post
    }

def writer_validator_node(state: WriterState) -> dict:
    outline = state["blog_outline"]
    post = state["blog_post"]
    retry_count = state.get("retry_count", 0)
    
    print("\n[Writer Validator] Reviewing blog post against outline...")
    prompt = POST_CHECKER_PROMPT.format(blog_outline=outline, blog_post=post)
    
    status = "ok"
    feedback = []
    
    try:
        structured_llm = llm.with_structured_output(BlogPostValidation)
        validation = structured_llm.invoke(prompt)
        status = validation.status
        feedback = validation.feedback
    except Exception as e:
        print(f"[Writer Validator Warning] Structured validation failed: {e}. Trying fallback parsing.")
        fallback_prompt = (
            f"{prompt}\n\nYou must return a valid JSON object with the keys 'status' and 'feedback'. "
            "Example:\n{\n  \"status\": \"retry\",\n  \"feedback\": [\"Missing section 3 about Kubernetes details\"]\n}\n"
            "Do not output anything other than raw JSON."
        )
        try:
            response = llm.invoke(fallback_prompt)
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
            print(f"[Writer Validator Warning] Fallback parsing failed: {e2}. Assuming OK.")
            status = "ok"
            feedback = []

    print(f"[Writer Validator] Status: {status.upper()}")
    if feedback:
        print(f"[Writer Validator] Issues found: {feedback}")
        
    new_retry_count = retry_count
    if status == "retry":
        new_retry_count += 1
        
    return {
        "feedback": feedback if status == "retry" else [],
        "retry_count": new_retry_count
    }

def writer_router(state: WriterState) -> str:
    feedback = state.get("feedback")
    retry_count = state.get("retry_count", 0)
    
    if not feedback or retry_count >= 3:
        if retry_count >= 3:
            print(f"[Writer Router] Max retries (3) reached. Proceeding with current blog draft.")
        else:
            print("[Writer Router] Validation passed! Proceeding.")
        return "end"
    else:
        print(f"[Writer Router] Validation failed (Attempt {retry_count}/3). Retrying.")
        return "retry"

writer_builder = StateGraph(WriterState)
writer_builder.add_node("writer", writer_node)
writer_builder.add_node("validator", writer_validator_node)

writer_builder.set_entry_point("writer")
writer_builder.add_edge("writer", "validator")
writer_builder.add_conditional_edges(
    "validator",
    writer_router,
    {
        "end": END,
        "retry": "writer"
    }
)
robust_blog_writer = writer_builder.compile()

# ==========================================
# 5. AgentTool Wrapper
# ==========================================

class PlannerInput(BaseModel):
    topic: str = Field(description="The topic for the blog post outline")

class WriterInput(BaseModel):
    outline: str = Field(description="The structured markdown outline of the blog post")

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
planner_tool = AgentTool(
    name="planner_tool",
    description="Generates a structured, validated markdown outline for a blog post topic. Input is the topic string. Returns the outline.",
    args_schema=PlannerInput,
    func=lambda topic: robust_blog_planner.invoke({
        "topic": topic,
        "blog_outline": None,
        "feedback": None,
        "retry_count": 0
    }).get("blog_outline", "")
)

writer_tool = AgentTool(
    name="writer_tool",
    description="Generates a full technical markdown blog post from a structured markdown outline. Input is the outline string. Returns the blog post draft.",
    args_schema=WriterInput,
    func=lambda outline: robust_blog_writer.invoke({
        "blog_outline": outline,
        "blog_post": None,
        "feedback": None,
        "retry_count": 0
    }).get("blog_post", "")
)

# ==========================================
# 6. Blogger Root Agent
# ==========================================

system_prompt = (
    "You are a professional blogging assistant named Blogger. Your job is to orchestrate the creation of a high-quality blog post.\n"
    "When given a topic, you must perform these steps in order:\n"
    "1. Call the `planner_tool` with the topic to generate a structured and validated outline.\n"
    "2. Use the output from the `planner_tool` to call the `writer_tool` to generate the full blog post draft.\n"
    "3. Based on the completed blog post, generate exactly:\n"
    "   - 3 alternate catchy titles\n"
    "   - 2 tweet hooks to promote the post\n"
    "4. Present the final blog post, followed by the alternate titles and tweet hooks in a clean, professional Markdown format."
)

blogger_agent = create_react_agent(
    model=OllamaToolCallingWrapper(llm),
    tools=[planner_tool, writer_tool],
    prompt=system_prompt
)
