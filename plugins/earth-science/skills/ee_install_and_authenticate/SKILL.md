---
name: ee-install-and-authenticate
description: >-
  Guides Google Earth Engine (EE) authentication, Cloud Project configuration,
  and ee.Initialize() setup. Use when setting up Earth Engine credentials,
  configuring a quota project, or diagnosing and resolving credential and
  project errors such as DefaultCredentialsError, RefreshError, missing quota
  project, expired tokens, disabled APIs, or unregistered accounts. Don't use
  for authenticating non-Earth-Engine Google Cloud Storage datasets such as
  WeatherNext, or as the standalone skill for embedding extraction, map
  rendering, or supervised modeling (use the corresponding AEF skill, which
  delegates EE auth setup here).
metadata:
  publisher: google
---

# Earth Engine Authentication Helper

This skill helps set up, diagnose, and resolve Earth Engine (EE) authentication
and API initialization issues for command line and agentic workflows.

## Prerequisites

1.  **`uv`**: Read the `uv` skill and follow its Setup instructions to ensure
    `uv` is installed and on PATH.
2.  **Google Cloud CLI (`gcloud`)**: The `gcloud` CLI tool must be installed to
    manage Application Default Credentials.
3.  **Google Cloud Project**: An active Google Cloud project registered for
    Earth Engine with the Earth Engine API enabled and billing/quota configured.

## Core Rules

### 1. The ONLY Supported Authentication Workflow (ADC)

This skill supports **exactly one** authentication workflow: using local
Application Default Credentials (ADC) stored via the `gcloud` command line tool.

-   Do not use or recommend `ee.Authenticate()` or in-script interactive OAuth
    browser flows — they block headless and agentic scripts (use the one-time
    `gcloud auth application-default login` terminal command for ADC setup
    instead).
-   Do not recommend Service Accounts or notebook-specific auth mechanisms.
-   Do not ask the user for a project ID; resolve it exclusively via the stored
    ADC quota project.
-   Always execute Earth Engine scripts using `uv run <script.py>` with PEP 723
    inline script metadata (do not use or recommend `pip install`).

Whenever you need to initialize Earth Engine, use the following wrapper with
PEP 723 inline script metadata. It relies on ADC and prints the exact terminal
commands needed to fix missing credentials, expired tokens, or unconfigured
projects:

