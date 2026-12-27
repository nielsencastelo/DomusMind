# Decisions

## 25/12/2026 · Facial Recognition in Studio

Origin: User request to have Domus enroll a face and identify the user.

| Decision | Reason |
|--------|--------|
| In Studio, not in Platform | The Platform lacks authentication; Studio has token, vault, and webcam |
| YuNet (MIT) and SFace (Apache-2.0) via OpenCV | Already included in `opencv-python-headless`; no new dependency and no GPU required |
| Used to identify by name, not for access | The system does not check for liveness |
| 3 to 5 photos, with the most similar one counting | Tolerates variations in pose and lighting |
| Separate authorization to say the name to Gemini | Authorizing photos does not imply authorization of identity |
| Threshold 0.42 with margin 0.05 between individuals | Measurement below; OpenCV suggests 0.363 as default |

**Threshold Measurement:** LFW, 3,000 identical pairs and 3,000 different pairs, `bench_faces.py … 3000`.

| Threshold | Fails to recognize | Confuses people |
|---------|-------------------|----------------|
| 0.363   | 1.87%             | 0.100%         |
| 0.40    | 2.83%             | 0.033%         |
| **0.42** | **3.40%**         | **0 out of 3,000** |
| 0.45    | 4.70%             | 0 out of 3,000 |

Zero out of 3,000 is not impossible: indicates less than about 0.1% per comparison, and risk increases with more enrolled individuals.

**HTTP Flow with Real Models** (`faces_real.py`): 10 enrolled, 90 correct out of 90 photos; 200 unknowns, none confused; median of 24 ms on processor; no network output.

**Limitations of the Measurement:** LFW contains press photos, mostly of adults. 🔴 Webcam, low light, children, similar relatives, dark glasses, and group differences were not tested. 🟡 A margin of 0.05 and quality limits (size, lighting, sharpness) are choices without independent measurement.

**Shared with voice systems:** `faces.Book` stores the enrollment rules for both. Changes here affect [voices/](../vozes/README.md) as well.

## Pending Items

- 🔴 Build the Docker image: Docker Desktop was closed. The step `python faces.py` was tested separately in a clean folder.
- 🔴 Test with real people using the webcam.
- 🔴 Studio does not support accounts: anyone with the panel token can view and delete all faces.
