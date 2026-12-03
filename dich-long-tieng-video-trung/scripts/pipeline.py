# pipeline.py - Duy AI Lab, skill "dich-long-tieng-video-trung"
# Video tieng Trung (Douyin hoac file cua ban) -> sub Viet + giong doc Viet. 7 buoc, chay le duoc tung buoc,
# buoc nao da co file ket qua thi bo qua (tru khi them --lam-lai), khong tu xoa file trung gian.
#
# Chi dung cho video ban so huu hoac duoc phep dung lai. Dang lai video cua nguoi khac khi chua xin phep
# la vi pham ban quyen va quy dinh cua nen tang.
#
# Can: Python 3.10+, ffmpeg trong PATH (ca ffprobe), pip install yt-dlp faster-whisper vieneu opencv-python numpy soundfile
#
# Lenh:
#   python pipeline.py run <link|file.mp4> [--mode duyet|full] [--ten video_01]
#   python pipeline.py batch links.txt [--mode duyet|full]      (mac dinh duyet: dung sau buoc 5)
#   python pipeline.py tiep <video_01>                          (sau khi duyet: chay buoc 6, 7)
#   python pipeline.py sua-sub <video_01> <sub_moi.srt>         (thay sub, chay lai 5, 6, 7)
#   python pipeline.py sua-voice <video_01> --toc-do 1.1        (chay lai 6, 7)
#   python pipeline.py lech <video_01> <giay>                   (doi timing sub, vd -0.5 hoac 1.2; chay lai 5, 6, 7)
#   python pipeline.py kiem-dich <video_01>                     (kiem sub_viet.srt truoc khi burn)
#   python pipeline.py buoc <download|clean|transcribe|translate|burn|tts|mux> <video_01|link>
import argparse, json, re, shutil, subprocess, sys, time, wave
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

GOC = Path.cwd()
INPUT, OUTPUT = GOC / "input", GOC / "output"
CAU_HINH = {
    "whisper_model": "small",          # tiny/base/small/medium; small hop may 8 GB khong GPU
    "giong": "Trúc Ly",                 # giong nu Bac, phong cach tu nhien cua VieNeu v3 Turbo; de trong = tu tim giong nu Bac
    "toc_do": 1.0,
    "max_tu": 15,
    "cookies_trinh_duyet": "",          # "edge"/"chrome", hoac "cookies.txt" (file Netscape) khi yt-dlp bao loi DPAPI
    "vung_sub": None,                   # [tu, den] theo ti le chieu cao, vd [0.755, 0.81]: khai tay khi tu do sub cung khong ra
    "tieng_goc": 0.7,                   # muc tieng goc (nhac nen + loi goc) luc khong long tieng; 0 = tat han tieng goc
    "tieng_goc_khi_long": 0.12,         # muc tieng goc luc giong Viet dang doc (0.12 = khoang -18 dB)
    "giong_viet": 1.4,                  # muc giong Viet khi tron (VieNeu doc nho hon nhac nen Douyin)
}
f_cfg = GOC / "cau_hinh.json"
if f_cfg.exists():
    CAU_HINH.update(json.loads(f_cfg.read_text(encoding="utf-8")))
LAM_LAI = False


# ---------- tien ich ----------
def thu_muc(ten):
    d = OUTPUT / ten
    (d / "srt").mkdir(parents=True, exist_ok=True)
    (d / "final").mkdir(parents=True, exist_ok=True)
    return d


def ghi_log(d, s):
    print(s)
    with open(d / "log.txt", "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {s}\n")


def chay(lenh, cwd=None):
    kq = subprocess.run(lenh, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if kq.returncode != 0:
        print(kq.stderr[-2000:])
        sys.exit(f"LOI khi chay: {' '.join(map(str, lenh[:4]))} ...")
    return kq.stdout


def da_co(f):
    if f.exists() and f.stat().st_size > 0 and not LAM_LAI:
        print(f"  Bo qua, da co {f.name}")
        return True
    return False


def do_dai(f):
    out = chay(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(f)])
    return float(json.loads(out)["format"]["duration"])


