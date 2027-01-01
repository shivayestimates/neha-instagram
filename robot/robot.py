"""Neha's Instagram robot. You do not need to edit this file.

photos/2027-02/05/  = the photo set for 5 February 2027
reels/2027-02/05/   = the Reel for 5 February 2027
Each folder holds the files and a caption.txt.
The folders can also come inside zip packs, added to the repository's Releases page.
"""
import calendar, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, time
import urllib.error, urllib.parse, urllib.request, zipfile
from datetime import datetime, timedelta, timezone

ROOT = os.environ.get("ROBOT_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IG, FB = "https://graph.instagram.com/v27.0", "https://graph.facebook.com/v27.0"   # the token decides which one
POLL = float(os.environ.get("POLL_SECONDS", "15"))
IST = timezone(timedelta(hours=5, minutes=30))
EARLY, REMIND, LATE = timedelta(minutes=20), timedelta(minutes=40), timedelta(hours=3)
PHOTO, VIDEO = (".jpg", ".jpeg", ".png", ".webp"), (".mp4", ".mov", ".m4v")
PIECE = re.compile(r"(.+)_(\d+)of(\d+)\.piece$", re.I)   # a big video cut into pieces: reel.mp4_1of3.piece
EMPTY = "WRITE THE CAPTION HERE"
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
STATE, TOKEN, PACKS = "robot/posted.json", "robot/token.json", "robot/packs.json"


class Problem(Exception):
    pass


def path(*p):
    return os.path.join(ROOT, *p)


def read_json(name, default=None):
    try:
        with open(path(name), encoding="utf-8-sig") as f:
            return json.load(f)
    except FileNotFoundError:
        if default is None:
            raise Problem(f"{name} is missing.")
        return default
    except ValueError as e:
        raise Problem(f"{name} has a typing mistake: {e}")


def write_json(name, value):
    with open(path(name), "w", encoding="utf-8") as f:
        json.dump(value, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")


def now():
    fake = os.environ.get("FAKE_NOW")
    return datetime.strptime(fake, "%Y-%m-%d %H:%M").replace(tzinfo=IST) if fake else datetime.now(IST)


def to_ist(stamp):
    """Instagram's time of a post, as Indian time."""
    try:
        return f"{datetime.strptime(stamp, '%Y-%m-%dT%H:%M:%S%z').astimezone(IST):%Y-%m-%dT%H:%M:%S}"
    except (TypeError, ValueError):
        return "9999"


def natural(name):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r"(\d+)", name)]


def all_files():
    """Every file in photos and reels. On GitHub the names come from git, so large videos are not downloaded."""
    if os.environ.get("ROBOT_GIT"):
        out = subprocess.run(["git", "-C", ROOT, "ls-files", "-z", "photos", "reels"], capture_output=True, check=True).stdout
        return [x for x in out.decode("utf-8").split("\0") if x]
    return [os.path.relpath(os.path.join(d, n), ROOT).replace(os.sep, "/")
            for k in ("photos", "reels") for d, _, names in os.walk(path(k)) for n in names]


# ---------- zip packs on the Releases page ----------
class Online(io.RawIOBase):
    """A file on the web that is read in parts, so a big pack is never downloaded whole."""

    def __init__(self, url):
        self.url, self.at = url, 0
        with self._get(0, 0) as r:
            self.size = int(r.headers["Content-Range"].split("/")[1])

    def _get(self, a, b):
        for n in range(4):
            try:
                r = urllib.request.urlopen(urllib.request.Request(self.url, headers={"Range": f"bytes={a}-{b}"}), timeout=90)
                if r.status == 206:
                    return r
                raise OSError("the file cannot be read in parts")
            except OSError:
                if n == 3:
                    raise
                time.sleep(min(POLL, 3) * (n + 1))

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, n, how=0):
        self.at = n + (0, self.at, self.size)[how]
        return self.at

    def readinto(self, buf):
        if self.at >= self.size or not len(buf):
            return 0
        want = min(len(buf), self.size - self.at)
        with self._get(self.at, self.at + want - 1) as r:
            data = r.read()
        if len(data) != want:
            raise OSError("the download stopped early")
        buf[:want] = data
        self.at += want
        return want


