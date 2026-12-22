# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Background spend watcher for AlphaFold 3 Cloud Batch and Cloud Run jobs."""

# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///

import argparse
from collections.abc import Sequence
import dataclasses
import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

JsonValue = (
    str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]
)

# Conservative upper-bound hourly USD rates per shape used when a regional SKU
# is absent from prices.json across all regions.
MAX_RATES: dict[str, float] = {
    "n2-highmem-80:SPOT": 3.50,
    "n2-highmem-80:STANDARD": 6.50,
    "cloud-run-l4": 1.75,
    "g2-standard-16:SPOT": 0.90,
    "g2-standard-16:STANDARD": 1.50,
    "a2-highgpu-1g:SPOT": 2.50,
    "a2-highgpu-1g:STANDARD": 4.10,
}

# Terminal Cloud Batch job states.
DONE_STATES: frozenset[str] = frozenset({
    "SUCCEEDED",
    "FAILED",
    "CANCELLED",
    "DELETION_IN_PROGRESS",
    "CANCELLATION_IN_PROGRESS",
})


@dataclasses.dataclass(frozen=True)
class PollStatus:
  """Result of evaluating a single watcher poll iteration.

  Attributes:
    payload: Status JSON payload to write to `<RUN_ID>.status.json`.
    active_jobs: Active (non-terminal) job entries to cancel when
      `payload["stopped_reason"]` is set.
    done_polls: Updated count of consecutive polls where all observed jobs are
      in a terminal state.
    should_exit: True if the watcher loop should clean up Cloud Run job
      definitions and terminate.
  """

  payload: dict[str, JsonValue]
  active_jobs: list[dict[str, JsonValue]]
  done_polls: int
  should_exit: bool


def cache_dir() -> pathlib.Path:
  """Resolves the AlphaFold 3 cache directory across platforms."""
  if env_dir := os.environ.get("AGY_AF3_CACHE_DIR"):
    return pathlib.Path(env_dir).expanduser()
  if xdg_dir := os.environ.get("XDG_CACHE_HOME"):
    return pathlib.Path(xdg_dir).expanduser() / "agy-af3"
  if sys.platform == "darwin":
    return pathlib.Path.home() / "Library" / "Caches" / "agy-af3"
  if sys.platform == "win32":
    local_app_data = os.environ.get("LOCALAPPDATA")
    base = (
        pathlib.Path(local_app_data)
        if local_app_data
        else pathlib.Path.home() / "AppData" / "Local"
    )
    return base / "agy-af3"
  return pathlib.Path.home() / ".cache" / "agy-af3"


def rate_for(
    prices: dict[str, dict[str, float]],
    region: str,
    shape: str,
) -> float:
  """Returns the hourly USD rate for (region, shape) with safe fallbacks."""
  reg_rates = prices.get(region, {})
  if shape in reg_rates:
    return float(reg_rates[shape])
  regional = [float(r[shape]) for r in prices.values() if shape in r]
  return max(regional) if regional else MAX_RATES.get(shape, 6.50)


def gcloud_json(
    gcloud: str,
    errors: list[str],
    *args: str,
) -> list[dict[str, JsonValue]]:
  """Runs a read-only gcloud list command and returns parsed JSON items."""
  proc = subprocess.run(
      [gcloud, *args, "--format=json", "--quiet"],
      capture_output=True,
      text=True,
      check=False,
  )
  if proc.returncode != 0 and proc.stderr.strip():
    errors.append(proc.stderr.strip().splitlines()[-1])
  out = proc.stdout.strip()
  return json.loads(out) if out.startswith("[") else []


def ts_s(val: str) -> float:
  """Parses an ISO-8601 timestamp string into Unix epoch seconds."""
  return datetime.datetime.fromisoformat(val.replace("Z", "+00:00")).timestamp()


def write_status_atomic(
    status_file: pathlib.Path,
    payload: dict[str, JsonValue],
) -> None:
  """Stamps updated_at and atomically writes the watcher status JSON file."""
  payload["updated_at"] = time.time()
  tmp_file = status_file.with_suffix(".json.tmp")
  tmp_file.write_text(json.dumps(payload, indent=2))
  os.replace(tmp_file, status_file)


