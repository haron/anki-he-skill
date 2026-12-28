# TODO

Ideas for the skill, not done yet.

## Hebrew audio on the card back (device TTS)

Add the built-in TTS tag `{{tts he_IL:Hebrew}}` to the back template of the Hebrew note type,
not the front (it would give the answer away).

- No audio files, no external service; a template text edit, so no full sync
  (`anki-he fit` after the change).
- AnkiMobile (iOS): Hebrew voice is built in.
- AnkiDroid: needs a TTS engine with Hebrew (e.g. Google TTS); a device without a speaker
  (e-reader) is unaffected.
- Risk: device voices sometimes misplace the stress — the IPA line stays the reference.
