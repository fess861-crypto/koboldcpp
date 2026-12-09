"""Model-free syntax and UI-contract checks for the Russian fork."""
from html.parser import HTMLParser
from pathlib import Path
import ast
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PAGES = {
    "klite.embd": ("Добро пожаловать в KoboldAI Lite!", "Локальная текстовая база"),
    "kcpp_musicui.embd": ("Создать музыку", "Язык расшифровки"),
    "kcpp_sdui.embd": ("Негативный запрос", "Множитель шума"),
}

class Scripts(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.body = None
        self.scripts = []
    def handle_starttag(self, tag, attrs):
        if tag != "script":
            return
        attrs = dict(attrs)
        script_type = attrs.get("type", "").lower()
        if not attrs.get("src") and script_type in {"", "module", "text/javascript", "application/javascript"}:
            self.body = []
    def handle_data(self, data):
        if self.body is not None:
            self.body.append(data)
    def handle_endtag(self, tag):
        if tag == "script" and self.body is not None:
            self.scripts.append("".join(self.body))
            self.body = None

def main():
    for name in ("koboldcpp.py", "kcpp_agent.py"):
        path = ROOT / name
        ast.parse(path.read_text(encoding="utf-8"), filename=name)
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "script.mjs"
        for name, labels in PAGES.items():
            source = (ROOT / "embd_res" / name).read_text(encoding="utf-8")
            assert re.search(r'<html[^>]+lang=["\x27]ru["\x27]', source), name
            assert all(label in source for label in labels), name
            parser = Scripts()
            parser.feed(source)
            assert parser.scripts, name
            for body in parser.scripts:
                target.write_text(body, encoding="utf-8")
                subprocess.run(["node", "--check", str(target)], check=True)
            print(f"{name}: {len(parser.scripts)} script(s) passed")
    print("Russian UI checks passed")

if __name__ == "__main__":
    main()
