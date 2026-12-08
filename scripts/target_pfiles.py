"""Extract observed target-position GTs; verify a PLINK hard-call round trip."""
import csv
import gzip
import hashlib
import json
import sys
from itertools import zip_longest
from pathlib import Path

import pysam


def require(ok, message):
    if not ok:
        raise ValueError(message)


def positions(chrom):
    with gzip.open('score.txt.gz', 'rt') as f:
        comments = {}
        for line in f:
            if not line.startswith('#'):
                break
            k, _, v = line.strip().lstrip('#').partition('=')
            comments[k] = v
        require(comments.get('HmPOS_build') == 'GRCh38', 'Expected GRCh38 harmonized score')
        return sorted({int(r['hm_pos']) for r in csv.DictReader(f, fieldnames=line.rstrip().split('\t'), delimiter='\t')
                       if r['hm_chr'].removeprefix('chr') == chrom and r['hm_pos'].isdecimal() and int(r['hm_pos']) > 0})


def extract(chrom, targets=None, source='input.vcf.gz', sequential=False):
    if targets is None:
        targets = positions(chrom)
    require(targets, 'No target positions')
    with pysam.VariantFile(source, **({} if sequential else {'index_filename':'input.vcf.gz.tbi'})) as src:
        samples = list(src.header.samples)
        require(samples and len(set(samples)) == len(samples), 'Invalid sample header')
        contig, = [c for c in src.header.contigs if c.removeprefix('chr') == chrom]
        header = pysam.VariantHeader()
        header.contigs.add(chrom)
        header.formats.add('GT', 1, 'String', 'Hard calls')
        for name in samples:
            header.add_sample(name)
        seen = set()
        with pysam.VariantFile('target.vcf.gz', 'wz', header=header) as dest:
            groups = ((None, src),) if sequential else ((p, src.fetch(contig, p-1, p)) for p in targets)
            for query_pos, records in groups:
                for rec in records:
                    pos = rec.pos if sequential else query_pos
                    if rec.pos != pos:
                        continue
                    alleles = rec.alleles or ()
                    require(len(alleles) == 2 and all(a and set(a) <= set('ACGT') for a in alleles)
                            and (len(alleles[0]) != len(alleles[1]) or len(alleles[0]) == 1),
                            'Expected literal biallelic SNV or indel at target position')
                    vid = ':'.join([chrom, str(pos), *rec.alleles])
                    require(vid not in seen and 'GT' in rec.format, 'Duplicate allele key or missing GT field')
                    seen.add(vid)
                    out = dest.new_record(contig=chrom, start=pos-1, alleles=rec.alleles, id=vid)
                    for name in samples:
                        gt = rec.samples[name]['GT']
                        if gt and all(a is None for a in gt):
                            gt = (None, None)
                        require(gt and len(gt) == 2 and (gt == (None,None) or all(a in (0,1) for a in gt)), 'Partial or non-diploid called GT: review import policy')
                        out.samples[name]['GT'] = gt
                    dest.write(out)
    require(seen, 'No observed target records')


def streamed_extract(chrom):
    from pysam import bcftools
    sites = positions(chrom)
    require(sites, 'No targets on requested chromosome')
    with pysam.VariantFile('input.vcf.gz') as v:
        contig, = [c for c in v.header.contigs if c.removeprefix('chr') == chrom]
    with open('positions.tsv','w') as f:
        for p in sites:
            print(contig, p, sep='\t', file=f)
    bcftools.view('-T','positions.tsv','--targets-overlap','0','-Ob','-o','selected.bcf','input.vcf.gz',catch_stdout=False)
    extract(chrom, sites, 'selected.bcf', sequential=True)
    Path('selected.bcf').unlink()


def dosage(call):
    gt = call['GT']
    if gt and all(a is None for a in gt):
        return None
    require(gt and len(gt) == 2 and all(a in (0,1) for a in gt), 'Invalid round-trip GT')
    return sum(gt)


def verify(chrom):
    records = missing = observed = 0
    last_pos = 0
    with pysam.VariantFile('target.vcf.gz') as src, pysam.VariantFile('check.vcf.gz') as back:
        names = list(src.header.samples)
        require(names == list(back.header.samples), 'PGEN sample order mismatch')
        for a, b in zip_longest(src, back):
            require(a is not None and b is not None, 'PGEN record count mismatch')
            require((a.chrom,a.pos,a.id,a.alleles) == (b.chrom,b.pos,b.id,b.alleles), 'PGEN allele identity or order mismatch')
            records += 1
            observed += a.pos != last_pos
            last_pos = a.pos
            for x, y in zip(a.samples.values(), b.samples.values()):
                d = dosage(x)
                require(d == dosage(y), 'PGEN hard-call or missingness mismatch')
                missing += d is None
    with open(f'chr{chrom}.psam') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    require([(r['#FID'],r['IID']) for r in rows] == [(n,n) for n in names], 'PSAM order or identity mismatch')
    return dict(chromosome=chrom, order_key=hashlib.sha256('\0'.join(names).encode()).hexdigest(), sample_count=len(names),
                records=records, observed_positions=observed, missing=missing, hard_call_roundtrip_passed=True)


if __name__ == '__main__':
    mode, arg = sys.argv[1:]
    if mode == 'extract':
        streamed_extract(arg)
    elif mode == 'verify':
        print(json.dumps(verify(arg)))
    elif mode == 'release':
        rows = [json.loads(p.read_text()) for p in Path('.').glob('chr*.internal.json')]
        require(sorted(r['chromosome'] for r in rows) == sorted(arg.split(',')), 'Incomplete chromosome set')
        require(len({(r.pop('order_key'), r['sample_count']) for r in rows}) == 1, 'Cross-chromosome sample order mismatch')
        print(json.dumps(dict(sample_order_identical=True, chromosomes=sorted(rows,key=lambda r:int(r['chromosome']))),indent=2))
