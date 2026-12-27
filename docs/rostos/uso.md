# Faces in Studio

1. Open Studio at localhost, log in with the administrative token, and select **Vision → Faces**. Use a private session on a shared computer. All users with the token can manage enrollments.
2. Enable local recognition. Keep the "Send name to Google" option disabled. This setting is independent of the conversation's vision provider. To maintain local conversation capabilities, select strict local mode with local models.
3. Choose **Enroll Person**. The individual must enter their name and grant consent before activating the webcam. Respect the privacy of visitors and minors. Take 3 to 5 photos following the indicated poses. Only accepted photos count. Canceling before saving or exiting the screen discards the samples. After submitting the enrollment, wait for confirmation and verify the list.
4. In **Home**, select the webcam, capture a frame, and ask “Who am I?” The response is an estimate and never authorizes actions. For identification responses, the dashboard uses a locally compatible browser voice if available. Otherwise, read the on-screen text.
5. In **Vision**, use **Rename**, **Retake Photos**, or **Delete Person**. Disabling the feature preserves enrollments. Deleting all entries also disables the feature. A deletion request in the conversation opens a confirmation screen.

If models are missing, consult the [engine guide](README.md). If the lock does not open, verify the original key before deciding to delete records. In case of access loss, log in again with the correct token.

The browser test uses simulated media and engine. Physical face recognition testing and local voice quality remain pending.
