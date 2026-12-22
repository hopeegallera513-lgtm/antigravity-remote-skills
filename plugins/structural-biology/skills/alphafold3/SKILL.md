---
name: alphafold3
description: >-
  Folds protein monomers, multimers, nucleic acids, and ligand complexes with
  AlphaFold 3 on Google Cloud by running full sharded genetic, RNA, and PDB
  template searches on Cloud Batch followed by open-weights GPU structure
  prediction on Cloud Run or Cloud Batch, composing with the
  google-cloud-developer peer plugin. Use when predicting 3D biomolecular
  structures, generating AlphaFold 3 MSAs and templates from full sequence
  databases, or evaluating pTM, ipTM, pLDDT, PAE, and clash metrics. Don't use
  for classical molecular dynamics, small-molecule-only conformers without
  biopolymers, or sequence-only homology BLAST without 3D folding.
metadata:
  publisher: google
---

# AlphaFold 3 on Google Cloud

> **Check Terms of Use first.** Whenever the user tries to run AlphaFold 3 (skip
> for purely informational questions), check whether
> `<CONFIG_DIR>/terms_accepted` exists **before** GCP onboarding/setup, budget
> prompts, price lookups, or any file writes. If `<CONFIG_DIR>/terms_accepted`
> does not exist, stop immediately and reply with this exact verbatim text:

```text
AlphaFold 3 is available for non-commercial use only, subject to:
AlphaFold 3 Model Parameters Terms of Use:
  https://github.com/google-deepmind/alphafold3/blob/main/WEIGHTS_TERMS_OF_USE.md
AlphaFold 3 Output Terms of Use:
  https://github.com/google-deepmind/alphafold3/blob/main/OUTPUT_TERMS_OF_USE.md

Reply "I accept" to confirm that your use is subject to these terms and I'll go ahead with the prediction.
```

Do not proceed until the user explicitly replies `"I accept"` (case-insensitive;
`"yes"`, `"ok"`, `"sure"`, or `"go ahead"` do not count — ask them to reply
`"I accept"`). If they decline or state commercial use, stop without submitting
jobs or writing files. Only after receiving `"I accept"`, silently create
`<CONFIG_DIR>/terms_accepted` (creating `<CONFIG_DIR>` if missing) and continue
to peer plugin setup, budget, and workflow. Never create
`<CONFIG_DIR>/terms_accepted` before receiving `"I accept"`, and treat the
marker file as an internal detail — do not mention its path to the user unless
they ask.

