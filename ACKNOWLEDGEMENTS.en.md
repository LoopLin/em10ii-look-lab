# Acknowledgements and Method References

> Quotation-volume audit (per source: lines quoted, licence, residual risk): [`docs/refs/PROVENANCE-AUDIT.md`](docs/refs/PROVENANCE-AUDIT.md).

This project builds on the work of several public reverse-engineering, emulation and camera-tooling projects. This page states **what we used**, **what we did not take**, and **what must not be carried across camera models**.

> Principle: we borrow methods, data structures, test discipline and product patterns. We do **not** copy third-party code, firmware, LUTs, photographs or long byte excerpts. Absolute addresses are never transplanted across camera models.
> This is not legal advice. If you reuse code from any project listed here, follow that project's own licence.
> This repository is distributed under GPL-3.0 (see `LICENSE`). Documentation is provided under CC BY 4.0. Apache-2.0 and MIT texts are included under `LICENSES/`.

## Same camera model (E-M10 Mark II / E120 / firmware 1.4)

### atx/fenykl

- Repository: <https://github.com/atx/fenykl> (commit `8c4052163aef8e23bbd625bba8a878eb1c0c311a`)
- What we used:
  - the one-shot loader plus on-card plugin model (`FENYKL.BIN` / `FENYKL.TST`), its boot gating, and the "delete the file to return to stock" recovery boundary;
  - the `plugin.toml` target/capability/body layout and the CPU0-only hook/slot permission model;
  - the R/B-swap idea of retargeting a colour-matrix pointer without a hook: compare-and-swap, interrupts disabled, uncached alias, restore, and owner-conflict rollback.
- What we actually verified: on 2026-12-01 we installed the loader on this project's E-M10 II 1.4 and ran a minimal hello plugin; `FENYKL.LOG` was written, and deleting the card-root plugin restored stock behaviour. No loader or plugin binary is distributed in this repository.
- What we did not take: no source code, loader, plugin code or binary was copied or redistributed; the experimental infrastructure was not imported into this repository.
- Licence: **MIT**, Copyright (c) 2026 Josef Gajdusek. The root `LICENSE` file was checked.

### Jakob-zett/olympus-film-recipes-lab (same model, firmware 1.4)

- Repository: <https://github.com/Jakob-zett/olympus-film-recipes-lab>
- What we used:
  - the `e120_lab/COLOR-AXES.md` analysis of the twelve 28-byte records: the native builder at `0x604B93D8` processes signed H/S/L at offsets `+12/+14/+16` and writes them to output offsets `+18/+20/+22`;
  - its documented limits: records 0 and 1 overlap a neighbouring table owner's long LUT transfer, record 11 has zero geometry, and the twelve PEN-F colour names cannot be carried over to the E120;
  - the `FILM-RECIPES.md` host model: Grainy Film I/II as the full recipe host, Muted as a look-only fallback, and the recipe fields with only one active at a time.
- What we actually used: these findings as a **static map and experimental criteria**. Our pointer-swap and single-record probes are independent implementations. No plugin source, LUT, recipe or photograph from that project was copied.
- Licence: the repository root currently returns 404 for `LICENSE`; the cited `COLOR-AXES.md` and `record_domains.py` files carry SPDX `MIT` identifiers. We treat the root licence as unresolved and only summarise factual findings. Confirm with the upstream author before reusing code.

### Meghnus/oly-truepic-harness

- Repository: <https://github.com/Meghnus/oly-truepic-harness>
- What we used: negative controls (a check must fail on an old package), lock-step dual runs, memory deltas, parallel lanes, and the principle that a realistic path simulation is better than hand-picking functions.
- What we did not take: no profiles, interpreter or test code was ported; we never treated "a public simulator ran on a Mark II" as real-camera evidence for this project.
- Licence: not verified in this repository; method reference only.

### meukmachine/em10_mk1

- Repository: <https://github.com/meukmachine/em10_mk1>
- What we used: a reference index for firmware containers, memory maps, RTOS tasks, USB/PTP, Wi-Fi APIs and myset data.
- What we did not take: no documents, tables or code were copied; Mark I addresses and layout were not carried over to the E120.
- Licence: not verified in this repository; reference index only.

## Same generation / other models (methods only)

### Meghnus/om10mi-mods

- Repository: <https://github.com/Meghnus/om10mi-mods>
- What we used:
  - the product pattern of placing HSL in a non-standard mode such as Color Creator;
  - the Color Wheel's twelve-sector HSL interaction (H/S/L −7..+7, live preview, saved recipes);
  - the approximate "matrix + tone curve" route for cameras without a 3D LUT stage.
- What we did not take:
  - no code, UI, menu index table, ART slot layout or Color Creator slot layout was copied;
  - its fourteen film looks are **Picture Mode slots**, not a switch inside Color Creator;
  - it does not prove that the E-M10 II standard modes have HSL; it shows HSL in Color Creator.
