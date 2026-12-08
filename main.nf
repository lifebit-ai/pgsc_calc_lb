nextflow.enable.dsl = 2

process EXTRACT_GT {
    tag "chr${chrom}"
    maxForks 3
    container 'quay.io/biocontainers/pysam@sha256:576a34822cc4a8d5ac405b7ff51975d59766942878fc564865aee4f455435474'
    input:
    tuple val(chrom), path(vcf, stageAs: 'input.vcf.gz'), path(tbi, stageAs: 'input.vcf.gz.tbi')
    path score, name: 'score.txt.gz'
    path helper, name: 'probe.py'
    output:
    tuple val(chrom), path('target.vcf.gz')
    script:
    """
    python probe.py extract ${chrom}
    """
}

process MAKE_PFILES {
    tag "chr${chrom}"
    container 'ghcr.io/pgscatalog/plink2@sha256:5774e0318b5d9144851e5804d471025cbe84df1e806885e7144121b56ec13c7e'
    input:
    tuple val(chrom), path(target)
    output:
    tuple val(chrom), path("chr${chrom}.pgen"), path("chr${chrom}.pvar"), path("chr${chrom}.psam"), path('check.vcf.gz'), path('source.vcf.gz')
    script:
    """
    plink2 --threads 1 --vcf target.vcf.gz --double-id --make-pgen --out chr${chrom}
    plink2 --threads 1 --pfile chr${chrom} --export vcf bgz id-paste=iid --out check
    cp -L target.vcf.gz source.vcf.gz
    """
}

process VERIFY_PFILES {
    tag "chr${chrom}"
    container 'quay.io/biocontainers/pysam@sha256:576a34822cc4a8d5ac405b7ff51975d59766942878fc564865aee4f455435474'
    input:
    tuple val(chrom), path(gen), path(variants), path(samples), path(check), path(target, stageAs: 'target.vcf.gz')
    path helper, name: 'probe.py'
    output:
    tuple path("chr${chrom}.internal.json"), path("verified/chr${chrom}.pgen"), path("verified/chr${chrom}.pvar"), path("verified/chr${chrom}.psam")
    script:
    """
    python probe.py verify ${chrom} > chr${chrom}.internal.json
    mkdir verified
    cp -L chr${chrom}.{pgen,pvar,psam} verified/
    """
}

process RELEASE_PFILES {
    container 'quay.io/biocontainers/pysam@sha256:576a34822cc4a8d5ac405b7ff51975d59766942878fc564865aee4f455435474'
    publishDir params.outdir, mode: 'copy'
    input:
    path reports
    path helper, name: 'probe.py'
    val expected
    output:
    path 'audit'
    path 'pfiles'
    script:
    """
    mkdir audit
    python probe.py release '${expected}' > audit/pfile_audit.json
    mkdir pfiles
    cp -L chr*.pgen chr*.pvar chr*.psam pfiles/
    """
}

workflow {
    def chroms = (params.chromosomes ?: '').toString().split(',', -1)*.trim()
    if (!chroms.every { it ==~ /(?:[1-9]|1[0-9]|2[0-2])/ } || chroms.toSet().size() != chroms.size()) error 'Supply distinct comma-separated autosomes (1-22)'
    if (!params.vcf_template?.contains('{NN}') || !params.scorefile) error 'Supply scorefile and vcf_template with a {NN} placeholder'
    def pairs = chroms.collect { c ->
        def uri = params.vcf_template.replace('{NN}', c.padLeft(2, '0'))
        tuple(c, file(uri, checkIfExists:true, glob:false), file(uri + '.tbi', checkIfExists:true, glob:false))
    }
    def helper = file("$projectDir/scripts/target_pfiles.py")
    EXTRACT_GT(Channel.fromList(pairs), file(params.scorefile, checkIfExists:true, glob:false), helper)
    MAKE_PFILES(EXTRACT_GT.out)
    VERIFY_PFILES(MAKE_PFILES.out, helper)
    RELEASE_PFILES(VERIFY_PFILES.out.flatten().collect(), helper, chroms.join(','))
}
