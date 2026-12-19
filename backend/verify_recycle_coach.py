import html
import os
import re

# Use Windows temp dir
with open(os.path.join(os.environ["TEMP"], "atlas.html"), "r", encoding="utf-8") as f:
    content = f.read()

# strip scripts/styles
content = re.sub(r"<script.*?</script>", " ", content, flags=re.DOTALL | re.IGNORECASE)
content = re.sub(r"<style.*?</style>", " ", content, flags=re.DOTALL | re.IGNORECASE)
text = re.sub(r"<[^>]+>", " ", content)
text = html.unescape(text)
text = re.sub(r"\s+", " ", text).strip()

# find relevant passages
passages = []
for kw in [
    "50",
    "five months",
    "5 months",
    "Rancho Cordova",
    "Atlas",
    "January",
    "call volume",
    "app users",
]:
    for m in re.finditer(re.escape(kw), text, re.IGNORECASE):
        s = max(0, m.start() - 200)
        e = min(len(text), m.end() + 200)
        passage = text[s:e]
        if passage.strip():
            passages.append((kw, passage))

for kw, passage in passages:
    print(f"--- {kw} ---")
    print(passage)