- Licence: not verified in this repository; product-pattern and method reference only.

### cmdada/em10-fw

- Repository: <https://github.com/cmdada/em10-fw>
- What we used:
  - **load padding**: regions filled with `0xFF` are not copied by `c_start`, so code written there is not present in RAM at runtime;
  - unaligned 32-bit loads fault on MN103, and a simulator that does not model this can produce "works offline, does not boot on hardware";
  - plugin-loader, simulator negative-control and recovery ideas.
- What we did not take: no code or Mark I address was copied; Mark I layout was not treated as E120 layout.
- Licence: GPL-3.0. No code from it is copied here (similarity audit: `docs/analysis/license-provenance.md`).

### fishcu/oly_fw_analysis (PEN-F precedent)

- Repository: <https://github.com/fishcu/oly_fw_analysis>
- What we used:
  - PEN-F's HSL placement and image-job structure;
  - the architectural observation that HSL can be an ordinary field in a standard job;
  - container/checksum checks, patch preflight and evidence grading.
- Code use: this repository's `tools/oly_container.py` is derived from that project's `tools/oly_container.py` and locally modified; it is distributed under Apache-2.0 (see `NOTICE`).
- What we did not take: no PEN-F addresses, job layout or HSL implementation was carried over; the E-M10 II has no identical COLOR job slot.
- Licence: Apache-2.0; the NOTICE and licence text are retained.

### cakelesscoder/caduceus-ep7 (E-P7 precedent)

- Repository: <https://github.com/cakelesscoder/caduceus-ep7>
- What we used:
  - the HSLFX / look-editor product pattern;
  - the `edits.json` idea of attaching expected stock bytes to every edit;
  - dead-zone registration, store audits, and acceptance across capture/preview/recording/compact paths;
  - crash logging to RAM and writing it to the card on the next boot.
- What we did not take: no HSLFX platform, EP7MOD protocol, grain recipe or address was copied.
- Licence: Apache-2.0; only summarised, no code copied.

### flatpanda/om-emu

- Repository: <https://github.com/flatpanda/om-emu>
- What we used: the multi-model JavaScript emulator, and its flow/UI/mode-dial support for checking whether execution reaches a given PC.
- What we did not take: HLE lab JPEGs were never treated as EXIF/ISP evidence, and zero hits were never treated as proof that a path does not exist.
- Licence: MIT; the simulator fork and Windows path fix retain the original copyright and licence.

## Style-fitting references (2026-12-02, local only)

### Fujifilm look cubes (`abpy/FujifilmCameraProfiles`)

- Repository: <https://github.com/abpy/FujifilmCameraProfiles>
- What we used: the **look tendencies** of 11 32³ `.cube` files (saturation, mid-tone slope, warmth) as local fitting targets.
- What we did not take: no `.cube` is present in this repository, and none of their values ship with this release.
- Licence: the repository has **no LICENSE file**; its README states the base is Adobe Camera Raw camera-matching profiles, so the files may be Adobe derivatives — treated as non-redistributable.

### Kodak Hald CLUT set

- What we used: the look tendencies of 9 Hald PNGs (4096² / 1728²), again as local comparison targets only.
- What we did not take: not redistributed, and no numeric table was extracted from them.
- Licence: **unattributed, no licence information** — treated as non-redistributable.

### Relation to our output

- What we publish is **our own measurement and code** (validation mean ΔE00 3.08, see `docs/color/EM102-LOOKS.md`), not the upstream files, and not enough to reconstruct them.
- If an upstream author objects to how they are referenced here, we will remove the corresponding material.

## Data and tools

### LibRaw

- Repository: <https://github.com/LibRaw/LibRaw>
- What we used: published camera colour-matrix values (factual data) as a starting point for fitting.
- What we did not take: no LibRaw code is distributed; published matrices are not treated as the only truth about the camera.
- Licence: LGPL-2.1 / CDDL-1.0; numeric values only, no code distribution.

### Olympus / OM Digital Solutions firmware

- Firmware copyright remains with its owner.
- This repository contains **no** official firmware, firmware image, official LUT or copyrighted asset. It contains only patch descriptions and self-made test images.
- Users must obtain firmware from official channels and accept the risk of flashing.

## What we did not take

- Any absolute address from another model (PEN-F, E-P7 or E-M10 Mark I);
- the E-P7 HSLFX platform, EP7MOD protocol or grain recipe;
- PEN-F COLOR job layout or HSL implementation;
- the E-M10 Mark I UI menu index, ART or Color Creator slot layout;
- fenykl loader/plugin source or binaries;
- Jakob-zett plugin source, its twelve recipes, LUTs or photographs;
- firmware, decoded output or long byte excerpts from any external repository;
- any photograph, personal path or device serial number.

## Trademarks

This project is not affiliated with, endorsed by or licensed by OM Digital Solutions, FUJIFILM or Eastman Kodak. Product names are used only for identification.
