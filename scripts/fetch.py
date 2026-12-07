"""Multimodel median harorat prognozi (O'zbekiston) -> data.json
Modellar: ECMWF IFS, ECMWF AIFS, ICON, GFS (Open-Meteo) + OpenWeather (OWM_KEY bo'lsa)."""
import json, os, sys, time, statistics, urllib.request, urllib.error
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Tashkent")
LATS = [37 + 1.5 * i for i in range(7)]      # 37 .. 46
LONS = [56 + 1.5 * j for j in range(13)]     # 56 .. 74
PTS = [(a, o) for a in LATS for o in LONS]
MODELS = ["ecmwf_ifs025", "ecmwf_aifs025_single", "icon_global", "gfs_global"]
DAYS = 7
now = datetime.now(TZ)
day0 = now.replace(hour=0, minute=0, second=0, microsecond=0)
STEPS = [day0 + timedelta(days=d, hours=h) for d in range(DAYS) for h in range(0, 24, 3)]
members = {}  # nom -> [step][point] qiymat yoki None


def get(url, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "uz-weather-map/1.0"})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(30 * (i + 1))   # limitga tegsa kutib qayta urinadi
                continue
            raise


for m in MODELS:
    try:
        url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
               "&hourly=temperature_2m&models=%s&timezone=Asia%%2FTashkent"
               "&start_date=%s&end_date=%s") % (
            ",".join(str(p[0]) for p in PTS), ",".join(str(p[1]) for p in PTS), m,
            day0.date(), (day0 + timedelta(days=DAYS - 1)).date())
        res = get(url)
        if isinstance(res, dict):
            res = [res]
        grid = [[None] * len(PTS) for _ in STEPS]
        for pi, r in enumerate(res):
            h = r["hourly"]
            t = h.get("temperature_2m") or next(v for k, v in h.items() if k.startswith("temperature_2m"))
            for si in range(len(STEPS)):
                v = [x for x in t[si * 3:si * 3 + 3] if x is not None]
                if v:
                    grid[si][pi] = sum(v) / len(v)
        members[m] = grid
        print("OK", m)
    except Exception as e:
        print("XATO", m, e)
    time.sleep(2)

key = os.environ.get("OWM_KEY", "").strip()
if key:
    grid = [[None] * len(PTS) for _ in STEPS]
    idx = {s: i for i, s in enumerate(STEPS)}
    ok = 0
    try:   # kalit ishlayaptimi - avval bitta so'rov bilan tekshiramiz
        get("https://api.openweathermap.org/data/2.5/forecast?lat=41&lon=69&units=metric&appid=%s" % key, tries=1)
    except urllib.error.HTTPError as e:
        print("OWM kalit XATO: HTTP", e.code, "(401 = kalit noto'g'ri yoki hali faollashmagan; yangi kalit ~2 soatda yoqiladi)")
        key = ""
    except Exception as e:
        print("OWM tekshiruv xato", e)
    for pi, (la, lo) in enumerate(PTS if key else []):
        try:
            r = get("https://api.openweathermap.org/data/2.5/forecast?lat=%s&lon=%s&units=metric&appid=%s" % (la, lo, key))
            for it in r["list"]:
                d = datetime.fromtimestamp(it["dt"], TZ)
                st = d.replace(hour=d.hour // 3 * 3, minute=0, second=0, microsecond=0)
                if st in idx:
                    grid[idx[st]][pi] = it["main"]["temp"]
            ok += 1
        except Exception as e:
            print("OWM xato", la, lo, e)
        time.sleep(1.1)
    if ok:
        members["openweather"] = grid
        print("OK openweather", ok)
else:
    print("OWM_KEY yo'q - OpenWeather o'tkazib yuborildi")

if not members:
    sys.exit("Hech qanday ma'lumot olinmadi")

values = []
for si in range(len(STEPS)):
    row = []
    for pi in range(len(PTS)):
        v = [g[si][pi] for g in members.values() if g[si][pi] is not None]
        row.append(round(statistics.median(v), 1) if v else None)
    values.append(row)

out = {"updated": now.isoformat(timespec="minutes"), "models": list(members),
       "lats": LATS, "lons": LONS,
       "steps": [s.strftime("%Y-%m-%dT%H:%M") for s in STEPS], "values": values}
with open("data.json", "w") as f:
    json.dump(out, f, separators=(",", ":"))
print("data.json yozildi:", len(STEPS), "qadam,", len(members), "model")
