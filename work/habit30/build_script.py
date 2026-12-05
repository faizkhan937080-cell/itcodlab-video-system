"""Integrity Hospital habit explainer (Hinglish, 54 s, same beats as health30): script JSON + voice spec. Run from repo root."""
import json
SEG = [
 ("s1", 0.9, "Hamesha thaka hua feel hota hai?"),
 ("s1b", 3.3, "Thirty habits, par aapko chahiye sirf ek row."),
 ("s2", 6.9, "Row one hai morning: paani, dhoop, stretch, protein, no phone."),
 ("s3", 11.7, "Neend aur paani kam hai, thakaan ka reason mila."),
 ("s4", 15.4, "Row two hai food: kam sugar, fibre, chai limit, time par khana, walk."),
 ("s5", 20.1, "Plan ready hai, thakne se pehle."),
 ("s6", 21.9, "Row three hai move: steps, stairs, posture, strength, breaks."),
 ("s7", 25.7, "Baithna kam, chalna zyada."),
 ("s8", 27.3, "Row four hai mind: breathing, journal, detox, dost, hobby."),
 ("s9", 31.3, "Teen chhupe trigger, ek hafte mein mile."),
 ("s10", 34.9, "Row five hai sleep: bedtime, andhera, no chai, thanda room, wind down."),
 ("s11", 38.9, "Ek simple plan, aaj raat se."),
 ("s12", 41.3, "Row six hai review: weight, paani, neend, mood, doctor visit."),
 ("s13", 46.0, "Chhoti habits, bada fark."),
 ("s14", 48.4, "Apni row chuno, for your body. Send karo, comment CHECK."),
]
text = " ".join(t for _, _, t in SEG)
script = {"topic": "Integrity Hospital: thirty daily habits that drain your energy, six rows (Hinglish, same 2.5D explainer style as health30)",
 "hook_formula": "you-word + stake in the first line (thirty habits, only one row), open loop to the comment CTA CHECK",
 "ref": {"text": "Hidden risk in your body? Thirty tests, but you only need one row.", "sentences": {"words_mean": 8}, "cta_words": ["comment", "check"]},
 "note": "Numbers on screen (sleep 5 hrs, water 1 L, screen 7.5, stress 24.2, sleep debt 6.4) are illustrative demo values: label as example before publishing.",
 "text": text, "facts": [], "segments": [{"id": i, "text": t, "at": a} for i, a, t in SEG]}
json.dump(script, open("work/habit30/script-v1.json", "w"), indent=1, ensure_ascii=False)
STYLE = "Speak brisk and energetic like a short-form health explainer narrator, natural Hinglish (Hindi and English mixed), every word crisp and clearly intelligible. Warm, confident, friendly."
voice = {"provider": "sarvam", "lang": "hi-IN", "voice": "priya", "speed": 1.1, "target_lufs": -14, "lead_in_s": 0.0, "lexicon": {"CHECK": "check"},
 "fallback": ["gemini"], "temperature": 1.0,
 "segments": [{"id": i, "text": t, "style": STYLE, "pause_after_s": 0.06} for i, _, t in SEG]}
json.dump(voice, open("trigger/voice/habit30-v1.json", "w"), indent=1, ensure_ascii=False)
print(len(text.split()), "words")