def open_pack(url):
    return zipfile.ZipFile(io.BufferedReader(Online(url), 1 << 20))


def look_for_packs():
    """Makes a list of what is inside every zip on the Releases page. Packs already listed are not opened again."""
    req = urllib.request.Request(f"{os.environ.get('GITHUB_API_URL', 'https://api.github.com')}/repos/{os.environ['GITHUB_REPOSITORY']}/releases?per_page=100",
                                 headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        releases = json.load(r)
    old, new = {p["id"]: p for p in read_json(PACKS, [])}, []
    for rel in releases:
        for a in rel["assets"]:
            if rel["draft"] or not a["name"].lower().endswith(".zip") or a.get("state") != "uploaded":
                continue
            if a["id"] in old:
                new.append(old[a["id"]])
                continue
            pack = dict(id=a["id"], name=a["name"], added=a["created_at"], url=a["browser_download_url"], files={}, captions={})
            try:
                with open_pack(pack["url"]) as z:
                    for n in z.namelist():
                        m = re.search(r"(?:^|/)((?:photos|reels)/20\d\d-\d\d/\d\d/[^/]+)$", n.replace("\\", "/"))
                        if not m or os.path.basename(n).startswith("."):
                            continue
                        pack["files"][m[1]] = n
                        if m[1].lower().endswith("/caption.txt"):
                            pack["captions"][m[1]] = decode(z.read(n))
                if not pack["files"]:
                    pack["wrong"] = "there are no day folders like photos/2027-02/05 inside"
            except (zipfile.BadZipFile, OSError) as e:
                print(f"Could not open {a['name']}: {e}")
                new.append(dict(pack, id=0, files={}, captions={}, wrong="this zip does not open, upload it again"))
                continue
            new.append(pack)
    write_json(PACKS, sorted(new, key=lambda p: (p["added"], p["name"])))


def decode(raw):
    for enc in (["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "cp1252"]):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return ""


def days():
    """What each day has: names of its files, the pack they are in, and the caption's text.
    A newer pack replaces a day from an older one. Files put in the repository itself come first."""
    found, wrong = {}, []
    for pack in read_json(PACKS, []):
        if pack.get("wrong"):
            wrong.append((pack["name"], pack["wrong"]))
        group = {}
        for f in pack["files"]:
            group.setdefault(f.rsplit("/", 1)[0], []).append(f.rsplit("/", 1)[1])
        for day, names in group.items():
            text = next((n for n in names if n.lower() == "caption.txt"), None)
            found[day] = dict(names=names, pack=pack, caption=pack["captions"].get(f"{day}/{text}"))
    own = {}
    for f in all_files():
        part = f.split("/")
        if part[-1].startswith(".") or part[-1] in ("Thumbs.db", "desktop.ini"):
            continue
        if len(part) != 4:
            wrong.append((f, "put files inside a day folder, like photos/2027-02/05"))
            continue
        own.setdefault("/".join(part[:3]), []).append(part[3])
    for day, names in own.items():
        text = next((n for n in names if n.lower() == "caption.txt"), None)
        caption = decode(open(path(day, text), "rb").read()) if text else None
        if text and len(names) == 1 and day in found:     # only a new caption: keep the pack's photos or video
            if EMPTY not in caption:
                found[day] = dict(found[day], caption=caption)
            continue
        found[day] = dict(names=names, pack=None, caption=caption)
    return found, wrong


def read_caption(text):
    extra, lines = {}, text.replace("\r\n", "\n").split("\n")
    while lines:                                  # TIME: and SONG: may stand at the top
        m = re.match(r"\s*(TIME|SONG)\s*:\s*(.*)$", lines[0], re.I)
        if m:
            extra[m[1].upper()] = m[2].strip()
        elif lines[0].strip():
            break
        lines.pop(0)
    return "\n".join(lines).strip(), extra


def read_item(kind, month, day, names, settings, pack=None, words=None):
    """One day's post. None if the folder has no photos or video yet."""
    here = f"{kind}/{month}/{day}"
    names = sorted((n for n in names if not n.startswith(".") and n not in ("Thumbs.db", "desktop.ini")), key=natural)
    text = [n for n in names if n.lower() == "caption.txt"]
    pieces = [n for n in names if kind == "reels" and PIECE.match(n) and PIECE.match(n)[1].lower().endswith(VIDEO)]
    files = [path(here, n) for n in names if n.lower().endswith(PHOTO if kind == "photos" else VIDEO)]
    other = [n for n in names if n not in text and n not in pieces and path(here, n) not in files]
    if other:
        raise Problem(f"this file cannot be used here: {other[0]}")
    if pieces:
        found = {(m[1], int(m[3])) for m in map(PIECE.match, pieces)}
        total = next(iter(found))[1]
        if files or len(found) > 1:
            raise Problem("there is more than one video, keep only one")
        gone = sorted(set(range(1, total + 1)) - {int(PIECE.match(n)[2]) for n in pieces})
        if gone:
            raise Problem(f"piece {gone[0]} of {total} of the video is missing, upload it again")
        files = [path(here, n) for n in pieces]
    if not files or (words or "").strip().upper() == "SKIP":
        return None
    if kind == "photos" and len(files) > 10:
        raise Problem(f"there are {len(files)} photos, and Instagram takes 10 at most")
    if kind == "reels" and len(files) > 1 and not pieces:
        raise Problem("there is more than one video, keep only one")
    if words is None:
        raise Problem("caption.txt is missing")
    caption, extra = read_caption(words)
    if not caption or EMPTY in caption:
        raise Problem("the caption is not written yet")
    if len(caption) > 2200 or len(re.findall(r"#\w", caption)) > 30:
        raise Problem("the caption is too long (2200 letters, 30 hashtags at most)")
    date = datetime.strptime(f"{month}-{day}", "%Y-%m-%d")
    clock = extra.get("TIME") or settings["times"][kind][DAYS[date.weekday()]]
    for form in ("%H:%M", "%I:%M %p", "%I:%M%p"):
        try:
            at = datetime.strptime(clock.strip().upper(), form)
            break
        except ValueError:
            at = None
    if at is None:
        raise Problem(f"this time is not clear: {clock}. Write it like 18:40 or 6:40 PM")
    if not 9 <= at.hour <= 21:
        raise Problem(f"the time {clock} is outside 9:00 AM to 9:59 PM, when the robot works")
    return dict(id=f"{kind}/{month}/{day}", kind=kind, files=files, caption=caption, song=extra.get("SONG", ""), pack=pack,
                when=date.replace(hour=at.hour, minute=at.minute, tzinfo=IST))


def read_all():
    """All posts, and a list of everything that is wrong."""
    settings, items, bad = read_json("settings.json"), [], []
    for kind in ("photos", "reels"):
        for d in DAYS:
            if d not in settings.get("times", {}).get(kind, {}):
                raise Problem(f"settings.json has no time for {kind} on {d}")
    found, wrong = days()
    bad += wrong
    for day_id, x in sorted(found.items()):
        (kind, month, day), names = day_id.split("/"), x["names"]
        where = f"{kind}/{month}/{day}"
        if not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", month):
            bad.append((where, "name the month folder like 2027-02"))
            continue
        last = calendar.monthrange(int(month[:4]), int(month[5:]))[1]
        if not re.fullmatch(r"\d\d", day) or not 1 <= int(day) <= last:
            bad.append((where, f"name the day folder 01 to {last}"))
            continue
        try:
            item = read_item(kind, month, day, names, settings, x["pack"], x["caption"])
            if item:
                items.append(item)
        except Problem as e:
            bad.append((where, str(e)))
    return sorted(items, key=lambda i: i["when"]), bad


def due(items, state, t):
    for i in items:
        lead = REMIND if i["song"] else EARLY
        if i["id"] not in state and i["when"] - lead <= t <= i["when"] + LATE:
            return i
    return None


def find(item_id):
    item_id = item_id.strip().strip("/")
    items, bad = read_all()
    for i in items:
        if i["id"] == item_id:
            return i
    raise Problem(dict(bad).get(item_id) or f"Nothing found at {item_id}. Write it like photos/2027-02/05")


# ---------- getting files ready ----------
def prepare(item, out):
    """Makes copies that Instagram accepts. The files in the repository are never changed."""
    os.makedirs(out, exist_ok=True)
    if item["pack"]:                              # take only this day's files out of the pack
        box = tempfile.mkdtemp()
        try:
            with open_pack(item["pack"]["url"]) as z:
                for n, f in enumerate(item["files"]):
                    name = os.path.relpath(f, ROOT).replace(os.sep, "/")
                    item["files"][n] = os.path.join(box, os.path.basename(f))
                    with z.open(item["pack"]["files"][name]) as a, open(item["files"][n], "wb") as b:
                        shutil.copyfileobj(a, b, 1 << 20)
        except (zipfile.BadZipFile, OSError, KeyError) as e:
            raise Problem(f"{item['pack']['name']} could not be read ({e}). If you replaced it, wait 15 minutes and try again")
    if item["kind"] == "photos":
        from PIL import Image, ImageOps
        for n, f in enumerate(item["files"], 1):
            im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
            w, h = im.size
            if w / h < 0.8:                       # too tall: keep the top, where the face is
                new = int(w / 0.8)
                top = int((h - new) * 0.2)
                im = im.crop((0, top, w, top + new))
            elif w / h > 1.91:
                new = int(h * 1.91)
                im = im.crop(((w - new) // 2, 0, (w - new) // 2 + new, h))
            if im.width > 1440:
                im = im.resize((1440, round(im.height * 1440 / im.width)), Image.LANCZOS)
            for q in (95, 90, 85, 75):
                im.save(os.path.join(out, f"{n}.jpg"), quality=q, subsampling=0)
                if os.path.getsize(os.path.join(out, f"{n}.jpg")) < 7_800_000:
                    break
        return
    try:
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        ff = "ffmpeg"
    src, dst = item["files"][0], os.path.join(out, "1.mp4")
    if PIECE.match(os.path.basename(src)):
        src = os.path.join(out, "joined.tmp")
        with open(src, "wb") as whole:
            for f in item["files"]:
                with open(f, "rb") as part:
                    shutil.copyfileobj(part, whole)
    info = subprocess.run([ff, "-hide_banner", "-i", src], capture_output=True, text=True, errors="replace").stderr
    video = next((x for x in info.split("\n") if " Video: " in x), "")
    audio = next((x for x in info.split("\n") if " Audio: " in x), "")
    if not video:
        raise Problem("the video file does not open")
    good = "h264" in video and "yuv420p" in video and "10" not in re.findall(r"yuv420p(10)?", video)
    v = ["-c:v", "copy"] if good else ["-vf", "scale='min(1920,iw)':-2", "-c:v", "libx264", "-crf", "17",
                                       "-maxrate", "24M", "-bufsize", "48M", "-pix_fmt", "yuv420p"]
    a = (["-c:a", "copy"] if "aac" in audio else ["-c:a", "aac", "-b:a", "128k"]) if audio else ["-an"]
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", src, "-map", "0:v:0", "-map", "0:a:0?", *v, *a,
                    "-movflags", "+faststart", dst], check=True)
    if src.endswith("joined.tmp"):
        os.remove(src)


# ---------- Instagram ----------
def call(method, where, **data):
    token = os.environ.get("IG_TOKEN", "").strip()
    if not token:
        raise Problem("The IG_TOKEN secret is missing. See Part D of the guide.")
    api = os.environ.get("IG_API") or (IG if token.startswith("IG") else FB)
    url, body = f"{api}/{where}", None
    if method == "GET" and data:
        url += "?" + urllib.parse.urlencode(data)
    elif data:
        body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, method=method, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        text, hint = e.read().decode("utf-8", "replace"), ""
        try:
            err = json.loads(text)["error"]
            text = f"{err.get('message')} {err.get('error_user_msg') or ''} (code {err.get('code')})"
            hint = " The token has probably expired: make a new one, Part D of the guide." if err.get("code") == 190 else ""
        except (ValueError, KeyError, TypeError):
            pass
        raise Problem(f"Instagram refused the request: {text}{hint}") from None
    except (urllib.error.URLError, TimeoutError) as e:
        raise Problem(f"Instagram did not answer: {e}") from None


def account():
    """Neha's account, for a token from Meta's Unified login or from the older Instagram login."""
    if os.environ.get("IG_TOKEN", "").strip().startswith("IG"):
        me = call("GET", "me", fields="user_id,username")
        return me["user_id"], me.get("username")
    found = call("GET", "me/assigned_instagram_accounts", fields="id,username").get("data", [])
    want = read_json("settings.json").get("instagram_username", "").strip().lstrip("@").lower()
    if want:
        found = [a for a in found if a.get("username", "").lower() == want]
    if not found:
        raise Problem("The token works, but it has no Instagram account" + (f" named {want}" if want else "") + ". Make the token again and choose Neha's account, Part D of the guide.")
    if len(found) > 1:
        raise Problem("The token has several accounts: " + ", ".join(a.get("username", "?") for a in found) + ". Write the right one in settings.json, next to instagram_username.")
    return found[0]["id"], found[0].get("username")


def wait_online(url, size, limit=300):
    end = time.time() + limit
    while time.time() < end:
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as r:
                if int(r.headers.get("Content-Length") or 0) == size:
                    return
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(min(POLL, 10))
    raise Problem("The files did not come online in time. Check Settings > Pages, Part C of the guide.")


def wait_ready(box, limit=1200):
    end = time.time() + limit
    while time.time() < end:
        r = call("GET", box, fields="status_code,status")
        if r.get("status_code") in ("FINISHED", "PUBLISHED"):
            return
        if r.get("status_code") in ("ERROR", "EXPIRED"):
            raise Problem(f"Instagram could not use the file: {r.get('status')}")
        time.sleep(POLL)
    raise Problem("Instagram took too long to get the file ready.")


def remember(item_id, value):
    state = read_json(STATE, {})
    state[item_id] = value
    write_json(STATE, state)


def publish(item, ready, base, at_once):
    user, _ = account()
    recent = call("GET", f"{user}/media", fields="caption,timestamp", limit=10).get("data", [])
    day_ago = f"{now() - timedelta(hours=12):%Y-%m-%dT%H:%M:%S}"
    if any((m.get("caption") or "").strip() == item["caption"] and to_ist(m.get("timestamp")) > day_ago for m in recent):
        print("A post with this caption is already on the profile, so nothing was posted.")
        return remember(item["id"], "already on profile")
    urls = []
    for n in sorted(os.listdir(ready), key=natural):
        urls.append(f"{base.rstrip('/')}/{n}")
        wait_online(urls[-1], os.path.getsize(os.path.join(ready, n)))
    label = {"is_ai_generated": "true"} if read_json("settings.json").get("ai_label", True) else {}
    if item["kind"] == "reels":
        box = call("POST", f"{user}/media", media_type="REELS", video_url=urls[0], share_to_feed="true",
                   caption=item["caption"], **label)["id"]
    elif len(urls) == 1:
        box = call("POST", f"{user}/media", image_url=urls[0], caption=item["caption"], **label)["id"]
    else:                                         # the AI label goes on the set, not on each photo
        kids = [call("POST", f"{user}/media", image_url=u, is_carousel_item="true")["id"] for u in urls]
        for k in kids:
            wait_ready(k)
        box = call("POST", f"{user}/media", media_type="CAROUSEL", children=",".join(kids),
                   caption=item["caption"], **label)["id"]
    wait_ready(box)
    pause = 0 if at_once else (item["when"] - now()).total_seconds()
    if pause > 0:
        print(f"Ready. Waiting {int(pause)} seconds for the planned time.", flush=True)
        time.sleep(pause)
    post = call("POST", f"{user}/media_publish", creation_id=box)["id"]
    print("Posted:", item["id"])
    remember(item["id"], post)


# ---------- reports ----------
def report():
    items, bad = read_all()
    state, t = read_json(STATE, {}), now()
    nxt = [i for i in items if i["id"] not in state and i["when"] + LATE >= t]
    out = [f"## {len(nxt)} posts waiting"]
    if bad:
        out += ["", f"### {len(bad)} things to fix", "These will not be posted until you fix them.", ""]
        out += [f"- **{a}**: {b}" for a, b in bad]
    if nxt:
        out += ["", "| When | What | How | Caption |", "|---|---|---|---|"]
        for i in nxt:
            how = f"By hand, song: {i['song']}" if i["song"] else "Automatic"
            what = f"{len(i['files'])} photo{'s' * (len(i['files']) > 1)}" if i["kind"] == "photos" else "Reel"
            first = i["caption"].split("\n")[0][:50]
            out.append("| " + " | ".join(x.replace("|", "/") for x in (f"{i['when']:%a %d %b, %I:%M %p}", what, how, first)) + " |")
    return "\n".join(out), len(bad)


def warnings():
    """Title and text of messages worth sending today."""
    out, t = [], now()
    items, _ = read_all()
    left = [i for i in items if i["when"] > t]
    if items and (not left or left[-1]["when"] - t < timedelta(days=4)):
        end = f"The last post is on {max(i['when'] for i in items):%d %B %Y}."
        out.append((f"Add new posts after {max(i['when'] for i in items):%d %B %Y}", f"{end} Add the next month's photos and Reels. See \"Every new month\" in the guide."))
    token = os.environ.get("IG_TOKEN", "").strip()
    if token:
        mark, seen = hashlib.sha256(token.encode()).hexdigest()[:12], read_json(TOKEN, {})
        if seen.get("mark") != mark:
            seen = dict(mark=mark, since=f"{t:%Y-%m-%d}")
            write_json(TOKEN, seen)
        end = datetime.strptime(seen["since"], "%Y-%m-%d").replace(tzinfo=IST) + timedelta(days=60)
        if not token.startswith("IG"):            # Meta can say when this kind of token ends; 0 means never
            try:
                when = call("GET", "debug_token", input_token=token)["data"]["expires_at"]
                end = datetime.fromtimestamp(when, IST) if when else None
            except (Problem, KeyError, TypeError):
                pass
        if end and end - t < timedelta(days=12):
            out.append((f"Make a new Instagram token before {end - timedelta(days=2):%d %B %Y}",
                        "The token stops working soon. Follow Part D of the guide and replace IG_TOKEN."))
    return out


def output(**values):
    text = "".join(f"{k}={v}\n" for k, v in values.items())
    print(text, end="")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(text)


def main(cmd="", *a):
    if cmd == "next":
        i = find(a[0]) if a and a[0] else due(read_all()[0], read_json(STATE, {}), now())
        output(id=i["id"] if i else "", type=("remind" if i["song"] else "post") if i else "")
    elif cmd == "packs":
        try:
            look_for_packs()
        except (OSError, KeyError, ValueError) as e:
            print(f"The Releases page could not be read now ({e}). Using the last list.")
    elif cmd == "prepare":
        prepare(find(a[0]), a[1])
    elif cmd == "publish":
        publish(find(a[0]), a[1], a[2], "--now" in a)
    elif cmd == "reminder":
        i = find(a[0])
        print(f"Post this Reel yourself at **{i['when']:%I:%M %p}**, because it needs a song from Instagram.\n\n"
              f"**Song:** {i['song']}\n\n**Video:** {i['id']} (use the copy on your phone or computer)\n\n**Caption:**\n\n"
              f"```\n{i['caption']}\n```\n\nSwitch on the AI label before you post. Close this message when it is done.")
    elif cmd == "done":
        remember(a[0], "reminder sent")
    elif cmd == "report":
        text, wrong = report()
        print(text)
        if "--strict" in a and wrong:
            sys.exit(1)
    elif cmd == "connection":
        print(f"Connected to Instagram account: {account()[1]}")
    elif cmd == "warnings":
        for n, (title, body) in enumerate(warnings()):
            with open(os.path.join(a[0], f"{n}.txt"), "w", encoding="utf-8") as f:
                f.write(title + "\n" + body + "\n")
    else:
        raise Problem("Unknown command")


if __name__ == "__main__":
    try:
        main(*sys.argv[1:])
    except Problem as e:
        sys.exit(f"PROBLEM: {e}")
