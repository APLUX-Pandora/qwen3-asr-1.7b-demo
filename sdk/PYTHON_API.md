# Python API

`pandora_qwen3_asr` · Loads encrypted Qwen3-ASR-1.7B `.pnpu` model packages and transcribes speech on Qualcomm NPU (up to 180 s offline or unlimited native streaming).

## Quick start

```python
from pandora_qwen3_asr import ASRModel

with ASRModel.from_pretrained(
    "models/targets/pnpu/Qwen3-ASR-1.7B-Q4_K_M.pnpu",
    mmproj_file="models/targets/pnpu/mmproj-Qwen3-ASR-1.7B-Q8_0.pnpu",
) as model:
    result = model.transcribe("examples/assets/zh_short.wav")
    print(result.text, result.finish_reason)
```

## API overview

| Name | Signature | Returns | Purpose |
| --- | --- | --- | --- |
| `ASRModel.from_pretrained` | `(model_file, *, mmproj_file, async_init=True, load_threads=3, runtime=None)` | `ASRModel` | Load an encrypted `.pnpu` LM and audio encoder pair |
| `ASRModel.capabilities` | property | `dict[str, Any]` | Backend capabilities and effective load configuration (`backend`, `model_format`, `async_init`, `load_threads`, `streaming`, `max_audio_duration_s`) |
| `ASRModel.transcribe` | `(audio, *, sample_rate=None, language=None, prompt=None, hotwords=None, channel=None, max_new_tokens=None)` | `TranscriptionResult` | Transcribe one audio clip (<= 180 s) |
| `ASRModel.transcribe_batch` | `(audios, *, sample_rate=None, language=None, prompt=None, hotwords=None, channel=None, max_new_tokens=None)` | `list[TranscriptionResult]` | Sequential convenience API: transcribe 1–8 audio clips (<= 180 s each) one by one in the same session and return results in input order (does not increase throughput) |
| `ASRModel.transcribe_stream` | `(audio, *, sample_rate=None, language=None, prompt=None, hotwords=None, channel=None, max_new_tokens=None)` | `TranscriptionStream` | Stream decoded text incrementally for one audio clip (<= 180 s) |
| `ASRModel.create_stream` | `(*, sample_rate=16000, language=None, prompt=None, channel=None, chunk_size_sec=2.0, unfixed_chunk_num=2, unfixed_token_num=5)` | `ASRStream` | Create a native incremental streaming session (8 s audio window cache, LM prefix locking, automatic safe rollover) |
| `ASRStream.feed` | `(pcm)` | `StreamUpdate` | Feed floating-point PCM chunks with continuous polyphase resampling and receive incremental updates |
| `ASRStream.finish` | `()` | `TranscriptionResult` | Flush trailing audio and return the final `TranscriptionResult` |
| `ASRStream.close` | `()` | `None` | Release native streaming session resources; safe to call twice |
| `ASRModel.close` | `()` | `None` | Release the model; safe to call twice |
| `TranscriptionStream.close` | `()` | `None` | Cancel in-flight decoding and release stream resources |
| `TranscriptionStream.result` | property | `TranscriptionResult \| None` | Final result after normal stream completion |
| `MAX_BATCH_SIZE` | `int` | `8` | Maximum number of audio clips per `transcribe_batch()` call |
| `SUPPORTED_LANGUAGES` | `tuple[str, ...]` | 8 language names | Supported language names accepted by `language=`: `"Chinese"`, `"English"`, `"Cantonese"`, `"Japanese"`, `"Korean"`, `"French"`, `"German"`, `"Spanish"` |
| `__version__` | `str` | Package version | Public SDK version string |

## Parameters

### `ASRModel.from_pretrained`

