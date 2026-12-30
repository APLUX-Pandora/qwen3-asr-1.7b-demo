# Model setup

## Device requirements

- A compatible Linux device with Aidlux LMS (`sudo lms check` returns true), drivers, DSP firmware and BSP/FastRPC support.
- Python 3.10–3.12 in the Demo environment (see [Install](../README.md#1-install)).
- The SDK includes its PNPU runtime libraries. Do not install separate NPU runtime libraries or set manual library paths.

## Targets

A single encrypted `.pnpu` model pair works across all supported SoCs below (not supported on QCS6490):

| SoC | Target folder |
| --- | --- |
| QCS8550 | `targets/pnpu` |
| QCS9075 | `targets/pnpu` |
| QCS8625 | `targets/pnpu` |
| QCS8275 | `targets/pnpu` |

## Download

The PNPU backend uses encrypted `.pnpu` packages verified at load time with live Aidlux LMS authorization (unencrypted or tampered packages are rejected).

| Variant | LM file | Audio encoder (`mmproj`) |
| --- | --- | --- |
| Q4_K_M | `targets/pnpu/Qwen3-ASR-1.7B-Q4_K_M.pnpu` | `targets/pnpu/mmproj-Qwen3-ASR-1.7B-Q8_0.pnpu` |

From the Demo root, in the activated environment, download the `Q4_K_M` LM and `Q8_0` audio encoder from `APLUX-Pandora/Qwen3-ASR-1.7B`:

```bash
hf download APLUX-Pandora/Qwen3-ASR-1.7B --local-dir models \
  --include "targets/pnpu/Qwen3-ASR-1.7B-Q4_K_M.pnpu" \
  --include "targets/pnpu/mmproj-Qwen3-ASR-1.7B-Q8_0.pnpu"
```

Run `hf auth login` first if the repository is private. `hf download` verifies each large file's checksum.

## Folder layout

After the download, `models/` looks like this:

```text
models/
└── targets/
    └── pnpu/
        ├── Qwen3-ASR-1.7B-Q4_K_M.pnpu
        └── mmproj-Qwen3-ASR-1.7B-Q8_0.pnpu
```

Pass the explicit file paths via `--model-file` and `--mmproj-file` in CLI and Web Demo, or `ASRModel.from_pretrained(model_file, mmproj_file=...)` in Python.

## Troubleshooting

| Message or symptom | What to do |
| --- | --- |
| `InputError: ... not a valid encrypted .pnpu package` | Download the encrypted `.pnpu` files from `APLUX-Pandora/Qwen3-ASR-1.7B` under `targets/pnpu/`. Unencrypted or modified files are rejected. |
| `BackendError` or LMS authorization error | Run `sudo lms check` and confirm it returns `true`. |
| `InputError: audio duration ... exceeds the 180.0 s limit` | For audio longer than 180 seconds, use native incremental streaming via `model.create_stream()` (see [examples/python/05_long_audio.py](../examples/python/05_long_audio.py)). |
| `UnsupportedFeatureError` when passing `hotwords` | Qwen3-ASR does not have a dedicated hotwords API; pass domain terms through `prompt=` instead. |
