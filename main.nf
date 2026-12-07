nextflow.enable.dsl = 2

process STREAM_BENCHMARK {
    tag "chr${chrom}"
    container 'quay.io/biocontainers/pysam@sha256:576a34822cc4a8d5ac405b7ff51975d59766942878fc564865aee4f455435474'
    publishDir params.outdir, mode: 'copy'
    input:
    path vcf, name: 'input.vcf.gz'
    path tbi, name: 'input.vcf.gz.tbi'
    path targets, name: 'score.txt.gz'
    path bench, name: 'stream_benchmark.py'
    path helper, name: 'target_pfiles.py'
    val chrom
    val limit
    output:
    path 'stream_benchmark.json'
    script:
    """
    python stream_benchmark.py ${chrom} ${limit} > stream_benchmark.json
    """
}

workflow {
    def chrom = params.chromosomes.toString()
    if (!(chrom ==~ /(?:[1-9]|1[0-9]|2[0-2])/)) error 'Select exactly one autosome'
    if (!(params.limit.toString() ==~ /[0-9]+/)) error 'limit must be a nonnegative integer'
    if (!params.vcf_template?.contains('{NN}') || !params.scorefile) error 'Supply vcf_template and scorefile'
    def uri = params.vcf_template.replace('{NN}', chrom.padLeft(2,'0'))
    STREAM_BENCHMARK(file(uri, checkIfExists:true, glob:false), file(uri+'.tbi', checkIfExists:true, glob:false), file(params.scorefile, checkIfExists:true, glob:false), file("$projectDir/scripts/stream_benchmark.py"), file("$projectDir/scripts/target_pfiles.py"), chrom, params.limit)
}
