import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rig2d.dialogue_audio import synthesize_manifest_dialogue, _default_voice_id
from produce_story import _retime_manifest
from rig2d.viseme_alignment import VISEME_SHAPES


class DialogueAudioTests(unittest.TestCase):
    def test_default_voice_is_stable_and_character_specific(self):
        ari = _default_voice_id("openai", "Ari")
        self.assertEqual(ari, _default_voice_id("openai", "Ari"))
        self.assertIn(ari, ("alloy", "ash", "ballad", "coral", "echo", "fable", "onyx", "nova", "sage", "shimmer", "verse", "marin", "cedar"))

    def test_per_character_voice_and_timed_audio_tracks(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "scene.json"
            manifest.write_text(json.dumps({
                "duration": 4,
                "actors": [{"id": "ari_1", "character_name": "Ari", "face_events": []}],
                "metadata": {
                    "dialogue": [{"character": "Ari", "lines": [
                        {"text": "Hello!", "start": 1.25, "end": 2.5}
                    ]}],
                    "character_identities": {"Ari": {"voice": {
                        "provider": "gemini", "voice_id": "Kore",
                        "language": "English", "style": "warm natural"
                    }}}
                }
            }), encoding="utf-8")
            def fake_generate(text, output, **kwargs):
                Path(output).write_bytes(b"fake audio")
                self.assertEqual(text, "Hello!")
                self.assertEqual(kwargs["provider"], "gemini")
                self.assertEqual(kwargs["voice"], "Kore")
                return Path(output)
            def fake_normalise(src, dst):
                import wave
                with wave.open(str(dst), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(100)
                    wav.writeframes(b"\x00\x00" * 200)
                return dst
            with patch("rig2d.dialogue_audio.generate_speech", side_effect=fake_generate), \
                 patch("rig2d.dialogue_audio._normalise_wav", side_effect=fake_normalise), \
                 patch("rig2d.dialogue_audio._merge_cues", return_value=[
                     {"start": 1.0, "end": 1.5, "expression": "talking", "priority": 5}
                 ]):
                tracks = synthesize_manifest_dialogue(
                    manifest, root / "audio", provider_mode="both", shot_offset=8.0)
            self.assertEqual(len(tracks), 1)
            self.assertEqual(tracks[0][1], 9.25)
            saved = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(saved["actors"][0]["face_events"][0]["expression"], "talking")
            self.assertEqual(saved["actors"][0]["face_events"][0]["start"], 1.0)
            visemes = saved["actors"][0]["phonemes"]
            self.assertGreater(len(visemes), 3)
            self.assertEqual(visemes[0]["start"], 1.25)
            self.assertEqual(visemes[-1]["end"], 3.25)
            self.assertTrue(all(v["shape"] in VISEME_SHAPES for v in visemes))

    def test_reuses_cached_dialogue_audio_when_voice_and_text_match(self):
        import wave
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "scene.json"
            manifest.write_text(json.dumps({
                "duration": 4,
                "actors": [{"id": "ari_1", "character_name": "Ari", "face_events": []}],
                "metadata": {"dialogue": [{"character": "Ari", "lines": [
                    {"text": "Hello again", "start": 1, "end": 2}
                ]}], "character_identities": {"Ari": {"voice": {
                    "provider": "openai", "voice_id": "alloy"
                }}}}
            }), encoding="utf-8")
            calls = []
            def fake_generate(text, output, **kwargs):
                calls.append(text)
                Path(output).write_bytes(b"raw")
            def fake_normalise(src, dst):
                with wave.open(str(dst), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(100)
                    wav.writeframes(b"\\x00\\x00" * 200)
                return dst
            with (
                patch("rig2d.dialogue_audio.generate_speech", side_effect=fake_generate),
                patch("rig2d.dialogue_audio._normalise_wav", side_effect=fake_normalise),
                patch("rig2d.dialogue_audio._merge_cues", return_value=[]),
            ):
                first = synthesize_manifest_dialogue(manifest, root / "audio", provider_mode="both")
                second = synthesize_manifest_dialogue(manifest, root / "audio", provider_mode="both")
            self.assertEqual(len(first), 1)
            self.assertEqual(len(second), 1)
            self.assertEqual(calls, ["Hello again"])

    def test_dialogue_manifest_visemes_preserve_real_audio_silence(self):
        import wave
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "scene.json"
            manifest.write_text(json.dumps({
                "duration": 3,
                "actors": [{"id": "ari_1", "character_name": "Ari", "face_events": []}],
                "metadata": {
                    "dialogue": [{"character": "Ari", "lines": [
                        {"text": "Hello world", "start": 0.25}
                    ]}],
                    "character_identities": {"Ari": {"voice": {
                        "provider": "openai", "voice_id": "alloy"
                    }}}
                }
            }), encoding="utf-8")

            def fake_generate(text, output, **kwargs):
                Path(output).write_bytes(b"fake audio")
                self.assertEqual(kwargs["model"], "gpt-4o-mini-tts")

            def fake_normalise(src, dst):
                samples = ([0] * 200 + [6000] * 300 + [0] * 300
                           + [6000] * 300 + [0] * 200)
                with wave.open(str(dst), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(1000)
                    wav.writeframes(b"".join(
                        int(v).to_bytes(2, "little", signed=True) for v in samples
                    ))
                return dst

            with (
                patch("rig2d.dialogue_audio.generate_speech", side_effect=fake_generate),
                patch("rig2d.dialogue_audio._normalise_wav", side_effect=fake_normalise),
                patch("rig2d.dialogue_audio._merge_cues", return_value=[]),
            ):
                synthesize_manifest_dialogue(manifest, root / "audio", provider_mode="both")

            saved = json.loads(manifest.read_text(encoding="utf-8"))
            visemes = saved["actors"][0]["phonemes"]
            self.assertTrue(visemes)
            # Audio-relative silence from 0.5–0.8 s becomes scene time 0.75–1.05 s.
            self.assertTrue(all(
                cue["end"] <= 0.75 or cue["start"] >= 1.05 for cue in visemes
            ))
            self.assertEqual(visemes[0]["start"], 0.45)
            self.assertAlmostEqual(visemes[-1]["end"], 1.35, places=2)

    def test_repeated_dialogue_synthesis_replaces_its_own_lip_sync_cues(self):
        import wave
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "scene.json"
            manifest.write_text(json.dumps({
                "duration": 4,
                "actors": [{"id": "ari_1", "character_name": "Ari", "face_events": []}],
                "metadata": {
                    "dialogue": [{"character": "Ari", "lines": [
                        {"text": "Hello again", "start": 1}
                    ]}],
                    "character_identities": {"Ari": {"voice": {
                        "provider": "openai", "voice_id": "alloy"
                    }}}
                }
            }), encoding="utf-8")

            def fake_generate(text, output, **kwargs):
                Path(output).write_bytes(b"fake audio")

            def fake_normalise(src, dst):
                with wave.open(str(dst), "wb") as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(1000)
                    wav.writeframes(b"\\x00\\x00" * 1000)
                return dst

            with (
                patch("rig2d.dialogue_audio.generate_speech", side_effect=fake_generate),
                patch("rig2d.dialogue_audio._normalise_wav", side_effect=fake_normalise),
                patch("rig2d.dialogue_audio._merge_cues", return_value=[
                    {"start": 1.0, "end": 1.5, "expression": "talking", "priority": 5}
                ]),
            ):
                synthesize_manifest_dialogue(manifest, root / "audio", provider_mode="both")
                first = json.loads(manifest.read_text(encoding="utf-8"))
                synthesize_manifest_dialogue(manifest, root / "audio", provider_mode="both")

            second = json.loads(manifest.read_text(encoding="utf-8"))
            self.assertEqual(
                len(first["actors"][0]["phonemes"]),
                len(second["actors"][0]["phonemes"]),
            )
            self.assertEqual(
                len(first["actors"][0]["face_events"]),
                len(second["actors"][0]["face_events"]),
            )

    def test_locked_provider_conflict_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manifest = root / "scene.json"
            manifest.write_text(json.dumps({
                "actors": [{"id": "ari_1", "face_events": []}],
                "metadata": {
                    "dialogue": [{"character": "Ari", "lines": [{"text": "Hi", "start": 0, "end": 1}]}],
                    "character_identities": {"Ari": {"voice": {
                        "provider": "gemini", "voice_id": "Kore"
                    }}}
                }
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "voice provider lock"):
                synthesize_manifest_dialogue(manifest, root / "audio", provider_mode="openai")



    def test_retime_manifest_scales_viseme_cues_with_other_timed_events(self):
        with tempfile.TemporaryDirectory() as folder:
            manifest = Path(folder) / "scene.json"
            manifest.write_text(json.dumps({
                "duration": 4,
                "actors": [{
                    "motion": [{"start": 1, "end": 2, "action": "talk"}],
                    "face_events": [{"start": 1, "end": 2, "expression": "talking"}],
                    "phonemes": [{"start": 1.25, "end": 1.5, "shape": "AA"}]
                }],
                "camera": [{"time": 2, "center": [0, 0]}],
                "prop_events": [{"start": 1, "end": 2, "prop_id": "sword",
                                 "action": "move", "position": [80, 60]}],
                "metadata": {"dialogue": [{"character": "Ari", "lines": [
                    {"text": "Hello", "start": 1.25, "end": 1.75}
                ]}]}
            }), encoding="utf-8")
            _retime_manifest(manifest, 8)
            saved = json.loads(manifest.read_text(encoding="utf-8"))
            actor = saved["actors"][0]
            self.assertEqual(actor["motion"][0]["start"], 2)
            self.assertEqual(actor["face_events"][0]["end"], 4)
            self.assertEqual(actor["phonemes"][0], {
                "start": 2.5, "end": 3.0, "shape": "AA"
            })
            self.assertEqual(saved["camera"][0]["time"], 4)
            self.assertEqual(saved["prop_events"][0]["start"], 2)
            self.assertEqual(saved["prop_events"][0]["end"], 4)
            self.assertEqual(saved["prop_events"][0]["position"], [80, 60])
            self.assertEqual(saved["metadata"]["dialogue"][0]["lines"][0], {
                "text": "Hello", "start": 2.5, "end": 3.5
            })

if __name__ == "__main__":
    unittest.main()
