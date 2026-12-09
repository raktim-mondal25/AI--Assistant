import base64
import os
import subprocess
from urllib.parse import urlencode


_ACTION_PATTERNS = {
    "message": r"^(send|send message)$",
    "call": r"^(voice|audio) call$|^start (voice|audio) call$",
    "video call": r"^(video) call$|^start (video) call$",
}


def build_whatsapp_url(mobile_no, message="", include_message=False):
    phone = "".join(character for character in mobile_no if character.isdigit())
    if not phone:
        raise ValueError("A valid phone number is required to open WhatsApp.")

    parameters = {"phone": phone}
    if include_message:
        parameters["text"] = message
    return "whatsapp://send?" + urlencode(parameters)


def _build_accessibility_script(action):
    try:
        button_pattern = _ACTION_PATTERNS[action]
    except KeyError as error:
        raise ValueError(f"Unsupported WhatsApp action: {action}") from error

    return f"""
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$ErrorActionPreference = 'Stop'
$buttonPattern = '{button_pattern}'
$deadline = (Get-Date).AddSeconds(25)
$root = [System.Windows.Automation.AutomationElement]::RootElement
$buttonCondition = [System.Windows.Automation.PropertyCondition]::new(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::Button
)
while ((Get-Date) -lt $deadline) {{
    $windows = $root.FindAll(
        [System.Windows.Automation.TreeScope]::Children,
        [System.Windows.Automation.Condition]::TrueCondition
    )
    foreach ($window in $windows) {{
        if ($window.Current.Name -notmatch 'WhatsApp') {{ continue }}
        $buttons = $window.FindAll(
            [System.Windows.Automation.TreeScope]::Descendants,
            $buttonCondition
        )
        foreach ($button in $buttons) {{
            if ($button.Current.Name -match $buttonPattern) {{
                try {{
                    $invoke = $button.GetCurrentPattern(
                        [System.Windows.Automation.InvokePattern]::Pattern
                    )
                    $invoke.Invoke()
                    exit 0
                }} catch {{
                    Write-Output "Could not invoke WhatsApp button '$($button.Current.Name)': $_"
                    exit 2
                }}
            }}
        }}
    }}
    Start-Sleep -Milliseconds 400
}}
Write-Error "Could not find the WhatsApp $buttonPattern button. Make sure the WhatsApp desktop app is open and its interface is in English."
exit 1
"""


def invoke_whatsapp_action(action):
    script = _build_accessibility_script(action)
    encoded_script = base64.b64encode(script.encode("utf-16le")).decode("ascii")
    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-WindowStyle",
                "Hidden",
                "-EncodedCommand",
                encoded_script,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(
            f"Timed out waiting for the WhatsApp {action} button."
        ) from error

    if result.returncode:
        details = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(
            details or f"WhatsApp {action} action failed with exit code {result.returncode}."
        )


def open_whatsapp_action(mobile_no, action, message=""):
    if action not in _ACTION_PATTERNS:
        raise ValueError(f"Unsupported WhatsApp action: {action}")

    whatsapp_url = build_whatsapp_url(
        mobile_no,
        message,
        include_message=(action == "message"),
    )
    launcher = getattr(os, "startfile", None)
    if launcher is None:
        raise OSError("Opening WhatsApp links is only supported on Windows.")

    launcher(whatsapp_url)
    invoke_whatsapp_action(action)
