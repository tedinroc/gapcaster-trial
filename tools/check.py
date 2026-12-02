#!/usr/bin/env python3
"""Offline checks for the GapCaster trial site. Standard library only (OpenCC optional).

    python3 tools/check.py                         # structure, accessibility, privacy, sync
    python3 tools/check.py --prepublish            # also: no placeholders or stray braces left,
                                                   # media present
    python3 tools/check.py --after-trial           # after 22:00 on 29 November 2026: --prepublish,
                                                   # except that media/A_ad.mp3, media/B_ad.mp3 and
                                                   # every file in review/ must be GONE
    python3 tools/check.py --forbid-file PATH      # extra private words that must not appear
                                                   # (one per line; keep that file OUT of the repo)

Exit code 0 when there are no errors. Warnings are printed but do not fail.
What it checks:
  HTML   tags balanced, unique ids, label/aria references resolve, every form control labelled,
         radios inside a fieldset whose first child is a legend, one h1 and no skipped heading
         levels, lang/title/viewport/CSP and a robots noindex meta present, audio/video have
         controls, an accessible name and no autoplay, no inline script or style, no third-party
         scripts/styles/fonts, local links resolve, buttons and links have text.
  CSP    every page has one. Pages that submit (listen.html, write.html, final.html) allow
         connect-src to the trial inbox origin only; every other page has connect-src 'none'. No
         other network origin appears in any CSP. Submitting pages load assets/common.js and have
         a 送出 button with an aria-live status.
  JS     the only network call on the site is the one fetch() in assets/common.js, to the inbox
         address held in its GC_INBOX constant (the only URL allowed in assets/). No XHR, beacons,
         sockets, dynamic import, innerHTML or document.write anywhere.
  Media  media/ holds only the public files listed below. review/<clip>-<half>/ holds only the
         draft-only files of a describer review page (review_pilot.html, clip.mp4,
         clip_with_ad.mp4, lines/AD###.wav, and clip.zh-TW.vtt for clip A). No audio or video
         anywhere else. A review page must carry noindex, load nothing external, and the files
         it plays must sit next to it. It carries the 23 November 送出 patch (btn-send,
         window.GCReviewLog, ../../assets/common.js and ../../assets/review-send.js) and its own
         inline script makes no network call. It has exactly the review CSP of
         tools/patch_review.py (connect-src: the trial inbox only).
         Round-2 versions (版本一/版本二, including any describer-approved audio), the
         round2-audio/ sets, ORDER.txt and other stage2/pilot-private/ files must never be in
         this folder, and no file may name or map them. .gitignore must exist and list them.
         (Round 2 was cancelled on 23 November 2026: one round only. These guards stay, because
         describer text must still never be published.)
  Round  one round of the protocol: participant pages, documents and scripts never mention a second
         round (第二輪), round-2 audio or 版本一/版本二, and never ask for a round. (The cancelled 23 November
         design. The second collection window of 2-3 December 2026 is written 第二梯次 and is allowed.) The review pages are not
         covered: they were not regenerated and still carry a round select and the word 核可版
         (README.md, 審閱頁 step 5 and 已知限制).
  Text   no home-directory paths, private words, simplified Chinese characters; e-mail
         addresses are listed as warnings (only the contact address should appear).
  Sync   listen.html, final.html, questions.md, questions.html and consent.html equal what
         tools/build.py generates, and every question and option on listen.html and final.html
         appears in questions.md in the same order. The vision-status question (q-vision) comes
         before the first clip; each clip's exposure question (q-B-pre, q-A-pre) comes before that
         clip's first player.
  Text   (also) no workers-dot-dev address anywhere; the inbox address appears only where it is
         allowed (assets/common.js, the submitting pages' and review pages' CSP, README.md and the
         tools).
  Demo   demo/ (added 1 December 2026) is the English demo page for judges. It holds exactly
         DEMO_FILES: index.html and demo.css, and a copy of the gapcaster repo's
         samples/tears-of-steel-0-82/ (review.html, clip_with_ad.mp4, poster.jpg, ad.vtt,
         lines/AD001-AD009.wav; English synthetic voice only). demo/index.html gets every page check
         above (CSP connect-src 'none'; links resolve from demo/), its transcript equals the cues of
         ad.vtt, it carries the label "this run (demo, not a tag row)", and it links nowhere in the
         trial pages (Chinese synthetic voice) except ../assets/site.css. demo/review.html is the
         sample's generated page with DEMO_REVIEW_HEAD added after <meta charset=utf-8> (and lang=en):
         noindex, one CSP before the first script, connect-src 'none', its inline script allowed by
         sha256 hash only, no network call or address, and every file it plays is in demo/. When the
         sample folder is on disk (--demo-source, default ../../gapcaster/samples/tears-of-steel-0-82
         from the site folder), the copies must equal it byte for byte, demo/review.html must equal the
         patched sample page, and every number marked data-metric on demo/index.html must equal that
         field of the sample's script.json metrics. VIDEO_URL_TBD on the page is a warning (the video
         link is added on 3 December 2026). .gitignore must re-include the demo's video and line audio.
  Rnd 2  (added 1 December 2026, for 第二梯次.) Every date written with its weekday on a participant page,
         document or script (2026 年 12 月 2 日（星期三）, 12 月 3 日（星期四）, 12/2（三）) names the right
         weekday. assets/common.js: WINDOW_TEXT says the same date, hour and weekday as WINDOW, and a
         warning when WINDOW is none of the inbox's windows (WINDOWS, or round 1's WINDOW_START/WINDOW_END,
         in ../trial-inbox/src/inbox.js when it is on disk: the inbox refuses sends outside its windows). Consent version: the version
         line of consent.md, CONSENT_VERSION in assets/common.js (and its KNOWN_CONSENT_VERSIONS), every
         "試用同意書 vN" on join.html and consent.html, and what join.js and consent.js send (page,
         payload.page_version, the licence statement) all name the same version.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import json
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
PAGES = ["index.html", "consent.html", "listen.html", "write.html", "questions.html", "join.html", "kit.html",
         "final.html", "demo/index.html"]
# Pages with a 送出 button: their CSP allows connect-src to the inbox origin, and nothing else.
SUBMIT_PAGES = {"listen.html", "write.html", "final.html", "consent.html", "join.html"}
# Trial pages with the Chinese/English switch (site v6); the demo is English only.
LANG_PAGES = {"index.html", "consent.html", "listen.html", "write.html", "questions.html", "join.html", "kit.html",
              "final.html"}
# The one script that may talk to the network (GC.send), and where the inbox address is kept.
NETWORK_JS = "assets/common.js"
INBOX_RE = re.compile(r'var GC_INBOX = "(https://[a-z0-9.-]+)(/api/submit)";')
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
ALLOWED_EXTERNAL_LINK_HOSTS = {"creativecommons.org", "github.com"}
# Public listener audio: no AD, and the raw draft with AD. Nothing else.
LISTENER_MEDIA = [f"media/{c}_{k}.mp3" for c in "AB" for k in ("noad", "ad")]
# Chinese synthetic voice: trial material only (LongMaoData data terms not cleared). Removed from the
# site after the trial ends (22:00 on 29 November 2026) and before the numbers lock (12:00 on
# 30 November), together with the whole review/ folder. `--after-trial` checks that they are gone.
TRIAL_ONLY_MEDIA = ["media/A_ad.mp3", "media/B_ad.mp3"]
WRITER_MEDIA = [f"media/write/{c}_h{h}.mp4" for c in "AB" for h in (1, 2)] + \
               [f"media/write/A_h{h}.zh-TW.vtt" for h in (1, 2)]
# Describer review pages (gapcaster review RUN --pilot --window ... [--subs ...]), one folder per clip
# half. Draft material only: never the describer's version (lines/*_edited.wav, the export folder,
# pilot_log.json), which carries describer text and stays in stage2/pilot-private/.
REVIEW_DIRS = [f"review/{c}-{h}" for c in "AB" for h in (1, 2)]
REVIEW_FILES = ("review_pilot.html", "clip.mp4", "clip_with_ad.mp4")
REVIEW_SUBS = "clip.zh-TW.vtt"              # clip A only: the official Traditional Chinese subtitles
REVIEW_LINE = re.compile(r"lines/AD\d{3,}\.wav")   # the pipeline's draft line audio
REVIEW_PAGES = {f"{d}/review_pilot.html" for d in REVIEW_DIRS}
# Words that would name the round-2 versions or map them to page order. Built from parts so
# this file does not trip its own check.
REVEALING = re.compile("|".join([r"appro" + r"ved", r"_dra" + r"ft\.mp3", r"核可" + r"版\.mp3"]), re.IGNORECASE)
# A review page's own code uses the line status "appro" + "ved" (the same words as the approved.json the
# default review page exports), so in that page only the file names are looked for.
REVEALING_FILES = re.compile("|".join([r"_dra" + r"ft\.mp3", r"核可" + r"版\.mp3"]), re.IGNORECASE)
# Text that maps a page version to what it is, e.g. a line copied from ORDER.txt.
MAPPING = re.compile(r"版本[一二]\s*[＝=：:→]\s*(草稿|核可|撰稿人|修改)")
# Audio and video belong in media/ only (and only the files listed above).
AV_SUFFIXES = {".mp3", ".m4a", ".m4b", ".wav", ".aac", ".ogg", ".oga", ".opus", ".flac", ".aif", ".aiff",
               ".caf", ".weba", ".mp4", ".m4v", ".mov", ".webm", ".mkv", ".avi", ".3gp"}
# English demo for judges (1 December 2026), served at gapcaster-trial/demo/. Exactly these files: the page and
# its stylesheet, and a copy of the gapcaster repo's samples/tears-of-steel-0-82/ (Tears of Steel 0-82.08 s,
# drafted on the B70 with scripts/demo.sh on the tag stage2-rc1; English synthetic voice). review.html is that
# folder's generated review page with DEMO_REVIEW_HEAD added after <meta charset=utf-8> and lang=en on <html>;
# every other copy is byte for byte.
DEMO_PAGE = "demo/index.html"
DEMO_REVIEW = "demo/review.html"
DEMO_COPIES = ["clip_with_ad.mp4", "poster.jpg", "ad.vtt"] + [f"lines/AD{i:03d}.wav" for i in range(1, 10)]
DEMO_FILES = {DEMO_PAGE, "demo/demo.css", DEMO_REVIEW} | {f"demo/{f}" for f in DEMO_COPIES}
DEMO_SOURCE = SITE.parent.parent / "gapcaster" / "samples" / "tears-of-steel-0-82"   # default --demo-source
DEMO_REVIEW_CSP = ("default-src 'self'; script-src {hashes}; style-src 'self' 'unsafe-inline'; "
                   "img-src 'self' data:; media-src 'self'; connect-src 'none'; form-action 'none'; "
                   "base-uri 'none'; object-src 'none'")
DEMO_REVIEW_HEAD = ('<meta name=robots content="noindex, nofollow"><meta name=referrer content=no-referrer>'
                    '<meta http-equiv="Content-Security-Policy" content="{csp}">')
DEMO_REVIEW_FROM = "<!doctype html><meta charset=utf-8>"
DEMO_REVIEW_TO = "<!doctype html><html lang=en><meta charset=utf-8>"
DEMO_LABEL = "this run (demo, not a tag row)"
DEMO_PLACEHOLDER = "VIDEO_URL_TBD"
# The demo sends judges nowhere in the trial pages (they use a Chinese synthetic voice); only the stylesheet.
DEMO_PARENT_REFS = {"../assets/site.css"}
NET_PATTERNS = (r"\bfetch\s*\(", r"XMLHttpRequest", r"sendBeacon", r"WebSocket", r"EventSource", r"\bimport\s*\(",
                r"https?://")
# Anything from stage2/pilot-private/ (the round-2 sets, the order key, the roster, values and
# private word lists). Matched case-insensitively against the whole path.
PRIVATE_PATH_PARTS = ("round2-audio", "pilot-private")
PRIVATE_NAMES = {"order.txt", "order-list.txt", "roster.csv", "site-values.json", "forbidden.txt",
                 "pilot_log.json", "voiceover-test.md"}
# Neutral names used only for the privately sent round-2 files.
PRIVATE_NAME_WORDS = ("版本一", "版本二", "沒有口述影像")
# One round only: what participant-facing text must never say again (a second round, its audio, the
# 版本一/版本二 names, a describer-approved version, or a round-2 link).
SECOND_ROUND = re.compile(r"第二輪|第\s*[2二]\s*輪|版本[一二]|核可版|round=2|[#&]r=2")
SECOND_ROUND_FILES = {"consent.md", "questions.md", "index.html", "consent.html", "listen.html", "write.html",
                      "questions.html", "join.html", "kit.html", "final.html", "assets/listen.js",
                      "assets/consent.js", "assets/write.js", "assets/common.js", "assets/join.js",
                      "assets/kit.js", "assets/final.js", "assets/review-send.js"}
# Lines .gitignore must keep (second line of defence for `git add -A`).
GITIGNORE_REQUIRED = ["round2-audio/", "ORDER.txt", "*版本一*", "*版本二*", "*沒有口述影像*", "*.mp3", "*.mp4",
                      "*.wav", "*_edited.wav", "appro" + "ved/"]

# Common simplified-only characters (Traditional/Taiwan text should never contain them).
SIMPLIFIED = set(
    "这们为说时发对问题请开关门见听读写谢话语经过还进选试码页频应该样个与业东两从会传体兴养"
    "内农决况别动务区单卖却历压厅县参双变号吗员围国图圆场块坏声处复头夹奖实宝宫寻导将尔尽层"
    "岁师带帮广庆库异张录彻忆态总恶惊战户扑执扩扫扬择报护拥换据摄敌数断无旧显术机杀杂权条来"
    "极构标树桥检楼欢残毕气汇汉没沟洁浅济测满滤灵灯点热爱环现电画盖监确离种积称稳穷笔筑简类"
    "紧红纪纯纸线练组细织终结给绝统继续维综绿网罗罚职联脑腾节苏药获营虽补装观规视览觉论证识"
    "诉译诗误调谈贝负财责贵贸费资质赞赶车轨转轮软轻较辆辑输边达运远连迟递遗邮针钟钱铁银错锁"
    "长间闻阅阶阳阴际陆陈险随难静顶顺须预领颜风飞饭馆马验鱼鸟麦黄齐齿龙净减凉冻吕产温鸡么"
)

errors: list[str] = []
warnings: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


class PageChecker(HTMLParser):
    def __init__(self, name: str):
        super().__init__(convert_charrefs=True)
        self.name = name
        self.stack: list[tuple[str, dict]] = []
        self.ids: dict[str, int] = {}
        self.label_for: list[str] = []
        self.aria_refs: list[tuple[str, str]] = []
        self.controls: list[tuple[str, dict, bool]] = []  # (tag, attrs, inside_label)
        self.headings: list[int] = []
        self.fieldset_first: list[bool] = []  # per open fieldset: waiting for first child
        self.text_targets: list[list] = []  # [tag, attrs, text]
        self.title = ""
        self.in_title = False
        self.in_script = False
        self.script_text = ""
        self.html_lang = None
        self.meta: dict[str, str] = {}
        self.links: list[str] = []
        self.srcs: list[str] = []

    # -- helpers
    def inside(self, tag: str) -> bool:
        return any(t == tag for t, _ in self.stack)

    def handle_starttag(self, tag, attrs_list):
        a = {k: (v if v is not None else "") for k, v in attrs_list}
        # first child of a fieldset must be its legend
        if self.fieldset_first and self.fieldset_first[-1]:
            if tag != "legend":
                err(f"{self.name}: <fieldset> whose first child is <{tag}>, not <legend>")
            self.fieldset_first[-1] = False
        if "id" in a:
            self.ids[a["id"]] = self.ids.get(a["id"], 0) + 1
        for ref_attr in ("aria-labelledby", "aria-describedby", "aria-controls"):
            if ref_attr in a:
                for ref in a[ref_attr].split():
                    self.aria_refs.append((ref_attr, ref))
        if "style" in a:
            err(f"{self.name}: inline style attribute on <{tag}> (blocked by the CSP)")
        if any(k.startswith("on") for k in a):
            err(f"{self.name}: inline event handler on <{tag}> (blocked by the CSP)")
        if tag == "html":
            self.html_lang = a.get("lang")
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            if "charset" in a:
                self.meta["charset"] = a["charset"]
            if "name" in a:
                self.meta[a["name"].lower()] = a.get("content", "")
            if "http-equiv" in a:
                self.meta[a["http-equiv"].lower()] = a.get("content", "")
        if tag == "label" and "for" in a:
            self.label_for.append(a["for"])
        if tag in ("input", "textarea", "select"):
            typ = a.get("type", "text").lower()
            if typ not in ("hidden", "submit", "button", "reset", "image"):
                self.controls.append((tag, a, self.inside("label")))
            if typ in ("radio", "checkbox") and typ == "radio" and not self.inside("fieldset"):
                err(f"{self.name}: radio {a.get('id')} is not inside a <fieldset>")
        if tag in ("audio", "video"):
            if "controls" not in a:
                err(f"{self.name}: <{tag}> without controls")
            if tag == "audio" and not (a.get("aria-labelledby") or a.get("aria-label")):
                err(f"{self.name}: <audio src={a.get('src')!r}> has no accessible name (aria-labelledby)")
            if "autoplay" in a:
                err(f"{self.name}: <{tag}> has autoplay")
            if "src" in a:
                self.srcs.append(a["src"])
        if "autoplay" in a and tag not in ("audio", "video"):
            err(f"{self.name}: autoplay on <{tag}>")
        if tag == "script":
            if "src" in a:
                self.srcs.append(a["src"])
            else:
                self.in_script = True
                self.script_text = ""
        if tag == "link":
            self.srcs.append(a.get("href", ""))
        if tag in ("source", "track", "img", "iframe", "embed", "object"):
            if tag in ("iframe", "embed", "object"):
                err(f"{self.name}: <{tag}> is not allowed")
            if "src" in a:
                self.srcs.append(a["src"])
            if tag == "img" and "alt" not in a:
                err(f"{self.name}: <img> without alt")
        if tag == "a":
            if "href" in a:
                self.links.append(a["href"])
            if a.get("target") == "_blank" and "noopener" not in a.get("rel", ""):
                err(f"{self.name}: target=_blank without rel=noopener")
        if tag == "button" and "type" not in a:
            err(f"{self.name}: <button> without a type attribute")
        if tag == "form" and a.get("action", "").startswith("http"):
            err(f"{self.name}: form posts to an external address")
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append(int(tag[1]))
        if tag in ("a", "button"):
            self.text_targets.append([tag, a, ""])
        if tag not in VOID:
            self.stack.append((tag, a))
            if tag == "fieldset":
                self.fieldset_first.append(True)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if tag == "title":
            self.in_title = False
        if tag == "script" and self.in_script:
            self.in_script = False
            if self.script_text.strip():
                err(f"{self.name}: inline <script> content (blocked by the CSP)")
        if tag == "fieldset" and self.fieldset_first:
            if self.fieldset_first[-1]:
                err(f"{self.name}: empty <fieldset> without <legend>")
            self.fieldset_first.pop()
        if tag in ("a", "button"):
            for t in reversed(self.text_targets):
                if t[0] == tag and t[2] is not None:
                    if not t[2].strip() and not t[1].get("aria-label"):
                        err(f"{self.name}: <{tag}> without text ({t[1].get('id') or t[1].get('href')})")
                    t[2] = None
                    break
        if not self.stack:
            err(f"{self.name}: stray </{tag}>")
            return
        if self.stack[-1][0] != tag:
            err(f"{self.name}: </{tag}> closes <{self.stack[-1][0]}> (line {self.getpos()[0]})")
            # try to recover
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    del self.stack[i:]
                    return
            return
        self.stack.pop()

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.in_script:
            self.script_text += data
        for t in self.text_targets:
            if t[2] is not None:
                t[2] += data


def check_page(name: str) -> PageChecker | None:
    path = SITE / name
    if not path.exists():
        err(f"missing page {name}")
        return None
    text = path.read_text(encoding="utf-8")
    if not text.lstrip().lower().startswith("<!doctype html>"):
        err(f"{name}: missing <!doctype html>")
    p = PageChecker(name)
    p.feed(text)
    p.close()
    if p.stack:
        err(f"{name}: unclosed tags at end: {[t for t, _ in p.stack]}")
    if not p.html_lang:
        err(f"{name}: <html> has no lang")
    if not p.title.strip():
        err(f"{name}: empty <title>")
    if "viewport" not in p.meta:
        err(f"{name}: no viewport meta")
    if p.meta.get("charset", "").lower() != "utf-8":
        err(f"{name}: charset is not utf-8")
    check_csp(name, p.meta.get("content-security-policy", ""))
    if name in SUBMIT_PAGES:
        if "assets/common.js" not in p.srcs:
            err(f"{name}: submits, but does not load assets/common.js (the only code allowed to send)")
        if "send" not in p.ids:
            err(f"{name}: submits, but has no 送出 button (id=\"send\")")
        if not re.search(r'id="send-status"[^>]*role="status"[^>]*aria-live="polite"', text):
            err(f"{name}: the 送出 status (id=\"send-status\") must be role=status, aria-live=polite")
    # Site v6 (2 December 2026): every trial page (not the English demo) has the language switch, loads
    # assets/lang.js before anything else draws, and names the contact address in its footer.
    if name in LANG_PAGES:
        if "assets/lang.js" not in p.srcs:
            err(f"{name}: does not load assets/lang.js (the Chinese/English switch)")
        if "data-lang-switch" not in text:
            err(f"{name}: has no language switch (a[data-lang-switch])")
        if 'href="mailto:tedinroc@gmail.com"' not in text.split('<footer', 1)[-1]:
            err(f"{name}: the footer does not give the contact address (consistent help on every page)")
    if "noindex" not in p.meta.get("robots", "").lower():
        err(f"{name}: no <meta name=\"robots\" content=\"noindex, nofollow\">")
    if "user-scalable=no" in p.meta.get("viewport", "") or "maximum-scale" in p.meta.get("viewport", ""):
        err(f"{name}: viewport blocks zooming")
    for k, n in p.ids.items():
        if n > 1:
            err(f"{name}: duplicate id {k!r}")
    for f in p.label_for:
        if f not in p.ids:
            err(f"{name}: <label for={f!r}> points to no element")
    for attr, ref in p.aria_refs:
        if ref not in p.ids:
            err(f"{name}: {attr}={ref!r} points to no element")
    labelled = set(p.label_for)
    for tag, a, inside_label in p.controls:
        if not (inside_label or a.get("id") in labelled or a.get("aria-label") or a.get("aria-labelledby")):
            err(f"{name}: <{tag} id={a.get('id')!r}> has no label")
    if p.headings.count(1) != 1:
        err(f"{name}: expected exactly one <h1>, found {p.headings.count(1)}")
    if p.headings and p.headings[0] != 1:
        err(f"{name}: first heading is h{p.headings[0]}, not h1")
    for prev, cur in zip(p.headings, p.headings[1:]):
        if cur > prev + 1:
            err(f"{name}: heading level jumps from h{prev} to h{cur}")
    base = path.parent  # relative links resolve from the page's own folder (the site root, or demo/)
    for src in p.srcs:
        if re.match(r"^(https?:)?//", src):
            err(f"{name}: external resource {src}")
        elif src and not src.startswith(("data:", "#")):
            target = base / src.split("#")[0].split("?")[0]
            if not target.exists():
                (err if not src.startswith("media/") else warn)(f"{name}: {src} does not exist yet")
    for href in p.links:
        if href.startswith(("http://", "https://")):
            host = re.sub(r"^https?://([^/]+).*$", r"\1", href)
            if host not in ALLOWED_EXTERNAL_LINK_HOSTS:
                warn(f"{name}: external link to {host}")
        elif href.startswith(("mailto:", "tel:", "#")) or not href:
            continue
        else:
            target = base / href.split("#")[0].split("?")[0]
            if not target.exists():
                (warn if href.startswith("media/") else err)(f"{name}: link to missing {href}")
    return p


_INBOX: list = []


def inbox_origin() -> str | None:
    """The trial inbox origin, from the GC_INBOX constant in assets/common.js (read once)."""
    if not _INBOX:
        path = SITE / NETWORK_JS
        m = INBOX_RE.search(path.read_text(encoding="utf-8")) if path.exists() else None
        _INBOX.append(m.group(1) if m else None)
    return _INBOX[0]


def csp_directives(csp: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for part in csp.split(";"):
        bits = part.split()
        if bits:
            out[bits[0].lower()] = bits[1:]
    return out


def check_csp(name: str, csp: str) -> None:
    """Pages that submit may connect to the inbox origin only; every other page connects nowhere.
    No directive may name any other network origin."""
    if not csp:
        err(f"{name}: no Content-Security-Policy")
        return
    d = csp_directives(csp)
    origin = inbox_origin()
    if d.get("script-src") != ["'self'"]:
        err(f"{name}: CSP script-src must be exactly 'self'")
    if d.get("default-src") != ["'self'"]:
        err(f"{name}: CSP default-src must be exactly 'self'")
    want = [origin] if name in SUBMIT_PAGES else ["'none'"]
    if d.get("connect-src") != want:
        err(f"{name}: CSP connect-src is {' '.join(d.get('connect-src', [])) or 'missing'}; it must be "
            f"{' '.join(str(w) for w in want)}" + (" (a page that submits: the inbox origin only)"
                                                   if name in SUBMIT_PAGES else " (this page does not submit)"))
    for k, vals in d.items():
        for v in vals:
            if re.match(r"^(https?:|wss?:|\*|data:|blob:)", v) and not (k == "connect-src" and v == origin
                                                                       and name in SUBMIT_PAGES):
                err(f"{name}: CSP {k} allows {v}; no network origin other than the inbox is allowed")


def check_js() -> None:
    """The only network call is the single fetch() in assets/common.js, to GC_INBOX."""
    bad = [r"XMLHttpRequest", r"sendBeacon", r"WebSocket", r"EventSource", r"importScripts", r"\bimport\s*\(",
           r"\.innerHTML\b", r"document\.write", r"\.src\s*=\s*['\"]https?:", r"new\s+Image\s*\("]
    origin = inbox_origin()
    if not origin:
        err(f"{NETWORK_JS}: no GC_INBOX constant of the form var GC_INBOX = \"https://.../api/submit\";")
    for path in sorted((SITE / "assets").glob("*.js")):
        rel = f"assets/{path.name}"
        text = path.read_text(encoding="utf-8")
        for pat in bad:
            if re.search(pat, text):
                err(f"{rel}: forbidden pattern {pat}")
        fetches = len(re.findall(r"\bfetch\s*\(", text))
        urls = re.findall(r"(?:https?:)?//[A-Za-z0-9.-]+\.[A-Za-z]{2,}[^\s\"'`)]*", text)
        if rel == NETWORK_JS:
            if fetches != 1:
                err(f"{rel}: expected exactly one fetch( (GC.send to the inbox), found {fetches}")
            if not re.search(r"window\.fetch\(GC_INBOX,", text):
                err(f"{rel}: the fetch must post to GC_INBOX and nothing else")
            others = [u for u in urls if not (origin and u.startswith(origin))]
            if others:
                err(f"{rel}: URLs other than the inbox: {', '.join(sorted(set(others)))}")
            if len([u for u in urls if origin and u.startswith(origin)]) != 1:
                err(f"{rel}: the inbox address must appear exactly once (in GC_INBOX)")
        else:
            if fetches:
                err(f"{rel}: forbidden pattern fetch( (only {NETWORK_JS} may send, through GC.send)")
            if urls:
                err(f"{rel}: external address {urls[0]} (no URL is allowed in the site's scripts)")


def check_css() -> None:
    for path in sorted((SITE / "assets").glob("*.css")) + sorted((SITE / "demo").glob("*.css")):
        text = path.read_text(encoding="utf-8")
        if re.search(r"@import|url\(\s*['\"]?(https?:)?//", text):
            err(f"{path.relative_to(SITE).as_posix()}: external import or url()")


def text_files():
    for p in sorted(SITE.rglob("*")):
        if p.is_file() and p.suffix in {".html", ".md", ".js", ".css", ".py", ".txt", ".json", ".vtt"}:
            yield p, p.relative_to(SITE).as_posix()


def review_allowed(rel: str) -> bool:
    """True for exactly the draft-only files a describer review page may publish."""
    for d in REVIEW_DIRS:
        if rel.startswith(d + "/"):
            rest = rel[len(d) + 1:]
            return (rest in REVIEW_FILES or bool(REVIEW_LINE.fullmatch(rest))
                    or (rest == REVIEW_SUBS and d.startswith("review/A-")))
    return False


def check_media() -> None:
    """Only the public files may sit in media/. The round-2 versions, the order key and anything
    else from stage2/pilot-private/ never belong anywhere in this folder."""
    allowed = set(LISTENER_MEDIA + WRITER_MEDIA)
    for p in sorted(SITE.rglob("*")):
        if not p.is_file():
            continue
        rel = unicodedata.normalize("NFC", p.relative_to(SITE).as_posix())
        if rel.startswith(".git/"):
            continue
        name = rel.rsplit("/", 1)[-1]
        low = rel.lower()
        if REVEALING.search(name):
            err(f"{rel}: file name names a round-2 version; such files stay in stage2/pilot-private/")
        if any(part in low for part in PRIVATE_PATH_PARTS):
            err(f"{rel}: path looks like stage2/pilot-private/ (round-2 audio or other private files); "
                "nothing from there may be copied into this folder")
        if name.lower() in PRIVATE_NAMES:
            err(f"{rel}: {name} belongs in stage2/pilot-private/ only (it may hold the round-2 order "
                "or personal data)")
        if any(w in rel for w in PRIVATE_NAME_WORDS):
            err(f"{rel}: name of a privately sent round-2 file (版本一、版本二、沒有口述影像); those files "
                "stay in stage2/pilot-private/round2-audio/")
        if rel.startswith("review/"):
            if p.name.startswith("."):
                warn(f"{rel}: hidden file in review/ (delete it before publishing)")
            elif not review_allowed(rel):
                why = (" It is a line re-voiced from a describer's edit: describer text stays in stage2/pilot-private/."
                       if "_edited" in name else "")
                err(f"{rel}: not one of the review-page files (review/A-1, A-2, B-1, B-2: review_pilot.html, "
                    f"clip.mp4, clip_with_ad.mp4, lines/AD###.wav; clip.zh-TW.vtt for clip A).{why}")
            continue
        if rel.startswith("demo/"):
            if p.name.startswith("."):
                warn(f"{rel}: hidden file in demo/ (delete it before publishing)")
            elif rel not in DEMO_FILES:
                err(f"{rel}: not one of the demo files ({', '.join(sorted(DEMO_FILES))}). The demo holds only "
                    "the English 0-82 s Tears of Steel sample and its page")
            continue
        if p.suffix.lower() in AV_SUFFIXES and not rel.startswith("media/"):
            err(f"{rel}: audio or video outside media/. Only the listed public media files may be "
                "published; round-2 audio stays in stage2/pilot-private/")
        if not rel.startswith("media/"):
            continue
        if p.name.startswith("."):
            warn(f"{rel}: hidden file in media/ (delete it before publishing)")
        elif rel not in allowed:
            err(f"{rel}: not one of the public media files. Round-2 versions (版本一、版本二) and any "
                "other private audio stay in stage2/pilot-private/, never in this folder")


def review_csp() -> str | None:
    """The review pages' CSP, as tools/patch_review.py writes it."""
    m = re.search(r'REVIEW_CSP = \((.*?)\)\n', (SITE / "tools" / "patch_review.py").read_text(encoding="utf-8"), re.S)
    return "".join(re.findall(r'"([^"]*)"', m.group(1))) if m else None


