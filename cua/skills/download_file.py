"""
CUA Skill: download_file
Downloads files from URLs with progress tracking and error handling.
"""

import os
import time
import hashlib
from pathlib import Path
from urllib.parse import urlparse, unquote
from typing import Dict

def run(params: Dict) -> Dict:
    """
    Download a file from a URL.
    
    params:
        url: str - URL to download from (required)
        path: str - Local file path to save to (optional, auto-generated if not provided)
        dest_dir: str - Destination directory (default: "downloads")
        filename: str - Custom filename (optional)
        timeout: int - Download timeout in seconds (default: 30)
        chunk_size: int - Download chunk size in bytes (default: 8192)
        verify_hash: str - Expected file hash for verification (optional)
        sandbox: bool - If True, simulate the download
        
    returns:
        Dict with ok: bool, saved: str, bytes: int, url: str, simulated: bool, error: str
    """
    url = params.get("url", "")
    file_path = params.get("path", "")
    dest_dir = params.get("dest_dir", "downloads")
    filename = params.get("filename", "")
    timeout = params.get("timeout", 30)
    chunk_size = params.get("chunk_size", 8192)
    verify_hash = params.get("verify_hash", "")
    sandbox = params.get("sandbox", True)
    
    if not url:
        return {"ok": False, "error": "missing_url"}
    
    # Determine the destination path
    if not file_path:
        if not filename:
            filename = _extract_filename_from_url(url)
        
        dest_path = Path(dest_dir) / filename
    else:
        dest_path = Path(file_path)
    
    if sandbox:
        # Simulate download by creating a placeholder file
        return _simulate_download(url, dest_path, verify_hash)
    
    # Real download
    try:
        return _real_download(url, dest_path, timeout, chunk_size, verify_hash)
    except Exception as e:
        return {"ok": False, "error": f"download_failed:{str(e)}", "url": url, "path": str(dest_path)}

def _extract_filename_from_url(url: str) -> str:
    """Extract filename from URL."""
    parsed = urlparse(url)
    filename = unquote(os.path.basename(parsed.path))
    
    # If no filename in URL, generate one
    if not filename or filename == "/":
        filename = "download.bin"
    
    # Ensure filename has an extension
    if "." not in filename:
        # Try to guess extension from URL
        if "image" in url.lower():
            filename += ".jpg"
        elif "pdf" in url.lower():
            filename += ".pdf"
        elif "zip" in url.lower():
            filename += ".zip"
        else:
            filename += ".bin"
    
    return filename

def _simulate_download(url: str, dest_path: Path, verify_hash: str = "") -> Dict:
    """Simulate a download by creating a placeholder file."""
    try:
        # Create parent directories
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create placeholder content
        placeholder_content = f"SIMULATED DOWNLOAD\nURL: {url}\nTimestamp: {time.time()}\n"
        
        # Write placeholder file
        with dest_path.open("w", encoding="utf-8") as f:
            f.write(placeholder_content)
        
        file_size = dest_path.stat().st_size
        
        # Simulate download time based on fake size
        simulated_size = len(url) * 100  # Fake size calculation
        time.sleep(min(simulated_size / 10000, 2.0))  # Cap simulation time
        
        result = {
            "ok": True,
            "saved": str(dest_path.resolve()),
            "bytes": file_size,
            "url": url,
            "simulated": True,
            "note": "Placeholder file created for simulation"
        }
        
        if verify_hash:
            # Simulate hash verification
            result["hash_verified"] = True
            result["hash_method"] = "simulated"
        
        return result
        
    except Exception as e:
        return {"ok": False, "error": f"simulation_failed:{str(e)}", "url": url}

