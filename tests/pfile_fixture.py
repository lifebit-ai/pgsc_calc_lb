"""Run in a scratch directory. Pass --reverse or --partial for negative tests."""
import gzip
import sys
from pathlib import Path
import pysam

for chrom in (1, 3):
    samples = 'toyB\ttoyA' if chrom == 3 and '--reverse' in sys.argv else 'toyA\ttoyB'
    gt = './1' if chrom == 1 and '--partial' in sys.argv else './.'
    p = Path(f'chr{chrom:02d}.vcf')
    p.write_text(f'##fileformat=VCFv4.2\n##contig=<ID=chr{chrom},length=100>\n'
                 '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
                 f'#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t{samples}\n'
                 f'chr{chrom}\t10\t.\tA\tG\t.\tPASS\t.\tGT\t0/1\t{gt}\n'
                 f'chr{chrom}\t10\t.\tA\tC\t.\tPASS\t.\tGT\t0/0\t1/1\n'
                 f'chr{chrom}\t15\t.\tGCA\tG\t.\tPASS\t.\tGT\t0/0\t1/1\n'
                 f'chr{chrom}\t16\t.\tA\tT\t.\tPASS\t.\tGT\t1/1\t0/1\n')
    pysam.tabix_index(str(p), preset='vcf', force=True)
with gzip.open('score.txt.gz','wt') as f:
    f.write('#HmPOS_build=GRCh38\nhm_chr\thm_pos\n1\t10\n3\t10\n1\t15\n3\t15\n')
