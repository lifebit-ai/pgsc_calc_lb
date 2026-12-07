"""Compare indexed and streamed extraction; publish aggregate metrics only."""
import hashlib
import json
import resource
import sys
import time
from pathlib import Path

import pysam
from pysam import bcftools
from target_pfiles import extract, positions, require


def spaced(sites, n):
    if len(sites) <= n:
        return sites
    return [sites[i*(len(sites)-1)//(n-1)] for i in range(n)] if n > 1 else sites[:1]


def signature(path, selected):
    h = hashlib.sha256()
    n = missing = 0
    found = set()
    with pysam.VariantFile(path) as src:
        names = list(src.header.samples)
        h.update(json.dumps(names).encode())
        for r in src:
            if selected is not None and r.pos not in selected:
                continue
            h.update(json.dumps([r.id, r.alleles]).encode())
            for sample in r.samples.values():
                gt = sample['GT']
                null = all(a is None for a in gt)
                h.update(bytes([255 if null else sum(gt)]))
                missing += null
            found.add(r.pos)
            n += 1
    return (h.digest(), len(names), n, len(found), missing)


chrom, limit = sys.argv[1], int(sys.argv[2])
sites = positions(chrom)
require(sites and limit >= 0, 'Invalid target set or limit')
run_sites = spaced(sites, limit) if limit else sites
reference = spaced(run_sites, 64)
t = time.monotonic()
extract(chrom, reference)
Path('target.vcf.gz').rename('reference.vcf.gz')
indexed_seconds = time.monotonic()-t
with pysam.VariantFile('input.vcf.gz') as src:
    contig, = [c for c in src.header.contigs if c.removeprefix('chr') == chrom]
with open('positions.tsv','w') as f:
    for p in run_sites:
        print(contig, p, sep='\t', file=f)
t = time.monotonic()
bcftools.view('-T','positions.tsv','--targets-overlap','0','-Ob','-o','selected.bcf','input.vcf.gz',catch_stdout=False)
extract(chrom, run_sites, 'selected.bcf', sequential=True)
seconds = time.monotonic()-t
require(signature('target.vcf.gz', set(reference)) == signature('reference.vcf.gz', None), 'Indexed/streamed genotype or identity mismatch')
_, samples, records, observed, missing = signature('target.vcf.gz', None)
require(0 < observed <= len(run_sites), 'Unexpected observed count')
print(json.dumps(dict(chromosome=chrom, manifest_positions=len(sites), requested_positions=len(run_sites),
    indexed_comparison_positions=len(reference), indexed_comparison_passed=True, observed_positions=observed,
    records=records, samples=samples, missing_calls=missing, indexed_subset_seconds=indexed_seconds,
    stream_extraction_seconds=seconds, peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    intermediate_bcf_bytes=Path('selected.bcf').stat().st_size, extracted_vcf_bytes=Path('target.vcf.gz').stat().st_size), indent=2))
