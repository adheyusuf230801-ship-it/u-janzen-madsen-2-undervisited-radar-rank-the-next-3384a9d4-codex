"""Deterministic, stdlib-only breakout forecast from one local snapshot."""
import json
import math
import statistics
import sys
from pathlib import Path


def number(value, default=0.0):
    try:
        result = float(value)
        return result if math.isfinite(result) and result >= 0 else default
    except (TypeError, ValueError, OverflowError):
        return default


def measure(game):
    if not isinstance(game, dict) or not isinstance(game.get('id'), str):
        return None
    visits = number(game.get('visits'), 100000)
    raw = game.get('daily_visits')
    if not isinstance(raw, list) or not raw:
        return None
    daily = [number(x) for x in raw[-14:]]
    if not any(daily):
        return None
    age = max(1, number(game.get('days_since_release'), len(daily)))
    active = daily[-min(len(daily), int(age)):]
    n = len(active)
    logs = [math.log(x + 20) for x in active]
    center = (n - 1) / 2
    mean = statistics.mean(logs)
    slope = sum((i - center) * x for i, x in enumerate(logs)) / max(1, n * (n*n - 1) / 12)
    rough = math.sqrt(sum((x - mean - slope * (i - center))**2 for i, x in enumerate(logs)) / n)
    level = statistics.mean(active[-3:])
    first = statistics.mean(daily[:3])
    recent = (statistics.mean(active[-3:]) + 20) / (statistics.mean(active[-6:-3]) + 20) if n >= 6 else 1
    return dict(id=game['id'], visits=visits, age=age, daily=daily,
                level=level, last=daily[-1], slope=slope, rough=rough,
                recent=recent, shape=level/max(daily),
                ratio=(statistics.mean(daily[-3:])+20)/(first+20),
                fav=min(.2, number(game.get('favorites'))/max(1, visits)),
                session=min(40, number(game.get('avg_session_min'))))


def game_score(f, drift):
    # Log projected 30-day run rate relative to the remaining visits needed.
    # Short launches borrow a conservative growth prior; noisy spikes do not.
    reliability = min(1, max(0, (f['age'] - 2) / 5))
    growth = reliability * f['slope'] + (1-reliability) * .06
    growth = max(-.12, min(.24, growth))
    quality = 4 * (f['fav'] - .05) + .03 * (f['session'] - 12)
    score = math.log(max(1, f['level']) * 30 / (100000-f['visits']))
    # Weak retention makes observed growth less likely to persist for 30 days.
    score += 18 * growth + quality + 2 * min(0, quality)
    score -= 3 * f['rough'] + 3 * max(0, .7-f['shape'])
    score -= 2 * max(0, math.log(max(1, f['recent'])/2.8))
    score -= .004 * max(0, f['age']-45)
    score -= 1.8 * (1-reliability)
    score += 2 * (drift-1)
    return score


def forecast(snapshot):
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get('games'), list):
        return []
    records = []
    seen = set()
    for game in snapshot['games']:
        f = measure(game)
        if f is not None and f['id'] not in seen:
            records.append(f)
            seen.add(f['id'])
    eligible = [f for f in records if f['visits'] < 25000]
    if not eligible:
        return []
    established = [f['ratio'] for f in records if f['visits'] >= 25000 and f['age'] >= 14]
    drift = statistics.median(established) if established else 1.0
    momentum = sum(f['slope'] > .065 and f['rough'] < .25 and f['level'] > 200 for f in eligible)
    if established and drift < .84 and momentum < 20:
        return []
    scored = [(game_score(f, drift), i, f['id']) for i, f in enumerate(eligible)]
    scored.sort(key=lambda item: (-item[0], item[1]))
    bar = .2 if drift < .98 else 0 if drift < 1.15 else -1
    return [ident for score, _, ident in scored[:10] if score >= bar]


def main():
    source = Path(sys.argv[1] if len(sys.argv) > 1 else '/input')
    target = Path(sys.argv[2] if len(sys.argv) > 2 else '/output')
    try:
        files = sorted(source.glob('*.in'))
        target.mkdir(parents=True, exist_ok=True)
    except OSError:
        return
    for path in files:
        try:
            snapshot = json.loads(path.read_text(encoding='utf-8-sig'))
            ranked = forecast(snapshot)
        except Exception:
            ranked = []
        try:
            (target / (path.stem + '.out')).write_text(
                json.dumps({'ranked': ranked}, separators=(',', ':'), ensure_ascii=True),
                encoding='utf-8')
        except OSError:
            pass


if __name__ == '__main__':
    main()