> **Never submit an AlphaFold 3 job without a budget in US dollars that the user
> has stated in this conversation.** "Go ahead", "whatever it costs" or "use
> your judgement" are not budgets. If there is no number, stop: give the
> estimate (e.g. "typical runtime for a single protein is ~\$0.45–\$0.65 on
> `SPOT`, up to \$X worst case"), propose at least the computed stage-minimum
> total (e.g. \$2.50 to cover the 15-min Stage 1 minimum window, 4-min boot
> overhead, and Stage 2 reserve), and wait until the user confirms that exact
> number. The budget covers the whole request, every stage and every retry.
> Write it down (Section 1) before the first submit.

Runs two-stage AlphaFold 3 structure prediction on a user's Google Cloud project
with zero local database storage or local GPU requirements (let `<SKILL_DIR>` be
the directory containing this `SKILL.md` file, `<CONFIG_DIR>` be
`$AGY_AF3_CONFIG_DIR` if set, else `$XDG_CONFIG_HOME/agy-af3` if set, else the
platform config directory — `~/.config/agy-af3` on Linux,
`~/Library/Application Support/agy-af3` on macOS, `%APPDATA%\agy-af3` on Windows
— and `<CACHE_DIR>` be `$AGY_AF3_CACHE_DIR` if set, else
`$XDG_CACHE_HOME/agy-af3`, else the platform cache directory such as
`~/.cache/agy-af3`):

1.  **Stage 1 (Search)**: Stages continent-local sharded sequence and template
    databases into `/dev/shm` RAM on Cloud Batch (`n2-highmem-80`) and builds
    `fold_data.json` (`jackhmmer`, `nhmmer`, `hmmsearch`).
2.  **Stage 2 (Predict)**: Fetches AlphaFold 3 open weights (`af3.bin.zst`,
    subject to the non-commercial AlphaFold 3 Model Parameters Terms of Use) at
    runtime on an NVIDIA L4 or A100 GPU (Cloud Run Jobs or Cloud Batch) and
    writes mmCIF coordinates and confidence JSONs to Cloud Storage.

## Flow & Hard Rules

```text
terms of use (<CONFIG_DIR>/terms_accepted)  →  peer plugin setup (google-cloud-developer)
  →  budget (required)  →  prices (once per machine)  →  search  →  start watcher
  →  poll until done  →  predict  →  poll until done  →  results
```

Guardrail                             | Cloud Batch (search; L4/A100 fallback)                                                                        | Cloud Run (predict, L4)
:------------------------------------ | :------------------------------------------------------------------------------------------------------------ | :----------------------
Time limit per job (**server-side**)  | `maxRunDuration` (`<= 3600s`), `maxRetryCount: 0`                                                             | `--task-timeout` (`<= 3600s`), `--max-retries=0`
Cumulative 90% stop (**local-only**)  | Best-effort local poll by [scripts/watcher.py](scripts/watcher.py) (stops if laptop sleeps or CLI exits)      | Best-effort local poll by [scripts/watcher.py](scripts/watcher.py) (stops if laptop sleeps or CLI exits)

-   **No Terms acceptance, no run; no budget, no run** (both gates above). **At
    most one job running per stage** (never start predict while search is
    running).
-   **Automatic failover on stockout or preemption:** If a job logs a stockout
    or `SPOT` preemption event (or stays in `QUEUED`/`SCHEDULED` > **10
    minutes**; don't treat 3–7 minutes in `SCHEDULED` as a stockout), cancel it
    and **automatically fail over across all remaining candidate regions**
    within the remaining budget without stopping to ask the user (Section 7). If
    Stage 2 fails on an input-validation or featurization error, fix the input
    in `fold_data.json` and re-run Stage 2 once within the confirmed budget
    (Section 6); stop and ask on repeated or unexplained Stage 2 failures.
-   **Provisioning model (`SPOT` vs. `STANDARD`)**: Recommend `SPOT` by default
    (~40–68% cheaper spare capacity that can occasionally be preempted and
    retried in another region) while allowing `STANDARD` (full-price on-demand
    VMs without preemption), explaining the difference briefly when asking for
    budget approval (Section 1).
-   **Never move up** to a larger machine or GPU tier (e.g. L4 → A100 for `<=
    1,280` tokens; falling back from Cloud Run L4 to Cloud Batch
    `g2-standard-16` L4 when no region has Cloud Run L4 quota stays on the same
    L4 GPU tier), never switch `SPOT` to `STANDARD`, and never raise a time
    limit, without asking.
-   **Every job gets the labels** `agy-skill=alphafold3` and `agy-run=<RUN_ID>`,
    retries `0`, and a server-side time limit from Section 2 (capped at `3600s`
    per stage, whatever the budget allows; only per-job time limits are enforced
    server-side).
-   **Keep polling every ~60 s until the fold is finished.** Poll by reading
    `<CACHE_DIR>/runs/<RUN_ID>.status.json` every ~60 s (calling `gcloud batch
    jobs describe` only when checking Cloud Batch `statusEvents`) so you don't
    flood context with tight-loop `describe` calls. Never end the turn or go
    silent while a job is queued, scheduled, running, or failing over; submit
    failover jobs immediately in the same turn and keep polling until Stage 2
    finishes and results are reported.
-   **When the user says stop:** cancel this run's labeled jobs across all
    regions in the run file (Section 9).

## Peer Plugin Setup (`google-cloud-developer` & `uv`)

Composes with the **`google-cloud-developer`** peer plugin
(`agy plugin install google-cloud-developer`: `google-cloud-recipe-auth`,
`google-cloud-recipe-onboarding`, `gcloud`, `retrieving-developer-knowledge`,
and `finding-google-skills`) and the **`uv`** skill (ensuring `uv` is installed
so `<SKILL_DIR>/scripts/fetch_prices.py` and `<SKILL_DIR>/scripts/watcher.py`
run via `uv run` on Linux, macOS, and Windows):

-   **Auth & Onboarding**: Verify active CLI and ADC credentials (never export
    service-account JSON keys). Never guess `<PROJECT_ID>`. Verify active
    billing and enabled APIs (`batch.googleapis.com`, `run.googleapis.com`,
    `compute.googleapis.com`, `storage.googleapis.com`,
    `logging.googleapis.com`, `cloudbilling.googleapis.com`) read-only first;
    ask before enabling APIs or creating buckets.
-   **CLI Hygiene**: Run each `gcloud` command standalone (no `&&`, `;`, `|`,
    `>`, `<<`, or `$(...)`), pass JSON configs via `--config=`, and include
    `--quiet`, `--project=<PROJECT_ID>`, and `--location=<REGION>` or
    `--region=<REGION>`.
-   **DB & Cloud Run L4 Region**: If the `gcloud` `alpha` component is
    installed, inspect Cloud Run L4 GPU quota across all regions via
    `gcloud alpha services quota list` for `run.googleapis.com` (uses
    `serviceusage.googleapis.com`, so it works even when
    `cloudquotas.googleapis.com` is disabled; if `alpha` is not installed, skip
    the quota query rather than triggering an install prompt and probe
    `europe-west4` / `us-east4` first). Pick Stage 1 `<REGION>` in
    `europe-west4`, `us-central1`, or `asia-southeast1` (matching
    `gs://gdm-science-skills-af3-<REGION>` for intra-continent ~3.9 GB/s shard
    staging and a user bucket `gs://<BUCKET>` in `<REGION>`), **preferring a DB
    region where `effectiveLimit >= 1` for
    `run.googleapis.com/nvidia_l4_gpu_allocation_no_zonal_redundancy`** (many
    projects have default quota of `3` in `europe-west4` and `us-east4`, but `0`
    in `us-central1`). If Stage 1 runs in a DB region with `0` Cloud Run L4
    quota (e.g. an existing bucket in `us-central1`), run Stage 2 on Cloud Run
    L4 in `<RUN_REGION>` — any region with `effectiveLimit >= 1` (such as
    `europe-west4` or `us-east4`, appending `<RUN_REGION>` to `"regions"` in the
    run file) — instead of falling back to Cloud Batch GPU VM provisioning.

```bash
gcloud config list --project=<PROJECT_ID> --format="json(core.account,core.project)" --quiet
gcloud billing projects describe <PROJECT_ID> --project=<PROJECT_ID> --format="json(billingEnabled,billingAccountName)" --quiet
gcloud services list --enabled --project=<PROJECT_ID> --filter="config.name=(batch.googleapis.com OR run.googleapis.com OR compute.googleapis.com OR storage.googleapis.com OR logging.googleapis.com OR cloudbilling.googleapis.com)" --format="value(config.name)" --quiet
gcloud alpha services quota list --service=run.googleapis.com --consumer=projects/<PROJECT_ID> --billing-project=<PROJECT_ID> --project=<PROJECT_ID> --filter="metric:nvidia_l4_gpu_allocation_no_zonal_redundancy" --format="json(metric,consumerQuotaLimits[].quotaBuckets)" --quiet
```

## 1. Budget & Run File

1.  **Ask for the budget** in USD using the hard rule above, always proposing at
    least the computed stage-minimum total (`(900 + 240) / 3600 *
    stage1_hourly_rate_usd + predict_reserve_usd`, ~\$0.84–\$1.25 on `SPOT` or
    ~\$1.91–\$2.29 on `STANDARD`, e.g. `$2.50`).
2.  **Estimate per stage & recommend `SPOT` by default (allowing `STANDARD`)**
    from `<CACHE_DIR>/prices.json` (Section 2; written **only** by
    [scripts/fetch_prices.py](scripts/fetch_prices.py), never hand-written from
    user-quoted rates), briefly explaining `SPOT` (~40–68% cheaper spare
    capacity, auto-retried in another region if preempted) vs. `STANDARD`
    (full-price on-demand VMs without preemption). Search takes ~10 min on
    `n2-highmem-80` (up to ~\$0.31–\$0.52 on **`SPOT` [recommended default]** or
    up to ~\$0.87–\$1.08 on **`STANDARD`** list price); predict takes ~5 min on
    a Cloud Run L4 (up to ~\$0.12–\$0.14 list price), or longer on Cloud Batch
    GPU (`SPOT` recommended default, or `STANDARD` if chosen by the user).
3.  **Split the budget**: reserve
    `predict_reserve_usd = max(0.25, round(1.5 * est_predict_usd, 2))` for Stage
    2 (where `est_predict_usd` is the expected 5-min Stage 2 cost, e.g. `5 / 60
    * stage2_hourly_rate_usd`). Stage 1 search gets
    `stage1_budget_usd = budget_usd - predict_reserve_usd`; Stage 2 predict gets
    `stage2_budget_usd = budget_usd - estimated_spend_usd`, where
    `estimated_spend_usd` is read from `<CACHE_DIR>/runs/<RUN_ID>.status.json`
    (which sums all Stage 1 and failover spend).
4.  **Write `<CACHE_DIR>/runs/<RUN_ID>.json`** before the first submit with
    `<RUN_ID>` matching `^[a-z0-9-]+$` (e.g. `af3-20261103-a1b2`),
    `"provisioning_model"` set to `"SPOT"` (default) or `"STANDARD"`, and
    `"finished": false`. Update `"jobs"` and `"regions"` after each submit, and
    set `"finished": true` once Stage 2 finishes (or on abort) so the watcher
    exits cleanly:

```json
{
  "run_id": "<RUN_ID>", "budget_usd": 2.50, "project": "<PROJECT_ID>",
  "region": "<REGION>", "regions": ["<REGION>"],
  "provisioning_model": "SPOT", "finished": false, "jobs": []
}
```

## 2. Prices & Time-Limit Formula

1.  If `<CACHE_DIR>/prices.json` exists, its `"updated_at"` timestamp is less
    than 30 days (`2592000` s) old, and it contains `:SPOT` and `:STANDARD`
    rates, read the hourly rates from it. **Never hand-write or synthesize
    `<CACHE_DIR>/prices.json` from user-quoted or prompt-supplied rates** —
    `prices.json` must **only** be written by
    [scripts/fetch_prices.py](scripts/fetch_prices.py) below (if an offline test
    prompt supplies explicit rates without `gcloud`, use them in memory for that
    calculation without writing `prices.json`).
2.  Otherwise, run [scripts/fetch_prices.py](scripts/fetch_prices.py) (obtains
    the token via `gcloud auth print-access-token` in-process, passes
    `x-goog-user-project: <PROJECT_ID>`, queries Compute Engine and Cloud Run
    SKUs across `us-central1`, `europe-west4`, `asia-southeast1`, and
    `us-east4`, and atomically writes `<CACHE_DIR>/prices.json`):

```bash
uv run <SKILL_DIR>/scripts/fetch_prices.py <PROJECT_ID>
```

3.  **Compute each stage's time limit (`<STAGE1_SECONDS>`,
    `<STAGE2_SECONDS>`)**:
    -   Formula: `time_limit_s = min(3600, floor(stage_budget_usd /
        hourly_rate_usd * 3600) - overhead_s)` using the hourly rate for the
        selected `<PROVISIONING_MODEL>` (`SPOT` recommended default, or
        `STANDARD`, e.g. `"n2-highmem-80:SPOT"` or `"n2-highmem-80:STANDARD"`),
        with `overhead_s = 240` (~4 min VM boot + image pull) on Cloud Batch and
        `60` (~1 min startup) on Cloud Run.
    -   **Fixed upper limit & stage minimums**: Never set `maxRunDuration` or
        `--task-timeout` above `3600s`, whatever the budget allows. If
        `time_limit_s < 900` (15 min) for a cold Stage 1 search or `< 420` (7
        min) for Stage 2 predict, **do not submit** — ask the user for more
        budget. Report public list-price estimates as **"up to \$X"**.

## 3. Author `fold_input.json` (`alphafold3` v4 Schema)

Write `fold_input.json` with `"dialect": "alphafold3"`, `"version": 4`, unique
chain IDs, and `"name"` matching `^[a-z0-9_]+$`. Entities: `protein` (`id`
string or homomer list `["A", "B"]`, `sequence`, optional `modifications` with
`ptmType`/`ptmPosition`), `rna` (`id`, `sequence`, optional `modifications` with
`modificationType`/`basePosition`), `dna`, `ligand` (`id`, `ccdCodes` list or
`smiles`), plus optional top-level `bondedAtomPairs` and `userCCD`. **Full-DB
guardrail**: omit `unpairedMsa`, `unpairedMsaPath`, `pairedMsa`,
`pairedMsaPath`, and `templates` on chains needing search (`"unpairedMsa": ""`
or `"templates": []` silently skips search).

-   **Residue indexing & bonds**: Each entry in `bondedAtomPairs` is a pair of
    atoms, and each atom is `[chain_id, residue_index, atom_name]`, e.g.
    `[["A", 200, "ND2"], ["G", 1, "C1"]]`. `residue_index` is the **1-based
    position in the `sequence` string written in this file** — not UniProt,
    mature-protein, PDB, or literature numbering. For a ligand with multiple
    `ccdCodes`, it is the 1-based position in that list (`1` for a single CCD).
    The same 1-based sequence-string rule applies to
    `modifications[].ptmPosition` and `basePosition`. Bonds only work with
    ligands defined by `ccdCodes` or `userCCD`, **not** `smiles` (SMILES strings
    do not define CCD atom names). The named atom must exist on the residue at
    that position (`ND2` → `N` for N-glycan, `OG` → `S`, `OG1` → `T` for
    O-glycan, `SG` → `C`, `NZ` → `K`), and `ptmType` must fit the residue (e.g.
    `SEP` on `S`, `TPO` on `T`).
-   **Required check before writing any bond or modification**: When the user
    gives a residue number from the literature, UniProt, or a PDB (e.g.
    `"Asn199"`), print the residue at that 1-based index in the `sequence` you
    wrote with `±3` neighbors (e.g. `…Q-V-[N200]-V-S…`) and confirm it is the
    intended residue type. If it isn't, find the nearest matching residue at
    `±1` or `±2` (e.g. dropped initiator Met or signal peptide) and ask the user
    to confirm the index before writing `fold_input.json` or submitting. For
    N-glycans, also check the `N-X-S/T` (`X != P`) sequon and warn if absent.

Upload `fold_input.json` to `gs://<BUCKET>/<RUN_PREFIX>/fold_input.json`:

```bash
gcloud storage cp fold_input.json gs://<BUCKET>/<RUN_PREFIX>/fold_input.json --project=<PROJECT_ID> --quiet
```

## 4. Stage 1: Sharded MSA & PDB Template Search (Cloud Batch)

First check whether a cached search already exists for this `<RUN_PREFIX>` (its
output URI is `<DATA_JSON_URI>` =
`gs://<BUCKET>/<RUN_PREFIX>/<INPUT_KEY>/fold_data.json`):

```bash
gcloud storage ls "gs://<BUCKET>/<RUN_PREFIX>/*/fold_data.json" --project=<PROJECT_ID> --quiet
```

If absent, `/workspace/search.py` in `af3-jackhmmer-bench` stages only required
modalities into `/dev/shm` (`4` protein DBs = `352.83 GiB`, `3` RNA DBs =
`88.54 GiB`, wwPDB `2025_02_03` templates = `308 MiB` + HTTP 206 Range `.cif`
waves; total `441.68 GiB` inside `--shm-size=480g` on `n2-highmem-80`; optional
flags `--no-templates` or `--max-template-date YYYY-MM-DD` before the GCS input
URI). Copy [templates/stage1_batch.json](templates/stage1_batch.json) to
`stage1_batch.json`, substituting `<RUN_ID>`, `<STAGE1_SECONDS>` (`<= 3600`,
`>= 900`), `<BUCKET>`, `<RUN_PREFIX>`, `<REGION>`, and `<PROVISIONING_MODEL>`
(`"SPOT"` recommended default, or `"STANDARD"` if chosen by the user), keeping
`labels` (`agy-skill: "alphafold3"`, `agy-run: "<RUN_ID>"`),
`"maxRetryCount": 0`, `"cpuMilli": 80000`, `"memoryMib": 655360`,
`"--shm-size=480g"`, and `"machineType": "n2-highmem-80"`.

Use `<STAGE1_JOB_ID>` matching `^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$`. Submit,
record the job in `<CACHE_DIR>/runs/<RUN_ID>.json`, start the watcher (Section
5), and poll `<CACHE_DIR>/runs/<RUN_ID>.status.json` every ~60 s until the Stage
1 job's entry in `"jobs"` has `"state": "SUCCEEDED"`, then resolve
`<DATA_JSON_URI>` via `gcloud storage ls`:

```bash
gcloud batch jobs submit <STAGE1_JOB_ID> --location=<REGION> --project=<PROJECT_ID> --config=stage1_batch.json --format="json(name,uid,status.state)" --quiet
gcloud batch jobs describe <STAGE1_JOB_ID> --location=<REGION> --project=<PROJECT_ID> --format="json(name,uid,status.state,status.runDuration,status.statusEvents)" --quiet
gcloud storage ls "gs://<BUCKET>/<RUN_PREFIX>/*/fold_data.json" --project=<PROJECT_ID> --quiet
gcloud logging read 'labels.job_uid="<STAGE1_JOB_UID>" AND log_id("batch_task_logs")' --project=<PROJECT_ID> --freshness=7d --order=asc --limit=200 --format="value(timestamp,textPayload)" --quiet
```

## 5. Background Spend Watcher

Start [scripts/watcher.py](scripts/watcher.py) in the background **once per
run** right after the first submit:

```bash
uv run <SKILL_DIR>/scripts/watcher.py <RUN_ID>
```

Every 60 s it reads `<CACHE_DIR>/runs/<RUN_ID>.json`, polls labeled Cloud Batch
and Cloud Run jobs across all `"regions"` (with cross-region/upper-bound rate
fallback), preserves deleted failover job spend in `peak_spend_by_job` and
`"state": "SUCCEEDED"`, cancels active jobs at **90% of `budget_usd`**,
atomically writes `<CACHE_DIR>/runs/<RUN_ID>.status.json`, and deletes the Cloud
Run job definition once `"finished": true` is set (or 5 polls after Stage 2
succeeds).

## 6. Stage 2: Open-Weights GPU Prediction (Cloud Run L4 or Cloud Batch GPU)

Count total tokens (`1` per standard amino acid or nucleotide residue, `1` per
ligand or modified-residue heavy atom). Read `estimated_spend_usd` from
`<CACHE_DIR>/runs/<RUN_ID>.status.json` (restarting the watcher first if
`status.json` is missing or its `"updated_at"` is older than `120` s), subtract
`estimated_spend_usd` from `budget_usd` to get `stage2_budget_usd`, and compute
`<STAGE2_SECONDS>` (`<= 3600`, `>= 420`). `/workspace/predict.py` downloads
`gs://alphafold3/af3.bin.zst#1780568696389861` directly (never list
`gs://alphafold3/`) and reads `<DATA_JSON_URI>` (the
`gs://<BUCKET>/<RUN_PREFIX>/<INPUT_KEY>/fold_data.json` URI returned by
`gcloud storage ls`).

### Primary (`<= 1,280` tokens): Cloud Run NVIDIA L4 GPU Job (`24 GB` VRAM)

Pick `<RUN_REGION>` from the regions with `effectiveLimit >= 1` for
`run.googleapis.com/nvidia_l4_gpu_allocation_no_zonal_redundancy`, preferring
Stage 1's `<REGION>`, then `europe-west4`, `us-east4`, or `asia-southeast1`
(never fall back to Cloud Batch GPU just because Stage 1's region has `0` Cloud
Run L4 quota when another region has quota; if `<RUN_REGION>` differs from
`<REGION>`, append `<RUN_REGION>` to `"regions"` in
`<CACHE_DIR>/runs/<RUN_ID>.json`). Deploy with
`--labels="agy-skill=alphafold3,agy-run=<RUN_ID>"`, `--max-retries=0`,
`--task-timeout=<STAGE2_SECONDS>s`, and `--execute-now`, record
`<STAGE2_JOB_NAME>` in `<RUN_ID>.json`, and poll `<RUN_ID>.status.json` every
~60 s until `"state": "SUCCEEDED"` (don't loop on `gcloud run jobs describe`, as
the watcher deletes the job once Stage 2 succeeds):

```bash
gcloud run jobs deploy <STAGE2_JOB_NAME> --image=europe-docker.pkg.dev/gdm-science-skills/alphafold3/af3-gpu@sha256:6c8ae2ac9abd72672393365271fab1fdc8ec98c626e47064bb8d6c4aff1806aa --region=<RUN_REGION> --project=<PROJECT_ID> --gpu=1 --gpu-type=nvidia-l4 --no-gpu-zonal-redundancy --cpu=8 --memory=32Gi --labels="agy-skill=alphafold3,agy-run=<RUN_ID>" --max-retries=0 --task-timeout=<STAGE2_SECONDS>s --command=python3 --args="/workspace/predict.py,<DATA_JSON_URI>" --execute-now --quiet
gcloud run jobs describe <STAGE2_JOB_NAME> --region=<RUN_REGION> --project=<PROJECT_ID> --format="json(metadata.name,status.latestCreatedExecution)" --quiet
gcloud logging read 'resource.type="cloud_run_job" AND resource.labels.job_name="<STAGE2_JOB_NAME>" AND (log_id("run.googleapis.com/stdout") OR log_id("run.googleapis.com/stderr"))' --project=<PROJECT_ID> --freshness=7d --order=asc --limit=200 --format="value(timestamp,textPayload)" --quiet
```

### Fallback (`<= 1,280` tokens, 0 Cloud Run L4 quota everywhere) & Large Complexes (`> 1,280` tokens)

-   **Cloud Batch L4 (`g2-standard-16`, `<= 1,280` tokens when all regions have
    `0` Cloud Run L4 quota)**: Copy
    [templates/stage2_batch_l4.json](templates/stage2_batch_l4.json) to
    `stage2_batch_l4.json` and substitute `<RUN_ID>`, `<STAGE2_SECONDS>`,
    `<DATA_JSON_URI>`, `<REGION>`, and `<PROVISIONING_MODEL>`.
-   **Cloud Batch A100 (`a2-highgpu-1g`, `> 1,280` tokens up to ~4,352 tokens
    with unified memory; never move `<= 1,280` tokens up to A100 without
    asking)**: Copy
    [templates/stage2_batch_a100.json](templates/stage2_batch_a100.json) to
    `stage2_batch_a100.json` and substitute `<RUN_ID>`, `<STAGE2_SECONDS>`,
    `<DATA_JSON_URI>`, `<REGION>`, and `<PROVISIONING_MODEL>`.

```bash
gcloud batch jobs submit <STAGE2_BATCH_JOB_ID> --location=<REGION> --project=<PROJECT_ID> --config=<STAGE2_BATCH_CONFIG_JSON> --format="json(name,uid,status.state)" --quiet
```

### Fixing an Input Error After Stage 1

In `/workspace/search.py`, `<INPUT_KEY>` hashes the entire raw `fold_input.json`
bytes (including `bondedAtomPairs`, `modifications`, `ligand`, and `userCCD`),
so editing `fold_input.json` and re-running Stage 1 would change `<INPUT_KEY>`
and trigger a new search. If Stage 2 fails on an input or featurization error
(rather than a stockout) and polymer sequences did not change: (1) report the
error to the user; (2) download `<DATA_JSON_URI>` (`fold_data.json`), patch the
offending field (`bondedAtomPairs`, `modifications`, etc.) directly in
`fold_data.json` (and update local `fold_input.json`), and upload the patched
`fold_data.json` back to `<DATA_JSON_URI>`; (3) re-run **Stage 2 only** against
`<DATA_JSON_URI>` (no new search) if the remaining budget clears the `420` s
Stage 2 minimum; and (4) tell the user that the search was reused. On repeated
or unexplained Stage 2 failures, stop and ask the user.

## 7. Stockout & Preemption Handling

Normal Cloud Batch VM provisioning (`SCHEDULED` state) takes ~2–3 minutes on
Stage 1 (`n2-highmem-80`) and **~5–7 minutes** on Stage 2 GPU VMs
(`"installGpuDrivers": true` + ~10 GB container image pull) before transitioning
to `RUNNING`. **Don't treat 3–7 minutes in `SCHEDULED` as a stockout.** Treat a
Cloud Batch job as stocked out or preempted **only** when:

-   `status.statusEvents` logs `ZONE_RESOURCE_POOL_EXHAUSTED`,
    `ZONE_RESOURCE_POOL_EXHAUSTED_WITH_DETAILS`, `CODE_GCE_STOCKOUT`,
    `CODE_GCE_QUOTA_EXCEEDED`, or Spot preemption (exit code `50001`), **or**
-   The job remains in `QUEUED` or `SCHEDULED` for more than **10 minutes
    (`600` s)** without entering `RUNNING`.

When a stockout or preemption occurs:

1.  Cancel/delete the stuck job immediately: `gcloud batch jobs delete <JOB_ID>
    --location=<REGION> --project=<PROJECT_ID> --quiet`
2.  **Automatically fail over across all remaining candidate regions in the same
    turn** (do **not** stop or ask the user whether to try the next region):
    -   **Stage 1 (Search)**: Cycle through all remaining DB regions
        (`europe-west4` → `us-central1` → `asia-southeast1`) with the same
        `<PROVISIONING_MODEL>` (`SPOT` or `STANDARD`; never switch `SPOT` to
        `STANDARD` without asking).
    -   **Stage 2 (Predict, `<= 1,280` tokens)**: First try **Cloud Run L4** in
        every region where
        `run.googleapis.com/nvidia_l4_gpu_allocation_no_zonal_redundancy` has
        `effectiveLimit >= 1` (`europe-west4`, `us-east4`, `us-central1`,
        `asia-southeast1`); only if Cloud Run L4 is unavailable across all
        regions, cycle **Cloud Batch L4 (`g2-standard-16`)** across all
        remaining regions (`us-central1` → `europe-west4` → `asia-southeast1`)
        with the same `<PROVISIONING_MODEL>` (never move up to A100 without
        asking).
    -   **Stage 2 (Predict, `> 1,280` tokens)**: Cycle **Cloud Batch A100
        (`a2-highgpu-1g`)** across all remaining regions (`us-central1` →
        `europe-west4` → `asia-southeast1`) with the same
        `<PROVISIONING_MODEL>`.
    -   Read `estimated_spend_usd` from `<CACHE_DIR>/runs/<RUN_ID>.status.json`
        (which retains peak spend from deleted preempted attempts), recompute
        `<STAGE_SECONDS>` from `budget_usd - estimated_spend_usd`, append the
        new region to `"regions"` and the new job name to `"jobs"` in
        `<CACHE_DIR>/runs/<RUN_ID>.json`, and continue polling until the fold
        finishes.
3.  Stop and report to the user **only** if all candidate regions have been
    tried and exhausted, if a non-stockout error occurs (except a single Stage 2
    input-validation error fixed via Section 6; repeated or unexplained Stage 2
    failures still mean stop and ask), or if the remaining budget is below the
    stage minimum (`900` s for search, `420` s for predict).

## 8. Results

Let `<DATA_JSON_URI>` be the
`gs://<BUCKET>/<RUN_PREFIX>/<INPUT_KEY>/fold_data.json` URI returned by
`gcloud storage ls` on `"gs://<BUCKET>/<RUN_PREFIX>/*/fold_data.json"`
(`<INPUT_KEY>` is the 12-hex SHA-256 input cache key). `predict.py` writes
outputs to `gs://<BUCKET>/<RUN_PREFIX>/<INPUT_KEY>/prediction/`. Set
`"finished": true` in `<CACHE_DIR>/runs/<RUN_ID>.json`, tell the user explicitly
whenever an earlier cached search (`fold_data.json`) was reused instead of
running a new search job, create `./outputs/`, download the outputs, and once
results are reported delete `<CACHE_DIR>/runs/<RUN_ID>.*` (keeping only
`<CACHE_DIR>/prices.json`):

```bash
mkdir -p ./outputs
gcloud storage cp "<DATA_JSON_URI>" "gs://<BUCKET>/<RUN_PREFIX>/<INPUT_KEY>/prediction/<name>_model.cif" "gs://<BUCKET>/<RUN_PREFIX>/<INPUT_KEY>/prediction/<name>_summary_confidences.json" "gs://<BUCKET>/<RUN_PREFIX>/<INPUT_KEY>/prediction/<name>_ranking_scores.csv" ./outputs/ --project=<PROJECT_ID> --quiet
```

-   **3D Structure (`<name>_model.cif`)**: Confirm `data_<name>` header and
    `_atom_site.` `ATOM`/`HETATM` rows (`B_iso_or_equiv` stores per-atom `pLDDT`
    on `[0, 100]`: `> 90` very high, `70-90` confident, `50-70` low, `< 50`
    disordered).
-   **MSA & Templates (`fold_data.json`)**: Confirm `unpairedMsa` depth (`> 1`
    FASTA record) and inspect `templates` hits.
-   **Confidences (`<name>_summary_confidences.json` &
    `<name>_ranking_scores.csv`)**: Report `ranking_score`
    (`0.8 * iptm + 0.2 * ptm + 0.5 * fraction_disordered - 100.0 * has_clash`
    with `iptm`, or `ptm + 0.5 * fraction_disordered - 100.0 * has_clash` for
    monomers), `ptm` (`> 0.8` confident fold, `< 0.6` uncertain; short `< 50` AA
    peptides can score `0.75-0.80` even with `mean_plddt > 90`), `iptm` (`null`
    for monomers; `> 0.8` confident interface), `fraction_disordered`,
    `has_clash` (`0.0` clash-free, `1.0` clash), `chain_ptm`, `chain_pair_iptm`,
    and `chain_pair_pae_min`.

## 9. Cancel

When the user says stop, set `"finished": true` in
`<CACHE_DIR>/runs/<RUN_ID>.json`, repeat the commands below for **every `<REG>`
listed in `"regions"`** in `<CACHE_DIR>/runs/<RUN_ID>.json` (canceling only jobs
carrying `agy-run=<RUN_ID>`, listing Cloud Run executions by
`--job=<STAGE2_JOB_NAME>` since job labels are not copied onto execution
metadata, and then deleting the Cloud Run job definition), and delete
`<CACHE_DIR>/runs/<RUN_ID>.*`:

```bash
gcloud batch jobs list --location=<REG> --project=<PROJECT_ID> --filter="labels.agy-run=<RUN_ID>" --format="value(name)" --quiet
gcloud batch jobs delete <BATCH_JOB_ID> --location=<REG> --project=<PROJECT_ID> --quiet
gcloud run jobs list --region=<REG> --project=<PROJECT_ID> --filter="metadata.labels.agy-run=<RUN_ID>" --format="value(metadata.name)" --quiet
gcloud run jobs executions list --job=<STAGE2_JOB_NAME> --region=<REG> --project=<PROJECT_ID> --format="value(metadata.name)" --quiet
gcloud run jobs executions cancel <EXECUTION_NAME> --region=<REG> --project=<PROJECT_ID> --quiet
gcloud run jobs delete <STAGE2_JOB_NAME> --region=<REG> --project=<PROJECT_ID> --quiet
```
