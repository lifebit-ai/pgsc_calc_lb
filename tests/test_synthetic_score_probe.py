import csv
import json
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bin" / "synthetic_score_probe.py"
FIXTURES = ROOT / "assets" / "examples" / "synthetic_score_probe"


class SyntheticScoreProbeTest(unittest.TestCase):
    def run_probe(
        self,
        output_dir: Path,
        samples: Path | None = None,
        dosages: Path | None = None,
        scorefile: Path | None = None,
    ):
        return subprocess.run(
            [
                "python3",
                str(SCRIPT),
                str(samples or FIXTURES / "samples.txt"),
                str(dosages or FIXTURES / "dosages.txt"),
                str(scorefile or FIXTURES / "scorefile.txt"),
                str(output_dir),
            ],
            text=True,
            capture_output=True,
        )

    def test_bundled_end_to_end_receipts(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "results"
            result = self.run_probe(output_dir)
            self.assertEqual(result.returncode, 0, result.stderr)

            with (output_dir / "aggregated_scores.txt").open(
                encoding="utf-8", newline=""
            ) as handle:
                rows = list(csv.DictReader(handle, delimiter="\t"))
            self.assertEqual([row["SUM"] for row in rows], ["-0.5", "0.25", "1"])
            self.assertEqual({row["DENOM"] for row in rows}, {"2"})

            provenance = json.loads(
                (output_dir / "provenance.json").read_text(encoding="utf-8")
            )
            self.assertEqual(provenance["probe"], "synthetic_weighted_sum_v1")
            self.assertEqual(provenance["genome_build"], "GRCh38")
            self.assertEqual(provenance["sample_count"], 3)
            self.assertEqual(provenance["variant_count"], 2)
            self.assertEqual(len(provenance["inputs"]["dosages_sha256"]), 64)

    def test_rejects_incomplete_matrix(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            lines = (FIXTURES / "dosages.txt").read_text(encoding="utf-8").splitlines()
            incomplete = tmp / "incomplete.txt"
            incomplete.write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
            result = self.run_probe(tmp / "results", dosages=incomplete)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("incomplete sample-by-variant matrix", result.stderr)

    def test_rejects_effect_allele_mismatch(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            text = (FIXTURES / "dosages.txt").read_text(encoding="utf-8")
            mismatched = tmp / "mismatched.txt"
            mismatched.write_text(
                text.replace("chr1:100:A:G\tG\t0", "chr1:100:A:G\tA\t0", 1),
                encoding="utf-8",
            )
            result = self.run_probe(tmp / "results", dosages=mismatched)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("effect allele mismatch", result.stderr)

    def test_rejects_out_of_range_dosage(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            text = (FIXTURES / "dosages.txt").read_text(encoding="utf-8")
            invalid = tmp / "invalid.txt"
            invalid.write_text(
                text.replace("chr1:100:A:G\tG\t0", "chr1:100:A:G\tG\t3", 1),
                encoding="utf-8",
            )
            result = self.run_probe(tmp / "results", dosages=invalid)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("dosage must be between 0 and 2", result.stderr)

    def test_rejects_wrong_scorefile_header(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            text = (FIXTURES / "scorefile.txt").read_text(encoding="utf-8")
            invalid = tmp / "invalid.txt"
            invalid.write_text(
                text.replace("effect_weight", "weight", 1), encoding="utf-8"
            )
            result = self.run_probe(tmp / "results", scorefile=invalid)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("expected tab-separated header", result.stderr)

    def test_schema_and_entrypoint_are_probe_specific(self):
        schema_index = json.loads((ROOT / "schema.json").read_text(encoding="utf-8"))
        schema = json.loads((ROOT / "nextflow_schema.json").read_text(encoding="utf-8"))
        config = (ROOT / "nextflow.config").read_text(encoding="utf-8")
        workflow = (ROOT / "main.nf").read_text(encoding="utf-8")

        self.assertEqual(
            schema_index["schemas"][0]["name"], "Synthetic weighted-score probe"
        )
        self.assertEqual(schema["title"], "Synthetic weighted-score probe")
        self.assertIn("mainScript = 'main.nf'", config)
        self.assertIn("stageAs: 'samples.txt'", workflow)
        self.assertIn("python@sha256:", workflow)


if __name__ == "__main__":
    unittest.main()
