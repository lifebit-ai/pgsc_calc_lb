#!/usr/bin/env python3

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path


def read_rows(path: Path, required: list[str]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if reader.fieldnames != required:
            raise ValueError(
                f"{path}: expected tab-separated header {required}, got {reader.fieldnames}"
            )
        rows = list(reader)
    if not rows:
        raise ValueError(f"{path}: no data rows")
    return rows


def finite_number(value: str, label: str) -> float:
    try:
        number = float(value)
    except ValueError as error:
        raise ValueError(f"{label}: expected a number, got {value!r}") from error
    if not math.isfinite(number):
        raise ValueError(f"{label}: expected a finite number")
    return number


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def score(
    samples_path: Path,
    dosages_path: Path,
    scorefile_path: Path,
    output_dir: Path,
    sampleset: str,
    score_id: str,
) -> None:
    sample_rows = read_rows(samples_path, ["FID", "IID"])
    score_rows = read_rows(scorefile_path, ["ID", "effect_allele", "effect_weight"])
    dosage_rows = read_rows(dosages_path, ["IID", "ID", "effect_allele", "dosage"])

    samples: dict[str, str] = {}
    for row in sample_rows:
        fid = row["FID"]
        iid = row["IID"]
        if not fid or not iid:
            raise ValueError("samples: FID and IID must be non-empty")
        if iid in samples:
            raise ValueError(f"samples: duplicate IID {iid}")
        samples[iid] = fid

    weights: dict[str, tuple[str, float]] = {}
    for row in score_rows:
        variant_id = row["ID"]
        allele = row["effect_allele"]
        if not variant_id or not allele:
            raise ValueError("scorefile: ID and effect_allele must be non-empty")
        if variant_id in weights:
            raise ValueError(f"scorefile: duplicate ID {variant_id}")
        weights[variant_id] = (
            allele,
            finite_number(row["effect_weight"], f"scorefile weight for {variant_id}"),
        )

    observed: dict[tuple[str, str], float] = {}
    for row in dosage_rows:
        iid = row["IID"]
        variant_id = row["ID"]
        key = (iid, variant_id)
        if iid not in samples:
            raise ValueError(f"dosages: unknown IID {iid}")
        if variant_id not in weights:
            raise ValueError(f"dosages: unknown ID {variant_id}")
        if key in observed:
            raise ValueError(f"dosages: duplicate IID/ID pair {iid}/{variant_id}")
        expected_allele = weights[variant_id][0]
        if row["effect_allele"] != expected_allele:
            raise ValueError(
                f"dosages: effect allele mismatch for {iid}/{variant_id}: "
                f"expected {expected_allele}, got {row['effect_allele']}"
            )
        dosage = finite_number(row["dosage"], f"dosage for {iid}/{variant_id}")
        if not 0 <= dosage <= 2:
            raise ValueError(f"dosages: dosage must be between 0 and 2 for {iid}/{variant_id}")
        observed[key] = dosage

    expected = {(iid, variant_id) for iid in samples for variant_id in weights}
    missing = sorted(expected - observed.keys())
    if missing:
        iid, variant_id = missing[0]
        raise ValueError(
            f"dosages: incomplete sample-by-variant matrix; first missing pair {iid}/{variant_id}"
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "aggregated_scores.txt").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
        writer.writerow(["sampleset", "FID", "IID", "PGS", "SUM", "DENOM", "AVG"])
        denominator = len(weights)
        for iid, fid in samples.items():
            score_sum = sum(
                observed[(iid, variant_id)] * effect_weight
                for variant_id, (_, effect_weight) in weights.items()
            )
            writer.writerow(
                [
                    sampleset,
                    fid,
                    iid,
                    score_id,
                    f"{score_sum:.12g}",
                    denominator,
                    f"{score_sum / denominator:.12g}",
                ]
            )

    provenance = {
        "genome_build": "GRCh38",
        "inputs": {
            "dosages_sha256": sha256(dosages_path),
            "samples_sha256": sha256(samples_path),
            "scorefile_sha256": sha256(scorefile_path),
        },
        "probe": "synthetic_weighted_sum_v1",
        "sample_count": len(samples),
        "sampleset": sampleset,
        "score_id": score_id,
        "variant_count": len(weights),
    }
    (output_dir / "provenance.json").write_text(
        json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate and aggregate bundled synthetic weighted-score inputs."
    )
    parser.add_argument("samples", type=Path)
    parser.add_argument("dosages", type=Path)
    parser.add_argument("scorefile", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--sampleset", default="synthetic_samples")
    parser.add_argument("--score-id", default="SYNTHETIC_SCORE_001")
    args = parser.parse_args()

    try:
        score(
            args.samples,
            args.dosages,
            args.scorefile,
            args.output_dir,
            args.sampleset,
            args.score_id,
        )
    except ValueError as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
