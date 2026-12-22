import json
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

with urlopen('http://127.0.0.1:8000/api/overview') as response:
    assert json.load(response)['metrics']['advertised_postings']==6
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome')
    page=browser.new_page()
    page.goto('http://127.0.0.1:5173')
    page.get_by_role('button',name='AI Career Guidance').click()
    page.get_by_label('Career question').fill('Synthetic Analyst')
    page.get_by_role('button',name='Ask assistant').click()
    page.locator('.career details').first.wait_for()
    assert 'Synthetic Analyst' in page.locator('.career [aria-live]').inner_text()
    browser.close()
