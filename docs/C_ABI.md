# C ABI

`sdk/include/pandora_qwen3_asr.h` · `sdk/lib/libpandora_qwen3_asr.so` · Loads encrypted Qwen3-ASR-1.7B `.pnpu` model packages and transcribes speech on Qualcomm NPU (up to 180 s offline or unlimited native streaming).

## Build and link

First install the Runtime wheel and SDK in your active environment (see [SDK installation](../sdk/README.md#install)).

From the Demo root, compile against the shipped header and single-library PNPU runtime:

```bash
runtime_dir=$(python -c "import pathlib,pandora_runtime; print(pathlib.Path(pandora_runtime.__file__).parent)")
cc -std=c99 -I sdk/include your_app.c -L sdk/lib -L"$runtime_dir" -Wl,--no-as-needed -l:libpandora_runtime.so.5 -Wl,--as-needed -Wl,-rpath,"$runtime_dir" -l pandora_qwen3_asr -Wl,-rpath,'$ORIGIN/sdk/lib' -o your_app
```

`libpandora_qwen3_asr.so` statically merges the PNPU host engine and locates the shipped DSP runtime libraries under `sdk/lib/pnpu/`.

## Lifecycle

```text
pq3asr_create_ex -> pq3asr_transcribe / pq3asr_transcribe_batch / pq3asr_transcribe_stream -> pq3asr_result_free -> pq3asr_destroy
pq3asr_create_ex -> pq3asr_stream_create -> pq3asr_stream_feed (repeat, pq3asr_stream_update_free) -> pq3asr_stream_finish (pq3asr_result_free) -> pq3asr_stream_destroy
```

If `pq3asr_create_ex` fails, `out_model` is set to `NULL`; release `out_err` with `pq3asr_error_free`. After a failed or cancelled `pq3asr_transcribe` or `pq3asr_transcribe_stream`, release `out_result` and `out_err` before retrying; the model handle remains valid for subsequent requests. For `pq3asr_transcribe_batch`, pass a caller-allocated array of `num_inputs` `pq3asr_result_t` entries as `out_results`: on `PQ3ASR_OK`, call `pq3asr_result_free` on each element; on error, no element needs freeing (release only `out_err`), and the model handle remains valid.

## Functions

| Function | Purpose | Returns |
| --- | --- | --- |
| `pq3asr_version()` | Return the SDK version string (`PQ3ASR_VERSION`) | `const char*` |
| `pq3asr_default_options()` | Return a zero-initialized `pq3asr_options_t` with default values | `pq3asr_options_t` |
| `pq3asr_default_load_options()` | Return default `pq3asr_load_options_t` (`async_init=1`, `load_threads=3`) | `pq3asr_load_options_t` |
| `pq3asr_default_stream_options()` | Return default `pq3asr_stream_options_t` (`sample_rate=16000`, `chunk_size_sec=2.0`, `unfixed_chunk_num=2`, `unfixed_token_num=5`) | `pq3asr_stream_options_t` |
| `pq3asr_create_ex(load_opts, runtime, out_model, out_err)` | Load an encrypted `.pnpu` model pair (`model_file` + `mmproj_file`) with optional `pandora_runtime_t*` (`NULL` uses defaults) | `pq3asr_status_t` |
| `pq3asr_destroy(model)` | Destroy a model handle (`NULL` is a no-op) | `void` |
| `pq3asr_transcribe(model, pcm, num_frames, sample_rate, num_channels, opts, out_result, out_err)` | Transcribe interleaved `float32` PCM audio (<= 180 s) | `pq3asr_status_t` |
| `pq3asr_transcribe_batch(model, inputs, num_inputs, opts, out_results, out_err)` | Sequential convenience API: transcribe 1–`PQ3ASR_MAX_BATCH_SIZE` (8) `pq3asr_audio_input_t` clips (<= 180 s each) one by one in the same session (does not increase throughput); `opts` applies to every item; fails the whole batch if any item is invalid | `pq3asr_status_t` |
| `pq3asr_transcribe_stream(model, pcm, num_frames, sample_rate, num_channels, opts, cb, user_data, out_result, out_err)` | Transcribe with incremental decoded-text callback (`cb` returns `0` to continue, non-zero to cancel) | `pq3asr_status_t` |
| `pq3asr_transcribe_file(model, audio_path, opts, out_result, out_err)` | Decode an audio file and transcribe it in one call | `pq3asr_status_t` |
| `pq3asr_transcribe_file_stream(model, audio_path, opts, cb, user_data, out_result, out_err)` | Decode an audio file and stream decoded text incrementally | `pq3asr_status_t` |
| `pq3asr_load_audio_file(audio_path, out_pcm, out_num_frames, out_sample_rate, out_err)` | Decode and resample an audio file to mono 16 kHz `float32` PCM (free with `pq3asr_audio_free`) | `pq3asr_status_t` |
| `pq3asr_load_audio_bytes(data, data_size, out_pcm, out_num_frames, out_sample_rate, out_err)` | Decode and resample encoded audio bytes to mono 16 kHz `float32` PCM (free with `pq3asr_audio_free`) | `pq3asr_status_t` |
| `pq3asr_model_decode_audio_file(model, audio_path, out_pcm, out_num_frames, out_sample_rate, out_num_channels, out_err)` | Decode an audio file preserving channels using the model's audio CPU affinity (free with `pq3asr_audio_free`) | `pq3asr_status_t` |
| `pq3asr_model_decode_audio_bytes(model, data, data_size, out_pcm, out_num_frames, out_sample_rate, out_num_channels, out_err)` | Decode encoded audio bytes preserving channels using the model's audio CPU affinity (free with `pq3asr_audio_free`) | `pq3asr_status_t` |
| `pq3asr_audio_free(pcm)` | Free PCM buffer returned by audio helper functions | `void` |
| `pq3asr_supported_languages(out_count)` | Return static array of the supported language names | `const char* const*` |
| `pq3asr_stream_create(model, opts, out_stream, out_err)` | Create a native incremental streaming session | `pq3asr_status_t` |
| `pq3asr_stream_feed(stream, pcm, num_frames, num_channels, out_update, out_err)` | Feed `float32` PCM frames into a streaming session and receive an incremental `pq3asr_stream_update_t` | `pq3asr_status_t` |
| `pq3asr_stream_finish(stream, out_result, out_err)` | Flush trailing audio and return the final `pq3asr_result_t` | `pq3asr_status_t` |
| `pq3asr_stream_destroy(stream)` | Destroy a streaming session handle (`NULL` is a no-op) | `void` |
| `pq3asr_stream_update_free(update)` | Free strings allocated inside `pq3asr_stream_update_t` | `void` |
| `pq3asr_result_free(result)` | Free strings allocated inside `pq3asr_result_t` | `void` |
| `pq3asr_error_free(err)` | Free the message string inside `pq3asr_error_t` | `void` |

## Error codes

| Code | Meaning | What the caller should do |
| --- | --- | --- |
| `PQ3ASR_OK` | Success | Read `out_result` (or each element of `out_results`), then call `pq3asr_result_free` on each |
| `PQ3ASR_ERR_INVALID_ARG` | Invalid pointer, option, sample rate, channel, language, or invalid/unencrypted/tampered `.pnpu` package | Fix inputs and free `out_err` |
| `PQ3ASR_ERR_UNSUPPORTED` | Unsupported feature or runtime setting requested | Remove unsupported setting and free `out_err` |
| `PQ3ASR_ERR_AUDIO_TOO_LONG` | Audio exceeds the 180 s offline limit | Split audio or use `pq3asr_stream_create` and free `out_err` |
| `PQ3ASR_ERR_MODEL_LOAD` | Missing model files or NPU initialization failure | Verify model files and device activation, then free `out_err` |
| `PQ3ASR_ERR_BACKEND` | PNPU backend execution failure | Check device activation (`sudo lms check`), then free `out_err` |
| `PQ3ASR_ERR_CANCELLED` | Stream callback returned non-zero | Free `out_result` and `out_err`; model remains usable |
| `PQ3ASR_ERR_INTERNAL` | Unexpected internal or allocation error | Free `out_err` and abort or recreate the handle |

## Threads and ownership

Input buffers (`pcm`, `inputs[i].pcm`, `opts->language`, `opts->prompt`) are borrowed only for the duration of the call; in `pq3asr_transcribe_batch`, `opts` applies to every item in `inputs`. Output strings in `pq3asr_result_t` (`text`, `language`, `finish_reason`: `"stop"`, `"length"`, or `"cancelled"`) and `pq3asr_error_t` (`message`) are owned by the caller and must be freed with `pq3asr_result_free` and `pq3asr_error_free`. For `pq3asr_transcribe_batch`, `out_results` must be a caller-allocated array of `num_inputs` `pq3asr_result_t` entries: on `PQ3ASR_OK`, call `pq3asr_result_free(&out_results[i])` for each `i` in `0 .. num_inputs - 1`; on error, the library frees any partial allocations so no element of `out_results` needs freeing (free only `out_err`). Strings returned by `pq3asr_version` and `pq3asr_supported_languages` have static lifetime and must not be freed.

Do not call `pq3asr_transcribe`, `pq3asr_transcribe_batch`, `pq3asr_transcribe_stream`, and `pq3asr_destroy` concurrently on the same `pq3asr_model_t*` handle without external synchronization. The stream callback runs synchronously on the calling thread's worker context; do not re-enter the model handle from inside the callback.

## Example

```c
#include <stdio.h>
#include "pandora_qwen3_asr.h"

int main(void) {
  printf("SDK version: %s\n", pq3asr_version());
  pq3asr_load_options_t load_opts = pq3asr_default_load_options();
  load_opts.model_file = "models/targets/pnpu/Qwen3-ASR-1.7B-Q4_K_M.pnpu";
  load_opts.mmproj_file = "models/targets/pnpu/mmproj-Qwen3-ASR-1.7B-Q8_0.pnpu";
  load_opts.async_init = 1;
  load_opts.load_threads = 3;

  pq3asr_model_t* model = NULL;
  pq3asr_error_t err = {0};
  if (pq3asr_create_ex(&load_opts, NULL, &model, &err) != PQ3ASR_OK) {
    fprintf(stderr, "load failed: %s\n", err.message ? err.message : "unknown");
    pq3asr_error_free(&err);
    return 1;
  }
  pq3asr_destroy(model);
  return 0;
}
```
