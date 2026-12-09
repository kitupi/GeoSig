# SwedishLeaves full ranking — 1.1.0

English reader edition of `LEEME.md` and `CAMBIOS.md` (19 November 2026). Original records are unchanged. Completed outputs are in `resultados_leaves_ranking_completo/`.

## Protocol and changes from the pilot

`ranking_completo.py` imports the exact pilot gallery and query phases instead of selecting new references, and verifies the dataset ZIP SHA-256. The gallery remains 210 references, 14 per class. The remaining 915 leaves generate 2,745 conditions at applied scale 1 and perimeter fractions 20%, 35% and 55%. Internal multiscale search remains active; the true scale is not given to GeoSig.

The 15 pilot phases are preserved. Phases for 900 additional leaves are deterministic SHA-256-derived functions of seed and filename, independent of outcomes. FFT-only and selective rankings are stored separately. Top-7 and Top-8 remove 53.33% and 46.67% of classes. Summaries separate all leaves, the 900 additional leaves, the 15 pilot leaves and individual classes. The 90 historical pilot ranking records are checked for reproduction, and differences are recorded without changing results to force agreement.

## Inputs and integrity

The input audit covers all 1,125 images, including resolution, contour point count, perimeter, components and border contact. Grayscale below 128 defines the leaf, converted in memory to white foreground on black. There is no resize or added smoothing. The historical largest-external-contour rule remains in effect; secondary components are recorded. Input errors stop the run without replacing cases. Identical foreground masks are excluded from the query's gallery.

The five engine files remain byte-identical to the pilot. Their hashes are checked against the pilot protocol. The selector, scale bank, Savitzky–Golay settings, sampling step and endpoint margins are unchanged. `protocolo_piloto.json` and `ranking_piloto.csv` retain the pilot provenance. Original image archives are not included.

## Independent reproduction

On Windows, `02_ejecutar.bat` reuses the sibling pilot `.venv` when available and installs nothing. If needed, `01_instalar.bat` creates a local environment with the declared dependencies. From this directory, using an environment with those dependencies:

```powershell
python ranking_completo.py --data "D:\data\leaves.zip" --out results_ranking_new
```

Keep the input ZIP unchanged. The output directory must be new; there is no automatic resume. Outputs include ranking and class scores, summaries, the input audit, protocol and hashes, incremental query records, state and pilot-reproduction checks. The final archive is `resultados_leaves_ranking_completo.zip`.

## Validation and interpretation

Historical preparation checks covered syntax, engine hashes and nominal 75-images-per-class inventory selection without running the classifier. Installed dependency versions can differ; reusing the pilot environment was recommended. The original rough runtime estimate was about five minutes, dependent on the machine and leaf geometry, not a benchmark guarantee.

This extends evidence within one fixed gallery split; it does not measure variation across galleries. Three fragments from a leaf are dependent. Resolution associations do not establish causality. No localization or parameter optimization was added.
