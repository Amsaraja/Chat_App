Realtime Chat — Polished (Final v2)
*** End Patch
Includes:
- Flask realtime chat with polished UI.
- Playwright E2E tests in tests/test_playwright.py.

Install & run:
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install
python app.py

Run tests:
pytest tests/test_playwright.py -q
