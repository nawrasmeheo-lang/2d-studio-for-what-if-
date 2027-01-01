"""Automatic grapheme-to-viseme alignment for dialogue lip sync.

This lightweight aligner needs no API or manual phoneme annotation. It uses
language-aware letter groups and the measured synthesized WAV duration.
The 43 viseme IDs each have a distinct procedural mouth profile.
"""
from __future__ import annotations

# (opening, width, roundness, teeth visibility, tongue visibility)
VISEME_SHAPES = {
    "AA": (0.96, 0.72, 0.28, 0.15, 0.12),
    "AE": (0.78, 0.88, 0.42, 0.45, 0.10),
    "AH": (0.70, 0.68, 0.72, 0.10, 0.18),
    "AO": (0.82, 0.60, 0.92, 0.08, 0.12),
    "AW": (0.88, 0.76, 0.82, 0.12, 0.14),
    "AY": (0.66, 0.86, 0.36, 0.48, 0.08),
    "EH": (0.52, 0.94, 0.24, 0.62, 0.08),
    "ER": (0.44, 0.74, 0.66, 0.20, 0.12),
    "EY": (0.58, 0.98, 0.30, 0.58, 0.06),
    "IH": (0.32, 0.92, 0.20, 0.70, 0.04),
    "IY": (0.22, 1.00, 0.12, 0.82, 0.02),
    "OW": (0.70, 0.58, 1.00, 0.08, 0.10),
    "OY": (0.74, 0.70, 0.88, 0.16, 0.10),
    "UH": (0.38, 0.64, 0.94, 0.08, 0.12),
    "UW": (0.28, 0.54, 1.00, 0.04, 0.06),
    "B":  (0.025, 0.92, 0.18, 0.00, 0.00),
    "P":  (0.018, 0.96, 0.12, 0.00, 0.00),
    "M":  (0.012, 0.90, 0.10, 0.00, 0.00),
    "F":  (0.10, 0.82, 0.16, 0.92, 0.00),
    "V":  (0.13, 0.78, 0.20, 0.88, 0.00),
    "TH": (0.22, 0.70, 0.30, 0.35, 0.16),
    "DH": (0.26, 0.72, 0.34, 0.30, 0.18),
    "T":  (0.12, 0.76, 0.18, 0.32, 0.00),
    "D":  (0.16, 0.78, 0.22, 0.30, 0.02),
    "S":  (0.08, 0.90, 0.10, 0.72, 0.00),
    "Z":  (0.10, 0.88, 0.14, 0.68, 0.00),
    "SH": (0.14, 0.72, 0.62, 0.38, 0.00),
    "ZH": (0.17, 0.70, 0.68, 0.34, 0.00),
    "CH": (0.16, 0.74, 0.56, 0.42, 0.00),
    "JH": (0.20, 0.76, 0.52, 0.38, 0.02),
    "K":  (0.30, 0.74, 0.46, 0.10, 0.10),
    "G":  (0.34, 0.76, 0.48, 0.08, 0.12),
    "NG": (0.25, 0.70, 0.60, 0.05, 0.10),
    "L":  (0.30, 0.84, 0.24, 0.56, 0.14),
    "R":  (0.24, 0.72, 0.78, 0.12, 0.12),
    "W":  (0.20, 0.48, 0.98, 0.02, 0.04),
    "Y":  (0.26, 0.94, 0.16, 0.62, 0.02),
    "HH": (0.48, 0.72, 0.70, 0.04, 0.08),
    "KH": (0.36, 0.68, 0.64, 0.04, 0.10),
    "N":  (0.20, 0.80, 0.20, 0.28, 0.06),
    "Q":  (0.30, 0.60, 0.88, 0.02, 0.08),
    "SIL":(0.00, 0.50, 0.00, 0.00, 0.00),
}

