"""Integrity clay reel: 26 shots. Each shot = narration line (one voice segment) + cast + camera. Held key poses A/B (boil)."""
T = dict(smile=-.7, droop=.85, tilt=(.2, -.1, .1))
SAD = dict(smile=-.8, droop=.8, tilt=(.3, .1, 0))
OK = dict(smile=.9, droop=.3)
SHOTS = [
 dict(id=1, text="Ramesh ji ko subah uthte hi thakaan.", cam="close", on="ramesh", cast=[("ramesh", 0, 0, None, T)]),
 dict(id=2, text="Raat bhar sote, phir bhi thake.", cam="med", on="ramesh", cast=[("ramesh", 0, 0, None, T)]),
 dict(id=3, text="Padosan boli, Ramesh ji, ye nuskha try karo.", cam="med", on="padosan", cast=[("padosan", 0, 0, -25, dict(tilt=(0, .05, .38)))]),
 dict(id=4, text="Roz subah garam paani pi lo.", cam="close", on="padosan", cast=[("padosan", 0, 0, -8, dict(smile=1.0, tilt=(0, .05, .12)))]),
 dict(id=5, text="Chacha ne kaha, arre, bilkul ulta karo!", cam="med", on="chacha", cast=[("chacha", 0, 0, None, dict(droop=.35, smile=-.4))]),
 dict(id=6, text="Thanda paani piyo, aur khoob so jao.", cam="close", on="chacha", cast=[("chacha", 0, 0, None, dict(droop=.5, smile=.3))]),
 dict(id=7, text="Ramesh ji confuse ho gaye.", cam="close", on="ramesh", cast=[("ramesh", 0, 0, None, dict(smile=-.3, droop=.5, look=(-.55, .2), tilt=(.05, .22, -.3)))]),
 dict(id=8, text="Ek din garam, ek din thanda.", cam="three", cast=[("chacha", -.42, .05, 14, None), ("ramesh", 0, 0, None, SAD), ("padosan", .42, .02, -30, None)]),
 dict(id=9, text="Haalat aur bigad gayi.", cam="med", on="ramesh", cast=[("ramesh", 0, 0, 0, SAD)]),
 dict(id=10, text="Phir Beti ne kaha, papa, bas ab bahut hua.", cam="close", on="beti", cast=[("beti", 0, 0, None, dict(smile=.2, droop=.15))]),
 dict(id=11, text="Hum Integrity Hospital chalte hain.", cam="two", cast=[("ramesh", -.2, 0, 22, T), ("beti", .2, 0, -18, dict(smile=.6))]),
 dict(id=12, text="Nuskhe nahi, jaanch karwani chahiye.", cam="close", on="beti", cast=[("beti", 0, 0, None, dict(smile=.7, droop=.2))]),
 dict(id=13, text="Doctor sahab ne pyaar se bithaya.", cam="med", on="doctor", cast=[("doctor", 0, 0, None, dict(smile=.5))]),
 dict(id=14, text="Kuch simple jaanch likh di.", cam="med", on="doctor", cast=[("doctor", 0, 0, -24, dict(smile=.3, tilt=(.12, -.05, -.2)))]),
 dict(id=15, text="Khoon ki jaanch, aur zaroori checkups.", cam="two", cast=[("doctor", .2, 0, -22, None), ("ramesh", -.2, 0, 24, dict(smile=-.3, droop=.6))]),
 dict(id=16, text="Report aayi, wajah saaf thi.", cam="close", on="doctor", cast=[("doctor", 0, 0, None, dict(smile=.45, tilt=(.04, -.03, -.12)))]),
 dict(id=17, text="Thakaan ka asli karan kuch aur nikla.", cam="close", on="ramesh", cast=[("ramesh", 0, 0, None, dict(smile=-.1, droop=.1, look=(0, 0), tilt=(.0, -.05, .05)))]),
 dict(id=18, text="Ab sahi salah se ilaaj shuru hua.", cam="three", cast=[("ramesh", -.42, .02, 20, dict(smile=.2, droop=.4)), ("beti", 0, 0, -6, dict(smile=.7)), ("doctor", .42, .05, -20, dict(smile=.4))]),
 dict(id=19, text="Kuch hi din mein Ramesh ji muskuraye.", cam="close", on="ramesh", cast=[("ramesh", 0, 0, None, dict(smile=1.0, droop=.3, tilt=(0, -.05, .05)))]),
 dict(id=20, text="Padosan boli, waah, ye to kamaal hai!", cam="close", on="padosan", cast=[("padosan", 0, 0, -8, dict(smile=1.0, droop=.2, tilt=(0, .05, .12)))]),
 dict(id=21, text="Chacha bole, hum bhi jaanch karwayenge.", cam="close", on="chacha", cast=[("chacha", 0, 0, None, dict(smile=.6, droop=.4))]),
 dict(id=22, text="Beti hasi, papa ab theek hain.", cam="close", on="beti", cast=[("beti", 0, 0, None, dict(smile=1.0, droop=.1))]),
 dict(id=23, text="Yaad rakhiye, nuskhe se pehle jaanch.", cam="med", on="doctor", cast=[("doctor", 0, 0, None, dict(smile=.5))]),
 dict(id=24, text="Thakaan ko halke mein mat lo.", cam="med", on="ramesh", cast=[("ramesh", 0, 0, None, dict(smile=.4, droop=.5))]),
 dict(id=25, text="Integrity Hospital mein jaanch karwao.", cam="three", cast=[("ramesh", -.42, .02, 20, OK), ("beti", 0, 0, -6, dict(smile=1.0)), ("doctor", .42, .05, -20, dict(smile=.6))]),
 dict(id=26, text="Comment check likho, hum batayenge.", cam="three", cast=[("ramesh", -.42, .02, 20, OK), ("beti", 0, 0, -6, dict(smile=1.0)), ("doctor", .42, .05, -20, dict(smile=.6))], end=True),
]
