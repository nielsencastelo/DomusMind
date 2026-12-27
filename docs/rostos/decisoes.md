# Decisions

## 25/12/2026 · Facial Recognition in Studio

Origin: user request for Domus to enroll faces and identify the user.

| Decision | Reason |
|--------|--------|
| In Studio, not in the Platform | The Platform has no authentication; Studio has a token, vault, and webcam |
| YuNet (MIT) and SFace (Apache-2.0) via OpenCV | Already included in the installed `opencv-python-headless`; no new dependency and no GPU |
| Used to address people by name, not to let them in | There is no liveness check |
| 3 to 5 photos, with the most similar one counting | Tolerates different poses and lighting |
| Separate authorization to tell Gemini the name | Authorizing photos is not authorizing identity |
| Threshold 0.42 with margin 0.05 between people | Measurement below; the value suggested by OpenCV is 0.363 |

**Threshold measurement:** LFW, 3,000 same-person pairs and 3,000 different-person pairs, `bench_faces.py … 3000`.

| Threshold | Fails to recognize | Confuses people |
|---------|-------------------|----------------|
| 0.363   | 1.87%             | 0.100%         |
| 0.40    | 2.83%             | 0.033%         |
| **0.42** | **3.40%**         | **0 in 3,000** |
| 0.45    | 4.70%             | 0 in 3,000 |

Zero in 3,000 does not mean impossible: it indicates less than about 0.1% per comparison, and the risk grows with more people enrolled.

**HTTP flow with the real models** (`faces_real.py`): 10 enrolled, 90 of 90 photos correct; 200 unknown people, none misidentified; median of 24 ms on the processor; no outbound network traffic.

**Limits of the measurement:** LFW contains press photos, almost all of adults. 🔴 Webcams, low light, children, look-alike relatives, sunglasses, and differences between groups of people were not measured. The 0.05 margin and the quality limits (size, lighting, sharpness) are 🟡 choices without their own measurement.

**Shared with voices:** `faces.Book` holds the enrollment rules for both. Changes there affect [vozes/](../vozes/README.md) as well.

## Pending Items

- 🔴 Build the Docker image: Docker Desktop was closed. The step `python faces.py` was tested separately in a clean folder.
- 🔴 Test with real people at the webcam.
- 🔴 Studio has no accounts: anyone with the dashboard token can view and delete all faces.
