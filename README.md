# Multi-Agent Blogger

A collaborative, self-correcting multi-agent blog post planning and writing system built with **LangChain**, **LangGraph**, **LangSmith**, and **Ollama**.

The system utilizes local LLMs (e.g. `qwen2.5-coder:32b`) to structure, write, validate, and polish blog posts.

## Architecture

The system implements a hierarchical, self-correcting multi-agent workflow:

![Multi-Agent System Architecture](agent_architecture_flow.png)

```mermaid
graph TD
    User([Topic]) --> Blogger[Blogger Root Agent]
    Blogger --> planner_tool[planner_tool]
    Blogger --> writer_tool[writer_tool]
    
    subgraph RobustBlogPlanner Loop
        planner_tool --> Planner[BlogPlanner Sub-Agent]
        Planner --> OutlineChecker[OutlineValidationChecker]
        OutlineChecker -- "retry (up to 3x)" --> Planner
    end
    
    subgraph RobustBlogWriter Loop
        writer_tool --> Writer[BlogWriter Sub-Agent]
        Writer --> PostChecker[BlogPostValidationChecker]
        PostChecker -- "retry (up to 3x)" --> Writer
    end
    
    writer_tool --> Output[Blog Post, Catchy Titles, Tweet Hooks]
```


1. **BlogPlanner Sub-Agent**: Generates a structured blog post outline (title, intro, 4-6 sections, conclusion) in Markdown.
2. **OutlineValidationChecker**: Reviews the outline. Returns "ok" if valid, or "retry" with structural feedback.
3. **RobustBlogPlanner Loop**: Wraps the planner and validation checker. Automatically retries generation up to 3 times on validation failure.
4. **BlogWriter Sub-Agent**: Generates the full technical article matching the outline structure, tailored for software engineers.
5. **BlogPostValidationChecker**: Evaluates the blog post against the outline and checks for stubs, placeholders, style issues, and format.
6. **RobustBlogWriter Loop**: Wraps the writer and validation checker. Automatically retries writing up to 3 times on validation failure.
7. **AgentTool Wrapper**: Integrates sub-graphs as standard LangChain tools (`planner_tool` and `writer_tool`).
8. **Blogger Root Agent**: Orchestrates the top-level execution. Calls the tools in sequence and generates 3 alternate titles and 2 tweet hooks for the final output.

---

## Setup & Configuration

### Prerequisites
- Python 3.8+ (Tested on Python 3.14)
- Ollama running locally

### 1. Install Ollama and pull the Model
Make sure Ollama is installed and running at `http://localhost:11434`. Pull the default model:
```bash
ollama pull qwen2.5-coder:32b
```
*(You can also use other models like `qwen3:14b` or `qwen2.5:14b` by changing the environment configuration)*.

### 2. Install Python Dependencies
The required packages should be installed in your python environment:
```bash
pip install langchain langchain-core langchain-ollama langgraph langchain-community pydantic python-dotenv
```

### 3. Environment Variables
Copy `.env.example` to `.env` and adjust the variables:
```bash
cp .env.example .env
```
Inside `.env`:
```env
OLLAMA_MODEL=qwen2.5-coder:32b
OLLAMA_BASE_URL=http://localhost:11434

# Enable LangSmith Tracing if desired
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your-api-key
LANGCHAIN_PROJECT=multi-agent-blogger
```

---

## Running the Application

### 1. Run Unit Tests
Verify the graph setups and tool configuration schemas:
```bash
python3 test_agent.py
```

### 2. Run the Blogger CLI
Generate a blog post by passing the topic as an argument:
```bash
python3 main.py --topic "Designing Robust Multi-Agent Workflows with LangGraph"
```
Or run without arguments to enter an interactive prompt:
```bash
python3 main.py
```
The program will display the step-by-step progress of the root orchestrator and individual sub-agent loops, and then write the final markdown article and promotion items to a file (e.g. `blog_post_<slug>.md`).
