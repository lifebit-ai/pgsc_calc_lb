nextflow.enable.dsl = 2

process INSPECT_GENOTYPES {
    tag "chr${chrom}"
    maxForks 3
    container 'quay.io/biocontainers/pysam@sha256:576a34822cc4a8d5ac405b7ff51975d59766942878fc564865aee4f455435474'
    input:
    tuple val(chrom), path(vcf, stageAs: 'input.vcf.gz'), path(tbi, stageAs: 'input.vcf.gz.tbi')
    path score, name: 'score.txt.gz'
    path helper, name: 'probe.py'
    output:
    path "chr${chrom}.internal.json"
    script:
    """
    python probe.py ${chrom} > chr${chrom}.internal.json
    """
}

process CHECK_ORDER {
    container 'quay.io/biocontainers/pysam@sha256:576a34822cc4a8d5ac405b7ff51975d59766942878fc564865aee4f455435474'
    publishDir params.outdir, mode: 'copy'
    input:
    path reports
    path helper, name: 'probe.py'
    val expected
    output:
    path 'genotype_preflight.json'
    script:
    """
    python probe.py summary '${expected}' > genotype_preflight.json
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
    def helper = file("$projectDir/scripts/genotype_preflight.py")
    INSPECT_GENOTYPES(Channel.fromList(pairs), file(params.scorefile, checkIfExists:true, glob:false), helper)
    CHECK_ORDER(INSPECT_GENOTYPES.out.collect(), helper, chroms.join(','))
}
