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

"""Fetches and caches GCP list prices for AlphaFold 3 machine and GPU shapes."""

# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///

import argparse
from collections.abc import Sequence
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
import urllib.request

# Cloud Billing Catalog service IDs for Compute Engine (6F81-5844-456A) and
# Cloud Run (152E-C115-5142); see:
# https://cloud.google.com/billing/v1/how-tos/catalog-api
BILLING_SERVICES: tuple[str, ...] = ("6F81-5844-456A", "152E-C115-5142")

# Candidate GCP regions used by Stage 1 search and Stage 2 prediction.
REGIONS: tuple[str, ...] = (
    "us-central1",
    "europe-west4",
    "asia-southeast1",
    "us-east4",
)

# Maps internal component rate keys to Cloud Billing SKU description prefixes.
RULES: tuple[tuple[str, str], ...] = (
    ("n2_cpu", "N2 Instance Core running in"),
    ("n2_ram", "N2 Instance Ram running in"),
    ("g2_cpu", "G2 Instance Core running in"),
    ("g2_ram", "G2 Instance Ram running in"),
    ("gce_l4", "Nvidia L4 GPU running in"),
    ("a2_cpu", "A2 Instance Core running in"),
    ("a2_ram", "A2 Instance Ram running in"),
    ("a100", "Nvidia Tesla A100 GPU running in"),
    ("spot_n2_cpu", "Spot Preemptible N2 Instance Core running in"),
    ("spot_n2_ram", "Spot Preemptible N2 Instance Ram running in"),
    ("spot_g2_cpu", "Spot Preemptible G2 Instance Core running in"),
    ("spot_g2_ram", "Spot Preemptible G2 Instance Ram running in"),
    (
        "spot_gce_l4",
        "Nvidia L4 GPU attached to Spot Preemptible VMs running in",
    ),
    ("spot_a2_cpu", "Spot Preemptible A2 Instance Core running in"),
    ("spot_a2_ram", "Spot Preemptible A2 Instance Ram running in"),
    (
        "spot_a100",
        "Nvidia Tesla A100 GPU attached to Spot Preemptible VMs running in",
    ),
    ("run_cpu", "Jobs CPU in"),
    ("run_ram", "Jobs Memory in"),
    ("run_l4", "NVIDIA L4 GPU with no zonal redundancy in"),
)

# Substrings identifying non-standard SKU variants excluded from standard/spot
# rates.
SKIP_DESCRIPTIONS: tuple[str, ...] = (
    "Sole Tenancy",
    "Custom",
    "Extended",
    "80GB",
    "Reserved",
    "DWS",
)

# Maps shape keys ("<machine>:<provisioning_model>" or "cloud-run-l4") to
# (component_key, quantity) pairs for hourly USD rate aggregation.
SHAPES: tuple[tuple[str, tuple[tuple[str, int], ...]], ...] = (
    ("n2-highmem-80:SPOT", (("spot_n2_cpu", 80), ("spot_n2_ram", 640))),
    ("n2-highmem-80:STANDARD", (("n2_cpu", 80), ("n2_ram", 640))),
    ("cloud-run-l4", (("run_cpu", 8), ("run_ram", 32), ("run_l4", 1))),
    (
        "g2-standard-16:SPOT",
        (("spot_g2_cpu", 16), ("spot_g2_ram", 64), ("spot_gce_l4", 1)),
    ),
    (
        "g2-standard-16:STANDARD",
        (("g2_cpu", 16), ("g2_ram", 64), ("gce_l4", 1)),
    ),
    (
        "a2-highgpu-1g:SPOT",
        (("spot_a2_cpu", 12), ("spot_a2_ram", 85), ("spot_a100", 1)),
    ),
    (
        "a2-highgpu-1g:STANDARD",
        (("a2_cpu", 12), ("a2_ram", 85), ("a100", 1)),
    ),
)


JsonValue = (
    str | int | float | bool | None | list["JsonValue"] | dict[str, "JsonValue"]
)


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