```python
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "earthengine-api",
#     "google-auth",
# ]
# ///

import sys

import ee
import google.auth
import google.auth.exceptions

_BANNER = "=" * 80
_EE_SCOPE = "https://www.googleapis.com/auth/earthengine"
_REGISTRATION_KEYWORDS = (
    "not registered",
    "signup",
    "not allowed",
    "registration",
)
_API_DISABLED_KEYWORDS = (
    "earth engine api has not been used",
    "not enabled",
)


def _print_error(title: str, *lines: str) -> None:
  """Prints an ASCII-safe error banner with remediation steps."""
  print(f"\n{_BANNER}")
  print(f"ERROR: {title}")
  for line in lines:
    print(line)
  print(f"{_BANNER}\n")


def _handle_ee_error(error: ee.EEException, project: str | None) -> None:
  """Prints ASCII guidance for an Earth Engine initialization error."""
  err_lower = str(error).lower()
  project_id = project or "<YOUR_PROJECT>"

  if any(keyword in err_lower for keyword in _REGISTRATION_KEYWORDS):
    _print_error(
        "Your Google Account or Cloud Project is not registered for Earth"
        " Engine.",
        f"Detected Cloud Project: {project_id}",
        f"Details: {error}\n",
        "To use Earth Engine, your Cloud Project must be registered for"
        " commercial or noncommercial use:\n",
        "  -> Noncommercial & Research Use (academic, research, education,"
        " nonprofit):",
        f"     Register: https://code.earthengine.google.com/register?project={project_id}",
        "     - Free of charge for eligible noncommercial use cases.",
        "     - Eligibility guidelines: https://earthengine.google.com/noncommercial\n",
        "  -> Commercial & Operational Use (business or government"
        " operational workloads):",
        f"     Enable in Cloud Marketplace: https://console.cloud.google.com/marketplace/product/google/earthengine.googleapis.com?project={project_id}",
        "     - Paid service available through Google Cloud (requires active"
        " Cloud Billing).",
        "     - Pricing and details: https://earthengine.google.com/commercial\n",
        "Complete registration in your browser, then re-run this script.",
    )
    return

  if any(keyword in err_lower for keyword in _API_DISABLED_KEYWORDS):
    _print_error(
        "Earth Engine API is not enabled on your Google Cloud Project.",
        f"Details: {error}\n",
        "Enable the API in Google Cloud Console:",
        f"-> https://console.cloud.google.com/apis/library/earthengine.googleapis.com?project={project_id}\n",
        "Or enable via gcloud CLI:",
        "     gcloud services enable earthengine.googleapis.com"
        f" --project={project_id}\n",
        "After enabling the API, re-run this script.",
    )
    return

  print(f"\nERROR: Earth Engine initialization failed: {error}\n")


def initialize_ee() -> bool:
  """Initializes Earth Engine using stored Application Default Credentials."""
  project: str | None = None
  try:
    credentials, default_project = google.auth.default(scopes=[_EE_SCOPE])

    # Prioritize the user's ADC quota project over the VM host project.
    project = getattr(credentials, "quota_project_id", None) or default_project
    if not project:
      _print_error(
          "No quota project found in Application Default Credentials.",
          "Earth Engine requires a Cloud Project for billing and quota.",
          "Run this command in your terminal, replacing <YOUR_PROJECT> with"
          " your Cloud project ID:\n",
          "     gcloud auth application-default set-quota-project"
          " <YOUR_PROJECT>\n",
          "After setting your quota project, re-run this script.",
      )
      return False

    ee.Initialize(credentials=credentials, project=project)
  except google.auth.exceptions.DefaultCredentialsError as error:
    _print_error(
        "Missing or invalid Google Cloud Application Default Credentials.",
        f"Details: {error}\n",
        "To authenticate locally, run the following in your terminal:\n",
        "  1. Authenticate your Google Account:",
        "     gcloud auth application-default login\n",
        "  2. Set your Cloud Project for Earth Engine quota:",
        "     gcloud auth application-default set-quota-project"
        " <YOUR_PROJECT>\n",
        "After authenticating, re-run this script.",
    )
    return False
  except google.auth.exceptions.RefreshError as error:
    _print_error(
        "Could not refresh Application Default Credentials (they may have"
        " expired or been revoked).",
        f"Details: {error}\n",
        "Re-authenticate in your terminal, then re-run this script:\n",
        "     gcloud auth application-default login",
    )
    return False
  except ee.EEException as error:
    _handle_ee_error(error, project)
    return False

  print(f"OK: Earth Engine successfully initialized (Project: {project})")
  return True


if __name__ == "__main__":
  sys.exit(0 if initialize_ee() else 1)
```

### 2. User Registration Required

-   **Interactive Registration Required**: Registration and Terms of Service
    acceptance must be completed directly by the user in a browser at
    `https://signup.earthengine.google.com/`. The Earth Engine backend enforces
    this requirement, and there is no programmatic CLI bypass.
-   **No Workaround Anti-Patterns**:
    -   Do NOT attempt `ee.Authenticate()`.
    -   Do NOT ask the user to generate or download Service Account keys.
-   **Clean User Handoff**: If registration is missing, output the direct
    registration URL
    (`https://code.earthengine.google.com/register?project=<project>`) and the
    distinction between noncommercial and commercial use, halt execution
    cleanly, and ask the user to confirm once registered.
-   **Resume on Confirmation**: Once the user replies that registration is
    complete, re-run `initialize_ee()` to verify access and resume the original
    task immediately.

### 3. Proactive Pre-Verification

-   **Upfront Check**: When a user requests an Earth Engine workflow,
    proactively run the `initialize_ee()` wrapper script with `uv run`. Do not
    ask them for a project ID.
-   **Intercept & Redirect**: If initialization returns `False` (exits
    non-zero), halt execution. Show the user the output or prompt them to run
    the specified `gcloud` commands or browser registration link. Do not attempt
    to run downstream analytical tasks until initialization succeeds.
-   **Re-validate Before Resuming**: After the user completes authentication or
    registration, re-run the `initialize_ee()` wrapper to ensure success before
    resuming their primary workflow.

### 4. Workflow Resumption

Once `initialize_ee()` succeeds (verified by the `OK: Earth Engine successfully
initialized` message printing the ADC project), automatically resume the user's
primary analytical workflow. Do not leave the user hanging.
