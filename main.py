import argparse
import os
import re
import sys
from agent import blogger_agent

def clean_final_output(text: str) -> str:
    if not text:
        return text
    
    # If the model repeated tool response/call blocks, extract content after the tags
    for tag in ["</tool_response>", "</tool>", "<tool_response>", "<tool>"]:
        if tag in text:
            parts = text.split(tag)
            text = parts[-1].strip()
            
    text = text.strip()
    
    # If the model repeated its raw tool call JSON, drop the JSON block
    if text.startswith("{") and "}" in text:
        try:
            import json
            blocks = text.split("\n\n")
            json.loads(blocks[0])
            text = "\n\n".join(blocks[1:]).strip()
        except Exception:
            pass
            
    return text

def main():
    parser = argparse.ArgumentParser(description="Mini OR Agent CLI")
    parser.add_argument(
        "--problem", 
        type=str, 
        help="The optimization problem description to formulate and solve"
    )
    args = parser.parse_args()

    # Default optimization problem if none provided
    problem = args.problem
    if not problem:
        problem = (
            "A factory produces two products: Product A and Product B. "
            "Product A requires 2 hours of assembly and yields $40 profit per unit. "
            "Product B requires 3 hours of assembly and yields $50 profit per unit. "
            "The assembly line has at most 120 hours of capacity. "
            "The market demands at most 30 units of Product A. "
            "Formulate and solve this linear program to maximize total profit."
        )
        print(f"No problem description provided. Using default optimization problem:\n'{problem}'\n")

    print(f"=== Running OR Solver Agent ===\n")
    
    # Input messages structure for the ReAct agent
    input_message = {"messages": [("user", f"Solve this optimization problem: {problem}")]}
    
    final_response = None
    printed_message_ids = set()
    
    try:
        for chunk in blogger_agent.stream(input_message, stream_mode="values"):
            if "messages" in chunk:
                messages = chunk["messages"]
                if not messages:
                    continue
                last_message = messages[-1]
                
                # Deduplicate messages by their ID
                if last_message.id in printed_message_ids:
                    continue
                printed_message_ids.add(last_message.id)
                
                # Display progress based on message type
                if last_message.type == "ai":
                    if last_message.tool_calls:
                        for tc in last_message.tool_calls:
                            print(f"\n🤖 [OR Solver] Decided to call tool: {tc['name']}")
                    else:
                        final_response = last_message.content
                elif last_message.type == "tool":
                    print(f"🛠️ [Tool] {last_message.name} finished executing.")
    except Exception as e:
        print(f"\n❌ Error during graph execution: {e}")
        sys.exit(1)

    if final_response:
        # Clean any repeated tool calls or formatting tags from the output
        final_response = clean_final_output(final_response)
        
        print("\n=== Final OR Solver Output ===\n")
        print(final_response)

        # Generate output files
        filepath = os.path.join(os.getcwd(), "or_solver_output.md")
        
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(final_response)
            print(f"\n✅ Saved math model and code output to: {filepath}")
            
            # Extract generated Python solver code block
            code_block = ""
            if "```python" in final_response:
                code_block = final_response.split("```python")[1].split("```")[0].strip()
            elif "```" in final_response:
                code_block = final_response.split("```")[1].split("```")[0].strip()
                
            if code_block:
                code_path = os.path.join(os.getcwd(), "solve_model.py")
                with open(code_path, "w", encoding="utf-8") as f:
                    f.write(code_block)
                print(f"✅ Extracted and saved Python solver script to: {code_path}\n")
        except Exception as e:
            print(f"\n❌ Error saving output files: {e}")
    else:
        print("\n❌ Failed to generate a response from the OR Solver agent.")

if __name__ == "__main__":
    main()