def compute_status(
    *,
    cfg: dict[str, JsonValue],
    prev_status: dict[str, JsonValue],
    prices: dict[str, dict[str, float]],
    batch_jobs_by_region: dict[str, list[dict[str, JsonValue]]],
    run_executions_by_region: dict[str, list[tuple[str, dict[str, JsonValue]]]],
    errors: list[str],
    now: float,
    prev_done_polls: int,
) -> PollStatus:
  """Computes cumulative spend, job states, budget cap, and exit condition."""
  run_id = str(cfg["run_id"])
  budget = float(cfg["budget_usd"])
  default_pm = str(cfg.get("provisioning_model", "SPOT"))
  prev_peaks_obj = prev_status.get("peak_spend_by_job")
  prev_peaks = prev_peaks_obj if isinstance(prev_peaks_obj, dict) else {}
  peak_by_id: dict[str, float] = {
      str(k): float(v)
      for k, v in prev_peaks.items()
      if isinstance(v, (int, float))
  }
  prev_jobs_obj = prev_status.get("jobs")
  prev_jobs_list = prev_jobs_obj if isinstance(prev_jobs_obj, list) else []
  prev_jobs: dict[str, dict[str, JsonValue]] = {
      str(j["id"]): j
      for j in prev_jobs_list
      if isinstance(j, dict) and "id" in j
  }

  jobs_by_id: dict[str, dict[str, JsonValue]] = {}
  all_done = True
  predict_ok = False

  for reg, batch_jobs in batch_jobs_by_region.items():
    for job in batch_jobs:
      name = str(job.get("name", "")).split("/")[-1]
      jid = f"batch:{reg}:{name}"
      status_obj = job.get("status")
      status_dict = status_obj if isinstance(status_obj, dict) else {}
      state = str(status_dict.get("state", "UNKNOWN"))
      alloc_obj = job.get("allocationPolicy")
      alloc_dict = alloc_obj if isinstance(alloc_obj, dict) else {}
      instances = alloc_dict.get("instances")
      first_inst = (
          instances[0] if isinstance(instances, list) and instances else {}
      )
      pol_obj = first_inst.get("policy") if isinstance(first_inst, dict) else {}
      pol = pol_obj if isinstance(pol_obj, dict) else {}
      mtype = str(pol.get("machineType", "n2-highmem-80"))
      pmodel = str(pol.get("provisioningModel", default_pm))
      predict_ok = predict_ok or (
          mtype != "n2-highmem-80" and state == "SUCCEEDED"
      )
      dur = str(status_dict.get("runDuration", ""))
      if dur.endswith("s"):
        elapsed = float(dur[:-1])
      elif state in ("QUEUED", "SCHEDULED"):
        elapsed = 0.0
      else:
        update_time = job.get("updateTime")
        if state in DONE_STATES and update_time:
          end_t = ts_s(str(update_time))
        else:
          end_t = now
        elapsed = max(0.0, end_t - ts_s(str(job["createTime"])))
      rate = rate_for(prices, reg, f"{mtype}:{pmodel}")
      spend = round(max(peak_by_id.get(jid, 0.0), elapsed / 3600.0 * rate), 4)
      peak_by_id[jid] = spend
      is_done = state in DONE_STATES
      all_done = all_done and is_done
      jobs_by_id[jid] = {
          "id": jid,
          "kind": "batch",
          "region": reg,
          "name": name,
          "machine_type": mtype,
          "provisioning_model": pmodel,
          "state": state,
          "done": is_done,
          "elapsed_s": round(elapsed, 1),
          "spend_usd": spend,
      }

  for reg, executions in run_executions_by_region.items():
    for rj_name, ex in executions:
      ex_meta_obj = ex.get("metadata")
      ex_meta = ex_meta_obj if isinstance(ex_meta_obj, dict) else {}
      ex_name = str(ex_meta.get("name", ""))
      jid = f"run:{reg}:{ex_name}"
      ex_status_obj = ex.get("status")
      status = ex_status_obj if isinstance(ex_status_obj, dict) else {}
      done = bool(
          status.get("completionTime")
          or status.get("succeededCount")
          or status.get("failedCount")
          or status.get("cancelledCount")
      )
      if status.get("succeededCount"):
        state = "SUCCEEDED"
      elif status.get("failedCount"):
        state = "FAILED"
      elif status.get("cancelledCount"):
        state = "CANCELLED"
      else:
        state = "RUNNING"
      predict_ok = predict_ok or (state == "SUCCEEDED")
      comp_time = status.get("completionTime")
      start_time = status.get("startTime")
      end_t = ts_s(str(comp_time)) if comp_time else now
      elapsed = max(0.0, end_t - ts_s(str(start_time))) if start_time else 0.0
      rate = rate_for(prices, reg, "cloud-run-l4")
      spend = round(max(peak_by_id.get(jid, 0.0), elapsed / 3600.0 * rate), 4)
      peak_by_id[jid] = spend
      all_done = all_done and done
      jobs_by_id[jid] = {
          "id": jid,
          "kind": "run",
          "region": reg,
          "job_name": rj_name,
          "name": ex_name,
          "state": state,
          "done": done,
          "elapsed_s": round(elapsed, 1),
          "spend_usd": spend,
      }

  for jid, old_job in prev_jobs.items():
    if jid not in jobs_by_id:
      if old_job.get("state") == "SUCCEEDED":
        end_state = "SUCCEEDED"
      else:
        end_state = "DELETED"
      is_predict_job = (
          old_job.get("kind") == "run"
          or old_job.get("machine_type", "n2-highmem-80") != "n2-highmem-80"
      )
      predict_ok = predict_ok or (end_state == "SUCCEEDED" and is_predict_job)
      jobs_by_id[jid] = {
          **old_job,
          "state": end_state,
          "done": True,
          "spend_usd": peak_by_id.get(jid, 0.0),
      }

  jobs = list(jobs_by_id.values())
  total_usd = round(sum(peak_by_id.values()), 4)
  if total_usd >= 0.9 * budget:
    reason: str | None = "budget_cap_90pct_reached"
  else:
    reason = None

  active_jobs = [job for job in jobs if not job.get("done")]
  done_polls = prev_done_polls + 1 if (jobs and all_done) else 0
  idle_limit = 5 if predict_ok else 30
  should_exit = bool(
      reason is not None or cfg.get("finished") or done_polls >= idle_limit
  )
  payload: dict[str, JsonValue] = {
      "run_id": run_id,
      "budget_usd": budget,
      "estimated_spend_usd": total_usd,
      "peak_spend_by_job": {k: v for k, v in peak_by_id.items()},
      "stopped_reason": reason,
      "last_errors": list(errors),
      "jobs": jobs,
  }
  return PollStatus(
      payload=payload,
      active_jobs=active_jobs,
      done_polls=done_polls,
      should_exit=should_exit,
  )