# Longest-match English digraphs are checked before single characters.
_ENGLISH_GROUPS = (
    ("tch", "CH"), ("dge", "JH"), ("th", "TH"), ("sh", "SH"),
    ("ch", "CH"), ("zh", "ZH"), ("ph", "F"), ("ng", "NG"),
    ("ck", "K"), ("qu", "Q"), ("ee", "IY"), ("ea", "IY"),
    ("oo", "UW"), ("ou", "AW"), ("ow", "AW"), ("oi", "OY"),
    ("oy", "OY"), ("ai", "EY"), ("ay", "EY"), ("ei", "EY"),
    ("ey", "EY"), ("er", "ER"), ("ir", "ER"), ("ur", "ER"),
    ("ar", "AA"), ("or", "AO"), ("wh", "W"),
)
_ENGLISH = {
    "a":"AE", "b":"B", "c":"K", "d":"D", "e":"EH", "f":"F",
    "g":"G", "h":"HH", "i":"IH", "j":"JH", "k":"K", "l":"L",
    "m":"M", "n":"N", "o":"AO", "p":"P", "q":"Q", "r":"R",
    "s":"S", "t":"T", "u":"UH", "v":"V", "w":"W", "x":"K",
    "y":"Y", "z":"Z",
}
_ARABIC = {
    "ا":"AA", "أ":"AH", "إ":"IH", "آ":"AA", "ء":"AH", "ؤ":"UW",
    "ئ":"IY", "ب":"B", "ت":"T", "ث":"TH", "ج":"JH", "ح":"HH",
    "خ":"KH", "د":"D", "ذ":"DH", "ر":"R", "ز":"Z", "س":"S",
    "ش":"SH", "ص":"S", "ض":"D", "ط":"T", "ظ":"DH", "ع":"AH",
    "غ":"G", "ف":"F", "ق":"Q", "ك":"K", "ل":"L", "م":"M",
    "ن":"N", "ه":"HH", "ة":"AH", "و":"W", "ؤ":"UW", "ي":"Y",
    "ى":"AA", "پ":"P", "ڤ":"V", "چ":"CH", "ژ":"ZH", "گ":"G",
}
_ARABIC_VOWEL_MARKS = {"َ":"AH","ً":"AH","ُ":"UW","ٌ":"UW","ِ":"IH","ٍ":"IH"}
_ARABIC_IGNORED_MARKS = set("ّْٰـ")

def text_to_visemes(text: str) -> list[str]:
    """Convert Arabic/English text to mouth-pose IDs.

    Arabic tashkeel is retained as pronunciation guidance: short-vowel marks
    add vowel poses and shadda lengthens the preceding consonant closure.
    This remains a grapheme heuristic, not a phoneme dictionary.
    """
    import unicodedata
    if not isinstance(text, str):
        raise TypeError("dialogue text must be a string")
    result = []
    value = unicodedata.normalize("NFKC", text).casefold()
    vowels = {"AA", "AE", "AH", "AO", "AW", "AY", "EH", "ER", "EY",
              "IH", "IY", "OW", "OY", "UH", "UW"}
    i = 0
    while i < len(value):
        char = value[i]
        if char.isspace():
            if result and result[-1] != "SIL":
                result.append("SIL")
            i += 1
            continue
        if char in _ARABIC_VOWEL_MARKS:
            result.append(_ARABIC_VOWEL_MARKS[char])
            i += 1
            continue
        if char == "ّ":
            # Unicode normalization may reorder shadda after a vowel mark.
            # Find the preceding consonant rather than only inspecting the
            # immediately preceding emitted pose.
            previous = next((shape for shape in reversed(result)
                             if shape != "SIL" and shape not in vowels), None)
            if previous is not None:
                result.append(previous)
            i += 1
            continue
        if char in _ARABIC_IGNORED_MARKS:
            i += 1
            continue
        if char in ".,!?;:،؟…":
            if result and result[-1] != "SIL":
                result.append("SIL")
            i += 1
            continue
        if char in _ARABIC:
            result.append(_ARABIC[char])
            i += 1
            continue
        matched = False
        if "a" <= char <= "z":
            for group, shape in _ENGLISH_GROUPS:
                if value.startswith(group, i):
                    result.append(shape)
                    i += len(group)
                    matched = True
                    break
        if matched:
            continue
        if char in _ENGLISH:
            result.append(_ENGLISH[char])
        i += 1
    while result and result[-1] == "SIL":
        result.pop()
    return result or ["SIL"]
def align_text_to_visemes(text: str, start: float, duration: float) -> list[dict]:
    """Distribute visemes across a synthesized utterance without manual timing.

    Vowels receive slightly more time than closures; small overlaps soften
    coarticulation. Times are absolute seconds in the scene timeline.
    """
    import math
    if not math.isfinite(start) or start < 0:
        raise ValueError("start must be a finite non-negative time")
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("duration must be a finite positive value")
    shapes = text_to_visemes(text)
    vowels = {"AA","AE","AH","AO","AW","AY","EH","ER","EY","IH","IY",
              "OW","OY","UH","UW"}
    closures = {"B","P","M","T","D","K","G","Q"}
    fricatives = {"F","V","TH","DH","S","Z","SH","ZH","CH","JH","HH","KH"}
    weights = [1.42 if shape in vowels else 0.42 if shape in closures
               else 0.72 if shape in fricatives else 1.15 if shape == "SIL"
               else 0.82 for shape in shapes]
    total = sum(weights)
    cursor = start
    events = []
    for shape, weight in zip(shapes, weights):
        span = duration * weight / total
        overlap = min(0.012, span * 0.12)
        events.append({
            "start": round(max(start, cursor - overlap), 4),
            "end": round(min(start + duration, cursor + span + overlap), 4),
            "shape": shape,
        })
        cursor += span
    events[0]["start"] = round(start, 4)
    events[-1]["end"] = round(start + duration, 4)
    return events


