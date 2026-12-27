# Decisions

## December 26, 2026 · Obey only enrolled voices

Origin: user request. **Changes** "the voice neither allows nor blocks actions": now it blocks. Visitors can talk, but not give orders.

| Decision | Why |
|---|---|
| On by default, in `guard.json`; only acts when someone is enrolled | It is what the user expects when enrolling their voice |
| To obey, similarity 0.45; to say the name it is still 0.60 | Here the question is "is it someone from the household?", and orders are short |
| 0.35 applies for 120 s after a correct voice, and speech shorter than 0.6 s is accepted for 60 s | "Yes" and "turn it off" ("Sim" and "apaga") are too short to recognize. 🟡 During that minute, a stranger saying just one word gets through |
| When in doubt, it asks for a longer sentence instead of treating the person as a stranger | The owner should not be told they are unknown |

**Measurement** (20 people, Portuguese, `bench_short.py`), with 0.45:

| Speech | Rejects the owner, clean / with noise | Accepts someone else |
|---|---|---|
| 0.9 s | 6% / 24% | 0.3% |
| 1.2 s | 1% / 9% | up to 0.5% |
| 1.5 s | 1% / 3% | up to 0.5% |
| 2.5 s | not recorded | 0.9% |

🟢 `test_speakers.py`. 🟡 A recording of the voice fools it: this prevents orders from visitors; it is not security against an intruder.
🔴 Alexa, Echo, and Home Assistant satellites do not recognize voices and do **not** go through this lock. 🔴 Still to be tested with two people at the microphone.

## December 25, 2026 · Recognizing who is speaking

| Decision | Why |
|---|---|
| In Studio, alongside faces | It has a token, vault, and microphone; enrollment reuses the same rules |
| Bilingual CAM++ model from [3D-Speaker](https://github.com/modelscope/3D-Speaker) (Apache-2.0), converted by [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) | The best of the three measured, even though it was not trained on Portuguese |
| ONNX Runtime 1.22.1 (MIT) on the processor | OpenCV cannot open these models; it does not take up the GPU |
| Feature extraction in NumPy | Avoids another dependency; maximum difference of 0.00007 from Kaldi |
| Threshold 0.60 and margin 0.05 | No confusion in the measurement |
| 0.45 between recordings of the same enrollment | With 0.60, legitimate sentences from the same person would be rejected |

**Measurement:** [Multilingual LibriSpeech](https://huggingface.co/datasets/facebook/multilingual_librispeech) in Portuguese (CC BY 4.0), 40 people, 3 recordings of up to 5 s
at enrollment, 232 queries per row, and 9,048 comparisons between different people. `bench_speakers.py`.

| Speech in the query | Not recognized | Unknown person taken for someone |
|---|---|---|
| 1 s | 47.8% (which is why it is not accepted) | 0 |
| 1.5 s | 16.4% | 0 |
| 2 s | 8.2% | 0 |
| 3 s | 2.2% | 0 |
| 3 s, with noise | 13.8% | 0 |
| 5 s | 1.7% | 0 |

With threshold 0.55 and 3 s, 0.9% of unknown people would already be confused with someone.

| Model, 3 s of speech | Not recognized at 0.60 | With noise |
|---|---|---|
| **CAM++ Chinese and English** | 2.2% | 13.8% |
| CAM++ VoxCeleb | 6.5% and confuses 0.9% | 34.5% |
| ERes2Net VoxCeleb | 6.5% | 32.3% |

**HTTP flow with the real model** (`speakers_real.py`): 10 enrolled, 100 of 100 sentences correct; 10 unknown, 130 sentences, none confused;
median of 45 ms and p95 of 54 ms on the processor; no outbound network traffic.

**Measurement limits:** these are audiobooks, with calm voices, and only 13 of the 40 people were queried with another recording from a different session. Real life is
harder. The threshold was chosen on the same dataset on which it was measured. 🔴 Not measured: a home microphone, children, relatives, a cold, two people at the
same time, or a recording played through a loudspeaker. Zero confusions here does not mean impossible.

## Open issues

- 🔴 Build the Docker image: Docker Desktop was closed. The dependencies were installed and tested on WSL with Python 3.12; the image uses 3.11.
- 🔴 Test with people at the microphone.
- 🔴 Studio has no accounts: anyone with the dashboard token can see and delete all voices.