def main(argv: Sequence[str] | None = None) -> None:
  """Polls labeled Cloud Batch and Cloud Run jobs every 60 s and caps spend."""
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument(
      "run_id",
      help="Run identifier matching <CACHE_DIR>/runs/<run_id>.json.",
  )
  run_id = parser.parse_args(argv).run_id
  gcloud = shutil.which("gcloud") or "gcloud"
  cache = cache_dir()
  run_file = cache / "runs" / f"{run_id}.json"
  status_file = cache / "runs" / f"{run_id}.status.json"
  prices = json.loads((cache / "prices.json").read_text())["hourly_usd"]

  done_polls = 0
  while True:
    if not run_file.exists():
      break
    cfg = json.loads(run_file.read_text())
    proj = str(cfg["project"])
    regions = list(
        dict.fromkeys([str(cfg["region"]), *(cfg.get("regions") or [])])
    )
    prev = json.loads(status_file.read_text()) if status_file.exists() else {}
    errors: list[str] = []
    batch_jobs_by_region: dict[str, list[dict[str, JsonValue]]] = {}
    run_executions_by_region: dict[
        str, list[tuple[str, dict[str, JsonValue]]]
    ] = {}

    for reg in regions:
      batch_jobs_by_region[reg] = gcloud_json(
          gcloud,
          errors,
          "batch",
          "jobs",
          "list",
          f"--location={reg}",
          f"--project={proj}",
          f"--filter=labels.agy-run={run_id}",
      )
      run_jobs = gcloud_json(
          gcloud,
          errors,
          "run",
          "jobs",
          "list",
          f"--region={reg}",
          f"--project={proj}",
          f"--filter=metadata.labels.agy-run={run_id}",
      )
      reg_execs: list[tuple[str, dict[str, JsonValue]]] = []
      for rj in run_jobs:
        meta_obj = rj.get("metadata")
        meta = meta_obj if isinstance(meta_obj, dict) else {}
        rj_name = str(meta.get("name", ""))
        for ex in gcloud_json(
            gcloud,
            errors,
            "run",
            "jobs",
            "executions",
            "list",
            f"--job={rj_name}",
            f"--region={reg}",
            f"--project={proj}",
        ):
          reg_execs.append((rj_name, ex))
      run_executions_by_region[reg] = reg_execs

    status = compute_status(
        cfg=cfg,
        prev_status=prev,
        prices=prices,
        batch_jobs_by_region=batch_jobs_by_region,
        run_executions_by_region=run_executions_by_region,
        errors=errors,
        now=time.time(),
        prev_done_polls=done_polls,
    )
    done_polls = status.done_polls

    if status.payload["stopped_reason"] is not None:
      for active in status.active_jobs:
        if active["kind"] == "batch":
          cmd = [
              "batch",
              "jobs",
              "delete",
              str(active["name"]),
              f"--location={active['region']}",
          ]
        else:
          cmd = [
              "run",
              "jobs",
              "executions",
              "cancel",
              str(active["name"]),
              f"--region={active['region']}",
          ]
        subprocess.run(
            [gcloud, *cmd, f"--project={proj}", "--quiet"], check=False
        )

    write_status_atomic(status_file, status.payload)

    if status.should_exit:
      for reg in regions:
        for rj in gcloud_json(
            gcloud,
            errors,
            "run",
            "jobs",
            "list",
            f"--region={reg}",
            f"--project={proj}",
            f"--filter=metadata.labels.agy-run={run_id}",
        ):
          meta_obj = rj.get("metadata")
          meta = meta_obj if isinstance(meta_obj, dict) else {}
          subprocess.run(
              [
                  gcloud,
                  "run",
                  "jobs",
                  "delete",
                  str(meta.get("name", "")),
                  f"--region={reg}",
                  f"--project={proj}",
                  "--quiet",
              ],
              check=False,
          )
      break
    time.sleep(60)


if __name__ == "__main__":
  main()
