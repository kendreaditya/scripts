import sys
import re
from bs4 import BeautifulSoup

def html_to_markdown(html_file, md_file):
    # Read HTML file
    with open(html_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    # Parse HTML
    soup = BeautifulSoup(html_content, 'html.parser')

    # Remove unwanted elements
    for element in soup(['script', 'style', 'code', 'pre', 'img', 'a', 'nav', 'header', 'footer']):
        element.decompose()

    # Extract text
    text = soup.get_text()

    # Clean up text
    text = re.sub(r'\n+', '\n\n', text)  # Replace multiple newlines with double newlines
    text = re.sub(r'\s+', ' ', text)      # Replace multiple spaces with single space
    text = text.strip()

    # Write to markdown file
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write(text)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python script.py input.html output.md")
        sys.exit(1)

    html_file = sys.argv[1]
    md_file = sys.argv[2]

    html_to_markdown(html_file, md_file)
    print(f"Converted {html_file} to {md_file}")
