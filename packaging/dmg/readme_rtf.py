"""Render the short installer guide from the Markdown shipped with this port."""
import re
from pathlib import Path

def inline(text):
    text = re.sub(r'\[([^]]+)\]\(([^)]+)\)', r'\1 (\2)', text)
    text = re.sub(r'([\\{}])', r'\\\1', text)
    return re.sub(r'`([^`]+)`', lambda m: r'{\f1\fs21 ' + m[1] + '}', text)

print(r'{\rtf1\ansi\deff0{\fonttbl{\f0 Helvetica;}{\f1 Monaco;}}{\colortbl;\red21\green70\blue117;}')
code = False
for line in Path(__file__).with_name('README.md').read_text(encoding='ascii').splitlines():
    if line.startswith('```'):
        code = not code
        continue
    if not line:
        continue
    style = r'\f0\fs24\sa110'
    if line.startswith('# '):
        style, line = r'\b\fs44\sa140', line[2:]
    elif line.startswith('## '):
        style, line = r'\b\fs26\cf1\sb140\sa100', line[3:]
    elif code:
        style = r'\f1\fs21\sa30'
    print(r'{\pard' + style + ' ' + inline(line) + r'\par}')
print('}')
