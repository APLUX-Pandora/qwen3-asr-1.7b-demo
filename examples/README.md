# Examples

## Overview

| Example | What it shows |
| --- | --- |
| [python/01_transcribe_file.py](python/01_transcribe_file.py) | Single-clip transcription (<= 180 s) with one-shot or incremental decoded-text streaming (`--stream`) |
| [python/02_transcribe_batch.py](python/02_transcribe_batch.py) | Sequential multi-clip transcription (up to 8 clips) via `transcribe_batch()`, returning results in input order |
| [python/03_multilingual.py](python/03_multilingual.py) | Automatic language detection across Chinese, English, Japanese, and Cantonese, plus forced language transcription |
| [python/04_context_prompt.py](python/04_context_prompt.py) | Guiding proper-noun recognition with `prompt=` (instead of `hotwords`, which Qwen3-ASR does not support) |
| [python/05_long_audio.py](python/05_long_audio.py) | Native incremental streaming of arbitrarily long audio via `create_stream()` (8 s window cache + LM prefix lock + auto rollover) |
| [python/06_transcribe_realtime.py](python/06_transcribe_realtime.py) | Simulated realtime continuous streaming via `create_stream()` without hard 8 s window cuts |

Sample audio sources and open licenses are documented in [assets/ATTRIBUTION.md](assets/ATTRIBUTION.md).

## Before you run

