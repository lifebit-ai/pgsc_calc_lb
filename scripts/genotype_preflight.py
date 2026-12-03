"""Inspect autosomal target-position records; publish aggregate counts only."""
import csv
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import pysam


def inspect(chrom):
    with gzip.open('score.txt.gz', 'rt') as f:
        meta = {}
        for line in f:
            if not line.startswith('#'):
                break
            key, _, value = line.strip().lstrip('#').partition('=')
            meta[key] = value
        if meta.get('HmPOS_build') != 'GRCh38':
            raise ValueError('Expected GRCh38 harmonized score')
        positions = {int(r['hm_pos']) for r in csv.DictReader(f, fieldnames=line.rstrip().split('\t'), delimiter='\t')
                     if r['hm_chr'].removeprefix('chr') == chrom and r['hm_pos'].isdecimal() and int(r['hm_pos']) > 0}
    if not positions:
        raise ValueError('No target positions')
    with pysam.VariantFile('input.vcf.gz', index_filename='input.vcf.gz.tbi') as v:
        names = list(v.header.samples)
        if not names or len(set(names)) != len(names) or not all(names):
            raise ValueError('Expected nonempty unique sample names')
        contigs = [c for c in v.header.contigs if c.removeprefix('chr') == chrom]
        if len(contigs) != 1:
            raise ValueError('Expected one matching VCF contig')
        report = dict(chromosome=chrom, sample_count=len(names), order_key=hashlib.sha256('\0'.join(names).encode()).hexdigest(),
                      target_positions=len(positions), biallelic_records=0, other_records=0,
                      gt_declared='GT' in v.header.formats, ds_declared='DS' in v.header.formats,
                      gt_complete_diploid=0, ds_valid_scalar=0)
        for pos in positions:
            for rec in v.fetch(contigs[0], pos-1, pos):
                if rec.pos != pos:
                    continue
                if len(rec.alleles or ()) != 2 or any(a not in {'A','C','G','T'} for a in rec.alleles):
                    report['other_records'] += 1
                    continue
                report['biallelic_records'] += 1
                for call in rec.samples.values():
                    gt = call.get('GT') or ()
                    ds = call.get('DS')
                    if isinstance(ds, tuple):
                        ds = ds[0] if len(ds) == 1 else None
                    report['gt_complete_diploid'] += int(len(gt) == 2 and all(a in (0, 1) for a in gt))
                    report['ds_valid_scalar'] += int(isinstance(ds, (float, int)) and math.isfinite(ds) and 0 <= ds <= 2)
        report['record_sample_pairs'] = len(names) * report['biallelic_records']
    return report


def summarize(rows, expected):
    if sorted(r['chromosome'] for r in rows) != sorted(expected):
        raise ValueError('Incomplete chromosome inventory')
    if len({(r['order_key'], r['sample_count']) for r in rows}) != 1:
        raise ValueError('Sample identities or order differ between chromosomes')
    return dict(sample_order_identical=True, sample_count=rows[0]['sample_count'],
                chromosomes=[{k:v for k,v in r.items() if k != 'order_key'} for r in sorted(rows, key=lambda r:int(r['chromosome']))])


if __name__ == '__main__':
    if sys.argv[1] == 'summary':
        rows = [json.loads(p.read_text()) for p in Path('.').glob('chr*.internal.json')]
        result = summarize(rows, sys.argv[2].split(','))
    else:
        result = inspect(sys.argv[1])
    print(json.dumps(result, sort_keys=True, indent=2))
