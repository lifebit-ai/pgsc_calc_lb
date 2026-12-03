nextflow.enable.dsl = 2

process INDEXED_OVERLAP {
    container 'quay.io/biocontainers/pysam@sha256:576a34822cc4a8d5ac405b7ff51975d59766942878fc564865aee4f455435474'
    publishDir params.outdir, mode: 'copy'
    input:
    path vcf, name: 'input.vcf.gz'
    path tbi, name: 'input.vcf.gz.tbi'
    path score, name: 'score.txt.gz'
    path helper, name: 'probe.py'
    val chrom
    output:
    path 'overlap.json'
    script:
    """
    python probe.py ${chrom} > overlap.json
    """
}

workflow {
    if (!(params.chrom?.toString() ==~ /(?:[1-9]|1[0-9]|2[0-2])/)) error 'Set chrom to an autosome (1-22)'
    if (!params.vcf || !params.tbi || !params.scorefile) error 'Supply vcf, tbi and scorefile'
    INDEXED_OVERLAP(file(params.vcf, checkIfExists:true, glob:false), file(params.tbi, checkIfExists:true, glob:false), file(params.scorefile, checkIfExists:true, glob:false), file("$projectDir/scripts/indexed_overlap.py"), params.chrom)
}
