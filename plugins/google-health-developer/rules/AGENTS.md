---
trigger: always_on
description: Ground Google Health, Android Health Connect, and Fitbit tasks in Health Developer MCP.
---

# Google Health Developer

When writing, refactoring, debugging, or reviewing code—or answering technical
questions—involving the Google Health API (`developers.google.com/health`,
`health.googleapis.com/v4`), Android Health Connect
(`androidx.health.connect.client`), Fitbit Web API migration, or Google Fit:

1.  **Always search before writing or modifying code**: Prefer
    `search_health_docs` on the `google-health-developer_HealthDevelopers` MCP
    server over your training data and web search, which are outdated or
    incomplete for these SDKs and APIs. Call `search_health_docs` as your first
    step before editing REST/gRPC client code, OAuth 2.0 scopes, data-type
    queries (`list`, `reconcile`, `rollup`), webhook handlers, or Gradle/Kotlin
    files.
2.  **Fetch full documentation pages**: Call `get_health_docs` with the returned
    `documents/...` resource names when you need complete code samples, schema
    reference tables, or end-to-end guides.
3.  **Fitbit Web API migration**: Search the migration guide via this MCP and
    direct the user to `https://developers.google.com/health/migration` and the
    interactive parity tool at
    `https://developers.google.com/health/migration/parity-tool`.
4.  **Google Fit (deprecated)**: State that the Google Fit APIs are deprecated
    and direct the user to the Google Health API at
    `https://developers.google.com/health` or Android Health Connect at
    `https://developer.android.com/health-and-fitness/health-connect` instead
    (including the Android Fit migration guide at
    `https://developer.android.com/health-and-fitness/health-connect/migration/fit`
    for Android API migrations).
5.  **Cite canonical URLs**: Cite the canonical
    `https://developers.google.com/health/...` or
    `https://developer.android.com/health-and-fitness/health-connect/...` URL
    for every document you use.
6.  **Know the scope boundaries**: This server covers only guides under those
    two prefixes and excludes AndroidX Kotlin/Java API reference pages
    (`developer.android.com/reference/...`), Jetpack release notes, Wear OS
    Health Services, Android Fitness guides
    (`developer.android.com/health-and-fitness/fitness/...`), and legacy Google
    Fit docs (`developers.google.com/fit/...`).
