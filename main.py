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
    parser = argparse.ArgumentParser(description="Multi-Agent Blogger CLI")
    parser.add_argument(
        "--topic", 
        type=str, 
        help="The topic for the blog post"
    )
    args = parser.parse_args()

    # Load topic
    topic = args.topic
    if not topic:
        try:
            topic = input("Enter the blog post topic: ").strip()
        except KeyboardInterrupt:
            print("\nExiting.")
            sys.exit(0)

    if not topic:
        print("Error: Topic cannot be empty.")
        sys.exit(1)

    print(f"\n=== Running Blogger Agent for Topic: '{topic}' ===\n")
    
    # Input messages structure for the ReAct agent
    input_message = {"messages": [("user", f"Write a blog post about: {topic}")]}
    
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
                            print(f"\n🤖 [Blogger] Decided to call tool: {tc['name']}")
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
        
        print("\n=== Final Blogger Output ===\n")
        print(final_response)

        # Generate output filename
        slug = re.sub(r'[^a-zA-Z0-9_\-]+', '_', topic.lower()).strip('_')
        filename = f"blog_post_{slug}.md"
        filepath = os.path.join(os.getcwd(), filename)
        
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(final_response)
            print(f"\n✅ Saved blog post to: {filepath}\n")
        except Exception as e:
            print(f"\n❌ Error saving file: {e}")
    else:
        print("\n❌ Failed to generate a response from the Blogger agent.")

if __name__ == "__main__":
    main()
