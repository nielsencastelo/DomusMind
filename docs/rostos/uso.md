# Faces in Studio

1. Open Studio at localhost, log in with the administrative token, and select **Vision → Faces**. Use a private session on a shared computer. Everyone with the token can manage the enrollments.
2. Enable local recognition. Leave sending the name to Google turned off. This option is independent of the conversation's vision provider. To keep the conversation local, select strict local mode and local models.
3. Choose **Add person**. The person must enter their own name and check the consent box before opening the webcam. Respect the privacy of visitors and minors. Take three to five photos following the indicated poses. Only accepted photos count. Canceling before saving or leaving the screen discards the samples. After submitting the enrollment, wait for confirmation and check the list.
4. In **Home**, select the webcam, capture a frame, and ask “Who am I?” The response is an estimate and never authorizes actions. For responses that identify someone, the dashboard uses a compatible local browser voice, if available. Otherwise, read the text.
5. In **Vision**, use **Rename**, **Retake photos**, or **Delete person**. Disabling recognition preserves the enrollments. Deleting all of them also disables it. A deletion request in the conversation opens the screen for confirmation.

If models are missing, see the [engine guide](README.md). If the vault does not open, check the original key before deciding to delete the records. If you lose access, sign in again with the correct token.

The browser test uses simulated media and a simulated engine. The physical recognition test and the quality of the local voice are still pending.
