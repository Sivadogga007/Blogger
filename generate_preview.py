import os
import sys
from markdown_it import MarkdownIt

def generate_preview():
    md_path = "README.md"
    html_path = "README.html"

    if not os.path.exists(md_path):
        print(f"Error: {md_path} not found.")
        sys.exit(1)

    print("Compiling README.md to HTML...")
    with open(md_path, "r", encoding="utf-8") as f:
        text = f.read()

    # Initialize markdown-it-py renderer
    md = MarkdownIt()
    html_content = md.render(text)

    # Wrap in clean, modern CSS wrapper matching macOS typography
    styled_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>README Preview</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            margin: 0 auto;
            max-width: 850px;
            padding: 40px;
            line-height: 1.6;
            color: #24292e;
            background-color: #ffffff;
        }}
        h1, h2, h3, h4 {{
            font-weight: 600;
            color: #1b1f23;
            border-bottom: 1px solid #eaecef;
            padding-bottom: 0.3em;
            margin-top: 24px;
            margin-bottom: 16px;
        }}
        h1 {{ font-size: 2em; }}
        h2 {{ font-size: 1.5em; }}
        h3 {{ font-size: 1.25em; }}
        p {{ margin-top: 0; margin-bottom: 16px; }}
        a {{ color: #0366d6; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        ul, ol {{ padding-left: 2em; margin-bottom: 16px; }}
        li {{ margin-bottom: 4px; }}
        pre {{
            background-color: #f6f8fa;
            border-radius: 6px;
            padding: 16px;
            overflow: auto;
            font-size: 85%;
            line-height: 1.45;
            border: 1px solid #e1e4e8;
        }}
        code {{
            background-color: rgba(27,31,35,0.05);
            border-radius: 3px;
            font-family: SFMono-Regular, Consolas, "Liberation Mono", Menlo, monospace;
            padding: .2em .4em;
            font-size: 85%;
        }}
        pre code {{
            background-color: transparent;
            padding: 0;
            font-size: inherit;
        }}
        img {{
            max-width: 100%;
            height: auto;
            display: block;
            margin: 24px auto;
            border: 1px solid #e1e4e8;
            border-radius: 6px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.05);
        }}
        blockquote {{
            border-left: .25em solid #dfe2e5;
            color: #6a737d;
            padding: 0 1em;
            margin: 0 0 16px 0;
        }}
        hr {{
            height: .25em;
            padding: 0;
            margin: 24px 0;
            background-color: #e1e4e8;
            border: 0;
        }}
    </style>
</head>
<body>
    {html_content}
</body>
</html>
"""

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(styled_html)

    print(f"Generated HTML preview at: {os.path.abspath(html_path)}")

    # Open HTML page in default macOS browser
    os.system(f"open {html_path}")

if __name__ == "__main__":
    generate_preview()
