import os
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlencode


_SEARCH_ENDPOINTS = {
    "google": "https://www.google.com/search",
    "edge": "https://www.bing.com/search",
    "brave": "https://search.brave.com/search",
}
_BROWSER_EXECUTABLES = {
    "edge": "msedge.exe",
    "brave": "brave.exe",
}


def identify_browser_open_request(query, assistant_name=""):
    normalized_query = query.casefold().strip()
    if assistant_name:
        normalized_query = re.sub(
            rf"\b{re.escape(assistant_name.casefold())}\b",
            "",
            normalized_query,
        )
    normalized_query = re.sub(r"[?.!,]", "", normalized_query).strip()

    match = re.fullmatch(
        r"open\s+(google|(?:microsoft\s+)?edge(?:\s+browser)?|brave(?:\s+browser)?)",
        normalized_query,
    )
    if not match:
        return None

    requested_browser = match.group(1).replace(" browser", "").strip()
    if requested_browser == "microsoft edge":
        return "edge"
    return requested_browser


def build_search_url(browser, search_query):
    try:
        endpoint = _SEARCH_ENDPOINTS[browser]
    except KeyError as error:
        raise ValueError(f"Unsupported search provider: {browser}") from error
    return endpoint + "?" + urlencode({"q": search_query})


def _find_browser_executable(browser):
    executable = _BROWSER_EXECUTABLES[browser]
    located_executable = shutil.which(executable)
    if located_executable:
        return Path(located_executable)

    install_roots = (
        os.environ.get("PROGRAMFILES"),
        os.environ.get("PROGRAMFILES(X86)"),
        os.environ.get("LOCALAPPDATA"),
    )
    if browser == "edge":
        relative_path = Path("Microsoft") / "Edge" / "Application" / executable
    else:
        relative_path = (
            Path("BraveSoftware")
            / "Brave-Browser"
            / "Application"
            / executable
        )

    for root in install_roots:
        if root:
            candidate = Path(root) / relative_path
            if candidate.is_file():
                return candidate

    if os.name == "nt":
        import winreg

        app_path = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{executable}"
        registry_views = (app_path, rf"SOFTWARE\WOW6432Node\{app_path}")
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for registry_path in registry_views:
                try:
                    with winreg.OpenKey(hive, registry_path) as key:
                        candidate = Path(winreg.QueryValue(key, None))
                except OSError:
                    continue
                if candidate.is_file():
                    return candidate

    browser_name = "Microsoft Edge" if browser == "edge" else "Brave"
    raise FileNotFoundError(f"Could not find the {browser_name} browser.")


def open_browser(browser, url=None):
    if browser not in _SEARCH_ENDPOINTS:
        raise ValueError(f"Unsupported browser: {browser}")

    if browser == "google":
        os.startfile(url or "https://www.google.com")
        return

    executable = _find_browser_executable(browser)
    command = [str(executable)]
    if url:
        command.append(url)
    subprocess.Popen(command)