def _real_download(url: str, dest_path: Path, timeout: int, chunk_size: int, verify_hash: str = "") -> Dict:
    """Perform actual file download."""
    import urllib.request
    import urllib.error
    
    try:
        # Create parent directories
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Prepare request
        req = urllib.request.Request(url)
        req.add_header('User-Agent', 'CUA-Downloader/1.0')
        
        downloaded_bytes = 0
        hash_obj = hashlib.sha256() if verify_hash else None
        
        with urllib.request.urlopen(req, timeout=timeout) as response:
            # Get content length if available
            content_length = response.headers.get('Content-Length')
            total_bytes = int(content_length) if content_length else None
            
            with dest_path.open("wb") as f:
                while True:
                    chunk = response.read(chunk_size)
                    if not chunk:
                        break
                    
                    f.write(chunk)
                    downloaded_bytes += len(chunk)
                    
                    if hash_obj:
                        hash_obj.update(chunk)
                    
                    # Optional: Progress callback could go here
        
        result = {
            "ok": True,
            "saved": str(dest_path.resolve()),
            "bytes": downloaded_bytes,
            "url": url,
            "method": "urllib"
        }
        
        # Verify hash if provided
        if verify_hash and hash_obj:
            calculated_hash = hash_obj.hexdigest()
            hash_match = calculated_hash.lower() == verify_hash.lower()
            
            result["hash_verified"] = hash_match
            result["calculated_hash"] = calculated_hash
            result["expected_hash"] = verify_hash
            
            if not hash_match:
                result["ok"] = False
                result["error"] = "hash_verification_failed"
        
        return result
        
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": f"http_error:{e.code}_{e.reason}", "url": url}
    except urllib.error.URLError as e:
        return {"ok": False, "error": f"url_error:{str(e.reason)}", "url": url}
    except Exception as e:
        return {"ok": False, "error": f"download_error:{str(e)}", "url": url}

def download_multiple_files(params: Dict) -> Dict:
    """
    Download multiple files from a list of URLs.
    
    params:
        urls: list - List of URLs to download
        dest_dir: str - Destination directory
        timeout: int - Timeout per file
        sandbox: bool - If True, simulate downloads
    """
    urls = params.get("urls", [])
    dest_dir = params.get("dest_dir", "downloads")
    timeout = params.get("timeout", 30)
    sandbox = params.get("sandbox", True)
    
    if not urls:
        return {"ok": False, "error": "no_urls_provided"}
    
    if not isinstance(urls, list):
        return {"ok": False, "error": "urls_must_be_list"}
    
    results = []
    success_count = 0
    total_bytes = 0
    
    for url in urls:
        # Create individual params for each download
        download_params = {
            "url": url,
            "dest_dir": dest_dir,
            "timeout": timeout,
            "sandbox": sandbox
        }
        
        result = run(download_params)
        results.append(result)
        
        if result.get("ok", False):
            success_count += 1
            total_bytes += result.get("bytes", 0)
    
    return {
        "ok": success_count == len(urls),
        "total_files": len(urls),
        "success_count": success_count,
        "failed_count": len(urls) - success_count,
        "total_bytes": total_bytes,
        "results": results,
        "simulated": sandbox
    }

def get_file_info(params: Dict) -> Dict:
    """
    Get information about a file without downloading it.
    
    params:
        url: str - URL to check
        timeout: int - Request timeout (default: 10)
        sandbox: bool - If True, simulate the request
    """
    url = params.get("url", "")
    timeout = params.get("timeout", 10)
    sandbox = params.get("sandbox", True)
    
    if not url:
        return {"ok": False, "error": "missing_url"}
    
    if sandbox:
        # Simulate file info
        return {
            "ok": True,
            "url": url,
            "content_length": 1024,
            "content_type": "application/octet-stream",
            "filename": _extract_filename_from_url(url),
            "simulated": True
        }
    
    try:
        import urllib.request
        
        req = urllib.request.Request(url)
        req.get_method = lambda: 'HEAD'  # HEAD request to get headers only
        
        with urllib.request.urlopen(req, timeout=timeout) as response:
            headers = dict(response.headers)
            
            return {
                "ok": True,
                "url": url,
                "status_code": response.status,
                "content_length": int(headers.get('Content-Length', 0)) or None,
                "content_type": headers.get('Content-Type', 'unknown'),
                "last_modified": headers.get('Last-Modified'),
                "filename": _extract_filename_from_url(url),
                "headers": headers
            }
            
    except Exception as e:
        return {"ok": False, "error": f"file_info_failed:{str(e)}", "url": url}

# Test function for standalone execution
if __name__ == "__main__":
    # Test basic download (sandbox mode)
    test_params = {
        "url": "https://httpbin.org/json",
        "dest_dir": "cua/logs/downloads",
        "sandbox": True
    }
    result = run(test_params)
    print("Download test:", result)
    
    # Test file info
    info_params = {"url": "https://httpbin.org/json", "sandbox": True}
    result = get_file_info(info_params)
    print("File info test:", result)
    
    # Test multiple downloads
    multi_params = {
        "urls": ["https://httpbin.org/json", "https://httpbin.org/xml"],
        "dest_dir": "cua/logs/downloads",
        "sandbox": True
    }
    result = download_multiple_files(multi_params)
    print("Multiple downloads test:", result)