"""Integrity heart reel script (style: mildly.elsewhere chain problem -> fix). Writes script-v1.json + trigger/voice spec."""
import json, sys
from pathlib import Path
# each segment: list of (hindi voice text, roman text, english caption)
S = [
 [("अगर आप पूरे शरीर के लिए सिर्फ़ एक pump बनाओ,", "Agar aap poore sharir ke liye sirf ek pump banao,", "If you build one pump for your whole body,"),
  ("तो आपके फेफड़े पानी से भर जाएँगे।", "toh aapke phephde paani se bhar jaayenge.", "your lungs flood with water.")],
 [("तो आप बीच में दीवार उठा देते हो।", "Toh aap beech mein deewar utha dete ho.", "So you raise a wall in the middle."),
  ("एक फेफड़ों के लिए हल्का, एक शरीर के लिए ज़ोरदार।", "Ek phephdon ke liye halka, ek sharir ke liye zordaar.", "Gentle pump for lungs, strong pump for body.")],
 [("पर pump ढीला पड़ते ही, खून पीछे भागता है।", "Par pump dheela padte hi, khoon peeche bhaagta hai.", "But when it relaxes, blood runs backward."),
  ("तो आप चार one-way दरवाज़े लगाते हो।", "Toh aap chaar one-way darwaaze lagate ho.", "So you add four one-way doors.")],
 [("पर दबाव में, दरवाज़े उलटे हो जाते हैं।", "Par dabaav mein, darwaaze ulte ho jaate hain.", "Under pressure, the doors flip inside out."),
  ("तो आप उन्हें डोरियों से बाँध देते हो।", "Toh aap unhe doriyon se baandh dete ho.", "So you tie them down with strings.")],
 [("दिल की muscle को, अंदर के खून से खाना नहीं मिलता।", "Dil ki muscle ko, andar ke khoon se khaana nahi milta.", "The thick muscle can't feed from inside."),
  ("तो आप बाहर से नालियाँ लपेट देते हो।", "Toh aap bahar se naaliyan lapet dete ho.", "So you wrap pipes around the outside.")],
 [("अब कमरे आगे-पीछे दबे, तो खून नहीं निकलता।", "Ab kamre aage-peeche dabe, toh khoon nahi nikalta.", "Rooms squeeze out of order? Nothing moves."),
  ("तो आप एक छोटा बिजली का switch लगाते हो।", "Toh aap ek chhota bijli ka switch lagate ho.", "So you add a tiny electric switch.")],
 [("ये एक दिन में, एक लाख बार धड़कता है,", "Ye ek din mein, ek lakh baar dhadakta hai,", "It beats 100,000 times a day,"),
  ("और सात हज़ार लीटर खून धकेलता है।", "aur saat hazaar litre khoon dhakelta hai.", "pushing 7,500 litres of blood.")],
 [("पूरी ज़िंदगी में, ढाई अरब धड़कन, बिना रुके।", "Poori zindagi mein, dhai arab dhadkan, bina ruke.", "A lifetime: 2.5 billion beats. Non-stop.")],
 [("इसीलिए दिल, चार कमरे, चार दरवाज़े,", "Isliye dil, chaar kamre, chaar darwaaze,", "That's why the heart is four rooms, four doors,"),
  ("और अपनी wiring वाला pump है।", "aur apni wiring wala pump hai.", "and its own wiring.")],
 [("ऐसे और content के लिए, Integrity Hospital को follow करो।", "Aise aur content ke liye, Integrity Hospital ko follow karo.", "Follow Integrity Hospital for more content like this.")],
]
for _s in S:
    if len(_s) == 2:
        a, b = _s
        _s[0] = (a[0].rstrip('।').rstrip(',') + ',', a[1].rstrip('.').rstrip(',') + ',', a[2])
roman = " ".join(p[1] for s in S for p in s)
facts = [
 {"number": "ek", "source": "https://en.wikipedia.org/wiki/Pulmonary_circulation", "note": "one pump; pulmonary artery pressure about 25/10 mmHg vs systemic 120/80 - lungs run at about a fifth of body pressure; high pressure floods lungs (pulmonary oedema)"},
 {"number": "do", "source": "https://en.wikipedia.org/wiki/Heart", "note": "right heart pumps to lungs (low pressure), left heart to body (high pressure); septum between"},
 {"number": "chaar", "source": "https://en.wikipedia.org/wiki/Heart", "note": "four chambers, four valves: tricuspid, pulmonary, mitral, aortic"},
 {"number": "dhai", "source": "https://www.heart.org/en/health-topics/high-blood-pressure/the-facts-about-high-blood-pressure", "note": "(verify) heart beats about 100,000 times a day; ~2.5 billion in a 70-80 year life"},
 {"number": "lakh", "source": "https://my.clevelandclinic.org/health/body/21704-heart", "note": "about 100,000 beats a day (Cleveland Clinic)"},
 {"number": "hazaar", "source": "https://my.clevelandclinic.org/health/body/21704-heart", "note": "about 7,500 litres a day"},
 {"number": "saat", "source": "https://my.clevelandclinic.org/health/body/21704-heart", "note": "about 2,000 gallons = about 7,500 litres blood pumped per day"},
 {"number": "arab", "source": "https://en.wikipedia.org/wiki/Heart", "note": "100,000 x 365 x 70 = 2.55 billion beats"},
 {"number": "dori", "source": "https://en.wikipedia.org/wiki/Chordae_tendineae", "note": "chordae tendineae (heart strings) tether valve leaflets to papillary muscles, stop prolapse"},
 {"number": "naaliyan", "source": "https://en.wikipedia.org/wiki/Coronary_arteries", "note": "coronary arteries arise from the aortic root and wrap the outside of the heart"},
 {"number": "switch", "source": "https://en.wikipedia.org/wiki/Sinoatrial_node", "note": "sinoatrial node = natural pacemaker, electrical impulse starts atria then ventricles"},
]
out = {"topic": "heart as an engineering cutaway: build a pump for the body (chain problem -> fix)",
 "hook_formula": "if-you-build-X-consequence (same type as ref 'If you dig a well in the desert the water keeps sinking'): second-person conditional + stakes",
 "creator_ref": "mildly.elsewhere reel-Df9trJcGWZO", "text": roman, "facts": facts,
 "note": "WebSearch tool not available to this agent: facts from known references, URLs NOT live-fetched; verify before final.",
 "segments": [{"id": f"s{i+1}", "text": " ".join(p[0] for p in s), "roman": " ".join(p[1] for p in s),
               "phrases": [{"hi": p[0], "roman": p[1], "en": p[2]} for p in s]} for i, s in enumerate(S)]}
Path("script-v2.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
Path("roman.txt").write_text(roman, encoding="utf-8")
spec = {"provider": "sarvam", "lang": "hi-IN", "voice": "kabir", "speed": 1.05, "target_lufs": -14, "lead_in_s": 0.2, "lexicon": {},
 "segments": [{"id": f"s{i+1}", "text": " ".join(p[0] for p in s), "pause_after_s": 0.3} for i, s in enumerate(S)]}
Path("../../trigger/voice/integrity-heart-s2.json").write_text(json.dumps(spec, indent=1, ensure_ascii=False), encoding="utf-8")
print(len(roman.split()), "roman words")