| Parameter | Type | Default | Range / unit | Meaning |
| --- | --- | --- | --- | --- |
| `model_file` | `str \| PathLike[str]` | required | Existing `.pnpu` file | Path to encrypted `.pnpu` LM weights. Unencrypted or tampered packages raise `InputError` |
| `mmproj_file` | `str \| PathLike[str]` | required | Existing `.pnpu` file | Path to encrypted `.pnpu` audio encoder weights. Unencrypted or tampered packages raise `InputError` |
| `async_init` | `bool` | `True` | `True` / `False` | Enable parallel PNPU session initialization and decryption (`False` forces serial init) |
| `load_threads` | `int` | `3` | Positive integer | Thread count for parallel PNPU initialization |
| `runtime` | `Runtime \| None` | `None` | `Runtime` | Optional hardware settings; `None` applies the SDK defaults (see [Runtime](RUNTIME_API.md)). Passing an unsupported runtime configuration raises `UnsupportedFeatureError` |

Internal PNPU settings (`context_length = 4096` tokens, dynamically checked for up to 180 s offline audio with automatic streaming rollover, and `kv_cache_type = "q8_0"`, resolved from `"auto"`) are managed automatically by the SDK and are not exposed as `from_pretrained` arguments.

### `transcribe`, `transcribe_batch`, and `transcribe_stream`

