# Local Pre-Packaging and `.gcloudignore` Guide (`--no-build`)

`gcloud alpha run deploy --no-build --run-upload` uploads the local workspace
directly onto `<BASE_IMAGE>` (Linux `x86_64`) without Cloud Build, Buildpacks,
or remote package managers.

## 1. Node.js (`package.json`)

-   **Install, Build & Prune Locally**: Run `npm install` (or `bun install`) and
    any `build` script (`npm run build`) locally before deploying (native C++
    addons on non-Linux hosts require a `BYOP` container build). After building,
    when `devDependencies` exist and none are invoked by `scripts.start`,
    `Procfile`, or `--command`, run `npm prune --omit=dev` (for `npm` installs;
    keep runtime and start packages in `dependencies`) to avoid uploading
    dev-only toolchains. **Fail-closed guard**: If install fails or
    `node_modules/` is missing/empty when dependencies exist, halt and report
    the error without running `deploy`.
-   **`Procfile` & `--command`/`--args`**: `--no-build` runs `Procfile` before
    `scripts.start` and does **not** put `./node_modules/.bin` on `PATH`. Update
    `Procfile` calls like `tsx server.ts` or `serve -s dist` to
    `web: ./node_modules/.bin/tsx server.ts` or `web: npm start`. Without a
    `Procfile`, split executable and args across `--command` and `--args`
    (`--command=./node_modules/.bin/tsx --args=server.ts` or
    `--command=npm --args=start`); `--command` splits on commas and runs without
    a shell.

## 2. Python (`requirements.txt` or `pyproject.toml`)

-   **WSGI / ASGI Auto-Start**: Without a `Procfile` or `--command`, the Python
    base image auto-starts `gunicorn` (WSGI) or `uvicorn` (ASGI) only if listed
    in `requirements.txt` / `pyproject.toml`; otherwise it runs `python main.py`
    or `python app.py`. If `main.py`/`app.py` defines a Flask/FastAPI/Starlette
    `app` without `if __name__ == "__main__":`, ensure `gunicorn` or `uvicorn`
    is listed before vendoring.
-   **Vendor into `./vendor` & Fail-Closed Guard** (do not rely on `.venv/`):

    ```bash
    # Linux x86_64 matching local python3 minor version:
    pip install --target ./vendor -r requirements.txt --quiet
    # Or pyproject.toml without requirements.txt:
    pip install --target ./vendor . --quiet

    # Cross-platform (macOS/Windows) or targeting a specific runtime ABI (e.g. python314):
    pip install --target ./vendor -r requirements.txt \
      --platform manylinux2014_x86_64 --implementation cp \
      --python-version 3.14 --only-binary=:all: --quiet
    ```

    **Fail-closed guard**: If `pip` fails or `./vendor` is missing/empty when
    dependencies exist, halt and report the exact `pip` error without deploying.
-   **`Procfile` & `--command`/`--args`**: Any `Procfile` or `--command` skips
    automatic `PYTHONPATH=./vendor` injection, and `./vendor/bin` is **not** on
    `PATH`. Always pass `--update-env-vars PYTHONPATH=./vendor:.` (combining any
    other env vars into `--update-env-vars`, never with mutually exclusive
    `--set-env-vars`). Invoke vendored CLIs (`gunicorn`, `uvicorn`, `streamlit`,
    `gradio`) via `python3 -m <pkg>` (e.g.,
    `web: python3 -m gunicorn -b :8080 server:app` or
    `--command=python3 --args=-m,gunicorn,-b,:8080,server:app`).

## 3. Go (`go.mod`)

-   **Pre-Compile Static Linux `x86_64` Binary**:
    `CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -o server .`
-   **Explicit Entrypoint**: `go126` scans for `+x` files and may run helper
    scripts (`*.sh`) or fail if multiple `+x` files exist; `osonly24` has no
    auto-detector. Set `Procfile` (`web: ./server`) or `--command="./server"`
    when using `osonly24` or when helper scripts exist (or `chmod -x *.sh` on
    `go126`).

## 4. `.gcloudignore` and 250 MiB Archive Limit

-   **Always Create/Verify `.gcloudignore`**: `--no-build --run-upload` does not
    auto-generate `.gcloudignore` from `.gitignore`.
-   **Keep Runtime Artifacts**: Never ignore `node_modules/`, `.next/`, `dist/`,
    `build/`, `out/`, `vendor/`, `_vendor/`, or `server`, and never include
    `#!include:.gitignore` when `.gitignore` ignores them.
-   **Exclude Caches, Maps, Type Declarations, Venvs & Secrets** (250 MiB
    compressed limit, 60s import timeout; keeping file count and archive size
    compact speeds up uploads):

    ```text
    .git/
    .env*
    .venv/
    venv/
    __pycache__/
    *.pyc
    .next/cache/
    node_modules/.cache/
    .cache/
    .turbo/
    coverage/
    *.map
    *.d.ts
    *.tsbuildinfo
    ```

    Never bundle ML weights, headless browser binaries (Playwright/Puppeteer
    Chromium), or large ML wheels (`torch`, `tensorflow`) into `./vendor/`.
