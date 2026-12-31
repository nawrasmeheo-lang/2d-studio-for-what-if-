# OpenAI and Gemini integration

The studio can use either provider for text planning and original image creation.
Credentials are read only from process environment variables; never commit real keys.

## Credentials
- `OPENAI_API_KEY` for OpenAI text and image endpoints.
- `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) for Gemini text and image endpoints.
- `AI_PROVIDER=openai` or `gemini` selects the default text provider.
- Optional models: `OPENAI_MODEL`, `GEMINI_MODEL`, `OPENAI_IMAGE_MODEL`,
  and `GEMINI_IMAGE_MODEL`.

## AI story direction
Use the AI director explicitly when planning or producing a story:

```bash
python plan_story.py story.txt --environment environment.json --character hero.json --ai-provider openai
python produce_story.py story.txt --environment environment.json --character hero.json --ai-provider gemini
```

The AI returns structured shot plans. The adapter validates locations, actions,
expressions, actor positions, and speech timing before scene manifests are written.
Without `--ai-provider`, the deterministic offline director remains in use.

## Generate original image assets
```bash
python generate_ai_image.py "Original 2D animation forest background, layered depth, no characters" --provider openai --output assets/forest.png
python generate_ai_image.py "Original character concept sheet, ..." --provider gemini --output output/character-concept.png
```

The image adapter saves a provider-returned PNG. It does not claim that a single
generated image is a rig-ready asset pack: the character import pipeline still
requires separate transparent body-part layers, aligned views, and measured joint
landmarks in its manifest. Use the character generation request and importer to
specify and validate that package.

## Security and cost
Keep keys in local environment variables or your deployment secret store. Do not
paste keys into chat, source files, commits, issues, or logs. Calls to either provider
may incur charges under the corresponding account. The application does not send
requests until an AI command is explicitly selected.


## Speech generation

OpenAI and Gemini speech generation are available through the story exporter.
Set `OPENAI_API_KEY` and/or `GEMINI_API_KEY` (Google's `GOOGLE_API_KEY`
is also accepted). `OPENAI_TTS_MODEL`, `OPENAI_TTS_VOICE`,
`GEMINI_TTS_MODEL`, and `GEMINI_TTS_VOICE` select defaults. Optional
`AI_TTS_PROVIDER=openai|gemini` selects the fallback provider when a
character has no provider lock.

Use `--tts-provider both` to allow a different locked provider per character,
or `--tts-provider openai|gemini` to require one provider. In both mode a
character's identity voice provider takes precedence, then `AI_TTS_PROVIDER`,
then `AI_PROVIDER`, then OpenAI. Each timed dialogue line is synthesized
separately, converted to PCM WAV for analysis/mixing, and placed at its
storyboard timestamp. The audio amplitude envelope produces `talking` face
events; provide a `mouth_talking` optional face layer for visible mouth
switching. This is activity-based mouth cueing, not phoneme/viseme lip sync.
OpenAI receives natural-delivery instructions; Gemini currently uses its
prebuilt voice selection without equivalent per-line style instructions.