def kich_thuoc(f):
    out = chay(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", str(f)])
    s = json.loads(out)["streams"][0]
    return s["width"], s["height"]


def ten_moi():
    OUTPUT.mkdir(exist_ok=True)
    n = 1
    while (OUTPUT / f"video_{n:02d}").exists():
        n += 1
    return f"video_{n:02d}"


def goc_cua(ten):
    ds = sorted(INPUT.glob(f"{ten}.*"))
    if not ds:
        sys.exit(f"Khong thay video goc input/{ten}.*")
    return ds[0]


# ---------- SRT ----------
def doc_srt(f):
    khoi, ds = re.split(r"\r?\n\s*\r?\n", Path(f).read_text(encoding="utf-8-sig").strip()), []
    for k in khoi:
        dong = [x for x in k.splitlines() if x.strip()]
        m = next((i for i, x in enumerate(dong) if "-->" in x), None)
        if m is None:
            continue
        a, b = [t.strip() for t in dong[m].split("-->")]
        ds.append([giay(a), giay(b), " ".join(dong[m + 1:]).strip()])
    return ds


def giay(t):
    h, m, s = t.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def tg(x):
    x = max(0.0, x)
    h, m, s = int(x // 3600), int(x % 3600 // 60), x % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)) % 1000:03d}"


def ghi_srt(ds, f):
    Path(f).write_text("\n".join(f"{i}\n{tg(a)} --> {tg(b)}\n{t}\n" for i, (a, b, t) in enumerate(ds, 1)), encoding="utf-8")


# ---------- tai Douyin khong can cookie trinh duyet ----------
# Theo cach cua PR tranhieutt/Hanzi-Cozy-Diary#47 (api/douyin.js), thu that 03/12/2026:
#   1. xin cookie ttwid an danh o ttwid.bytedance.com (khong co ttwid thi trang share khong kem du lieu video)
#   2. mo trang share iesdouyin.com/share/video/<id>/ bang UA dien thoai -> window._ROUTER_DATA -> play_addr.uri
#   3. aweme.snssdk.com/aweme/v1/play/?video_id=..&ratio=1080p (ban "play" khong watermark) 302 sang CDN
#   4. tai file tu CDN, KHONG gui Referer (CDN chan Referer la)
UA_DT = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
         "(KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")


def _mo(url, data=None, headers=None, theo_redirect=True):
    import urllib.request
    h = {"User-Agent": UA_DT, **(headers or {})}
    rq = urllib.request.Request(url, data=data, headers=h)
    if theo_redirect:
        return urllib.request.urlopen(rq, timeout=30)

    class Chan(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    try:
        return urllib.request.build_opener(Chan).open(rq, timeout=30)
    except urllib.error.HTTPError as e:              # 301/302 bi chan -> doc Location trong loi
        return e


def douyin_id(link):
    """Lay aweme id tu link douyin.com/video/<id>, iesdouyin.com/share/video/<id>, ?modal_id=<id>,
    v.douyin.com/<ma> hoac ca doan chu chia se copy tu app. Khong phai Douyin thi tra None."""
    import urllib.parse
    m = re.search(r"https?://\S+", link)
    url = m.group(0) if m else link.strip()
    if not re.match(r"https?://([a-z0-9-]+\.)*(douyin|iesdouyin)\.com/", url, re.I):
        return None
    if re.match(r"https?://v\.douyin\.com/", url, re.I):
        url = _mo(url).geturl()
    m = re.search(r"(?:iesdouyin\.com/share|douyin\.com)/(?:video|note|slides)/(\d{8,})", url, re.I)
    if m:
        return m.group(1)
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("modal_id", [""])[0]
    return q if re.fullmatch(r"\d{8,}", q) else None


def tai_douyin(aid, ra):
    """Tai video Douyin <aid> ve file ra (mp4 khong watermark). Tra ve mo ta video; loi thi raise."""
    body = json.dumps({"region": "cn", "aid": 1768, "needFid": False, "service": "www.ixigua.com",
                       "migrate_info": {"ticket": "", "source": "node"}, "cbUrlProtocol": "https",
                       "union": True}).encode()
    r = _mo("https://ttwid.bytedance.com/ttwid/union/register/", body, {"Content-Type": "application/json"})
    ck = re.search(r"ttwid=[^;]+", " ".join(r.headers.get_all("Set-Cookie") or []))
    if not ck:
        raise RuntimeError("khong xin duoc cookie ttwid")
    html = _mo(f"https://www.iesdouyin.com/share/video/{aid}/", headers={"Cookie": ck.group(0)}).read().decode("utf-8", "replace")
    m = re.search(r"window\._ROUTER_DATA\s*=\s*(\{.*?\})\s*</script>", html, re.S)
    item = None
    if m:
        for v in json.loads(m.group(1)).get("loaderData", {}).values():
            lst = v.get("videoInfoRes", {}).get("item_list") if isinstance(v, dict) else None
            if lst:
                item = lst[0]
                break
    if not item:
        raise RuntimeError("trang share khong kem du lieu video")
    if item.get("images"):
        raise RuntimeError("bai nay la bai anh, khong co video")
    pa = item.get("video", {}).get("play_addr", {})
    vid = pa.get("uri") or ""
    if not vid and pa.get("url_list"):
        vid = re.search(r"video_id=([^&]+)", pa["url_list"][0]).group(1)
    cdn = None
    for ratio in ("1080p", "720p"):                      # xin ban cao nhat truoc
        loc = _mo(f"https://aweme.snssdk.com/aweme/v1/play/?video_id={vid}&ratio={ratio}&line=0",
                  theo_redirect=False).headers.get("Location")
        if loc and loc.startswith("http"):
            cdn = loc.replace("http:", "https:", 1)
            break
    if not cdn:
        raise RuntimeError("khong lay duoc link CDN")
    tam = ra.with_suffix(".tai.mp4")
    with _mo(cdn) as src, open(tam, "wb") as dst:        # urllib khong tu gui Referer
        shutil.copyfileobj(src, dst, 1 << 20)
    if tam.stat().st_size < 10_000:
        tam.unlink(missing_ok=True)
        raise RuntimeError("file tai ve qua nho")
    tam.replace(ra)
    return item.get("desc") or ""


# ---------- 7 buoc ----------
def download(link, ten):
    """1. Tai video ve input/<ten>.mp4 (hoac chep file co san cua ban)."""
    INPUT.mkdir(exist_ok=True)
    ra = INPUT / f"{ten}.mp4"
    if da_co(ra):
        return ra
    p = Path(link)
    if p.exists():
        shutil.copy2(p, ra)
        print(f"  Da chep file {p.name} -> input/{ra.name}")
        return ra
    try:
        aid = douyin_id(link)
    except Exception as e:
        aid = None
        print(f"  Khong mo duoc link rut gon Douyin ({e}), thu yt-dlp")
    if aid:
        try:
            mo_ta = tai_douyin(aid, ra)
            ghi_log(thu_muc(ten), f"download: Douyin {aid} (cach ttwid, khong watermark), {ra.stat().st_size / 1e6:.1f} MB. Mo ta: {mo_ta}")
            return ra
        except Exception as e:
            print(f"  Tai Douyin truc tiep loi ({e}), thu yt-dlp")
            link = f"https://www.douyin.com/video/{aid}"
    lenh =[sys.executable, "-m", "yt_dlp", "-f", "bv*+ba/b", "--merge-output-format", "mp4", "-o", str(INPUT / f"{ten}.%(ext)s"), link]
    ck = CAU_HINH["cookies_trinh_duyet"]
    if ck:
        # Edge/Chrome ban moi ma hoa cookie (app-bound) -> yt-dlp bao "Failed to decrypt with DPAPI".
        # Khi do xuat cookies.txt (dinh dang Netscape) va ghi duong dan file .txt vao cau_hinh.json.
        lenh[3:3] = ["--cookies", ck] if ck.lower().endswith(".txt") else ["--cookies-from-browser", ck]
    chay(lenh)
    if not ra.exists():
        sys.exit("yt-dlp chay xong nhung khong thay file mp4. Douyin co the bat dang nhap: dat cookies_trinh_duyet trong cau_hinh.json")
    return ra


def co_sub_cung(video):
    """Doan co sub cung: canh chu dam o 1/4 duoi khung hinh, lap lai o nhieu khung hinh. Tra ve (co_sub, y1, y2)."""
    import cv2, numpy as np
    cap = cv2.VideoCapture(str(video))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    mat_do, hang = [], []
    for i in range(24):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * (i + 0.5) / 24))
        ok, fr = cap.read()
        if not ok:
            continue
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        e = cv2.Canny(g, 100, 200)
        h = e.shape[0]
        duoi, giua = e[int(h * 0.68):int(h * 0.95)], e[int(h * 0.35):int(h * 0.62)]
        md_d, md_g = duoi.mean() / 255, giua.mean() / 255
        mat_do.append(md_d > 0.04 and md_d > 1.5 * md_g)
        hang.append(e.mean(axis=1) / 255)
    cap.release()
    if not mat_do:
        return False, 0, 0
    ti_le = sum(mat_do) / len(mat_do)
    if ti_le < 0.4:
        return False, 0, 0
    tb = np.mean([hang[i] for i, x in enumerate(mat_do) if x], axis=0)
    h = len(tb)
    vung = [y for y in range(int(h * 0.6), int(h * 0.97)) if tb[y] > 0.06]
    if not vung:
        return False, 0, 0
    y1, y2 = max(0, min(vung) - int(h * 0.01)), min(h, max(vung) + int(h * 0.01))
    return True, y1, y2


