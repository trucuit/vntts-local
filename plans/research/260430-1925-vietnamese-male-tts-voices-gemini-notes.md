MCP issues detected. Run /mcp list for status.I will research and compare natural Vietnamese male TTS options for local macOS deployment, focusing on the specified models and their feasibility for your project.

I will now perform a targeted search for specific Vietnamese male voice models, installation details for macOS (MPS), and license terms for the top contenders to provide a more actionable recommendation.

I will now examine the project's current implementation of VieNeu to better understand how to integrate or replace it with the recommended alternatives.

I will now read `vieneu_runner.py` and `core.py` to analyze the current usage of VieNeu and identify opportunities for enhancement.

I will search for a naturalness comparison of Vietnamese male TTS models and look for any newer, highly-rated models on Hugging Face that might surpass the current options.

I will now read the `README.md` to check for any existing notes or instructions regarding the "natural" voices and their optimization.

I will list the contents of the `demo_voices/` directory to see if there are any high-quality reference audio files that could be used to improve the TTS naturalness.

Based on my research and analysis of your current `vntts-local` project, here is a comparison of natural Vietnamese male TTS options for local macOS (Apple Silicon) deployment.

### 1. Comparison of Top Alternatives

| Model | Best For | Male Naturalness | macOS Performance | Install Complexity | Licensing |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **VieNeu-TTS** (Current) | **Authentic Native Feel** | ⭐⭐⭐⭐⭐ | **High** (Metal/MPS) | Low | Apache 2.0 |
| **F5-TTS (MLX)** | **Expressive Cloning** | ⭐⭐⭐⭐⭐ | **Highest** (Native MLX) | Medium | CC-BY-NC |
| **Fish Speech** | **Commercial Use** | ⭐⭐⭐⭐ | Good (MPS/CPU) | Medium | Apache 2.0 |
| **XTTS-v2** | **Stable Narration** | ⭐⭐⭐ | Moderate (Heavy CPU) | Low | CPML (Non-com) |
| **MeloTTS** | **Speed/Low Latency** | ⭐⭐⭐ | **Fastest** (CPU) | Very Low | MIT |

---

### 2. Detailed Breakdown

#### **VieNeu-TTS (Top Native Choice)**
Since your project already uses this, the most effective way to increase "naturalness" is to use **Reference Voice Cloning** instead of default presets.
*   **Strengths:** Specifically trained on ~1000h of Vietnamese; understands the 6 tones and North/South prosody better than any multilingual model.
*   **Male Voices:** Includes excellent native samples like **Bình (North)** and **Vĩnh (South)**.
*   **Pro Tip:** Your `demo_voices/` folder contains high-quality samples. You can point `vieneu` to use these as references for even better results than the built-in presets.

#### **F5-TTS (Best for Professional Cloning)**
This is a "flow-matching" model that avoids the robotic "metallic" artifacts of older TTS.
*   **Naturalness:** Extremely human-like prosody. It captures breathing and emotional nuances.
*   **macOS optimization:** Use the **MLX** version ([f5-tts-mlx](https://github.com/lucasnewman/f5-tts-mlx)) which is optimized for Apple Silicon and runs significantly faster than the PyTorch version.
*   **Model:** Use fine-tuned Vietnamese weights from Hugging Face (e.g., [thanhtantran/F5-TTS-Vietnamese-1000h](https://huggingface.co/thanhtantran/F5-TTS-Vietnamese-1000h)).

#### **Fish Speech (The Commercial Alternative)**
A massive multilingual model that handles Vietnamese surprisingly well via its "no-phoneme" architecture.
*   **Naturalness:** Very high audio fidelity.
*   **License:** Apache 2.0 makes it the best choice if you plan to use this in a commercial product.
*   **macOS:** Supports MPS; requires ~4GB VRAM/RAM.

#### **MeloTTS (The Speed Champion)**
If your priority is real-time interaction (e.g., a chatbot) over deep emotional naturalness.
*   **Naturalness:** Clean and clear, but can sound slightly "flat" compared to F5 or VieNeu.
*   **Performance:** Almost instant on any Mac.

---

### 3. Actionable Recommendations for your Project

1.  **Immediate Enhancement (VieNeu):** 
    Modify your `vieneu_runner.py` to allow custom reference paths. Your current code maps `male` to a built-in sample. You can achieve significantly better "male naturalness" by feeding it a high-quality 10-second `.wav` of a natural male speaker (like the ones in your `demo_voices/` folder).
    ```python
    # Example of using a custom reference
    audio = tts.infer(text="Xin chào", voice=tts.encode_reference("demo_voices/male-natural-binh.wav"))
    ```

2.  **Next-Step Upgrade (F5-TTS-MLX):**
    If VieNeu's "Bình" still sounds too robotic for your needs, install `f5-tts-mlx`. It is the current state-of-the-art for local macOS voice cloning.
    *   **Install:** `pip install f5-tts-mlx`
    *   **Weights:** Download the Vietnamese fine-tune from Hugging Face.

3.  **Experimental (CosyVoice):**
    Keep an eye on **CosyVoice 3.0**. While its Vietnamese is currently "zero-shot" (cloned from English/Chinese), the base audio quality is industry-leading. However, installation is complex (requires specific Conda envs and large model weights).

### Citations & Docs
*   **VieNeu-TTS:** [GitHub - pnnbao97/VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS)
*   **F5-TTS (MLX):** [GitHub - lucasnewman/f5-tts-mlx](https://github.com/lucasnewman/f5-tts-mlx)
*   **Fish Speech:** [GitHub - fishaudio/fish-speech](https://github.com/fishaudio/fish-speech)
*   **MeloTTS (Vietnamese):** [Hugging Face - myshell-ai/MeloTTS-Vietnamese](https://huggingface.co/myshell-ai/MeloTTS-Vietnamese)
