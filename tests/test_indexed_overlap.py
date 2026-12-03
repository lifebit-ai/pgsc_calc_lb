import gzip
import os
import sys
import tempfile
import unittest
from pathlib import Path

import pysam

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from indexed_overlap import overlap


def fixtures():
    Path('input.vcf').write_text('##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\nchr1\t10\t.\tA\tG\t.\tPASS\t.\n')
    pysam.tabix_index('input.vcf', preset='vcf')
    with gzip.open('score.txt.gz', 'wt') as f:
        f.write('#HmPOS_build=GRCh38\n#pgs_id=synthetic\nhm_chr\thm_pos\teffect_allele\tother_allele\n1\t10\tG\tA\n1\t10\tT\tC\n1\t11\tG\tA\n2\t10\tG\tA\n')


class TestOverlap(unittest.TestCase):
    def test_indexed_counts_and_missing_contig(self):
        old = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp:
            try:
                os.chdir(tmp)
                fixtures()
                self.assertEqual(overlap('1'), dict(position_absent=1, compatible=1, incompatible_or_unresolved=1, score_rows=3, chromosome='1', score_id='synthetic'))
                with self.assertRaises(ValueError):
                    overlap('2')
            finally:
                os.chdir(old)