def clean(ten):
    """2. Co sub cung tieng Trung o duoi thi che vung do (lam mo), khong co thi chep nguyen."""
    d = thu_muc(ten)
    ra = d / "video_clean.mp4"
    if da_co(ra):
        return ra
    goc = goc_cua(ten)
    vs = CAU_HINH.get("vung_sub")
    if vs:
        # Thu that 02/12/2026 voi video Douyin that: sub nho nam o 76-81% chieu cao, nguoi dung che nua duoi khung hinh
        # nen ham tu do (so mat do net chu voi phan giua) bao "khong co sub". Khai vung_sub thi dung vung nay.
        h0 = kich_thuoc(goc)[1]
        co, y1, y2 = True, int(float(vs[0]) * h0), int(float(vs[1]) * h0)
    else:
        co, y1, y2 = co_sub_cung(goc)
    if not co:
        shutil.copy2(goc, ra)
        ghi_log(d, "clean: khong thay sub cung, chep nguyen video goc. Video CO sub Trung ma khong bi lam mo: "
                   "xem 1 khung hinh, khai \"vung_sub\": [tu, den] (ti le chieu cao) trong cau_hinh.json roi chay lai voi --lam-lai")
        return ra
    w, h = kich_thuoc(goc)
    cao = y2 - y1
    # boxblur: ban kinh kenh mau phai < cao/4 (kenh mau yuv420 cao bang nua). Dai sub 70px voi ban kinh 20 bao
    # "Invalid chroma_param radius value 20" -> tu co ban kinh theo chieu cao dai.
    r = max(1, min(20, cao // 4 - 1))
    loc = f"[0:v]split[a][b];[b]crop={w}:{cao}:0:{y1},boxblur={r}:3[m];[a][m]overlay=0:{y1},format=yuv420p[v]"
    chay(["ffmpeg", "-y", "-i", str(goc), "-filter_complex", loc, "-map", "[v]", "-map", "0:a?", "-c:v", "libx264",
          "-preset", "veryfast", "-crf", "20", "-c:a", "copy", str(ra)])
    (d / "vung_sub.json").write_text(json.dumps({"y1": y1, "y2": y2, "h": h}), encoding="utf-8")  # de buoc 5 dat sub Viet de len
    ghi_log(d, f"clean: thay sub cung, lam mo vung y={y1}-{y2} (cao {cao}px / {h}px)")
    return ra


def transcribe(ten):
    """3. faster-whisper nghe tieng Trung -> srt/transcript_zh.srt"""
    d = thu_muc(ten)
    ra = d / "srt" / "transcript_zh.srt"
    if da_co(ra):
        return ra
    from faster_whisper import WhisperModel
    import soundfile as sf
    t0 = time.time()
    # Thu that 01/12/2026: faster-whisper 1.2.1 doc file qua thu vien av, ban av cai kem vieneu bao loi
    # "open() got an unexpected keyword argument 'metadata_errors'". Tach am thanh bang ffmpeg roi dua mang so vao.
    wav = d / "_am_thanh_16k.wav"
    chay(["ffmpeg", "-y", "-i", str(d / "video_clean.mp4"), "-vn", "-ac", "1", "-ar", "16000", str(wav)])
    am, _ = sf.read(wav, dtype="float32")
    m = WhisperModel(CAU_HINH["whisper_model"], device="cpu", compute_type="int8")
    seg, info = m.transcribe(am, language="zh", vad_filter=True)
    ds = [[s.start, s.end, s.text.strip()] for s in seg if s.text.strip()]
    ghi_srt(ds, ra)
    ghi_log(d, f"transcribe: {len(ds)} cau, model {CAU_HINH['whisper_model']}, {time.time() - t0:.1f} giay")
    return ra


def kiem_dich(ten):
    """Kiem sub_viet.srt: timing tang dan, khong trong, <= max_tu tu/cau, phu het cac doan tieng Trung, giu so."""
    d = thu_muc(ten)
    f_vi, f_zh = d / "srt" / "sub_viet.srt", d / "srt" / "transcript_zh.srt"
    if not f_vi.exists():
        return [f"chua co {f_vi.name}"]
    vi, zh, loi = doc_srt(f_vi), doc_srt(f_zh), []
    dai = do_dai(d / "video_clean.mp4")
    for i, (a, b, t) in enumerate(vi, 1):
        if not t:
            loi.append(f"cau {i} trong")
        if b <= a or b > dai + 0.5:
            loi.append(f"cau {i} timing sai ({tg(a)} -> {tg(b)})")
        if i > 1 and a < vi[i - 2][0]:
            loi.append(f"cau {i} bat dau truoc cau {i - 1}")
        if len(t.split()) > CAU_HINH["max_tu"]:
            loi.append(f"cau {i} co {len(t.split())} tu (toi da {CAU_HINH['max_tu']})")
    for j, (a, b, t) in enumerate(zh, 1):
        if not any(x < b and y > a for x, y, _ in vi):
            loi.append(f"doan tieng Trung {j} ({tg(a)}) khong co sub Viet nao")
        so = re.findall(r"\d+(?:[.,]\d+)?", t)
        gan = " ".join(x[2] for x in vi if x[0] < b and x[1] > a)
        for s in so:
            if s not in gan.replace(".", "").replace(",", "") and s not in gan:
                loi.append(f"so {s} o doan {j} khong thay trong sub Viet")
    return loi


def translate(ten):
    """4. Buoc nay do AI agent lam theo quy tac dich trong SKILL.md: doc transcript_zh.srt, viet srt/sub_viet.srt.
    Ham chi kiem file agent viet ra; chua co hoac sai quy tac thi dung lai (ma thoat 3)."""
    d = thu_muc(ten)
    loi = kiem_dich(ten)
    if loi:
        ghi_log(d, "translate: CHO DICH / CAN SUA:\n  - " + "\n  - ".join(loi[:30]))
        print(f"\n>> Agent: dich {d / 'srt' / 'transcript_zh.srt'} theo quy tac trong SKILL.md, luu thanh {d / 'srt' / 'sub_viet.srt'}, roi chay lai.")
        sys.exit(3)
    ghi_log(d, f"translate: sub_viet.srt dat ({len(doc_srt(d / 'srt' / 'sub_viet.srt'))} cau)")
    return d / "srt" / "sub_viet.srt"


def burn(ten):
    """5. Burn sub Viet: chu trang, vien den, duoi giua, 1-2 dong."""
    d = thu_muc(ten)
    ra = d / "video_sub.mp4"
    if da_co(ra):
        return ra
    w, h = kich_thuoc(d / "video_clean.mp4")
    # Co chu va le tinh theo khung 288 dong cua libass (khong phu thuoc do phan giai). Thu that 01/12/2026:
    # co 16 ra 3 dong tren video doc 720x1280 -> doc 11 (video doc) / 16 (video ngang) cho 1-2 dong.
    co = 11 if h > w else 16
    le = 17                                            # khoang 6% chieu cao tinh tu mep duoi
    f_vung = d / "vung_sub.json"
    if f_vung.exists():                                # dat sub Viet de len vung sub Trung da lam mo
        v = json.loads(f_vung.read_text(encoding="utf-8"))
        le = max(8, round((v["h"] - v["y2"]) / v["h"] * 288))
    style = (f"FontName=Arial,FontSize={co},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,"
             f"Outline=1.5,Shadow=0,Bold=1,Alignment=2,MarginV={le},WrapStyle=0")
    # chay trong thu muc video de duong dan srt khong co o dia (tranh loi dau ':' cua bo loc subtitles tren Windows)
    chay(["ffmpeg", "-y", "-i", "video_clean.mp4", "-vf", f"subtitles=srt/sub_viet.srt:force_style='{style}'",
          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "copy", "video_sub.mp4"], cwd=d)
    ghi_log(d, f"burn: xong video_sub.mp4 (co chu {co}, le duoi {le}/288, khung {w}x{h})")
    return ra


def chon_giong(tts):
    # VieNeu 3.8.6 tra ve danh sach (nhan, ten), vd ("⭐ Trúc Ly — Nữ · Bắc · Phong cách tự nhiên", "Trúc Ly")
    ten = CAU_HINH["giong"]
    if ten:
        return ten
    for v in tts.list_preset_voices():
        nhan = (v[0] if isinstance(v, (list, tuple)) else str(v)).lower()
        if "nữ · bắc" in nhan:
            return v[1] if isinstance(v, (list, tuple)) else v
    sys.exit("Khong tu tim duoc giong nu Bac. Chay: python -c \"from vieneu import Vieneu; print(Vieneu(mode='v3turbo').list_preset_voices())\" roi ghi ten giong vao cau_hinh.json, muc 'giong'")


def tts(ten):
    """6. VieNeu v3 Turbo doc tung cau sub_viet.srt, dat dung moc thoi gian -> voice_viet.wav dai bang video."""
    import numpy as np, soundfile as sf
    d = thu_muc(ten)
    ra = d / "voice_viet.wav"
    if da_co(ra):
        return ra
    from vieneu import Vieneu
    t0 = time.time()
    m = Vieneu(mode="v3turbo")
    giong = chon_giong(m)
    tam = d / "_tts"
    tam.mkdir(exist_ok=True)
    cau = doc_srt(d / "srt" / "sub_viet.srt")
    dai = do_dai(d / "video_clean.mp4")
    sr, track, canh_bao = None, None, []
    for i, (a, b, t) in enumerate(cau):
        f, f_chu = tam / f"cau_{i + 1:03d}.wav", tam / f"cau_{i + 1:03d}.txt"
        dau = f"{giong}|{t}"                                   # chi doc lai cau nao doi chu hoac doi giong
        if not f.exists() or not f_chu.exists() or f_chu.read_text(encoding="utf-8") != dau:
            m.save(m.infer(t, voice=giong), str(f))
            f_chu.write_text(dau, encoding="utf-8")
        x, r = sf.read(f, dtype="float32")
        if x.ndim > 1:
            x = x.mean(axis=1)
        if sr is None:
            sr, track = r, np.zeros(int((dai + 1) * r), dtype="float32")
        toc = float(CAU_HINH["toc_do"])
        khung = (cau[i + 1][0] if i + 1 < len(cau) else dai) - a      # duoc doc tran sang khoang lang toi cau sau
        if len(x) / sr / toc > khung > 0:
            can = min(1.5, len(x) / sr / khung)
            canh_bao.append(f"cau {i + 1} dai {len(x) / sr:.1f}s, khung {khung:.1f}s -> tang toc {can:.2f}")
            toc = max(toc, can)
        if abs(toc - 1.0) > 0.01:
            f2 = tam / f"cau_{i + 1:03d}_x{toc:.2f}.wav"
            chay(["ffmpeg", "-y", "-i", str(f), "-filter:a", f"atempo={toc:.3f}", str(f2)])
            x, _ = sf.read(f2, dtype="float32")
            if x.ndim > 1:
                x = x.mean(axis=1)
        s = int(a * sr)
        e = min(len(track), s + len(x))
        track[s:e] += x[:e - s]
    track = np.clip(track[:int(dai * sr)], -1, 1)
    sf.write(ra, track, sr)
    ghi_log(d, f"tts: {len(cau)} cau, giong '{giong}', toc do {CAU_HINH['toc_do']}, {time.time() - t0:.1f} giay"
            + ("".join("\n  CANH BAO " + c for c in canh_bao) if canh_bao else ""))
    return ra


def tron_tieng(d):
    """Tron tieng goc (nhac nen + loi goc) voi giong Viet: cho nao giong Viet dang doc thi ha tieng goc xuong
    (ducking), het cau thi tra lai muc cu. Do cho co giong tren chinh voice_viet.wav nen khop tung cau."""
    import numpy as np, soundfile as sf
    v, sr = sf.read(d / "voice_viet.wav", dtype="float32")
    if v.ndim > 1:
        v = v.mean(axis=1)
    f_goc = d / "_tieng_goc.wav"
    chay(["ffmpeg", "-y", "-i", str(d / "video_sub.mp4"), "-vn", "-ac", "2", "-ar", str(sr), str(f_goc)])
    g, _ = sf.read(f_goc, dtype="float32")
    if g.ndim == 1:
        g = np.stack([g, g], axis=1)
    n = min(len(v), len(g))
    v, g = v[:n], g[:n]
    # 1) chia khung 10 ms, khung nao giong Viet du to la "dang doc"
    hop = sr // 100
    k = n // hop
    rms = np.sqrt((v[:k * hop].reshape(k, hop) ** 2).mean(axis=1))
    co = rms > 0.01
    # 2) noi rong: ha truoc 0.15 s, giu sau 0.4 s (lap ca khoang nghi giua cac tu, tranh nhac nen nhap nho)
    truoc, sau = 15, 40
    mo = np.zeros(k, dtype=bool)
    for i in np.flatnonzero(co):
        mo[max(0, i - truoc):i + sau] = True
    # 3) muc tieng goc: binh thuong / khi long, lam muot 0.25 s de len xuong em
    binh, ha = float(CAU_HINH["tieng_goc"]), float(CAU_HINH["tieng_goc_khi_long"])
    muc = np.where(mo, ha, binh).astype("float32")
    w = 25
    muc = np.convolve(np.pad(muc, (w // 2, w - 1 - w // 2), mode="edge"), np.ones(w) / w, mode="valid")
    gain = np.interp(np.arange(n), np.arange(k) * hop + hop / 2, muc).astype("float32")
    x = g * gain[:, None] + v[:, None] * float(CAU_HINH["giong_viet"])
    dinh = float(np.abs(x).max())
    if dinh > 0.98:                                       # tranh vo tieng khi cong 2 nguon
        x *= 0.98 / dinh
    ra = d / "_am_thanh_tron.wav"
    sf.write(ra, x, sr)
    f_goc.unlink(missing_ok=True)
    return ra, float(mo.mean())


def mux(ten):
    """7. Ghep giong Viet vao video_sub.mp4 -> final/video_final.mp4. tieng_goc > 0 thi giu tieng goc va
    tu ha nho khi co giong Viet; tieng_goc = 0 thi tat tieng goc nhu cu."""
    d = thu_muc(ten)
    ra = d / "final" / "video_final.mp4"
    if da_co(ra):
        return ra
    am, ghi_chu = d / "voice_viet.wav", "tat tieng goc"
    if float(CAU_HINH["tieng_goc"]) > 0 and "audio" in chay(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type",
                                                          "-of", "csv=p=0", str(d / "video_sub.mp4")]):
        am, ty_le = tron_tieng(d)
        ghi_chu = (f"giu tieng goc {CAU_HINH['tieng_goc']}, ha xuong {CAU_HINH['tieng_goc_khi_long']} khi long "
                   f"({ty_le:.0%} thoi luong)")
    chay(["ffmpeg", "-y", "-i", str(d / "video_sub.mp4"), "-i", str(am), "-map", "0:v", "-map", "1:a",
          "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(ra)])
    ghi_log(d, f"mux: xong {ra.relative_to(GOC)} ({do_dai(ra):.1f} giay), {ghi_chu}")
    return ra


# ---------- dieu phoi ----------
def toi_buoc5(nguon, ten):
    download(nguon, ten)
    clean(ten)
    transcribe(ten)
    translate(ten)
    burn(ten)


def main():
    global LAM_LAI
    p = argparse.ArgumentParser()
    p.add_argument("lenh")
    p.add_argument("a", nargs="?")
    p.add_argument("b", nargs="?")
    p.add_argument("--mode", default="duyet", choices=["duyet", "full"])
    p.add_argument("--ten")
    p.add_argument("--toc-do", type=float)
    p.add_argument("--lam-lai", action="store_true")
    g = p.parse_args()
    LAM_LAI = g.lam_lai
    if g.toc_do:
        CAU_HINH["toc_do"] = g.toc_do
    if g.lenh == "run":
        ten = g.ten or ten_moi()
        toi_buoc5(g.a, ten)
        if g.mode == "full":
            tts(ten); mux(ten)
        else:
            print(f"\nDUNG DE DUYET: output/{ten}/video_sub.mp4 va output/{ten}/srt/sub_viet.srt. On thi chay: python pipeline.py tiep {ten}")
    elif g.lenh == "batch":
        links = [x.strip() for x in Path(g.a).read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
        for link in links:
            ten = ten_moi()
            print(f"\n=== {ten}: {link}")
            try:
                toi_buoc5(link, ten)
                if g.mode == "full":
                    tts(ten); mux(ten)
            except SystemExit as e:
                print(f"  {ten} dung o buoc dang lam ({e}). Lam tiep video sau.")
    elif g.lenh == "tiep":
        LAM_LAI = False
        tts(g.a); mux(g.a)
    elif g.lenh == "sua-sub":
        d = thu_muc(g.a)
        shutil.copy2(g.b, d / "srt" / "sub_viet.srt")
        loi = kiem_dich(g.a)
        if loi:
            sys.exit("Sub moi chua dat:\n  - " + "\n  - ".join(loi))
        LAM_LAI = True
        burn(g.a); tts(g.a); mux(g.a)
    elif g.lenh == "sua-voice":
        LAM_LAI = True
        tts(g.a); mux(g.a)
    elif g.lenh == "lech":
        d, dt = thu_muc(g.a), float(g.b)
        f = d / "srt" / "sub_viet.srt"
        shutil.copy2(f, d / "srt" / f"sub_viet_truoc_lech_{time.strftime('%H%M%S')}.srt")
        ghi_srt([[max(0, a + dt), max(0.05, b + dt), t] for a, b, t in doc_srt(f)], f)
        ghi_log(d, f"lech: doi timing sub {dt:+.2f} giay")
        LAM_LAI = True
        burn(g.a); tts(g.a); mux(g.a)
    elif g.lenh == "kiem-dich":
        loi = kiem_dich(g.a)
        print("DAT" if not loi else "CHUA DAT:\n  - " + "\n  - ".join(loi))
        sys.exit(0 if not loi else 3)
    elif g.lenh == "buoc":
        ham = {"download": download, "clean": clean, "transcribe": transcribe, "translate": translate,
               "burn": burn, "tts": tts, "mux": mux}[g.a]
        if g.a == "download":
            ham(g.b, g.ten or ten_moi())
        else:
            ham(g.b)
    else:
        sys.exit("Lenh khong dung. Xem danh sach lenh o dau file pipeline.py")


if __name__ == "__main__":
    main()