| Parameter | Type | Default | Range / unit | Meaning |
| --- | --- | --- | --- | --- |
| `audio` / `audios` | `str \| PathLike[str] \| bytes \| bytearray \| numpy.ndarray` (or sequence of 1–8 items for `transcribe_batch`) | required | <= 180 s | Audio file path, encoded audio bytes, or 1D/2D `float32` PCM array; clips exceeding 180 s or the `n_ctx` token budget raise `InputError` |
| `sample_rate` | `int \| Sequence[int \| None] \| None` | `None` | Positive integer (Hz) | Required when an item is a `numpy.ndarray`; must be `None` for file paths or encoded bytes. `transcribe_batch` accepts either a single value or a per-item sequence |
| `language` | `str \| None` | `None` | `None`, `"auto"`, or one of [Supported languages](#supported-languages) | `None` or `"auto"` (case-insensitive) enables automatic language detection (Auto mode); passing one of the 8 supported language names or their ISO language codes (case-insensitive, e.g., `"Chinese"` or `"zh"`) forces that language. Empty strings and unsupported values raise `InputError` |
| `prompt` | `str \| None` | `None` | UTF-8 text | Optional system context (such as proper nouns or domain terms) to guide recognition; guidance is best-effort and not guaranteed |
| `hotwords` | `Any` | `None` | `None` or empty | Not supported by Qwen3-ASR; passing any non-empty value raises `UnsupportedFeatureError` (use `prompt=` instead) |
| `channel` | `int \| None` | `None` | `>= 0` | Channel index for multi-channel audio; `None` downmixes 2-channel stereo to mono and rejects inputs with more than 2 channels |
| `max_new_tokens` | `int \| None` | `None` | Positive integer | Maximum tokens to decode; `None` uses the model's default limit |

### `ASRModel.create_stream`

| Parameter | Type | Default | Range / unit | Meaning |
| --- | --- | --- | --- | --- |
| `sample_rate` | `int` | `16000` | `8000`–`192000` Hz | Input PCM sample rate; non-16 kHz audio is resampled continuously across chunks |
| `language` | `str \| None` | `None` | `None`, `"auto"`, or one of [Supported languages](#supported-languages) | Automatic detection (`None` / `"auto"`) or forced language name / ISO code |
| `prompt` | `str \| None` | `None` | UTF-8 text | Optional system context prompt |
| `channel` | `int \| None` | `None` | `>= 0` or `None` | Multi-channel selector (`None` averages 2-channel stereo, rejects >2 channels) |
| `chunk_size_sec` | `float` | `2.0` | `> 0` s | Minimum accumulated audio interval before triggering an incremental decode step |
| `unfixed_chunk_num` | `int` | `2` | `>= 0` | Cold-start chunks decoded freely before LM prefix locking activates |
| `unfixed_token_num` | `int` | `5` | `>= 0` | Trailing tokens kept unfixed for rollback stabilization on each step |

### Supported languages

Pass `language=None` (default) or `language="auto"` for automatic language detection (Auto mode), or pass one of the 8 verified language names or corresponding ISO language codes below (case-insensitive; canonical names are exposed as `SUPPORTED_LANGUAGES`):

| Value (`language`) | ISO code | Mode / Language |
| --- | --- | --- |
| `None` (default) / `"auto"` | — | Automatic language detection (Auto mode) |
| `"Chinese"` | `"zh"` | Chinese (Mandarin) |
| `"English"` | `"en"` | English |
| `"Cantonese"` | `"yue"` | Cantonese |
| `"Japanese"` | `"ja"` | Japanese |
| `"Korean"` | `"ko"` | Korean |
| `"French"` | `"fr"` | French |
| `"German"` | `"de"` | German |
| `"Spanish"` | `"es"` | Spanish |

## Results and cleanup

### `TranscriptionResult`

| Field | Type | Meaning |
| --- | --- | --- |
| `text` | `str` | Transcribed text (empty string for silent or non-speech input) |
| `language` | `str \| None` | Detected or forced language name (`None` if none detected) |
| `duration_s` | `float` | Input audio duration in seconds |
| `finish_reason` | `str` | `"stop"` on normal completion, `"length"` if `max_new_tokens` was reached |
| `is_complete` | `bool` (property) | Read-only derived property: `True` when `finish_reason == "stop"`, `False` otherwise |

### `StreamUpdate`

| Field | Type | Meaning |
| --- | --- | --- |
| `delta` | `str` | Newly decoded or revised text fragment |
| `text` | `str` | Full accumulated transcript so far |
| `language` | `str \| None` | Detected or forced language name (`None` if not yet detected) |
| `committed_text` | `str` | Permanently committed prefix (locked tokens and prior rollover segments; `""` for `transcribe_stream()`) |
| `is_final` | `bool` | `True` for final stream output, `False` for intermediate updates |

### Errors

| Exception | When |
| --- | --- |
| `ASRError` | Base class for all SDK errors |
| `InputError` (`InvalidInputError`) | Invalid audio, missing or unexpected `sample_rate`, audio exceeding 180 s, unsupported `language`, invalid option types/ranges, or unencrypted/tampered `.pnpu` packages |
| `UnsupportedFeatureError` | Non-empty `hotwords` or unsupported runtime options |
| `ModelLoadError` | Missing model files or NPU initialization failure |
| `BackendError` | Native PNPU execution error |
| `ClosedModelError` | Calling `transcribe`, `transcribe_batch`, `transcribe_stream`, or `create_stream` after `close()` |

### Lifecycle

Use `ASRModel` as a context manager (`with ASRModel.from_pretrained(...) as model:`) or call `model.close()` when finished. Calling `close()` more than once is safe; calling `transcribe`, `transcribe_batch`, `transcribe_stream`, or `create_stream` after `close()` raises `ClosedModelError`. Returned `TranscriptionResult` and `StreamUpdate` objects are immutable and independent of subsequent calls.

`transcribe_batch` provides a sequential convenience API: it validates all inputs up front (failing the whole call if any clip is invalid) and then runs each clip one by one in the same session, reusing loaded weights. It does not perform parallel batched execution or increase throughput over calling `transcribe` in a loop.

`transcribe_stream` runs decoded-text streaming: the full clip (<= 180 s) is encoded first, then decoded text deltas are yielded as tokens are generated (it is not live microphone streaming). Always use `with model.transcribe_stream(...) as stream:` or call `stream.close()` so early exit cancels decoding cleanly before the next request:

```python
with model.transcribe_stream("examples/assets/zh_short.wav") as stream:
    for update in stream:
        print(update.delta, end="", flush=True)
    result = stream.result
```

## Advanced

`transcribe()` accepts offline clips up to 180 seconds directly, and `create_stream()` supports arbitrarily long audio or continuous live microphone streams via 8-second audio window caching, LM prefix locking, and automatic safe KV rollover:

```python
with model.create_stream(sample_rate=16000, chunk_size_sec=2.0) as stream:
    for chunk in pcm_chunks:
        update = stream.feed(chunk)
        if update.delta:
            print(update.delta, end="", flush=True)
    result = stream.finish()
```

For CPU affinity, performance modes, and NPU device selection, see [Runtime](RUNTIME_API.md).