Complete [Install](../README.md#1-install) and [Get the model](../README.md#2-get-the-model). Run every command from the Demo root in the activated environment. Stop the Web Demo first; examples and the Web Demo share the NPU.

All scripts accept `--model-file` (default `models/targets/pnpu/Qwen3-ASR-1.7B-Q4_K_M.pnpu`), `--mmproj-file` (default `models/targets/pnpu/mmproj-Qwen3-ASR-1.7B-Q8_0.pnpu`), `--load-threads 3`, and `--no-async-init`.

## Python examples

### 01_transcribe_file.py

Transcribe a single audio clip (<= 180 s) in one-shot mode, or switch to incremental decoded-text output with `--stream`.

```bash
python examples/python/01_transcribe_file.py
```

| Option | Default | Purpose |
| --- | --- | --- |
| `--model-file` | `models/targets/pnpu/Qwen3-ASR-1.7B-Q4_K_M.pnpu` | Encrypted `.pnpu` LM model file |
| `--mmproj-file` | `models/targets/pnpu/mmproj-Qwen3-ASR-1.7B-Q8_0.pnpu` | Encrypted `.pnpu` audio encoder file |
| `--audio` | `examples/assets/zh_short.wav` | Input audio file (<= 180 s) |
| `--stream` | off | Print decoded text incrementally via `transcribe_stream()` |
| `--language` | `None` (`auto`) | Omit or pass `auto` for automatic language detection; or pass one of the 8 [supported languages](#supported-languages) (name or ISO code) |

Output (one-shot):

```text
Language: Chinese
Duration: 4.20s
Text:     甚至出现交易几乎停滞的情况。
```

Output (`--stream`):

```bash
python examples/python/01_transcribe_file.py --stream
```

```text
Streaming decoded text: 甚至出现交易几乎停滞的情况。
Language: Chinese
Duration: 4.20s
```

### 02_transcribe_batch.py

Transcribe multiple audio clips (up to 8, <= 180 s each) in a single `transcribe_batch()` call and print each result in input order. `transcribe_batch()` is a sequential convenience API that validates all inputs up front and runs each clip one by one in the same session; it does not increase throughput over calling `transcribe()` in a loop.

```bash
python examples/python/02_transcribe_batch.py
```

| Option | Default | Purpose |
| --- | --- | --- |
| `--audio` | `zh_short.wav en_short.wav ja_short.wav yue_short.wav` | One or more input audio files (<= 180 s each, up to 8) |
| `--language` | `None` | Optional forced language name or ISO code for the batch |

Output:

```text
Batch size: 4
[1] zh_short.wav (Chinese, 4.20s): 甚至出现交易几乎停滞的情况。
[2] en_short.wav (English, 11.00s): And so, my fellow Americans, ask not what your country can do for you; ask what you can do for your country.
[3] ja_short.wav (Japanese, 7.20s): うちの中学は弁当制で持って行けない場合は五十円の学校販売のパンを買う。
[4] yue_short.wav (Cantonese, 5.15s): 呢幾個字都表達唔到我想講嘅意思。
```

### 03_multilingual.py

Demonstrate automatic language detection (`language=None`) on Chinese, English, Japanese, and Cantonese clips, followed by forced language transcription (`language="English"`).

```bash
python examples/python/03_multilingual.py
```

Output:

```text
=== 1. Automatic language detection (language=None) ===
[Chinese] detected='Chinese' (4.20s)
  甚至出现交易几乎停滞的情况。
[English] detected='English' (11.00s)
  And so, my fellow Americans, ask not what your country can do for you; ask what you can do for your country.
[Japanese] detected='Japanese' (7.20s)
  うちの中学は弁当制で持って行けない場合は五十円の学校販売のパンを買う。
[Cantonese] detected='Cantonese' (5.15s)
  呢幾個字都表達唔到我想講嘅意思。

=== 2. Forced language (language='English') ===
[English] forced='English' (11.00s)
  And so, my fellow Americans, ask not what your country can do for you; ask what you can do for your country.
```

### 04_context_prompt.py

Compare transcription with and without a system context prompt (`prompt=`) on audio containing a proper noun. Qwen3-ASR does not provide a dedicated `hotwords` API; passing proper nouns or domain vocabulary via `prompt=` guides recognition.

```bash
python examples/python/04_context_prompt.py
```

| Option | Default | Purpose |
| --- | --- | --- |
| `--audio` | `examples/assets/prompt_terms.wav` | Audio containing proper nouns or domain terms |
| `--prompt` | `"Hester Prynne"` | Context prompt text |

Output:

```text
=== Without prompt ===
Language: English
Text:     Yet these thoughts affected Hester Prynne less with hope than apprehension.

=== With prompt ('Hester Prynne') ===
Language: English
Text:     Yet these thoughts affected Hester Prynne less with hope than apprehension.
```

### 05_long_audio.py

Stream an arbitrarily long WAV file into `ASRModel.create_stream()` in fixed-size chunks. The PNPU backend caches every completed 8-second audio window, locks stable prefix tokens in the LM KV cache, and rolls over automatically before reaching `n_ctx=4096`.

```bash
python examples/python/05_long_audio.py
```

| Option | Default | Purpose |
| --- | --- | --- |
| `--audio` | `examples/assets/long_audio.wav` | Long audio file (any length) |
| `--chunk-size-sec` | `2.0` | Chunk duration in seconds fed to `create_stream()` |
| `--language` | `None` | Optional forced language name or ISO code |

### 06_transcribe_realtime.py

Simulate realtime continuous streaming by feeding chunks at playback speed into `ASRModel.create_stream()`.

```bash
python examples/python/06_transcribe_realtime.py
```

| Option | Default | Purpose |
| --- | --- | --- |
| `--audio` | `examples/assets/long_audio.wav` | Input audio file |
| `--language` | `None` | Optional forced language name or ISO code |
| `--chunk-size-sec` | `2.0` | Streaming decode interval in seconds |
| `--unfixed-chunk-num` | `2` | Cold-start chunks before prefix locking begins |
| `--unfixed-token-num` | `5` | Trailing tokens kept unfixed for rollback stabilization |
| `--speed` | `1.0` | Playback pacing multiplier (`1.0` = realtime, `0` = no sleep) |

## Reference

### Supported languages

All Python examples default to automatic language detection (**Auto mode**, equivalent to omitting `--language`, passing `--language auto`, or calling `language=None` / `language="auto"` in Python). To force a specific language, pass one of the 8 verified language names or corresponding ISO language codes below (case-insensitive):

| Value (`--language` / `language=`) | ISO code | Mode / Language |
| --- | --- | --- |
| *(omitted)* / `auto` (`None` / `"auto"`) | — | Automatic language detection (Auto mode) |
| `Chinese` | `zh` | Chinese (Mandarin) |
| `English` | `en` | English |
| `Cantonese` | `yue` | Cantonese |
| `Japanese` | `ja` | Japanese |
| `Korean` | `ko` | Korean |
| `French` | `fr` | French |
| `German` | `de` | German |
| `Spanish` | `es` | Spanish |

[Python API](../sdk/PYTHON_API.md) · [Runtime](../sdk/RUNTIME_API.md).
