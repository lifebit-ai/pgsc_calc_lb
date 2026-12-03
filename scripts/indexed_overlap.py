"""Aggregate position and literal biallelic SNV overlap. No genotype output."""
import csv
import gzip
import json
import sys

import pysam


def overlap(chrom):
    receipt = dict(position_absent=0, incompatible_or_unresolved=0, compatible=0)
    with pysam.TabixFile('input.vcf.gz', index='input.vcf.gz.tbi') as vcf, gzip.open('score.txt.gz', 'rt') as score:
        contigs = [c for c in vcf.contigs if c.removeprefix('chr') == chrom]
        if len(contigs) != 1:
            raise ValueError('Expected one matching contig in the index')
        meta = {}
        for header in score:
            if not header.startswith('#'):
                break
            key, _, value = header.strip().lstrip('#').partition('=')
            meta[key] = value
        if meta.get('HmPOS_build') != 'GRCh38':
            raise ValueError('Expected a GRCh38 harmonized score')
        rows = csv.DictReader(score, fieldnames=header.rstrip().split('\t'), delimiter='\t')
        if not {'hm_chr', 'hm_pos', 'effect_allele'} <= set(rows.fieldnames):
            raise ValueError('Missing score columns')
        for row in rows:
            if row['hm_chr'].removeprefix('chr') != chrom:
                continue
            pos = row['hm_pos']
            if not pos.isdecimal() or int(pos) < 1:
                receipt['incompatible_or_unresolved'] += 1
                continue
            pos = int(pos)
            pair = {row['effect_allele'], row.get('other_allele') or row.get('hm_inferOtherAllele')}
            valid = len(pair) == 2 and pair <= set('ACGT') and pair not in ({'A','T'}, {'C','G'})
            present = False
            matched = False
            for line in vcf.fetch(contigs[0], pos-1, pos, parser=pysam.asVCF()):
                if line.pos != pos-1:
                    continue
                present = True
                matched |= valid and pair == {line.ref, line.alt}
            receipt['compatible' if matched else 'incompatible_or_unresolved' if present else 'position_absent'] += 1
    total = sum(receipt.values())
    if not total:
        raise ValueError('No score rows on requested chromosome')
    return dict(receipt, score_rows=total, chromosome=chrom, score_id=meta.get('pgs_id'))


if __name__ == '__main__':
    print(json.dumps(overlap(sys.argv[1]), sort_keys=True))
