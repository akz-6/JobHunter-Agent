import asyncio
import requests
import trafilatura
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
import time
import random
from fake_useragent import UserAgent

class BrowserTool:
    def __init__(self):
        self.ua = UserAgent()
        self.js_indicators = ["react", "vue", "angular", "nextjs", "javascript", "loading...", "app-root", "id=\"__next\""]

    def _has_js_content(self, html: str) -> bool:
        """Determines if the page likely requires JavaScript to render content."""
        html_lower = html.lower()
        # Basic heuristic: if page is very short or has many JS framework indicators
        if len(html) < 2000:
            return True
        return any(indicator in html_lower for indicator in self.js_indicators)

    async def fetch_page_content(self, url: str) -> str:
        """Fetches page content using requests, falls back to Playwright if needed."""
        headers = {"User-Agent": self.ua.random}
        
        html = ""
        # Step 1: Try with requests first (fastest)
        try:
            print(f"[BrowserTool] Attempting fast fetch for: {url}")
            response = await asyncio.to_thread(requests.get, url, headers=headers, timeout=15)
            response.raise_for_status()
            html = response.text
            
            # Step 2: Detect if JS is needed
            if not self._has_js_content(html):
                print("[BrowserTool] Successful fast fetch.")
                return self._clean_and_extract(html)
            
            print("[BrowserTool] JS detected. Falling back to Playwright...")
            
        except Exception as e:
            print(f"[BrowserTool] Request failed: {e}. Falling back to Playwright...")

        # Step 3: Fallback to Playwright (robust)
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page(user_agent=self.ua.random)
                await page.goto(url, wait_until="networkidle", timeout=60000)
                # Extra wait for dynamic content
                await asyncio.sleep(2)
                html = await page.content()
                await browser.close()
                print("[BrowserTool] Successful Playwright fetch.")
                return self._clean_and_extract(html)
        except Exception as e:
            print(f"[BrowserTool] Playwright fetch also failed: {e}")
            return self._clean_and_extract(html) if html else ""

    def _clean_and_extract(self, html: str) -> str:
        """Uses trafilatura to extract clean text from HTML."""
        if not html:
            return ""
            
        clean_text = trafilatura.extract(html)
        
        if not clean_text:
            print("[Trafilatura] Extraction failed, falling back to basic BeautifulSoup cleaning.")
            clean_text = self._basic_clean(html)
            
        print(f"[Trafilatura] Raw HTML size: {len(html)}")
        print(f"[Trafilatura] Clean text size: {len(clean_text)}")
        
        return clean_text

    def _basic_clean(self, html: str) -> str:
        """Basic BeautifulSoup cleaning as a fallback for Trafilatura."""
        soup = BeautifulSoup(html, "html.parser")
        for script_or_style in soup(["script", "style", "meta", "link", "noscript", "header", "footer"]):
            script_or_style.decompose()
        text = soup.get_text(separator=' ')
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        return '\n'.join(chunk for chunk in chunks if chunk)

browser_tool = BrowserTool()
