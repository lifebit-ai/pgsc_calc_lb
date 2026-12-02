#!/usr/bin/env nextflow

nextflow.enable.dsl = 2

process SYNTHETIC_SCORE_PROBE {
    tag "${score_id}"

    container 'docker.io/library/python@sha256:f3fa41d74a768c2fce8016b98c191ae8c1bacd8f1152870a3f9f87d350920b7c'

    cpus 1
    memory 1.GB
    time 1.h

    publishDir "${params.outdir}/synthetic-score-probe", mode: 'copy'

    input:
    path(samples, stageAs: 'samples.txt')
    path(dosages, stageAs: 'dosages.txt')
    path(scorefile, stageAs: 'scorefile.txt')
    val sampleset
    val score_id

    output:
    path 'aggregated_scores.txt', emit: scores
    path 'provenance.json', emit: provenance

    script:
    """
    synthetic_score_probe.py \
        samples.txt \
        dosages.txt \
        scorefile.txt \
        . \
        --sampleset '${sampleset}' \
        --score-id '${score_id}'
    """
}

workflow {
    if (params.genome != 'GRCh38') {
        error "The synthetic score probe requires --genome GRCh38"
    }
    if (!(params.sampleset ==~ /[A-Za-z0-9_.-]+/)) {
        error "--sampleset may contain only letters, numbers, dots, underscores, and hyphens"
    }
    if (!(params.score_id ==~ /[A-Za-z0-9_.-]+/)) {
        error "--score_id may contain only letters, numbers, dots, underscores, and hyphens"
    }

    SYNTHETIC_SCORE_PROBE(
        file(params.samples, checkIfExists: true),
        file(params.dosages, checkIfExists: true),
        file(params.scorefile, checkIfExists: true),
        params.sampleset,
        params.score_id
    )
}
