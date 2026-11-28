# Gwen-TTS blocker

- Time: 2026-04-30T20:29:23
- Python: 3.12.13 (<project>/voice_projects/gwen-tts/.venv/bin/python)
- Platform: macOS-26.4.1-arm64-arm-64bit
- Torch: 2.11.0
- CUDA available: False
- MPS available: True
- Model: `g-group-ai-lab/gwen-tts-0.6B`
- Output target: `<project>/demo_voices/lab/gwen-binh-clone.wav`

## Error

```text
Traceback (most recent call last):
  File "<stdin>", line 91, in <module>
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/torch/utils/_contextlib.py", line 124, in decorate_context
    return func(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/qwen_tts/inference/qwen3_tts_model.py", line 603, in generate_voice_clone
    talker_codes_list, _ = self.model.generate(
                           ^^^^^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/torch/utils/_contextlib.py", line 124, in decorate_context
    return func(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/qwen_tts/core/models/modeling_qwen3_tts.py", line 2272, in generate
    talker_result = self.talker.generate(
                    ^^^^^^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/torch/utils/_contextlib.py", line 124, in decorate_context
    return func(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/transformers/generation/utils.py", line 2564, in generate
    result = decoding_method(
             ^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/transformers/generation/utils.py", line 2787, in _sample
    outputs = model_forward(**model_inputs, return_dict=True)
              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/torch/nn/modules/module.py", line 1779, in _wrapped_call_impl
    return self._call_impl(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/torch/nn/modules/module.py", line 1790, in _call_impl
    return forward_call(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/transformers/utils/generic.py", line 918, in wrapper
    output = func(self, *args, **kwargs)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/qwen_tts/core/models/modeling_qwen3_tts.py", line 1671, in forward
    predictor_result = self.code_predictor.generate(
                       ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/torch/utils/_contextlib.py", line 124, in decorate_context
    return func(*args, **kwargs)
           ^^^^^^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/transformers/generation/utils.py", line 2564, in generate
    result = decoding_method(
             ^^^^^^^^^^^^^^^^
  File "<project>/voice_projects/gwen-tts/.venv/lib/python3.12/site-packages/transformers/generation/utils.py", line 2829, in _sample
    next_tokens = torch.multinomial(probs, num_samples=1).squeeze(1)
                  ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
RuntimeError: probability tensor contains either `inf`, `nan` or element < 0
```

## Next step

Thu lai tren may co CUDA, hoac doi sang backend Qwen3-TTS/Gwen ho tro MPS/MLX neu co.
