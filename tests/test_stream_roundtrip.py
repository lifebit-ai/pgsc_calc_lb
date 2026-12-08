import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import pysam
from target_pfiles import verify


class RoundTripTest(unittest.TestCase):
    def test_changed_genotype_fails(self):
        import os
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {}):
            cwd = os.getcwd()
            try:
                os.chdir(tmp)
                for filename, gt in [('target', '0/1'), ('check', '0/0')]:
                    p = Path(filename + '.vcf')
                    p.write_text('##fileformat=VCFv4.2\n##contig=<ID=1>\n'
                                 '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
                                 '#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\ttoy\n'
                                 f'1\t1\t1:1:A:G\tA\tG\t.\tPASS\t.\tGT\t{gt}\n')
                    pysam.tabix_compress(str(p), str(p)+'.gz')
                with self.assertRaisesRegex(ValueError, 'hard-call or missingness mismatch'):
                    verify('1')
            finally:
                os.chdir(cwd)
