# Select an Onboarding Region

On remote hosts, `gcloud` cannot detect the user's country from the host
connection, so `[suggested]` defaults to `us-east1`. Choose `<SELECTED_REGION>`
from the printed `Available regions:` list without asking the user or running
IP/network lookups (this applies only to initial Starter Tier onboarding; for
existing projects, use `canonical-location`):

1.  **User-requested region**: If the user explicitly requested a region listed
    in `Available regions:`, use it.
2.  **Non-default suggestion**: If a region other than `us-east1` is marked
    `[suggested]`, use `<SUGGESTED_REGION>` directly.
3.  **`us-east1` (or missing) `[suggested]`**: Map the user's country to
    `<GROUP>` using **only** an explicit user country or location already in the
    conversation or session context (such as a current-location note, not a
    place mentioned in the app being built). Ignore message timestamps and UTC
    offsets (for example, `The current local time is: ...`), and never infer
    location or a sub-country region from the host timezone, `date`, locale, or
    IP — remote hosts reflect the host's clock, not the user's:
    -   `AMER`: North, Central, and South America, and the Caribbean (including
        the United States and Canada).
    -   `EMEA`: Europe, Africa, and Western Asia / Middle East.
    -   `APAC`: East, South, Southeast, and Central Asia, and Oceania.
    -   **No country in context (or unmapped)**: skip Step 4 and use
        `<SUGGESTED_REGION>` (or the first listed region if none is marked
        `[suggested]`).
4.  **Weighted pick**: Run this command once, alone (never chain, pipe, or wrap
    it with `gcloud`, and never pick a region yourself or choose the "closest"
    region), passing `<GROUP>` and the comma-separated region IDs from
    `Available regions:` (omit `[suggested]`):

    ```bash
    python3 - "<GROUP>" "<AVAILABLE_REGIONS_CSV>" <<'EOF'
    import random, sys
    WEIGHTS = {
        "AMER": [("us-east1", 55), ("us-west1", 15), ("us-west2", 30)],
        "EMEA": [
            ("europe-west1", 15), ("europe-west2", 75), ("europe-west3", 10),
        ],
        "APAC": [
            ("asia-east1", 35), ("asia-south1", 25), ("asia-southeast1", 40),
        ],
    }
    group = sys.argv[1].strip().upper()
    avail = {r.strip().split()[0] for r in sys.argv[2].split(",") if r.strip()}
    pool = [(r, w) for r, w in WEIGHTS.get(group, []) if r in avail]
    if pool:
      rs, ws = zip(*pool)
      print(random.choices(rs, weights=ws, k=1)[0])
    EOF
    ```

    Use the printed region as `<SELECTED_REGION>`. If `python3` is missing,
    fails, or prints nothing (for example, no region in `<GROUP>` is in
    `Available regions:`), do **not** install Python, troubleshoot it, search
    for another interpreter, or retry — immediately fall back to
    `<SUGGESTED_REGION>` (or the first listed region if none is marked
    `[suggested]`). Run `gcloud alpha express projects create` with
    `--region=<SELECTED_REGION> --no-write-metadata --quiet` (retaining
    `--auto-accept-tos-ids=...` only when retrying from `SKILL.md` Outcome 1.2
    after passing it; omit it in Outcome 3) as its own separate command, and do
    not echo the picker command or raw output to the user.
