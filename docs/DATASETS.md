# Dataset identity and preprocessing

Original dataset archives are obtained separately from their distributors. Re-encoding images or rebuilding a ZIP can change its hash even if its appearance is unchanged; the frozen runners intentionally check historical inputs. Do not bypass a failed hash check and label the result a reproduction of the archived run.

| Dataset | Original ZIP SHA-256 |
| --- | --- |
| MPEG-7 CE-Shape-1 | `47c47c76448760f6775e89c0f24f29da8fc8533d37a7123e425f97837b6cc116` |
| Swedish Leaves | `018f47024ba2355cf6ac89579553bddbf03de0dcb70d794adc537f9267d6aa37` |

MPEG-7 uses white foreground on black background. The historical `rat-09.gif` exception is inverted only when its bytes match SHA-256 `29a4555dc3dbfeb27558b1ba0ae25642186153d41553cb882441e0ce101ba102`. Foreground proportion is not a polarity heuristic.

Swedish Leaves uses dark foreground: grayscale <128 is leaf, inverted in memory for the historical extractor. No image resizing or extra smoothing is introduced. Names encode classes (`01_...bw.jpg` through `15_...bw.jpg`). Audits, image hashes, gallery/query manifests and phases are in the saved result folders.

The original image archives are omitted. Dataset-derived numerical geometry appears in NPZ files for reproducibility; rights to the original datasets are not transferred. Published dataset references should accompany reuse of those inputs. The package can reconstruct saved-result figures without obtaining the original images.
