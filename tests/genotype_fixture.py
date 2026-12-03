"""Create tiny test inputs in the working directory."""
from pathlib import Path
import gzip
import sys
import pysam

for chrom in (1, 3):
    path = Path(f'chr{chrom:02d}.vcf')
    samples = 'toyB\ttoyA' if chrom == 3 and '--reverse' in sys.argv else 'toyA\ttoyB'
    path.write_text(f'##fileformat=VCFv4.2\n##contig=<ID={chrom},length=100>\n'
                    '##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">\n'
                    '##FORMAT=<ID=DS,Number=A,Type=Float,Description="Dosage">\n'
                    f'#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\tFORMAT\t{samples}\n'
                    f'{chrom}\t10\t.\tA\tG\t.\tPASS\t.\tGT:DS\t0/1:1\t./.:.\n')
    pysam.tabix_index(str(path), preset='vcf', force=True)
with gzip.open('score.txt.gz','wt') as f:
    f.write('#HmPOS_build=GRCh38\nhm_chr\thm_pos\n1\t10\n3\t10\n')
