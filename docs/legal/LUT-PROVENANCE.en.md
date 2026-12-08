# LUT provenance and distribution stance (2026-12-02)

Every "reference look" used in this project was used **on one local machine only**. None of it is redistributed.

| Source | Form | License status | How we used it | What we ship |
|---|---|---|---|---|
| `abpy/FujifilmCameraProfiles` (GitHub) | 11 32³ `.cube` files | **No LICENSE file**; the README states the base is Adobe Camera Raw camera-matching profiles, so they may be Adobe derivatives | decoded locally as a fitting reference | nothing |
| A set of Kodak Hald CLUT PNGs | 9 PNGs (4096², 1728²) | **unattributed, no license information** | same | nothing |
| `jakob/...` (same-model lab notes) | notes and probe records | no repository-level license | read as a method reference, cited as research material | quoted excerpts only |

What we do publish: the fitting code (GPL-3.0) and our own error numbers ([`EM102-LOOKS.md`](../color/EM102-LOOKS.md), validation mean ΔE00 3.08) — not the upstream files, and not enough to reconstruct them.