def extract_sku_rates(
    skus: list[dict[str, JsonValue]],
    sku_rates: dict[str, dict[str, float]],
) -> None:
  """Populates regional component hourly USD rates from Cloud Billing SKUs."""
  for sku in skus:
    desc = str(sku.get("description", ""))
    category = sku.get("category")
    usage_type = (
        category.get("usageType") if isinstance(category, dict) else None
    )
    if usage_type not in ("OnDemand", "Preemptible") or any(
        skip in desc for skip in SKIP_DESCRIPTIONS
    ):
      continue
    for key, prefix in RULES:
      if not desc.startswith(prefix):
        continue
      pricing_info = sku.get("pricingInfo")
      if not isinstance(pricing_info, list) or not pricing_info:
        continue
      first_info = pricing_info[0]
      if not isinstance(first_info, dict):
        continue
      expr = first_info.get("pricingExpression")
      if not isinstance(expr, dict):
        continue
      tiered_rates = expr.get("tieredRates")
      if not isinstance(tiered_rates, list) or not tiered_rates:
        continue
      last_tier = tiered_rates[-1]
      if not isinstance(last_tier, dict):
        continue
      unit_price = last_tier.get("unitPrice")
      if not isinstance(unit_price, dict):
        continue
      usage_unit = str(expr.get("usageUnit", ""))
      mult = 3600.0 if usage_unit.endswith("s") else 1.0
      units = int(str(unit_price.get("units", 0)))
      nanos = int(str(unit_price.get("nanos", 0)))
      rate = (units + nanos / 1e9) * mult
      service_regions = sku.get("serviceRegions")
      if not isinstance(service_regions, list):
        continue
      for reg in set(str(r) for r in service_regions) & set(REGIONS):
        sku_rates[reg][key] = rate


def compute_hourly_usd(
    sku_rates: dict[str, dict[str, float]],
) -> dict[str, dict[str, float]]:
  """Computes total hourly USD rates per region and shape when all SKUs exist."""
  hourly_usd: dict[str, dict[str, float]] = {}
  for reg, reg_skus in sku_rates.items():
    hourly_usd[reg] = {
        shape: round(sum(weight * reg_skus[k] for k, weight in parts), 4)
        for shape, parts in SHAPES
        if all(k in reg_skus for k, _ in parts)
    }
  return hourly_usd


def main(argv: Sequence[str] | None = None) -> None:
  """Fetches SKUs from Cloud Billing Catalog API and writes prices.json."""
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument(
      "project",
      nargs="?",
      help=(
          "GCP project ID for x-goog-user-project quota attribution (defaults"
          " to the active gcloud project)."
      ),
  )
  args = parser.parse_args(argv)
  gcloud = shutil.which("gcloud") or "gcloud"
  token = subprocess.check_output(
      [gcloud, "auth", "print-access-token", "--quiet"], text=True
  ).strip()
  if args.project is not None:
    project = args.project
  else:
    project = subprocess.check_output(
        [gcloud, "config", "get-value", "project", "--quiet"], text=True
    ).strip()
  headers = {"Authorization": f"Bearer {token}"}
  if project and project != "(unset)":
    headers["x-goog-user-project"] = project

  sku_rates: dict[str, dict[str, float]] = {r: {} for r in REGIONS}
  for svc in BILLING_SERVICES:
    base_url = (
        f"https://cloudbilling.googleapis.com/v1/services/{svc}/skus"
        "?pageSize=5000"
    )
    url = base_url
    while url:
      req = urllib.request.Request(url, headers=headers)
      with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())
      skus = data.get("skus", [])
      if isinstance(skus, list):
        extract_sku_rates(skus, sku_rates)
      page_token = data.get("nextPageToken")
      url = f"{base_url}&pageToken={page_token}" if page_token else ""

  hourly_usd = compute_hourly_usd(sku_rates)
  dest = cache_dir() / "prices.json"
  dest.parent.mkdir(parents=True, exist_ok=True)
  tmp = dest.with_suffix(".json.tmp")
  tmp.write_text(
      json.dumps(
          {"updated_at": time.time(), "hourly_usd": hourly_usd}, indent=2
      )
  )
  tmp.replace(dest)
  print(dest.read_text())


if __name__ == "__main__":
  main()
