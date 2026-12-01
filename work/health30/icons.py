"""Extract the 30 + 3 social icons from @iconify-json/{mdi,healthicons} (npm; licences Apache-2.0 / MIT) into health30/icons.json. Run: python3 work/health30/icons.py <dir with node_modules>"""
import json, sys
D = sys.argv[1]
MAP = {  # id: (pack, name)
 "vitd": ("mdi", "white-balance-sunny"), "b12": ("mdi", "pill"), "ferritin": ("healthicons", "blood-drop"), "cbc": ("mdi", "microscope"), "tsh": ("mdi", "butterfly"),
 "lipid": ("mdi", "test-tube"), "hba1c": ("healthicons", "diabetes-blood-sample"), "apob": ("mdi", "molecule"), "ecg": ("healthicons", "heart-cardiogram"), "crp": ("mdi", "flask"),
 "liver": ("healthicons", "liver"), "pylori": ("mdi", "bacteria"), "stool": ("healthicons", "medical-sample"), "celiac": ("mdi", "barley"), "ultra": ("healthicons", "ultrasound-scanner"),
 "t3t4": ("healthicons", "thyroid"), "insulin": ("healthicons", "syringe"), "cortisol": ("mdi", "lightning-bolt"), "pcos": ("mdi", "gender-female"), "prolactin": ("mdi", "baby-bottle"),
 "magnesium": ("mdi", "atom"), "iron": ("mdi", "magnet"), "sleep": ("mdi", "sleep"), "omega": ("mdi", "fish"), "homocys": ("mdi", "dna"),
 "kidney": ("healthicons", "kidneys"), "uric": ("mdi", "diamond-stone"), "calcium": ("healthicons", "bone"), "urine": ("healthicons", "urine-sample"), "xray": ("healthicons", "xray"),
 "instagram": ("mdi", "instagram"), "youtube": ("mdi", "youtube"), "facebook": ("mdi", "facebook"), "heartpulse": ("mdi", "heart-pulse"), "check": ("mdi", "check-bold"),
}
cache, out = {}, {}
for k, (p, n) in MAP.items():
    d = cache.setdefault(p, json.load(open(f"{D}/node_modules/@iconify-json/{p}/icons.json")))
    ic = d["icons"][n]
    out[k] = {"body": ic["body"], "w": ic.get("width", d.get("width")), "h": ic.get("height", d.get("height")), "src": f"{p}:{n}"}
json.dump(out, open("remotion/src/components/health30/icons.json", "w"), indent=0)
print(len(out), "icons")
