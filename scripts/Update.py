"""data/ papkasini yaratadi: weather.json (har safar), regions va districts (bir marta)."""
import json, os, time, urllib.request
from statistics import median
from datetime import datetime, timezone, timedelta

def get(url):
    for n in range(4):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return json.load(r)
        except Exception:
            if n == 3:
                raise
            time.sleep(20 * (n + 1))

def save(name, data):
    with open("data/" + name, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))

def kind(codes):
    if any(c >= 95 for c in codes): return 5
    if any(c in (56, 57, 66, 67) for c in codes): return 4
    snow = any(71 <= c <= 77 or c in (85, 86) for c in codes)
    rain = any(51 <= c <= 65 or 80 <= c <= 82 for c in codes)
    return 3 if snow and rain else 2 if snow else 1 if rain else 0

MODELS = ["ecmwf_ifs025", "ecmwf_aifs025_single", "icon_seamless", "ukmo_seamless", "gfs_seamless"]

def weather():
    lats, lons = list(range(37, 47)), list(range(56, 75))
    a = ",".join(str(la) for la in lats for _ in lons)
    o = ",".join(str(lo) for _ in lats for lo in lons)
    j = get(f"https://api.open-meteo.com/v1/forecast?latitude={a}&longitude={o}"
            "&hourly=temperature_2m,apparent_temperature,precipitation,weather_code"
            f"&models={','.join(MODELS)}&forecast_days=3&timezone=Asia%2FTashkent")
    now = datetime.now(timezone(timedelta(hours=5))).strftime("%Y-%m-%dT%H:%M")
    used = [m for m in MODELS
            if any(v is not None for v in j[0]["hourly"].get(f"temperature_2m_{m}", []))]
    print("Ishlagan modellar:", ", ".join(used))
    d = dict(updated=now, models=used, lats=lats, lons=lons, steps=[], values=[], feel=[], precip=[], type=[])
    for h in range(0, 72, 3):
        d["steps"].append(j[0]["hourly"]["time"][h])
        ix = [h + 1, h + 2, min(h + 3, 71)]
        T, F, P, Y = [], [], [], []
        for p in j:
            q = p["hourly"]
            def series(var, idx):  # har bir model bo'yicha 3 soatlik qiymatlar
                rows = ([q.get(f"{var}_{m}", [None] * 72)[i] for i in idx] for m in MODELS)
                return [r for r in rows if None not in r]
            t = series("temperature_2m", range(h, h + 3))
            f = series("apparent_temperature", range(h, h + 3))
            r = series("precipitation", ix)
            if min(len(t), len(f), len(r)) < 3:
                raise RuntimeError("3 tadan kam model javob berdi")
            T.append(round(median(sum(x) / 3 for x in t), 1))
            F.append(round(median(sum(x) / 3 for x in f), 1))
            P.append(round(median(sum(x) for x in r), 2))
            kinds = [kind(c) for c in series("weather_code", ix)]
            wet = [k for k in kinds if k]
            # momaqaldiroq: kamida 2 model; boshqa tur: ko'pchilik tanlagani
            Y.append(5 if kinds.count(5) >= 2 else
                     max(set(wet), key=wet.count) if wet and P[-1] >= 0.1 else 0)
        for key, row in zip(("values", "feel", "precip", "type"), (T, F, P, Y)):
            d[key].append(row)
    save("weather.json", d)

def borders(name, level):
    if os.path.exists("data/" + name):
        return  # qo'lda tuzatilgan nomlar ustidan yozilmaydi
    meta = get(f"https://www.geoboundaries.org/api/current/gbOpen/UZB/{level}/")
    save(name, get(meta["simplifiedGeometryGeoJSON"]))

os.makedirs("data", exist_ok=True)
weather()
borders("uzbekistan.json", "ADM0")
borders("regions.json", "ADM1")
borders("districts.json", "ADM2")
print("Tayyor")