def align_audio_to_visemes(text: str, start: float, duration: float,
                            audio_path, *, frame_ms: int = 10) -> list[dict]:
    """Use synthesized-waveform pauses to refine text-derived viseme timing."""
    import wave
    import math
    from pathlib import Path
    if not math.isfinite(start) or start < 0:
        raise ValueError("start must be a finite non-negative time")
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("duration must be a finite positive value")
    if not isinstance(frame_ms, int) or isinstance(frame_ms, bool) or frame_ms < 5:
        raise ValueError("frame_ms must be an integer of at least 5")
    try:
        with wave.open(str(Path(audio_path)), "rb") as wav:
            channels, width, rate, count = (wav.getnchannels(), wav.getsampwidth(),
                                            wav.getframerate(), wav.getnframes())
            if channels < 1 or width not in (1, 2, 3, 4) or rate <= 0:
                return align_text_to_visemes(text, start, duration)
            raw = wav.readframes(count)
        import struct
        frame_samples = max(1, round(rate * frame_ms / 1000))
        bytes_per_sample = width * channels
        stride = frame_samples * bytes_per_sample
        energies = []
        for offset in range(0, len(raw) - bytes_per_sample + 1, stride):
            chunk = raw[offset:offset + stride]
            sample_count = len(chunk) // width
            if not sample_count:
                continue
            if width == 1:
                values = [byte - 128 for byte in chunk]
            else:
                fmt = {2: "<h", 3: None, 4: "<i"}[width]
                if width == 3:
                    values = [int.from_bytes(chunk[i:i + 3], "little", signed=True)
                              for i in range(0, len(chunk) - 2, 3)]
                else:
                    values = [item[0] for item in struct.iter_unpack(fmt, chunk[:sample_count * width])]
            energies.append(math.sqrt(sum(value * value for value in values) / len(values)))
        peak = max(energies, default=0)
        if peak <= 0:
            return align_text_to_visemes(text, start, duration)
        # Estimate the noise floor from the quietest fifth of frames. A
        # peak-only threshold mistakes steady room hiss for continuous speech.
        ordered = sorted(energies)
        noise_floor = ordered[max(0, (len(ordered) - 1) // 5)]
        dynamic_range = peak - noise_floor
        if dynamic_range <= {1: 1, 2: 180, 3: 180, 4: 180}[width]:
            return align_text_to_visemes(text, start, duration)
        threshold = noise_floor + max(dynamic_range * 0.18,
                                      {1: 1, 2: 180, 3: 180, 4: 180}[width])
        # Never align beyond the caller's usable scene/audio duration.
        frame_limit = max(1, math.ceil(duration * 1000 / frame_ms))
        active = [energy >= threshold for energy in energies[:frame_limit]]
        # Bridge brief stop closures; retain meaningful inter-word pauses.
        max_gap = max(1, round(60 / frame_ms))
        i = 0
        while i < len(active):
            if active[i]:
                i += 1
                continue
            j = i
            while j < len(active) and not active[j]:
                j += 1
            if i > 0 and j < len(active) and j - i <= max_gap:
                active[i:j] = [True] * (j - i)
            i = j
        regions, i = [], 0
        while i < len(active):
            if not active[i]:
                i += 1
                continue
            j = i + 1
            while j < len(active) and active[j]:
                j += 1
            left, right = i * frame_ms / 1000, min(duration, j * frame_ms / 1000)
            if right > left:
                regions.append((left, right))
            i = j
        if not regions:
            return align_text_to_visemes(text, start, duration)
        shapes = text_to_visemes(text)
        vowels = {"AA","AE","AH","AO","AW","AY","EH","ER","EY","IH","IY","OW","OY","UH","UW"}
        closures = {"B","P","M","T","D","K","G","Q"}
        fricatives = {"F","V","TH","DH","S","Z","SH","ZH","CH","JH","HH","KH"}
        weights = [1.42 if s in vowels else 0.42 if s in closures
                   else 0.72 if s in fricatives else 0.82 for s in shapes]
        voiced_total = sum(right - left for left, right in regions)
        def expand(position):
            remaining = max(0.0, min(voiced_total, position))
            for left, right in regions:
                width_s = right - left
                if remaining <= width_s:
                    return left + remaining
                remaining -= width_s
            return regions[-1][1]
        events, cursor = [], 0.0
        region_offsets = []
        offset = 0.0
        for left, right in regions:
            region_offsets.append((offset, offset + right - left, left))
            offset += right - left
        for shape, weight in zip(shapes, weights):
            span = voiced_total * weight / sum(weights)
            begin, finish = cursor, cursor + span
            for region_begin, region_end, audio_begin in region_offsets:
                overlap_begin = max(begin, region_begin)
                overlap_end = min(finish, region_end)
                if overlap_end > overlap_begin:
                    events.append({
                        "start": round(start + audio_begin + overlap_begin - region_begin, 4),
                        "end": round(start + audio_begin + overlap_end - region_begin, 4),
                        "shape": shape,
                    })
            cursor = finish
        if not events:
            return align_text_to_visemes(text, start, duration)
        return events
    except (OSError, EOFError, wave.Error, ValueError, ImportError):
        return align_text_to_visemes(text, start, duration)
