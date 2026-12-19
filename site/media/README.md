# Offline chapter media for M2, M3 and P4

Original synthetic example and graphics. The source is [script.json](script.json)
and [the renderer](../../tools/render_chapter_media.py). These are local,
single-speaker synthetic narrations; the texts do not reproduce voice-dataset
recordings. Timings: 0–9 s, 9–18 s, 18–28 s. The same worked example is used in
the audio, linear video and interactive video; the exported formats differ in
their learning actions. The interaction stops before the last chapter in P4.

Voice model references: [Ukrainian Piper model card and CC0 dataset note](https://huggingface.co/rhasspy/piper-voices/blob/main/uk/uk_UA/ukrainian_tts/medium/MODEL_CARD)
and [English Piper LJSpeech model card and public-domain dataset note](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ljspeech/medium/MODEL_CARD).
Model weights are not part of this repository. The Python-only site build embeds
the four shipped media files. Re-rendering narration is a separate maintainer
operation; see the renderer docstring for its dependencies. To use a new worked
example, replace the script, graphic numbers, actual media bytes and navigation
and caption timings together, and reverify against the independent answer.
