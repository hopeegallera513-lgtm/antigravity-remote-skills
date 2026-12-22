# Cloud Run Deployment Troubleshooting Reference

Failure playbooks for Cloud Run source deployments and startup errors. Keep
retry counts capped at 2 retries (3 total attempts) and inspect revision logs
per [`../SKILL.md`](../SKILL.md) §6.

-   **Startup / Port Mismatch**
    (`The user-provided container failed to start and listen on the port` /
    `Default STARTUP TCP probe failed` on `PORT=8080`): Inspect source and
    revision logs. Containers must bind `0.0.0.0` on `$PORT` (default `8080`,
    e.g., Python `int(os.environ.get('PORT', 8080))` or Node
    `process.env.PORT || 8080`). Fix hardcoded ports (e.g., `5000`, `3000`) in
    app code rather than passing `--port`. This is an app bug, **not** a Starter
    Tier limit (do not suggest upgrading/billing). Redeploy after fixing.
-   **Missing Modules at Startup** (`not found`, `Cannot find module`,
    `ModuleNotFoundError`): Ensure dependencies were installed/vendored locally
    (`npm install` / `npm run build` or
    `pip install --target ./vendor -r requirements.txt`) and remove
    `node_modules/`, `.next/`, `dist/`, `build/`, `out/`, `vendor/` from
    `.gcloudignore` ([`../SKILL.md`](../SKILL.md) §1), then redeploy.
-   **Missing Billing**: Do NOT retry repeatedly; delegate to `add-billing`
    (Mode A Starter Tier upgrade, Mode B `BYOP` billing check / Console
    attachment).
-   **API Not Enabled (`SERVICE_DISABLED`)**: Never pre-check or pre-enable
    APIs; handle this error reactively using the project mode in
    [`../SKILL.md`](../SKILL.md) §0. `BYOP` → `add-billing` Mode B (verify
    billing, confirm with the user, then
    `gcloud services enable <API> --project="${PROJECT_ID}" --quiet` and retry).
    Starter Tier → **Starter Tier Errors** below.
-   **Starter Tier Errors**: Classify with
    [`../../add_billing/references/starter_tier_errors.md`](../../add_billing/references/starter_tier_errors.md).
    `enforceCloudRunServiceMaxScaleOne` (`--max=1`) and
    `disallowCloudRunStartupCpuBoost` (`--no-cpu-boost`) are **FIX**es, not
    upgrades.
-   **Source Build / Upload Failures**: Bare `gcloud run deploy --source .` uses
    Cloud Build and GCS staging; always use `gcloud alpha run deploy --source .
    --no-build --base-image=<BASE_IMAGE> --run-upload`
    ([`../SKILL.md`](../SKILL.md) §1). For archive size, file-count, or upload
    timeout failures, prune devDependencies (`npm prune --omit=dev`) when not
    needed at startup and exclude caches, source maps, and type declarations in
    `.gcloudignore` ([`no_build_packaging.md`](no_build_packaging.md) §4).
-   **Invalid `--base-image`**: Pick an active `Runtime ID`
    ([`../SKILL.md`](../SKILL.md) §1) and redeploy.