def check_review() -> None:
    """Describer review pages: generated by gapcaster (tested there), so not held to the checks of the
    site's own pages; here only noindex, nothing external, the files they play are next to them, the
    送出 patch, and the review CSP (connect-src: the inbox origin only)."""
    want_csp = review_csp()
    origin = inbox_origin()
    if not want_csp:
        err("tools/patch_review.py: no REVIEW_CSP")
    else:
        d = csp_directives(want_csp)
        if d.get("connect-src") != [origin]:
            err(f"tools/patch_review.py: REVIEW_CSP connect-src must be exactly the inbox origin ({origin})")
        for k, vals in d.items():
            for v in vals:
                if re.match(r"^(https?:|wss?:|\*|blob:)", v) and not (k == "connect-src" and v == origin):
                    err(f"tools/patch_review.py: REVIEW_CSP {k} allows {v}")
    for d in REVIEW_DIRS:
        folder = SITE / d
        if not folder.is_dir():
            continue
        page = folder / "review_pilot.html"
        if not page.exists():
            err(f"{d}/: review_pilot.html is missing")
            continue
        text = page.read_text(encoding="utf-8")
        if not re.search(r"<meta name=\"?robots\"? content=\"?noindex", text):
            err(f"{d}/review_pilot.html: no robots noindex meta (rebuild it with the current gapcaster)")
        csps = re.findall(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', text)
        if len(csps) != 1 or (want_csp and csps[0] != want_csp):
            err(f"{d}/review_pilot.html: needs exactly one CSP meta, equal to REVIEW_CSP "
                "(run python3 tools/patch_review.py)")
        elif text.find("<meta http-equiv=\"Content-Security-Policy\"") > text.find("<script"):
            err(f"{d}/review_pilot.html: the CSP meta must come before the first script")
        # The 送出 patch of 23 November 2026 (README.md, 審閱頁): the page's own script hands the log
        # to assets/review-send.js, which sends it through GC.send in assets/common.js.
        for need, what in ((r"id=\"?btn-send\b", "the 送出記錄 button (id=btn-send)"),
                           (r"id=\"?send-status\b[^>]*role=\"?status", "the 送出 status line (role=status)"),
                           (r"window\.GCReviewLog=", "window.GCReviewLog in the page script"),
                           (r'<script src="\.\./\.\./assets/common\.js"></script>', "../../assets/common.js"),
                           (r'<script src="\.\./\.\./assets/review-send\.js"></script>', "../../assets/review-send.js")):
            if not re.search(need, text):
                err(f"{d}/review_pilot.html: missing the 送出 patch: {what} (README.md, 審閱頁)")
        inline = "".join(re.findall(r"<script>(.*?)</script>", text, re.S))
        for pat in (r"\bfetch\s*\(", r"XMLHttpRequest", r"sendBeacon", r"WebSocket", r"EventSource",
                    r"\bimport\s*\(", r"https?://"):
            if re.search(pat, inline):
                err(f"{d}/review_pilot.html: its inline script has a network call or address ({pat}); only "
                    "assets/common.js may send")
        for ref in re.findall(r"\b(?:src|href)=\"([^\"]*)\"", text):
            if re.match(r"^(https?:)?//", ref):
                err(f"{d}/review_pilot.html: external resource {ref}")
            elif ref and not ref.startswith(("data:", "#", "blob:")) and not (folder / ref).exists():
                warn(f"{d}/review_pilot.html: {ref} does not exist yet")


def inline_scripts(text: str) -> list[str]:
    """The bodies of a page's inline scripts that run (JSON data blocks and src= scripts excluded)."""
    out = []
    for attrs, body in re.findall(r"<script\b([^>]*)>(.*?)</script>", text, re.S | re.I):
        if re.search(r"\bsrc\s*=", attrs) or re.search(r"type\s*=\s*\"?application/(ld\+)?json", attrs, re.I):
            continue
        out.append(body)
    return out


def demo_review_csp(text: str) -> str:
    """The demo review page's CSP: its inline scripts allowed by sha256 hash only, connect-src 'none'."""
    hashes = ["'sha256-" + base64.b64encode(hashlib.sha256(b.encode("utf-8")).digest()).decode() + "'"
              for b in inline_scripts(text)]
    return DEMO_REVIEW_CSP.format(hashes=" ".join(hashes) or "'none'")


def demo_review_from_sample(sample: str) -> str | None:
    """What demo/review.html must be, given the sample's generated review.html."""
    if not sample.startswith(DEMO_REVIEW_FROM):
        return None
    head = DEMO_REVIEW_HEAD.format(csp=demo_review_csp(sample))
    return DEMO_REVIEW_TO + head + sample[len(DEMO_REVIEW_FROM):]


def vtt_cues(text: str) -> list[tuple[str, str]]:
    """(start, text) of each cue of a WebVTT file."""
    cues = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        lines = block.strip().split("\n")
        for i, ln in enumerate(lines):
            m = re.match(r"^(\d{2}:\d{2}:\d{2}\.\d{3}) --> \d{2}:\d{2}:\d{2}\.\d{3}", ln)
            if m:
                cues.append((m.group(1), " ".join(x.strip() for x in lines[i + 1:]).strip()))
                break
    return cues


def check_demo_review() -> None:
    """demo/review.html: the sample's generated review page, sealed: noindex, one CSP before the first script
    with connect-src 'none' and its inline script by hash, no network call or address, and everything it plays
    is a demo file next to it."""
    page = SITE / DEMO_REVIEW
    if not page.exists():
        return
    text = page.read_text(encoding="utf-8")
    if not re.search(r"<html lang=\"?en\"?>", text):
        err(f"{DEMO_REVIEW}: <html lang=en> missing")
    if not re.search(r"<meta name=\"?robots\"? content=\"?noindex", text):
        err(f"{DEMO_REVIEW}: no robots noindex meta")
    csps = re.findall(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', text)
    want = demo_review_csp(text)
    if len(csps) != 1 or csps[0] != want:
        err(f"{DEMO_REVIEW}: needs exactly one CSP meta, equal to: {want}")
    elif text.find('<meta http-equiv="Content-Security-Policy"') > text.find("<script"):
        err(f"{DEMO_REVIEW}: the CSP meta must come before the first script")
    if csps and csp_directives(csps[0]).get("connect-src") != ["'none'"]:
        err(f"{DEMO_REVIEW}: CSP connect-src must be exactly 'none' (the demo sends nothing)")
    for k, vals in (csp_directives(csps[0]) if csps else {}).items():
        for v in vals:
            if re.match(r"^(https?:|wss?:|\*|blob:)", v) or (k == "script-src" and v == "'unsafe-inline'"):
                err(f"{DEMO_REVIEW}: CSP {k} allows {v}")
    if re.search(r"<script\b[^>]*\bsrc\s*=", text, re.I):
        err(f"{DEMO_REVIEW}: loads a script file (the demo review page is self-contained)")
    inline = "".join(inline_scripts(text))
    for pat in NET_PATTERNS:
        if re.search(pat, inline):
            err(f"{DEMO_REVIEW}: its inline script has a network call or address ({pat})")
    markup = re.sub(r"data:[^\"']*", "data:", re.sub(r"<script\b[^>]*>.*?</script>", "", text, flags=re.S | re.I))
    if re.search(r"https?://", markup):
        err(f"{DEMO_REVIEW}: names a network address")
    m = re.search(r"<[a-zA-Z][^>]*?\s(on[a-z]+)\s*=", markup)
    if m:
        err(f"{DEMO_REVIEW}: inline event handler {m.group(1)}= (blocked by the CSP)")
    for ref in re.findall(r"\b(?:src|href|poster)=[\"']?([^\"'\s>]*)", markup):
        if not ref or ref.startswith(("data:", "#", "blob:")):
            continue
        if re.match(r"^(https?:)?//", ref) or f"demo/{ref}" not in DEMO_FILES:
            err(f"{DEMO_REVIEW}: {ref} is not a demo file next to it")
        elif not (SITE / "demo" / ref).exists():
            err(f"{DEMO_REVIEW}: {ref} does not exist")


def check_demo_page() -> None:
    """demo/index.html beyond the page checks: the player, the transcript (= ad.vtt), the label, no trial links."""
    page = SITE / DEMO_PAGE
    if not page.exists():
        return
    text = page.read_text(encoding="utf-8")
    videos = re.findall(r"<video\b[^>]*>", text)
    if len(videos) != 1:
        err(f"{DEMO_PAGE}: expected one <video>, found {len(videos)}")
    else:
        v = videos[0]
        for need in ('poster="poster.jpg"', 'preload="none"'):
            if need not in v:
                err(f"{DEMO_PAGE}: the <video> needs {need}")
    if '<source src="clip_with_ad.mp4" type="video/mp4">' not in text:
        err(f"{DEMO_PAGE}: the <video> must play clip_with_ad.mp4")
    track = re.search(r"<track\b[^>]*>", text)
    if not track or not all(x in track.group(0) for x in ('kind="captions"', 'src="ad.vtt"', 'srclang="en"', "default")):
        err(f"{DEMO_PAGE}: needs <track kind=\"captions\" src=\"ad.vtt\" srclang=\"en\" ... default>")
    if 'href="review.html"' not in text:
        err(f"{DEMO_PAGE}: no link to the describer's review page (review.html)")
    if DEMO_LABEL not in re.sub(r"<[^>]+>", "", text).lower():
        err(f"{DEMO_PAGE}: the run's numbers must be labelled \"{DEMO_LABEL}\"")
    for ref in re.findall(r"\b(?:src|href|poster)=\"([^\"]*)\"", text):
        if ref.startswith("../") and ref not in DEMO_PARENT_REFS:
            err(f"{DEMO_PAGE}: links to {ref}; the demo links nowhere in the trial pages (Chinese synthetic "
                f"voice), only {', '.join(sorted(DEMO_PARENT_REFS))}")
    for frag in re.findall(r"href=\"#([^\"]+)\"", text):
        if not re.search(rf"\bid=\"{re.escape(frag)}\"", text):
            err(f"{DEMO_PAGE}: link to #{frag}, which is no id on the page")
    vtt = SITE / "demo" / "ad.vtt"
    if vtt.exists():
        cues = vtt_cues(vtt.read_text(encoding="utf-8"))
        items = [(s, re.sub(r"\s+", " ", re.sub(r"<span class=\"ts\">[^<]*</span>|<[^>]+>", "", body)).strip())
                 for s, body in re.findall(r"<li data-start=\"([0-9:.]+)\">(.*?)</li>", text, re.S)]
        if [c[0] for c in cues] != [i[0] for i in items]:
            err(f"{DEMO_PAGE}: the transcript's start times differ from ad.vtt's cues")
        for (start, cue), (_, item) in zip(cues, items):
            if item != cue:
                err(f"{DEMO_PAGE}: transcript line at {start} differs from ad.vtt: {item!r} vs {cue!r}")
    if DEMO_PLACEHOLDER in text:
        warn(f"{DEMO_PAGE}: {DEMO_PLACEHOLDER} is still on the page (the video link is added on 3 December 2026)")


def check_demo_sync(source: Path) -> None:
    """The demo's copies equal the gapcaster sample folder, and the page's numbers equal its script.json."""
    if not (SITE / "demo").exists():
        return
    if not source.is_dir():
        warn(f"demo/: the sample folder {source.name}/ was not found (--demo-source); copies and numbers not compared")
        return
    for f in DEMO_COPIES:
        a, b = SITE / "demo" / f, source / f
        if a.exists() and b.exists() and a.read_bytes() != b.read_bytes():
            err(f"demo/{f} differs from the sample's {f}: copy it again")
    rp = SITE / DEMO_REVIEW
    if rp.exists() and (source / "review.html").exists():
        want = demo_review_from_sample((source / "review.html").read_text(encoding="utf-8"))
        if want is None:
            err(f"the sample's review.html does not start with {DEMO_REVIEW_FROM!r}: update DEMO_REVIEW_FROM")
        elif rp.read_text(encoding="utf-8") != want:
            err(f"{DEMO_REVIEW} is not the sample's review.html with DEMO_REVIEW_HEAD added (copy it again: replace "
                f"{DEMO_REVIEW_FROM!r} with {DEMO_REVIEW_TO!r} followed by DEMO_REVIEW_HEAD)")
    page = SITE / DEMO_PAGE
    sj = source / "script.json"
    if not (page.exists() and sj.exists()):
        return
    metrics = json.loads(sj.read_text(encoding="utf-8")).get("metrics", {})
    text = page.read_text(encoding="utf-8")
    marked = re.findall(r"<span data-metric=\"([a-z_.]+)\">([^<]*)</span>", text)
    if not marked:
        err(f"{DEMO_PAGE}: no number is marked data-metric (each must trace to script.json)")
    for field, shown in marked:
        val = metrics
        for part in field.split("."):
            val = val.get(part) if isinstance(val, dict) else None
        if val is None or isinstance(val, (dict, list)):
            err(f"{DEMO_PAGE}: data-metric={field!r} is not a number in the sample's script.json metrics")
        elif shown.strip() != str(val):
            err(f"{DEMO_PAGE}: {field} shows {shown.strip()!r}; script.json metrics has {val}")
    dj = source / "demo.json"
    if dj.exists():
        demo = json.loads(dj.read_text(encoding="utf-8"))
        for key in ("start_utc", "end_utc"):
            t = str(demo.get(key, ""))[11:19]
            if t and t not in text:
                err(f"{DEMO_PAGE}: demo.json {key} ({t} UTC) is not on the page")
        if demo.get("commit") and demo["commit"][:7] not in text:
            err(f"{DEMO_PAGE}: demo.json commit {demo['commit'][:7]} is not on the page")
        if demo.get("tag") and demo["tag"] not in text:
            err(f"{DEMO_PAGE}: demo.json tag {demo['tag']} is not on the page")


# Pages and documents participants read. After removing {{NAME}} placeholders (reported
# separately), no brace may remain: a leftover such as {LINE ID x} means a placeholder was
# filled inside a Python f-string or similar and the braces would be read aloud.
PARTICIPANT_TEXT = set(PAGES) | {"consent.md", "questions.md"}


def check_text(forbid: list[str], prepublish: bool) -> None:
    # Built from parts so this file does not itself contain a home-directory prefix.
    users = "Us" + "ers"
    home_re = re.compile("(/" + users + r"/[A-Za-z0-9._-]+|/ho" + r"me/[a-z0-9._-]+|[A-Za-z]:\\" + users + r"\\)")
    email_re = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    placeholder_re = re.compile(r"\{\{[A-Z][A-Z0-9_]*\}\}")
    try:
        import opencc  # optional, used for a second opinion on simplified characters
        s2tw = opencc.OpenCC("s2tw")
    except Exception:
        s2tw = None
    emails: dict[str, set] = {}
    # Built from parts so this file does not name the address it forbids.
    workers = "workers" + "." + "dev"
    origin = inbox_origin()
    inbox_host = origin.split("//", 1)[1] if origin else None
    for path, rel in text_files():
        text = path.read_text(encoding="utf-8")
        is_tool = rel.startswith("tools/")
        if home_re.search(text):
            err(f"{rel}: contains a home-directory path")
        if workers in text.lower():
            err(f"{rel}: contains a {workers} address (the inbox is only reached at its pages.dev address)")
        if inbox_host and inbox_host in text:
            n = text.count(inbox_host)
            if rel in SUBMIT_PAGES or rel in REVIEW_PAGES:
                if n != 1:
                    err(f"{rel}: the inbox address appears {n} times; only the CSP connect-src may name it")
            elif rel not in (NETWORK_JS, "README.md") and not is_tool:
                err(f"{rel}: names the inbox address; only {NETWORK_JS} (GC_INBOX) and the CSP of the "
                    "submitting pages may")
        for word in forbid:
            if word and word.lower() in text.lower():
                err(f"{rel}: contains a private word from the forbid file")
        for m in email_re.finditer(text):
            emails.setdefault(m.group(0), set()).add(rel)
        # The demo review page, like the trial review pages, uses the line status "appro" + "ved" in its code.
        revealing = REVEALING_FILES if rel in REVIEW_PAGES or rel == DEMO_REVIEW else REVEALING
        # amendment-7.md is a verbatim copy of the published protocol, which says no approved version is made.
        if rel != "tools/check.py" and rel != "amendment-7.md" and revealing.search(text):
            err(f"{rel}: names or maps a round-2 version ({revealing.search(text).group(0)!r}); "
                "which version is which may only be written in stage2/pilot-private/")
        if rel != "tools/check.py" and MAPPING.search(text):
            err(f"{rel}: maps a round-2 version to what it is ({MAPPING.search(text).group(0)!r}); "
                "that key belongs in stage2/pilot-private/round2-audio/ORDER.txt only")
        if rel in SECOND_ROUND_FILES and SECOND_ROUND.search(text):
            err(f"{rel}: mentions a second round or its versions ({SECOND_ROUND.search(text).group(0)!r}); "
                "the cancelled second round of 23 November 2026 must not come back (the December window is "
                "written 第二梯次)")
        if rel in PARTICIPANT_TEXT:
            rest = placeholder_re.sub("", text)
            stray = [m.start() for m in re.finditer(r"[{}]", rest)]
            for pos in stray[:5]:
                snippet = rest[max(0, pos - 25):pos + 25].replace("\n", " ")
                err(f"{rel}: stray brace (single-brace leftover of a placeholder?): …{snippet}…")
            if len(stray) > 5:
                err(f"{rel}: {len(stray) - 5} more stray brace(s)")
        if rel != "tools/check.py":
            found = sorted({ch for ch in text if ch in SIMPLIFIED})
            if found:
                err(f"{rel}: simplified characters {''.join(found)}")
            if s2tw is not None:
                cjk = "".join(ch for ch in text if "一" <= ch <= "鿿")
                conv = s2tw.convert(cjk)
                diff = sorted({a for a, b in zip(cjk, conv) if a != b})
                if diff:
                    warn(f"{rel}: OpenCC s2tw would change {''.join(diff)} (check by eye)")
        if prepublish and rel not in ("README.md",) and not is_tool:
            for m in placeholder_re.finditer(text):
                err(f"{rel}: unfilled placeholder {m.group(0)}")
            if "【待填" in text:
                err(f"{rel}: unfilled 【待填】 marker")
    for addr, files in sorted(emails.items()):
        warn(f"e-mail address {addr} in {', '.join(sorted(files))} (should only be the contact address)")


def check_gitignore() -> None:
    """.gitignore keeps `git add -A` from picking up round-2 audio and other private files.
    It is only a second line of defence: check_media() is what blocks publishing."""
    path = SITE / ".gitignore"
    if not path.exists():
        err(".gitignore is missing (it keeps round-2 audio and private files out of `git add -A`)")
        return
    lines = {unicodedata.normalize("NFC", ln.strip()) for ln in path.read_text(encoding="utf-8").splitlines()}
    for need in GITIGNORE_REQUIRED:
        if need not in lines:
            err(f".gitignore is missing the line {need}")
    for m in LISTENER_MEDIA + WRITER_MEDIA:
        if m.endswith((".mp3", ".mp4")) and "!" + m not in lines:
            err(f".gitignore does not re-include the public file {m} (add the line !{m})")
    for d in REVIEW_DIRS:
        for f in ("clip.mp4", "clip_with_ad.mp4", "lines/AD*.wav"):
            if f"!{d}/{f}" not in lines:
                err(f".gitignore does not re-include the review-page file {d}/{f} (add the line !{d}/{f})")
    for f in ("demo/clip_with_ad.mp4", "demo/lines/AD*.wav"):
        if f"!{f}" not in lines:
            err(f".gitignore does not re-include the demo file {f} (add the line !{f})")


def load_build():
    spec = importlib.util.spec_from_file_location("gc_build", SITE / "tools" / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class LegendCollector(HTMLParser):
    """Collect, in order, every legend, option label and text-question label in listen.html."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.items: list[str] = []
        self.cur: str | None = None
        self.skip_depth = 0
        self.in_setup = False
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id") == "setup":
            self.in_setup = True
            self.skip_depth = 1
            return
        if self.in_setup:
            if tag not in VOID:
                self.skip_depth += 1
            return
        if tag in ("legend", "label"):
            self.cur = ""

    def handle_endtag(self, tag):
        if self.in_setup:
            if tag not in VOID:
                self.skip_depth -= 1
                if self.skip_depth == 0:
                    self.in_setup = False
            return
        if tag in ("legend", "label") and self.cur is not None:
            t = self.cur.strip()
            if t:
                self.items.append(t)
            self.cur = None

    def handle_data(self, data):
        if self.cur is not None:
            self.cur += data


def check_sync() -> None:
    try:
        build = load_build()
    except Exception as e:  # pragma: no cover
        err(f"cannot load tools/build.py: {e}")
        return
    expected = {
        "listen.html": build.build_listen(),
        "final.html": build.build_final(),
        "questions.md": build.build_questions_md(),
        "questions.html": build.build_questions_html(),
        "consent.html": build.build_consent(),
    }
    for name, text in expected.items():
        path = SITE / name
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            err(f"{name} is out of date: run python3 tools/build.py")
    if getattr(build, "INBOX_ORIGIN", None) != inbox_origin():
        err(f"tools/build.py INBOX_ORIGIN ({getattr(build, 'INBOX_ORIGIN', None)}) differs from the GC_INBOX "
            f"origin in {NETWORK_JS} ({inbox_origin()})")
    # Every legend/option/question label on listen.html must appear in questions.md, in order.
    listen = (SITE / "listen.html").read_text(encoding="utf-8")
    # The vision-status question comes first: before the first clip's section and any player.
    qv = listen.find('id="q-vision"')
    first_sec = min([i for i in (listen.find(f'<section aria-labelledby="h-{c["id"]}">') for c in build.CLIPS) if i >= 0],
                    default=-1)
    first_audio = listen.find("<audio")
    if qv < 0:
        err("listen.html: no vision-status question (q-vision)")
    elif (first_sec >= 0 and qv > first_sec) or (first_audio >= 0 and qv > first_audio):
        err("listen.html: the vision-status question must come before the first clip")
    if 'data-line="視力"' not in listen:
        err("listen.html: the vision-status question must give the result-code line 視力")
    # The exposure question of each clip must be answered before any playback of that clip.
    for clip in build.CLIPS:
        c = clip["id"]
        q = listen.find(f'id="q-{c}-pre"')
        first_player = listen.find(f'src="media/{c}_')
        if q < 0:
            err(f"listen.html: clip {c} has no exposure question (q-{c}-pre)")
        elif first_player >= 0 and q > first_player:
            err(f"listen.html: clip {c}'s exposure question comes after its first player")
        sec = listen.find(f'<section aria-labelledby="h-{c}">')
        if q >= 0 and (sec < 0 or q < sec):
            err(f"listen.html: clip {c}'s exposure question is not inside the clip's section")
    if re.search(r'name="(in-)?round"|data-round|data-r2', listen):
        err("listen.html: asks for a round or keeps round-2 markup (one round only)")
    lc = LegendCollector()
    lc.feed(listen)
    md = (SITE / "questions.md").read_text(encoding="utf-8")
    skip_labels = {"結果碼（也可以自己選取複製）", "回覆文字（也可以自己選取複製）"}
    pos = 0
    for item in lc.items:
        if item in skip_labels:
            continue
        i = md.find(item, pos)
        if i < 0:
            err(f"questions.md is missing (or out of order): {item}")
        else:
            pos = i + len(item)
    # The describers' final questions (final.html) appear in the describer section of questions.md.
    final_path = SITE / "final.html"
    if final_path.exists():
        fc = LegendCollector()
        fc.feed(final_path.read_text(encoding="utf-8"))
        pos = md.find("## 撰稿人做完以後的問題")
        if pos < 0:
            err("questions.md has no describer section (## 撰稿人做完以後的問題)")
            pos = 0
        for item in fc.items:
            if item in skip_labels:
                continue
            i = md.find(item, pos)
            if i < 0:
                err(f"questions.md (describer section) is missing (or out of order): {item}")
            else:
                pos = i + len(item)


# --- Round 2 (第二梯次, added 1 December 2026): dates, the trial window and the consent version ---------

WEEKDAYS = "一二三四五六日"   # Monday .. Sunday, as datetime.date.weekday() counts
# "2026 年 12 月 2 日（星期三）", "12 月 3 日（星期四）", "11 月 29 日星期日", and the short "12/2（三）".
DATE_WEEKDAY = re.compile(r"(?:(\d{4}) 年 )?(\d{1,2}) 月 (\d{1,2}) 日[（(]?星期([一二三四五六日天])[）)]?")
SHORT_WEEKDAY = re.compile(r"(?<![\d/])(\d{1,2})/(\d{1,2})\s*[（(]([一二三四五六日天])[）)]")
TRIAL_YEAR = 2026   # the year of a date written without one
WEEKDAY_FILES = PARTICIPANT_TEXT | SECOND_ROUND_FILES


def check_weekdays() -> None:
    """A date written with its weekday must name the right weekday (a wrong one sends people on the wrong day)."""
    import datetime
    for rel in sorted(WEEKDAY_FILES):
        path = SITE / rel
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        found = [(m.start(), m.group(1), m.group(2), m.group(3), m.group(4), m.group(0)) for m in DATE_WEEKDAY.finditer(text)]
        found += [(m.start(), None, m.group(1), m.group(2), m.group(3), m.group(0)) for m in SHORT_WEEKDAY.finditer(text)]
        year = TRIAL_YEAR
        for _, y, mo, d, wd, shown in sorted(found):
            if y:
                year = int(y)
            try:
                day = datetime.date(year, int(mo), int(d))
            except ValueError:
                err(f"{rel}: {shown!r} is not a date")
                continue
            want = WEEKDAYS[day.weekday()]
            if wd.replace("天", "日") != want:
                err(f"{rel}: {shown!r}: {day.isoformat()} is a 星期{want}, not 星期{wd}")


WINDOW_RE = re.compile(r'var WINDOW = \{ start: "([^"]+)", end: "([^"]+)" \};')
WINDOW_TEXT_RE = re.compile(r'(start|end): "(\d{4}) 年 (\d{1,2}) 月 (\d{1,2}) 日（星期(.)）(凌晨|上午|中午|下午|晚上) (\d{1,2}) 點（臺北時間）"')
INBOX_JS = SITE.parent / "trial-inbox" / "src" / "inbox.js"


def clock_hour(part: str, h: int) -> int:
    """凌晨 0 點 = 0, 上午 9 點 = 9, 中午 12 點 = 12, 下午 3 點 = 15, 晚上 10 點 = 22."""
    return h + 12 if part in ("下午", "晚上") and h < 12 else h


def check_window() -> None:
    """WINDOW (what the join and consent pages and the send messages use) says what WINDOW_TEXT says, and
    agrees with the inbox's own window when the inbox source is on disk (a warning: it lives elsewhere)."""
    path = SITE / NETWORK_JS
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    m = WINDOW_RE.search(text)
    if not m:
        err(f"{NETWORK_JS}: no WINDOW of the form var WINDOW = {{ start: \"...\", end: \"...\" }};")
        return
    iso = {"start": m.group(1), "end": m.group(2)}
    for k, v in iso.items():
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+08:00", v):
            err(f"{NETWORK_JS}: WINDOW.{k} {v!r} must be Taipei time, e.g. 2026-12-02T12:00:00+08:00")
            return
    if iso["start"] >= iso["end"]:
        err(f"{NETWORK_JS}: WINDOW starts at or after it ends")
    texts = {t.group(1): t for t in WINDOW_TEXT_RE.finditer(text)}
    for k in ("start", "end"):
        t = texts.get(k)
        if not t:
            err(f"{NETWORK_JS}: WINDOW_TEXT.{k} must read like \"2026 年 12 月 2 日（星期三）中午 12 點（臺北時間）\"")
            continue
        shown = (int(t.group(2)), int(t.group(3)), int(t.group(4)), clock_hour(t.group(6), int(t.group(7))))
        v = iso[k]
        want = (int(v[0:4]), int(v[5:7]), int(v[8:10]), int(v[11:13]))
        if shown != want or v[14:19] != "00:00":
            err(f"{NETWORK_JS}: WINDOW_TEXT.{k} ({t.group(0).split(': ', 1)[1]}) does not say WINDOW.{k} ({v})")
    if INBOX_JS.exists():
        inbox = INBOX_JS.read_text(encoding="utf-8")
        # Round 1's inbox had WINDOW_START / WINDOW_END; from round 2 on it has WINDOWS, one entry per round.
        windows = re.findall(r'start: "([^"]+)", end: "([^"]+)"', inbox)
        s = re.search(r'WINDOW_START = "([^"]+)"', inbox)
        e = re.search(r'WINDOW_END = "([^"]+)"', inbox)
        if s and e:
            windows.append((s.group(1), e.group(1)))
        if windows and (iso["start"], iso["end"]) not in windows:
            warn(f"{NETWORK_JS}: WINDOW ({iso['start']} to {iso['end']}) is not one of the inbox's windows "
                 f"({'; '.join(a + ' to ' + b for a, b in windows)}; ../trial-inbox/src/inbox.js). The inbox refuses "
                 "sends outside its own windows: change it there and redeploy it before the round opens.")


def check_consent_version() -> None:
    """consent.md, common.js, the two consent pages and what they send all name one consent version."""
    md = (SITE / "consent.md").read_text(encoding="utf-8") if (SITE / "consent.md").exists() else ""
    common = (SITE / NETWORK_JS).read_text(encoding="utf-8") if (SITE / NETWORK_JS).exists() else ""
    mm = re.search(r"^版本 (v\d+)（", md, re.M)
    mj = re.search(r'var CONSENT_VERSION = "(v\d+)";', common)
    if not mm:
        err("consent.md: no version line (版本 vN（日期）。)")
    if not mj:
        err(f"{NETWORK_JS}: no CONSENT_VERSION")
    if not (mm and mj):
        return
    v = mj.group(1)
    if mm.group(1) != v:
        err(f"consent.md is version {mm.group(1)}, but {NETWORK_JS} CONSENT_VERSION is {v}")
    known = re.search(r"var KNOWN_CONSENT_VERSIONS = \[([^\]]*)\];", common)
    if not known or f'"{v}"' not in known.group(1):
        err(f"{NETWORK_JS}: KNOWN_CONSENT_VERSIONS must include CONSENT_VERSION {v}")
    for page in ("join.html", "consent.html"):
        p = SITE / page
        if not p.exists():
            continue
        named = re.findall(r"試用同意書 (v\d+)", p.read_text(encoding="utf-8"))
        if not named:
            err(f"{page}: does not name the consent version (試用同意書 {v})")
        for n in sorted(set(named) - {v}):
            err(f"{page}: names 試用同意書 {n}; the consent is {v}")
    ok_ref = "GC.CONSENT_VERSION"
    for js, page_word in (("assets/join.js", "join"), ("assets/consent.js", "consent")):
        p = SITE / js
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        pv = re.findall(r"page_version:\s*([^,}\s]+)", text)
        if not pv:
            err(f"{js}: sends no payload.page_version")
        for ref in pv:
            if ref not in (ok_ref, f'"{v}"'):
                err(f"{js}: sends page_version {ref}; it must be {v} (use GC.CONSENT_VERSION)")
        pages = re.findall(r'GC\.envelope\("consent",\s*\w+,\s*([^,]+),', text)
        if not pages:
            err(f"{js}: no GC.envelope(\"consent\", ...) call")
        for ref in pages:
            if ref.strip() not in (f'"{page_word} " + {ok_ref}', f'"{page_word} {v}"'):
                err(f"{js}: sends page {ref.strip()}; it must be \"{page_word} {v}\"")
        for ref in re.findall(r"statement:\s*([^,]+),", text):
            if ref.strip() not in (f'"試用同意書 " + {ok_ref} + " 第 7 節授權聲明"', f'"試用同意書 {v} 第 7 節授權聲明"'):
                err(f"{js}: the licence statement {ref.strip()} must name 試用同意書 {v}")
        for n in sorted(set(re.findall(r'"(?:join|consent) (v\d+)"|試用同意書 (v\d+)', text)) - {(v, ""), ("", v)}):
            err(f"{js}: names consent version {n[0] or n[1]}; the consent is {v}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prepublish", action="store_true")
    ap.add_argument("--after-trial", action="store_true",
                    help="after 22:00 on 29 November 2026: like --prepublish, but the trial-only Chinese "
                         "synthetic voice (media/*_ad.mp3, review/) must be gone")
    ap.add_argument("--forbid-file")
    ap.add_argument("--demo-source", default=str(DEMO_SOURCE),
                    help="the gapcaster repo's samples/tears-of-steel-0-82/ folder that demo/ copies "
                         "(default: ../../gapcaster/samples/tears-of-steel-0-82 from the site folder)")
    args = ap.parse_args()
    if args.after_trial:
        args.prepublish = True
    forbid: list[str] = []
    if args.forbid_file:
        forbid = [w.strip() for w in Path(args.forbid_file).read_text(encoding="utf-8").splitlines() if w.strip()]
    for page in PAGES:
        check_page(page)
    check_js()
    check_css()
    check_media()
    check_review()
    check_demo_review()
    check_demo_page()
    check_demo_sync(Path(args.demo_source))
    check_text(forbid, args.prepublish)
    check_sync()
    check_weekdays()
    check_window()
    check_consent_version()
    if not (SITE / ".nojekyll").exists():
        err(".nojekyll is missing (GitHub Pages would run Jekyll and mangle {{...}} text)")
    check_gitignore()
    if args.prepublish:
        for m in LISTENER_MEDIA + WRITER_MEDIA:
            if args.after_trial and m in TRIAL_ONLY_MEDIA:
                continue
            if not (SITE / m).exists():
                err(f"missing media file {m}")
        for f in sorted(DEMO_FILES):
            if not (SITE / f).exists():
                err(f"missing demo file {f}")
    if args.after_trial:
        for m in TRIAL_ONLY_MEDIA:
            if (SITE / m).exists():
                err(f"{m} is still here: after the trial it must be removed from the site "
                    "(Chinese synthetic voice, trial material only)")
        left = [p for p in (SITE / "review").rglob("*") if p.is_file()] if (SITE / "review").exists() else []
        if left:
            err(f"review/ still holds {len(left)} file(s): after the trial the whole review/ folder "
                "must be removed from the site")
    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"{len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
