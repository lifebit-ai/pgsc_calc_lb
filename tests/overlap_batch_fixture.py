"""Generate a two-chromosome fixture in the current test directory."""
from pathlib import Path
import gzip
import pysam

for chrom in (1, 3):
    path = Path(f'chr{chrom:02d}.vcf')
    path.write_text('##fileformat=VCFv4.2\n#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO\n'
                    f'chr{chrom}\t10\t.\tA\tG\t.\tPASS\t.\n')
    pysam.tabix_index(str(path), preset='vcf', force=True)
with gzip.open('score.txt.gz', 'wt') as out:
    out.write('#HmPOS_build=GRCh38\n#pgs_id=example\nhm_chr\thm_pos\teffect_allele\tother_allele\n'
              '1\t10\tA\tG\n3\t10\tC\tT\n3\t11\tA\tC\n')
