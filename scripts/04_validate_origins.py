"""
04_validate_origins.py
----------------------
Checks the behavioural origin rule against an independent source of truth.

WHY
  Step 03 infers where a track comes from by where it performs best. That is a
  reasonable rule, but a rule is not evidence. This step tests it: for the
  artists who carry most of the charted streams, it looks up the country
  MusicBrainz records for them and measures how often the two agree.

  Artists are matched to MusicBrainz by their Spotify artist ID, through
  MusicBrainz's stored Spotify URL relationship - not by name. Name matching
  would fail on exactly the acts this project cares about: regional artists
  whose names collide with better-known ones, and non-Latin scripts.

  Three agreement rates are reported:
    exact  - inferred origin market == MusicBrainz country
    bloc   - the two markets share a chart language (Austria / Germany,
             Uruguay / Argentina, Ireland / UK). This is the rate that matters
             for the paper's claims, because the claims are about repertoire,
             and repertoire travels with language before it travels with a
             passport.
    region - the two markets sit in the same IFPI reporting region.

  The gap between exact and bloc agreement is the measured size of the
  small-market-next-to-a-big-one bias that 03 flags but cannot fix.

Run:  python3 scripts/04_validate_origins.py
No third-party libraries required. Takes about 20 minutes on a first run:
MusicBrainz allows one request per second and the script honours that.
"""

import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
PROC = os.path.join(HERE, "..", "data", "processed")
CACHE = os.path.join(HERE, "..", "data", "raw", "_musicbrainz")
TRACKS = os.path.join(PROC, "track_origins.csv")
MARKETS = os.path.join(PROC, "markets.csv")
OUT = os.path.join(PROC, "origin_validation.csv")
REPORT = os.path.join(PROC, "origin_validation.txt")

N_ARTISTS = 1000          # ranked by chart points; covers most charted streams
PAUSE = 1.1               # MusicBrainz asks for one request per second
UA = "global-repertoire-shift/1.0 ( https://github.com/Reby0318 )"
LOOKUP = ("https://musicbrainz.org/ws/2/url"
          "?resource=https://open.spotify.com/artist/{sid}&inc=artist-rels&fmt=json")

csv.field_size_limit(10_000_000)


