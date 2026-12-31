# OpenAI and Gemini text providers

The optional provider client in `rig2d/ai_text.py` supports both OpenAI
Responses API and Google Gemini `generateContent`. It uses only Python's
standard library and does not store credentials.

## Configure

Set one or both credentials in the environment (do not commit real keys):

- `OPENAI_API_KEY`
- `GEMINI_API_KEY` (or `GOOGLE_API_KEY`)

Optional settings:

- `AI_PROVIDER=openai` or `AI_PROVIDER=gemini` (default: openai)
- `OPENAI_MODEL=gpt-4.1-mini`
- `GEMINI_MODEL=gemini-2.5-flash`

Example from Python:

```python
from rig2d.ai_text import available_providers, generate_text, generate_json

print(available_providers())  # booleans only; never prints secret values
story_notes = generate_text("حوّل هذه الفكرة إلى مخطط مشاهد: ...", provider="openai")
scene_plan = generate_json("أعد كائن JSON فقط ...", provider="gemini")
```

You may pass `api_key=` explicitly for a one-off call, but prefer environment
variables. Never paste keys into source files, commits, issues, or logs.

## Scope and limitations

This is a real text-generation API client for both providers. It is not yet
wired into `plan_story.py` or the desktop editor, and it does not generate
images, character layers, voices, or video. Those require separate provider
adapters and validation. The existing deterministic story director remains
the default offline path.
