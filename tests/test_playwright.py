import pytest, subprocess, time, os
from playwright.sync_api import sync_playwright, expect

@pytest.fixture(scope='session', autouse=True)
def server():
    p = subprocess.Popen(['python', 'app.py'], cwd=os.path.dirname(__file__) + '/..', stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    time.sleep(1.5)
    yield
    p.terminate()

def test_send_message():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto('http://127.0.0.1:5005/')
        page.fill('#message-input','E2E Hello')
        page.click('#send-btn')
        assert page.locator('.msg', has_text='E2E Hello').count() > 0
        browser.close()