def load_markets():
    info, blocs = {}, {}
    with open(MARKETS, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            info[row["country_code"]] = (row["market"], row["region"])
            blocs[row["country_code"]] = set(
                b for b in row["language_bloc"].split("|") if b)
    return info, blocs


def artist_origins():
    """
    One row per artist, as step 03 sees them.

    Origin is already an artist-level property there, so this only has to add
    up chart points. Two columns matter for the test:

      inferred_origin  - the market the rule actually assigns, or blank when
                         the artist fell below the home-share floor and their
                         repertoire is counted as global
      home_candidate   - their strongest market either way

    Both are checked. Whether the candidate market still matches MusicBrainz
    for artists the rule declined to place is the question that decides
    whether the upper bound on local share means anything.
    """
    total = Counter()
    name, origin, candidate, share, reach = {}, {}, {}, {}, defaultdict(Counter)
    with open(TRACKS, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            aid = r["artist_id"]
            total[aid] += float(r["chart_points"])
            reach[aid][r["reach_class"]] += float(r["chart_points"])
            name.setdefault(aid, r["artist"])
            origin.setdefault(aid, r["origin_market_code"])
            candidate.setdefault(aid, r["artist_home_candidate"])
            share.setdefault(aid, float(r["artist_home_share"]))
    out = [{
        "artist_id": aid,
        "artist": name[aid],
        "inferred_origin": origin[aid],
        "home_candidate": candidate[aid],
        "home_share": share[aid],
        "has_home_market": 1 if origin[aid] else 0,
        "chart_points": total[aid],
        "reach_class": reach[aid].most_common(1)[0][0],
    } for aid in total]
    out.sort(key=lambda r: -r["chart_points"])
    return out


def musicbrainz_country(spotify_id):
    """Country code MusicBrainz records for this Spotify artist, or None."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{spotify_id}.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    result = {"country": None, "mb_name": None, "status": "not found"}
    request = urllib.request.Request(
        LOOKUP.format(sid=spotify_id),
        headers={"User-Agent": UA, "Accept": "application/json"},
    )
    delay = PAUSE
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                payload = json.load(response)
            for relation in payload.get("relations", []):
                artist = relation.get("artist")
                if not artist:
                    continue
                country = artist.get("country")
                if not country:
                    area = artist.get("area") or artist.get("begin-area") or {}
                    country = area.get("iso-3166-1-codes", [None])[0] \
                        if area.get("iso-3166-1-codes") else None
                result = {"country": country, "mb_name": artist.get("name"),
                          "status": "ok" if country else "no country on record"}
                break
            break
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                result["status"] = "no musicbrainz link"
                break
            time.sleep(delay)
            delay = min(delay * 2, 30)
        except Exception:                                   # noqa: BLE001
            time.sleep(delay)
            delay = min(delay * 2, 30)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(result, f)
    return result


def main():
    if not os.path.exists(TRACKS):
        sys.exit("track_origins.csv not found. Run scripts/03_build_kpis.py first.")

    info, blocs = load_markets()
    artists = artist_origins()[:N_ARTISTS]
    print(f"Checking the top {len(artists):,} charted artists against MusicBrainz.")
    print("One request per second, cached on disk - safe to stop and restart.\n")

    rows, checked = [], 0
    for n, artist in enumerate(artists, 1):
        path = os.path.join(CACHE, f"{artist['artist_id']}.json")
        fresh = not os.path.exists(path)
        record = musicbrainz_country(artist["artist_id"])
        if fresh:
            time.sleep(PAUSE)

        mb = (record.get("country") or "").lower()
        inferred = artist["inferred_origin"] or artist["home_candidate"]
        if mb:
            checked += 1
        rows.append({
            "artist": artist["artist"],
            "artist_id": artist["artist_id"],
            "chart_points": round(artist["chart_points"]),
            "reach_class": artist["reach_class"],
            "has_home_market": artist["has_home_market"],
            "home_share": round(artist["home_share"], 4),
            "inferred_origin_code": inferred,
            "inferred_origin": info.get(inferred, (inferred, ""))[0],
            "inferred_region": info.get(inferred, ("", ""))[1],
            "musicbrainz_country": mb.upper(),
            "musicbrainz_name": record.get("mb_name") or "",
            "status": record.get("status"),
            "exact_match": int(bool(mb) and mb == inferred),
            "bloc_match": int(bool(mb) and (
                mb == inferred or bool(blocs.get(mb, set()) & blocs.get(inferred, set())))),
            "region_match": int(bool(mb) and mb in info and
                                info[mb][1] == info.get(inferred, ("", ""))[1]),
            "in_chart_panel": int(mb in info),
        })
        if n % 50 == 0:
            print(f"  {n:,}/{len(artists):,}  resolved {checked:,}", flush=True)

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    write_report(rows, info)
    print(f"\n  {os.path.normpath(OUT)}")
    print(f"  {os.path.normpath(REPORT)}")
    print("\nDone. Next step:  python3 scripts/05_build_site.py")


def write_report(rows, info):
    usable = [r for r in rows if r["musicbrainz_country"] and r["in_chart_panel"]]
    n = len(usable) or 1

    def rate(field, subset=None):
        subset = subset if subset is not None else usable
        return (sum(r[field] for r in subset) / len(subset) * 100) if subset else 0.0

    with open(REPORT, "w", encoding="utf-8") as f:
        w = f.write
        w("Origin rule - validation against MusicBrainz\n")
        w("=" * 64 + "\n\n")
        w(f"artists checked                  {len(rows):,}\n")
        w(f"resolved to a MusicBrainz country{len(usable):>7,}"
          f"  ({len(usable)/len(rows)*100:.0f}%)\n\n")
        w(f"exact agreement   {rate('exact_match'):>6.1f}%   "
          "inferred market == MusicBrainz country\n")
        w(f"bloc agreement    {rate('bloc_match'):>6.1f}%   "
          "same chart language\n")
        w(f"region agreement  {rate('region_match'):>6.1f}%   "
          "same IFPI reporting region\n\n")

        w("BY WHETHER THE RULE WOULD PLACE THE ARTIST AT ALL\n")
        w("  (artists below the home-share floor are counted as global\n")
        w("   repertoire; the market tested for them is their strongest one,\n")
        w("   which is what the upper bound on local share rests on)\n")
        w(f"  {'':<16}{'n':>6}{'exact':>9}{'bloc':>9}{'region':>9}\n")
        for flag, tag in ((1, "placed"), (0, "global repertoire")):
            subset = [r for r in usable if r["has_home_market"] == flag]
            if not subset:
                continue
            w(f"  {tag:<16}{len(subset):>6}{rate('exact_match', subset):>8.1f}%"
              f"{rate('bloc_match', subset):>8.1f}%"
              f"{rate('region_match', subset):>8.1f}%\n")

        w("\nBY HOW WIDELY THE ARTIST TRAVELS\n")
        w(f"  {'reach':<16}{'n':>6}{'exact':>9}{'bloc':>9}{'region':>9}\n")
        for band in ("Single-market", "Regional", "Global"):
            subset = [r for r in usable if r["reach_class"] == band]
            if not subset:
                continue
            w(f"  {band:<16}{len(subset):>6}{rate('exact_match', subset):>8.1f}%"
              f"{rate('bloc_match', subset):>8.1f}%{rate('region_match', subset):>8.1f}%\n")

        w("\nBY INFERRED REGION\n")
        w(f"  {'region':<30}{'n':>6}{'exact':>9}{'bloc':>9}\n")
        regions = sorted({r["inferred_region"] for r in usable})
        for region in regions:
            subset = [r for r in usable if r["inferred_region"] == region]
            w(f"  {region:<30}{len(subset):>6}{rate('exact_match', subset):>8.1f}%"
              f"{rate('bloc_match', subset):>8.1f}%\n")

        w("\nWHERE THE RULE DISAGREES MOST (inferred -> MusicBrainz, top pairs)\n")
        misses = Counter()
        for r in usable:
            if not r["exact_match"]:
                misses[(r["inferred_origin_code"], r["musicbrainz_country"].lower())] += 1
        for (inferred, actual), count in misses.most_common(20):
            a = info.get(inferred, (inferred.upper(),))[0]
            b = info.get(actual, (actual.upper(),))[0]
            w(f"  {a:<24} -> {b:<24}{count:>4}\n")

        w("\nUNRESOLVED\n")
        for status, count in Counter(r["status"] for r in rows).most_common():
            w(f"  {status:<32}{count:>6}\n")


if __name__ == "__main__":
    main()
