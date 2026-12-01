"""Integrity Hospital health-test explainer (Faiz scene prompt, 54 s): script JSON + voice spec. Run from repo root."""
import json
SEG = [
 ("s1", 0.9, "Hidden risk in your body?"),
 ("s1b", 3.3, "Thirty tests, but you only need one row."),
 ("s2", 6.9, "Row one is fatigue: vitamin D, B12, ferritin, blood count, thyroid."),
 ("s3", 11.7, "Ferritin and vitamin D are low, so the root cause is found."),
 ("s4", 15.4, "Row two is heart: lipids, HbA1c, ApoB, ECG, CRP."),
 ("s5", 20.1, "A plan is ready before trouble starts."),
 ("s6", 21.9, "Row three is gut: liver, pylori, stool, celiac, ultrasound."),
 ("s7", 25.7, "Bloating gets scanned, not guessed."),
 ("s8", 27.3, "Row four is hormone: thyroid, insulin, cortisol, PCOS, prolactin."),
 ("s9", 31.3, "Three hidden triggers, found in one visit."),
 ("s10", 34.9, "Row five is sleep: magnesium, iron, sleep study, omega three, homocysteine."),
 ("s11", 38.9, "One consult builds your plan."),
 ("s12", 41.3, "Row six is annual: kidney, uric acid, calcium, urine, chest X-ray."),
 ("s13", 46.0, "Doctor reviewed, and risks ruled out."),
 ("s14", 48.4, "Just pick the row for your body. Send this, comment CHECK."),
]
src = "https://itcodlab.com/brief-health30"
facts = [{"number": n, "source": src, "note": "brief figure (Faiz scene prompt, demo UI), not a statistic"} for n in ("thirty", "one", "one", "two", "three", "four", "five", "six", "three", "three")]
text = " ".join(t for _, _, t in SEG)
script = {"topic": "Integrity Hospital: thirty health tests in six rows (Faiz scene prompt, clinical 2.5D explainer)",
 "hook_formula": "you-word + stake in the first line (thirty tests, only one row), open loop to the comment CTA CHECK",
 "ref": {"text": "Can one chat run thirty of your apps? Yes, with six commands, five apps each. Comment apps, and share this.", "sentences": {"words_mean": 9}, "cta_words": ["comment", "check"]},
 "note": "Prompt by Faiz. Lab numbers on screen (ferritin 8 ng/mL, vitamin D 14, insulin 18.4, cortisol 24.2, TSH 6.4) are demo values from the prompt: VERIFY reference ranges before publishing.",
 "text": text, "facts": facts, "segments": [{"id": i, "text": t, "at": a} for i, a, t in SEG]}
json.dump(script, open("work/health30/script-v1.json", "w"), indent=1, ensure_ascii=False)
STYLE = "Speak FAST, brisk and energetic like a short-form health explainer narrator, about one hundred and seventy words per minute, no long pauses, but every word crisp and clearly intelligible. Warm, confident, friendly. "
tone = {"s1": "A curious, inviting opening question", "s14": "Calm advice, then a friendly call to action"}
voice = {"provider": "gemini", "lang": "en-IN", "voice": "Sulafat", "speed": 1.0, "target_lufs": -14, "lead_in_s": 0.0, "lexicon": {"CHECK": "check", "HbA1c": "H b A one C", "ApoB": "Apo B", "PCOS": "P C O S", "ECG": "E C G", "CRP": "C R P"},
 "fallback": ["gemini", "sarvam"], "fallback_voices": {"gemini": "Achird", "sarvam": "priya"}, "temperature": 0.9,
 "segments": [{"id": i, "text": t, "style": STYLE + tone.get(i, "Smooth, clear, a light rhythm for lists"), "pause_after_s": 0.06} for i, _, t in SEG]}
json.dump(voice, open("trigger/voice/health30-v2.json", "w"), indent=1, ensure_ascii=False)
print(len(text.split()), "words")
