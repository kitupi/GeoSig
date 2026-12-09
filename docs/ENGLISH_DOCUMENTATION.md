# English documentation guide

This is the English entry point for the archived experiments. The root README, reproduction guide, dataset guide, artifact map, citation metadata and release notes are in English. Each experiment directory now has an English README covering its operation, protocol, development changes and interpretation.

## Where to start

- [Reproduction levels](REPRODUCIBILITY.md): inspect saved evidence or regenerate publication assets without running GeoSig.
- [Evidence-to-artifact map](ARTIFACT_MAP.md): find the results supporting each analysis.
- [Dataset handling](DATASETS.md): polarity, source archives and preprocessing.
- [Archived output glossary](OUTPUT_GLOSSARY.md): interpret unchanged Spanish field names.
- [Windows release instructions](SUBIR_DESDE_WINDOWS.md): repository upload and release preparation.

## Experiment documentation

| Experiment | English reader edition | Historical source documents |
| --- | --- | --- |
| MPEG-7 paired comparison, historical preprocessing | [GeoSig37-D](../experiments/mpeg7/GeoSig40B_codigo/historico_37D_intacto/README.md) | `LEEME.md`, `CAMBIOS.md` in that directory |
| MPEG-7 polarity correction and classification | [GeoSig40/40B](../experiments/mpeg7/GeoSig40B_codigo/README.md) | `LEEME_GeoSig40.md`, `LEEME_GeoSig40B.md`, `CAMBIOS.md`, checksum header comments |
| MPEG-7 scale sensitivity | [GeoSig42](../experiments/mpeg7/GeoSig42_codigo/README.md) | `LEEME_GeoSig42.md`, `VALIDACION_INTERNA.md`, checksum header comments |
| MPEG-7 complete-support localization | [GeoSig44](../experiments/mpeg7/GeoSig44_codigo/README.md) | `LEEME_GeoSig44.md`, `CAMBIOS.md` |
| SwedishLeaves pilot | [Pilot 1.0.0](../experiments/GeoSig-SwedishLeaves-piloto-1.0.0/README.md) | `LEEME.md`, `CAMBIOS.md` |
| SwedishLeaves full ranking | [Ranking 1.1.0](../experiments/GeoSig-SwedishLeaves-ranking-1.1.0/README.md) | `LEEME.md`, `CAMBIOS.md` |
| SwedishLeaves scale-dependent ranking | [Scales 1.2.0](../experiments/GeoSig-SwedishLeaves-escalas-1.2.0/README.md) | `LEEME.md`, `CAMBIOS.md`, `PROTOCOLO.md` |
| SwedishLeaves same-origin localization | [Localization 1.3.0](../experiments/GeoSig-SwedishLeaves-localizacion-1.3.0/README.md) | `LEEME.md`, `CAMBIOS.md`, `PROTOCOLO.md` |
| Illustrative real-contour figures | [Figure provenance](../results/figure_examples/README.md) | Original Spanish edition retained as `README.es.md` |
| Archived MPEG-7 classification documentation | [Archive guide](../archives/mpeg7/classification/README.md) | Duplicates of the GeoSig40/40B historical documents |

## Language and historical integrity

The English reader editions consolidate the historical instructions and change records; they are not certified, line-by-line translations. They distinguish historical preparation-time checks from the later completed evaluations. Saved results and their manifests are the evidence for completed runs.

Original Spanish experiment records remain byte-for-byte unchanged. Their historical statements such as “the complete run is pending” describe the date of preparation, not the current release. Code comments, command-line output, CSV/JSON keys, original filenames and archive contents are also preserved. Translating these in place would alter frozen source files, break historical hashes, or require changes to analysis scripts. The glossary provides English explanations without changing those interfaces.

Historical commands are supplied for independent reproduction, not as a requirement to repeat experiments before using the saved evidence. Use new output directories and the original dataset archives; never overwrite archived results.

The English documentation update changes no engine, runner, numerical result or figure. Its validation checks files and links only; it does not execute GeoSig.
