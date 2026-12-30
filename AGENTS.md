# English narration

Use **Heart** (`af_heart`), Kokoro's female US English voice, at **0.97×** for English folding lessons. Keep this narrator across episodes and camera formats unless the user requests a change.

## Writing and rendering

- Use `narration(lesson)` in [src/voice.py](src/voice.py) for the defaults. It sets `lang` to `en-us`. New lesson JSON can omit `voice` and `speed`. To pin the settings, use `"voice": "af_heart"` and `"speed": 0.97` as in [Paper puppy](lessons/puppy.json).
- Write short, direct instructions. Give the viewer time to find the corner and follow the hand. Preserve the 14 approved English lines in Paper puppy.
- Reuse the same speech takes and cue times for wide and portrait renders. For a close-up, trim the shared soundtrack and offset its captions to the clip start.
- Leave at least 90 ms between the end of each take and the next cue or the end of the lesson. If a new cue runs long, adjust the action and caption timing together. Keep the voice and speed unchanged.

## Checking a change

Run `make test` to check the default and pinned settings. After changing narration or timing, run `make render` and then `make verify`. Check both full mixes for −14 ± 1 LUFS, true peak at or below −1 dBTP and no quiet interval longer than 0.30 s. Listen for clear directions over the music and check that captions follow the spoken words and the hands. See the [V5 review](docs/QA.md#primary-voice) for the reference cue and measurements.
