"""Popcorn decoy reel (Hinglish, 36 s, loopable): script JSON + voice spec. Run from repo root."""
import json
STYLE = ("Speak like a sharp, conversational mid-twenties Indian narrator telling an investigative story: natural Hinglish (Hindi and English mixed), every word crisp and "
         "clearly intelligible, brisk but not rushed, curious upward inflection on the hook, slower and clear on the reveal, warm and intelligent, not robotic, not overly dramatic.")
# id, window start (s), spoken text (numbers in words so TTS reads them right), on-screen caption words (digits ok)
SEG = [
 ("s1", 0.05, "Aapka multiplex wala Medium popcorn... ek trap hai.", "Aapka multiplex wala MEDIUM popcorn ek TRAP hai"),
 ("s2", 3.25, "Counter par sochte ho na? Sirf tees rupaye extra mein Large... smart deal lagti hai!", "Counter par sochte ho na? Sirf ₹30 EXTRA mein Large SMART DEAL lagti hai"),
 ("s3", 8.55, "Theatre wale Medium tub kabhi bechna hi nahi chahte. Isse Decoy Effect kehte hain, jiska kaam sirf Large ko sasta dikhana hai.", "Medium tub KABHI BECHNA nahi chahte. Isse DECOY EFFECT kehte hain. Sirf LARGE ko sasta dikhana"),
 ("s4", 16.05, "Medium menu se hata do, toh seventy percent log Small lete hain. Par teen sau chalees rupaye ka Medium wapas daalo, toh eighty two percent log seedha Large uthate hain!", "Medium HATA DO toh 70% SMALL lete hain. Medium WAPAS DAALO toh 82% LARGE uthate hain"),
 ("s5", 25.05, "Aur yeh sirf popcorn nahi. Coffee cup sizes, streaming plans, phone storage, har jagah wahi middle decoy hai.", "Sirf popcorn nahi. COFFEE cup sizes, STREAMING plans, PHONE STORAGE sab mein DECOY"),
 ("s6", 31.55, "Agli baar counter par smart deal dikhe, toh ek second rukna... kyunki", "Agli baar SMART DEAL dikhe ek second RUKNA kyunki"),
]
text = " ".join(t for _, _, t, _ in SEG)
script = {"topic": "Cinema popcorn decoy trap: medium tub makes large look cheap (Decoy Effect), Hinglish loopable 36 s reel", "hook_formula": "open-loop trap claim in first line, last line loops back into the hook",
 "ref": {"text": "style reference: Faiz's vulture/diclofenac editorial-illustration reel (cream/sunset palette, hatch texture, condensed headline, tracked-caps caption bar)", "sentences": {"words_mean": 8}, "cta_words": []},
 "note": "70% / 82% and the three popcorn prices are illustrative example numbers from the brief (not from one study): the reel labels them ILLUSTRATIVE EXAMPLE.",
 "text": text, "segments": [{"id": i, "text": t, "at": a, "show": sh} for i, a, t, sh in SEG]}
json.dump(script, open("work/decoy/script-v1.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
spec = {"provider": "sarvam", "lang": "hi-IN", "voice": "amit", "speed": 1.2, "target_lufs": -14, "lead_in_s": 0.0, "lexicon": {}, "fallback": ["gemini"], "temperature": 1.0,
 "segments": [{"id": i, "text": t, "style": STYLE, "pause_after_s": 0.06} for i, _, t, _ in SEG]}
json.dump(spec, open("trigger/voice/decoy-v1.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(text.split()), "words")
