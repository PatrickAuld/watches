import base64
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).parent
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    images = browser.new_page().evaluate((root / "field.js").read_text())
    for name, data in images.items():
        (root / "assets" / f"{name}.png").write_bytes(base64.b64decode(data))
    browser.close()
