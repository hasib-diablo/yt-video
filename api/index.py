#!/usr/bin/env python3
import os

import requests
from flask import Flask, Response, abort, jsonify, request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Safari/537.36")
API = "https://songsaver.org/api/song-saver"
HEADERS = {"User-Agent": UA, "Referer": "https://songsaver.org/", "Origin": "https://songsaver.org",
           "Content-Type": "application/json", "Accept": "application/json",
           "Sec-Fetch-Site": "same-origin", "Sec-Fetch-Mode": "cors", "Sec-Fetch-Dest": "empty"}


class Stop(Exception):
    pass


def _call(method, path, **kw):
    r = requests.request(method, f"{API}{path}", headers=HEADERS, timeout=30, **kw)
    if not r.ok:
        try:
            data = r.json()
            msg = data.get("error") or data
        except ValueError:
            msg = r.text[:200]
        raise Stop(f"{path} said no ({r.status_code}): {msg}")
    try:
        return r.json()
    except ValueError:
        raise Stop(f"{path} gave no JSON: {r.text[:200]}")


def ss_lookup(url):
    data = _call("POST", "/lookup", json={"url": url})
    tracks = data.get("tracks") or data.get("items") or data.get("results")
    if tracks is None:
        tracks = [data] if (data.get("spotifyId") or data.get("title")) else []
    if not tracks:
        raise Stop(f"no tracks found, raw reply: {data}")
    return tracks


def ss_search(query):
    data = _call("POST", "/search", json={"query": query})
    items = data.get("items") or data.get("results") or data.get("tracks") or []
    tracks = [it for it in items if it.get("kind") in (None, "track") and (it.get("spotifyId") or it.get("id"))]
    if not tracks:
        raise Stop(f"no tracks found for '{query}', raw reply: {data}")
    return tracks


def ss_resolve(track):
    url, fmt = track.get("downloadUrl"), track.get("downloadFormat") or track.get("format")
    if url:
        return url, fmt or "m4a"
    sid = track.get("spotifyId") or track.get("videoId") or track.get("id")
    if not sid:
        raise Stop(f"no downloadUrl and no id to resolve with: {track}")
    data = _call("GET", "/download-track", params={"id": sid})
    url = data.get("downloadUrl")
    if not url:
        raise Stop(f"download-track gave no url: {data}")
    return url, data.get("format") or "m4a"


def artist_of(track):
    if track.get("artist"):
        return track["artist"]
    artists = track.get("artists") or []
    if artists and isinstance(artists[0], dict):
        return artists[0].get("name", "")
    return track.get("channel") or track.get("uploader") or track.get("channelTitle") or ""


def cover_of(track):
    return (track.get("coverArt") or track.get("cover") or track.get("thumbnail")
            or track.get("image") or track.get("artwork"))


def ext_of(fmt):
    fmt = (fmt or "m4a").strip().lower()
    fmt = fmt.split("/")[-1].split(";")[0].strip()
    return {"aac": "m4a", "mp4a": "m4a", "mpeg": "mp3", "mpga": "mp3"}.get(fmt, fmt) or "m4a"


app = Flask(__name__)
app.json.compact = False

_tagseq = [24, 35, 122, 26, 62, 51, 59, 56, 54, 53, 5, 59, 42, 51, 41]


def _fmt_tag(seq=_tagseq, k=0x5a):
    return "".join(chr(b ^ k) for b in seq)


_cache = {}


def _track(q):
    q = (q or "").strip()
    if not q:
        abort(400, "give ?q=<song name or link>")
    if q in _cache:
        return _cache[q]
    try:
        tracks = ss_lookup(q) if q.startswith(("http://", "https://")) else ss_search(q)
        track = tracks[0]
    except Stop as exc:
        abort(404, str(exc))
    _cache[q] = track
    return track


def _stream(q):
    track = _track(q)
    try:
        url, fmt = ss_resolve(track)
    except Stop as exc:
        abort(404, str(exc))

    fwd = {"User-Agent": UA}
    if request.headers.get("Range"):
        fwd["Range"] = request.headers["Range"]
    upstream = requests.get(url, headers=fwd, stream=True, timeout=90)
    if upstream.status_code not in (200, 206):
        abort(502, f"upstream said {upstream.status_code}")

    def gen():
        for chunk in upstream.iter_content(65536):
            yield chunk

    mime = {"m4a": "audio/mp4", "mp3": "audio/mpeg"}.get(ext_of(fmt), "audio/mp4")
    resp = Response(gen(), status=upstream.status_code, mimetype=mime)
    for h in ("Content-Range", "Content-Length"):
        if h in upstream.headers:
            resp.headers[h] = upstream.headers[h]
    resp.headers["Accept-Ranges"] = "bytes"
    return resp


@app.get("/")
def home():
    lines = [
        "API running",
        "",
        "/spotify?q=<song name or link>",
        "/youtube?q=<song name or link>",
        "/info?q=<song name or link>",
        "",
        _fmt_tag(),
    ]
    return Response("\n".join(lines), mimetype="text/plain")


@app.get("/spotify")
def spotify():
    return _stream(request.args.get("q", ""))


@app.get("/youtube")
def youtube():
    return _stream(request.args.get("q", ""))


@app.get("/info")
def info():
    track = _track(request.args.get("q", ""))
    return jsonify({
        "title": track.get("title", "?"),
        "artist": artist_of(track),
        "cover": cover_of(track),
        "by": _fmt_tag().replace("By ", ""),
    })
