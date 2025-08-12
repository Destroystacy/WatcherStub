"""
CUA Skill: browser_open_url
Opens URLs in web browsers with various options.
"""

import time
import webbrowser
from typing import Dict

def run(params: Dict) -> Dict:
    """
    Open a URL in the default or specified browser.
    
    params:
        url: str - URL to open (required)
        browser: str - Specific browser to use (optional)
        new_tab: bool - Open in new tab (default: True)
        wait_time: float - Time to wait after opening (default: 1.0)
        sandbox: bool - If True, simulate the action
        
    returns:
        Dict with ok: bool, opened: str, browser: str, simulated: bool, error: str
    """
    url = params.get("url", "")
    browser_name = params.get("browser", "")
    new_tab = params.get("new_tab", True)
    wait_time = params.get("wait_time", 1.0)
    sandbox = params.get("sandbox", True)
    
    if not url:
        return {"ok": False, "error": "missing_url"}
    
    # Validate URL format
    if not _is_valid_url(url):
        return {"ok": False, "error": "invalid_url_format", "url": url}
    
    if sandbox:
        # Simulate browser opening
        time.sleep(0.2)  # Brief delay to simulate action
        return {
            "ok": True,
            "opened": url,
            "browser": browser_name or "default",
            "new_tab": new_tab,
            "simulated": True,
            "note": f"Simulated opening {url}"
        }
    
    # Real browser opening
    try:
        if browser_name:
            browser_obj = _get_browser(browser_name)
            if browser_obj:
                browser_obj.open(url, new=2 if new_tab else 1, autoraise=True)
                used_browser = browser_name
            else:
                # Fallback to default if specific browser not found
                webbrowser.open(url, new=2 if new_tab else 1, autoraise=True)
                used_browser = "default"
        else:
            # Use default browser
            webbrowser.open(url, new=2 if new_tab else 1, autoraise=True)
            used_browser = "default"
        
        # Wait for browser to start
        time.sleep(wait_time)
        
        return {
            "ok": True,
            "opened": url,
            "browser": used_browser,
            "new_tab": new_tab,
            "method": "webbrowser"
        }
        
    except Exception as e:
        return {"ok": False, "error": f"browser_open_failed:{str(e)}", "url": url}

def _is_valid_url(url: str) -> bool:
    """Basic URL validation."""
    url_lower = url.lower()
    return (url_lower.startswith(("http://", "https://", "ftp://", "file://")) or
            url_lower.startswith("www.") or
            "." in url)

def _get_browser(browser_name: str):
    """Get specific browser object."""
    browser_mappings = {
        "chrome": "google-chrome",
        "google-chrome": "google-chrome",
        "firefox": "firefox",
        "safari": "safari",
        "edge": "microsoft-edge",
        "microsoft-edge": "microsoft-edge",
        "opera": "opera",
        "chromium": "chromium"
    }
    
    browser_lower = browser_name.lower()
    browser_cmd = browser_mappings.get(browser_lower, browser_name)
    
    try:
        return webbrowser.get(browser_cmd)
    except webbrowser.Error:
        # Try alternative names
        alternatives = {
            "chrome": ["chrome", "google-chrome", "chromium"],
            "firefox": ["firefox", "mozilla"],
            "safari": ["safari"],
            "edge": ["microsoft-edge", "edge"]
        }
        
        for alt_name in alternatives.get(browser_lower, []):
            try:
                return webbrowser.get(alt_name)
            except webbrowser.Error:
                continue
        
        return None

def open_multiple_urls(params: Dict) -> Dict:
    """
    Open multiple URLs at once.
    
    params:
        urls: list - List of URLs to open
        browser: str - Browser to use
        delay: float - Delay between opening each URL (default: 0.5)
        sandbox: bool - If True, simulate the action
    """
    urls = params.get("urls", [])
    browser_name = params.get("browser", "")
    delay = params.get("delay", 0.5)
    sandbox = params.get("sandbox", True)
    
    if not urls:
        return {"ok": False, "error": "no_urls_provided"}
    
    if not isinstance(urls, list):
        return {"ok": False, "error": "urls_must_be_list"}
    
    results = []
    success_count = 0
    
    for i, url in enumerate(urls):
        # Create individual params for each URL
        url_params = {
            "url": url,
            "browser": browser_name,
            "sandbox": sandbox,
            "wait_time": 0.1  # Shorter wait for batch operations
        }
        
        result = run(url_params)
        results.append(result)
        
        if result.get("ok", False):
            success_count += 1
        
        # Add delay between URLs (except for last one)
        if i < len(urls) - 1:
            time.sleep(delay)
    
    return {
        "ok": success_count == len(urls),
        "total_urls": len(urls),
        "success_count": success_count,
        "failed_count": len(urls) - success_count,
        "results": results,
        "simulated": sandbox
    }

def search_web(params: Dict) -> Dict:
    """
    Perform a web search by opening search URL.
    
    params:
        query: str - Search query
        engine: str - Search engine (google, bing, duckduckgo, default: google)
        browser: str - Browser to use
        sandbox: bool - If True, simulate the action
    """
    query = params.get("query", "")
    engine = params.get("engine", "google").lower()
    browser_name = params.get("browser", "")
    sandbox = params.get("sandbox", True)
    
    if not query:
        return {"ok": False, "error": "missing_search_query"}
    
    # Search engine URLs
    search_engines = {
        "google": "https://www.google.com/search?q=",
        "bing": "https://www.bing.com/search?q=",
        "duckduckgo": "https://duckduckgo.com/?q=",
        "yahoo": "https://search.yahoo.com/search?p=",
        "yandex": "https://yandex.com/search/?text="
    }
    
    if engine not in search_engines:
        return {"ok": False, "error": "unsupported_search_engine", "engine": engine}
    
    # URL encode the query (basic encoding)
    encoded_query = query.replace(" ", "+").replace("&", "%26")
    search_url = search_engines[engine] + encoded_query
    
    # Use the main browser opening function
    search_params = {
        "url": search_url,
        "browser": browser_name,
        "sandbox": sandbox
    }
    
    result = run(search_params)
    
    if result.get("ok", False):
        result["search_query"] = query
        result["search_engine"] = engine
        result["search_url"] = search_url
    
    return result

# Test function for standalone execution
if __name__ == "__main__":
    # Test basic URL opening (sandbox mode)
    test_params = {"url": "https://example.com", "sandbox": True}
    result = run(test_params)
    print("URL open test:", result)
    
    # Test web search
    search_params = {"query": "python automation", "engine": "google", "sandbox": True}
    result = search_web(search_params)
    print("Web search test:", result)
    
    # Test multiple URLs
    multi_params = {
        "urls": ["https://example.com", "https://httpbin.org"],
        "sandbox": True
    }
    result = open_multiple_urls(multi_params)
    print("Multiple URLs test:", result)