"""_site/ dagi saytni Chrome'da ochib, ikkala robot videosini oldindan tayyorlaydi."""
import functools, http.server, os, subprocess, threading
from playwright.sync_api import sync_playwright

H = functools.partial(http.server.SimpleHTTPRequestHandler, directory="_site")
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8000), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.makedirs("_site/video", exist_ok=True)

with sync_playwright() as p:
    br = p.chromium.launch(channel=os.environ.get("CHANNEL", "chrome"))
    pg = br.new_page(viewport={"width": 540, "height": 960}, timezone_id="Asia/Tashkent")
    pg.route("**/*tile.openstreetmap.org/**", lambda r: r.abort())
    pg.goto("http://127.0.0.1:8000/index.html")
    pg.wait_for_function("typeof D !== 'undefined' && !!D", timeout=120000)
    pg.evaluate("loadGeo().then(r => r.length)")  # chegara yuklanmasa shu yerda xato beradi
    for q, name in (("p", "yogin"), ("t", "harorat")):
        with pg.expect_download(timeout=900000) as dl:
            pg.evaluate(f"void robot('{q}', true)")
        raw = f"{name}.raw"
        dl.value.save_as(raw)
        out = f"_site/video/{name}_robot_tahlili.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-an", "-r", "15",
                        "-c:v", "libx264", "-crf", "28", "-pix_fmt", "yuv420p",
                        "-movflags", "+faststart", out], check=True)
        os.remove(raw)
        print(out, round(os.path.getsize(out) / 1e6, 1), "MB")
    br.close()
srv.shutdown()
