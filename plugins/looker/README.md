# Looker Plugin for Antigravity

Connect Antigravity to your managed **Looker MCP Server**
(`https://\${LookerFQDN}/mcp`) to explore LookML models, run ad-hoc queries and
saved Looks, create and update dashboards, author LookML, and run instance
health checks.

## Setup

### 1. Register the OAuth Client App in Looker (One-Time Admin Setup)

Before signing in via OAuth, an administrator on your Looker instance must
register `antigravity` as an OAuth client application using Looker's **Register
OAuth App** endpoint (`POST /api/4.0/oauth_client_apps/{client_guid}`):

1.  Open the **API Explorer** on your Looker instance (via **Admin > API > Use
    API Explorer**, or
    `/extensions/marketplace_extension_api_explorer::api-explorer/4.0/methods/Auth/register_oauth_client_app`).
2.  Select the **`register_oauth_client_app`** endpoint under **Auth** and click
    **Run It**.
3.  Set **`client_guid`** to `antigravity`.
4.  Enter the following JSON in the **request body**:

    ```json
    {
      "redirect_uri": "https://antigravity.google/oauth-callback",
      "display_name": "antigravity",
      "description": "antigravity",
      "enabled": true
    }
    ```
5.  Check the confirmation box and click **Run** to register the OAuth client.

### 2. Enable and Authenticate the Plugin

1.  Enable the **Looker** plugin in the **Plugins** settings panel (or via
    `/plugin` in the CLI).
2.  When prompted, enter your **Looker Instance FQDN** (for example,
    `mycompany.cloud.looker.com` or `sandbox.looker-devrel.com`, without
    `https://`).
3.  Complete the OAuth sign-in flow in your browser when prompted by the Looker
    MCP server.

## Capabilities

-   **Semantic Data Exploration**: Discover models (`get_models`), explores
    (`get_explores`), dimensions (`get_dimensions`), measures (`get_measures`),
    filters (`get_filters`), and parameters (`get_parameters`).
-   **Querying & Content**: Execute Looker queries (`query`, `query_sql`,
    `query_url`), run or create Looks (`get_looks`, `run_look`, `make_look`),
    and build or run dashboards (`get_dashboards`, `run_dashboard`,
    `make_dashboard`, `add_dashboard_element`, `add_dashboard_filter`).
-   **LookML Development**: Inspect and edit project files (`get_projects`,
    `get_project_files`, `get_project_file`, `create_project_file`,
    `update_project_file`, `create_view_from_table`), toggle `dev_mode`,
    validate LookML (`validate_project`), and run LookML data tests
    (`get_lookml_tests`, `run_lookml_tests`).
-   **Instance Health**: Run `health_pulse`, `health_analyze`, and
    `health_vacuum` diagnostics.
