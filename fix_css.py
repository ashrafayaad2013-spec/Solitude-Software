from pathlib import Path
import re

target = Path(r"C:\Users\ashra\Desktop\5ol_utility\sol_utility.py")
code = target.read_text(encoding="utf-8")

def escape_css_block(match):
    selector = match.group(1)
    body = match.group(2)
    if "{{" not in body:
        body = body.replace("{", "{{").replace("}", "}}")
    return f"{selector} {body}"

code = re.sub(
    r"(QPushButton:(?:!)?checked)\s*(\{[^{}]+?\})",
    escape_css_block,
    code,
    flags=re.S,
)

target.write_text(code, encoding="utf-8")
print("FIXED_CSS_FSTRING")
