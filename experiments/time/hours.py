"""Actual hours per Linear issue (DEC time tracking).

Counts the time an issue sits in "In Progress", from Linear status history.
Works even when people forget the rules:
- forgot Paused at night: timer stops at 23:00 of the day it started
- two issues In Progress at once: that time is split between them
- a "⏱ Xh" comment on the issue overrides the timer (manual fix)
- Done but never In Progress and no comment: estimate is used, marked "estimate"
- label 30dk: the plan is 0.5 h (Linear estimates are whole numbers, so the estimate stays 1)
Run: python3 experiments/time/hours.py [--cycle N]   (needs LINEAR_API_KEY in .env)
Self-check: python3 experiments/time/hours.py --test
"""

import argparse
import json
import os
import re
import sys
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta, timezone, tzinfo
from itertools import pairwise
from pathlib import Path


def _last_sunday(year, month):
    """Date (midnight) of the last Sunday of a 31-day month."""
    last_day = datetime(year, month, 31)
    return last_day - timedelta(days=(last_day.weekday() + 1) % 7)


class Bucharest(tzinfo):
    """Europe/Bucharest (Cyprus uses it too).

    UTC+2, UTC+3 from last Sun of March to last Sun of Oct, 01:00 UTC.
    Own class because zoneinfo needs tzdata on Windows.
    Transition hours (03:00-04:00) are outside the counted window.
    """

    def _dst_utc(self, year):
        """UTC moments where summer time starts and ends in this year."""
        return (_last_sunday(year, 3) + timedelta(hours=1), _last_sunday(year, 10) + timedelta(hours=1))

    def fromutc(self, dt):
        """Convert a UTC datetime to Bucharest local time."""
        naive = dt.replace(tzinfo=None)
        start, end = self._dst_utc(naive.year)
        return (naive + timedelta(hours=3 if start <= naive < end else 2)).replace(tzinfo=self)

    def utcoffset(self, dt):
        """Offset from UTC for a local datetime."""
        naive = dt.replace(tzinfo=None)
        start, end = self._dst_utc(naive.year)
        is_summer = start + timedelta(hours=2) <= naive < end + timedelta(hours=3)
        return timedelta(hours=3 if is_summer else 2)

    def dst(self, dt):
        """Summer-time part of the offset."""
        return self.utcoffset(dt) - timedelta(hours=2)

    def tzname(self, dt):
        """EEST in summer, EET otherwise."""
        return "EEST" if self.dst(dt) else "EET"


TZ = Bucharest()
ACTIVE = "In Progress"
HALF_HOUR_LABEL = "30dk"
DAY_START, DAY_END = 8, 23  # time outside this window is not counted
DAY_CAP = timedelta(hours=8)  # max counted per issue per day
LOG_RE = re.compile(r"⏱\s*(\d+(?:[.,]\d+)?)\s*h")
ROOT = Path(__file__).resolve().parents[2]

QUERY = """
query($cycle: Float!, $after: String) {
  issues(first: 25, after: $after, filter: {cycle: {number: {eq: $cycle}}}) {
    nodes {
      identifier title estimate createdAt assignee { name } state { name type }
      labels { nodes { name } }
      history(first: 100) { nodes { createdAt fromState { name } toState { name } } }
      comments(first: 50) { nodes { body createdAt } }
    }
    pageInfo { hasNextPage endCursor }
  }
}"""


def load_env():
    """Copy KEY=value lines of the repo .env into os.environ (existing values win)."""
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and not line.lstrip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def gql(key, variables):
    """Run QUERY against the Linear API and return the `issues` page."""
    req = urllib.request.Request(
        "https://api.linear.app/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        body = json.load(resp)
    if "errors" in body:
        sys.exit(f"Linear API error: {body['errors']}")
    return body["data"]["issues"]


def fetch_issues(key, cycle):
    """All issues of one cycle, following pagination."""
    issues, after = [], None
    while True:
        page = gql(key, {"cycle": cycle, "after": after})
        issues += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            return issues
        after = page["pageInfo"]["endCursor"]


def parse_time(text):
    """Parse a Linear ISO timestamp (a trailing Z means UTC)."""
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def issue_number(identifier):
    """Sort key: the number of an issue id such as 'DEC-12'."""
    return int(identifier.split("-")[1])


def row_issue_number(row):
    """Sort key for compute() rows: the issue number."""
    return issue_number(row[0]["identifier"])


def first_item(pair):
    """Sort key: the first element of a pair."""
    return pair[0]


def intervals(issue, now):
    """(start, end, still_open) spans spent in ACTIVE, from status-change events."""
    events = sorted(
        ((parse_time(change["createdAt"]), change) for change in issue["history"]["nodes"] if change["toState"]),
        key=first_item,
    )
    spans, start = [], None
    # created directly in In Progress: the first change leaves it, or there is no change yet
    first_from = (events[0][1].get("fromState") or {}).get("name") if events else issue["state"]["name"]
    if first_from == ACTIVE:
        start = parse_time(issue["createdAt"])
    for at, change in events:
        state = change["toState"]["name"]
        if state == ACTIVE and start is None:
            start = at
        elif state != ACTIVE and start is not None:
            spans.append((start, at, False))
            start = None
    if start is not None:
        spans.append((start, now, True))
    return spans


def day_bounds(day):
    """(DAY_START, DAY_END) as Bucharest datetimes for one date."""
    return (
        datetime(day.year, day.month, day.day, DAY_START, tzinfo=TZ),
        datetime(day.year, day.month, day.day, DAY_END, tzinfo=TZ),
    )


def cut_at_night(start, end):
    """Stop at DAY_END of the start day. Returns (end, forgot) where forgot = ran into the next workday."""
    day = start.astimezone(TZ).date()
    stop = day_bounds(day)[1]
    next_start = day_bounds(day + timedelta(days=1))[0]
    return min(end, stop), end > next_start


def _boundary_times(spans):
    """Sorted distinct start and end times of all spans."""
    times = set()
    for issue_spans in spans.values():
        for start, end in issue_spans:
            times.add(start)
            times.add(end)
    return sorted(times)


def split_shared(spans):
    """Split time between issues that are In Progress together.

    spans: {issue_id: [(start, end)]} of one person
    returns ({issue_id: [(start, end, weight)]}, shared_ids)
    """
    points = _boundary_times(spans)
    pieces, shared = defaultdict(list), set()
    for slice_start, slice_end in pairwise(points):
        active = [
            issue_id
            for issue_id, issue_spans in spans.items()
            if any(start <= slice_start and slice_end <= end for start, end in issue_spans)
        ]
        for issue_id in active:
            pieces[issue_id].append((slice_start, slice_end, 1 / len(active)))
        if len(active) > 1:
            shared.update(active)
    return pieces, shared


def counted(pieces):
    """Weighted hours inside the daily window, capped per day."""
    per_day = defaultdict(timedelta)
    for start, end, weight in pieces:
        day = start.astimezone(TZ).date()
        while day <= end.astimezone(TZ).date():
            lo, hi = day_bounds(day)
            overlap = min(end, hi) - max(start, lo)
            if overlap > timedelta(0):
                per_day[day] += overlap * weight
            day += timedelta(days=1)
    return sum((min(day_time, DAY_CAP) for day_time in per_day.values()), timedelta(0)).total_seconds() / 3600


def logged(issue):
    """Hours from the latest '⏱ Xh' comment, or None."""
    logs = []
    for comment in (issue.get("comments") or {}).get("nodes", []):
        match = LOG_RE.search(comment["body"])
        if match:
            logs.append((comment["createdAt"], float(match.group(1).replace(",", "."))))
    logs.sort()
    return logs[-1][1] if logs else None


def planned(issue):
    """Planned hours, None if the issue has no estimate."""
    labels = [label["name"] for label in (issue.get("labels") or {}).get("nodes", [])]
    if HALF_HOUR_LABEL in labels:
        return 0.5
    return None if issue["estimate"] is None else float(issue["estimate"])


def resolve(issue, timer):
    """(hours, source) with fallbacks: comment > timer > estimate (Done only)."""
    log = logged(issue)
    if log is not None:
        return log, "comment"
    if timer > 0:
        return timer, "timer"
    plan = planned(issue)
    if issue["state"]["type"] == "completed" and plan is not None:
        return plan, "estimate"
    return 0.0, "-"


def issue_spans(issue, now, flags):
    """Counted (start, end) spans of one issue; records overnight/running flags."""
    iid = issue["identifier"]
    spans = []
    for start, end, still_open in intervals(issue, now):
        end, forgot = cut_at_night(start, end)
        if forgot:
            flags["overnight"].append(iid)
        if still_open and not forgot:
            flags["running"].append(iid)
        if end > start:
            spans.append((start, end))
    return spans


def compute(issues, now):
    """Rows (issue, timer_h, actual_h, source) sorted by number, plus warning flags."""
    flags = defaultdict(list)
    by_owner = defaultdict(dict)
    for issue in issues:
        iid = issue["identifier"]
        owner = (issue["assignee"] or {}).get("name") or iid
        by_owner[owner][iid] = issue_spans(issue, now, flags)
    timer = {}
    for spans in by_owner.values():
        pieces, shared = split_shared(spans)
        flags["shared"] += sorted(shared)
        for iid in spans:
            timer[iid] = counted(pieces.get(iid, []))
    rows = []
    for issue in issues:
        hours, source = resolve(issue, timer[issue["identifier"]])
        rows.append((issue, timer[issue["identifier"]], hours, source))
        if source == "estimate":
            flags["estimate"].append(issue["identifier"])
        if issue["state"]["type"] == "completed" and source != "comment":
            flags["no_log"].append(issue["identifier"])
    rows.sort(key=row_issue_number)
    return rows, flags


def report(issues, now):
    """Print the markdown table, totals and warnings."""
    rows, flags = compute(issues, now)
    print("| Issue | Title | Owner | State | Estimate (h) | Timer (h) | Actual (h) | Source |")
    print("|---|---|---|---|---|---|---|---|")
    for issue, timer, hours, source in rows:
        owner = (issue["assignee"] or {}).get("name", "-")
        estimate = planned(issue)
        print(
            f"| {issue['identifier']} | {issue['title'][:50]} | {owner} | {issue['state']['name']} | "
            f"{'-' if estimate is None else f'{estimate:g}'} | {timer:.1f} | {hours:.1f} | {source} |"
        )
    total_est = sum(planned(row_issue) or 0 for row_issue, *_ in rows)
    print(f"\nTotal: estimate {total_est:g} h, actual {sum(row[2] for row in rows):.1f} h")
    missing = [row_issue["identifier"] for row_issue, *_ in rows if row_issue["estimate"] is None]
    bad_half = [
        row_issue["identifier"] for row_issue, *_ in rows if planned(row_issue) == 0.5 and row_issue["estimate"] != 1
    ]
    notes = [
        ("No estimate", missing),
        (f"Label {HALF_HOUR_LABEL} needs estimate 1", bad_half),
        ("Timer still running (counted until now, max 23:00)", flags["running"]),
        ("Left In Progress overnight (cut at 23:00, check real hours)", flags["overnight"]),
        ("Two+ In Progress at once (time split)", flags["shared"]),
        ("Done without timer or ⏱ comment (estimate used)", flags["estimate"]),
        ("Done without ⏱ comment (post Actual as '⏱ Xh — note')", flags["no_log"]),
    ]
    for label, ids in notes:
        if ids:
            print(f"{label}: {', '.join(sorted(set(ids), key=issue_number))}")


def selftest():
    """Self-check on made-up issues (no network)."""
    utc = timezone.utc
    now = datetime(2026, 10, 30, 12, tzinfo=utc)

    def issue(
        iid, *ev, owner="A", state=("Todo", "unstarted"), est=2, created="2026-10-25T00:00:00Z", logs=(), labels=()
    ):
        return {
            "identifier": iid,
            "title": "t",
            "estimate": est,
            "createdAt": created,
            "assignee": {"name": owner},
            "state": {"name": state[0], "type": state[1]},
            "labels": {"nodes": [{"name": label} for label in labels]},
            "history": {
                "nodes": [
                    {
                        "createdAt": at,
                        "fromState": {"name": from_name} if from_name else None,
                        "toState": {"name": to_name} if to_name else None,
                    }
                    for at, from_name, to_name in ev
                ]
            },
            "comments": {"nodes": [{"body": body, "createdAt": at} for at, body in logs]},
        }

    def hours(*issues):
        result = {}
        for found, _, hours_value, source in compute(list(issues), now)[0]:
            result[found["identifier"]] = (hours_value, source)
        return result

    # 08:00-10:00 Bucharest (UTC+2 in late Oct) = 2 h
    test_issue = issue("DEC-1", ("2026-10-26T06:00:00Z", "Todo", ACTIVE), ("2026-10-26T08:00:00Z", ACTIVE, "Paused"))
    assert abs(hours(test_issue)["DEC-1"][0] - 2) < 1e-6
    # forgot Paused overnight: only 22:00-23:00 counts, next morning does not
    test_issue = issue("DEC-1", ("2026-10-26T20:00:00Z", "Todo", ACTIVE), ("2026-10-27T09:00:00Z", ACTIVE, "Done"))
    rows, flags = compute([test_issue], now)
    assert abs(rows[0][1] - 1) < 1e-6 and flags["overnight"] == ["DEC-1"]
    # long day capped at 8 h
    test_issue = issue("DEC-1", ("2026-10-26T05:00:00Z", "Todo", ACTIVE), ("2026-10-26T19:00:00Z", ACTIVE, "Paused"))
    assert abs(hours(test_issue)["DEC-1"][0] - 8) < 1e-6
    # two issues In Progress at once for one person: 09-11 shared -> 1 h each, 11-12 only DEC-2
    issue_a = issue("DEC-1", ("2026-10-26T06:00:00Z", "Todo", ACTIVE), ("2026-10-26T08:00:00Z", ACTIVE, "Paused"))
    issue_b = issue("DEC-2", ("2026-10-26T06:00:00Z", "Todo", ACTIVE), ("2026-10-26T09:00:00Z", ACTIVE, "Paused"))
    by_id = hours(issue_a, issue_b)
    assert abs(by_id["DEC-1"][0] - 1) < 1e-6 and abs(by_id["DEC-2"][0] - 2) < 1e-6
    # different people are not split
    issue_b["assignee"] = {"name": "B"}
    by_id = hours(issue_a, issue_b)
    assert abs(by_id["DEC-1"][0] - 2) < 1e-6 and abs(by_id["DEC-2"][0] - 3) < 1e-6
    # created directly in In Progress (09:00), paused 10:00
    test_issue = issue("DEC-1", ("2026-10-26T07:00:00Z", ACTIVE, "Paused"), created="2026-10-26T06:00:00Z")
    assert abs(hours(test_issue)["DEC-1"][0] - 1) < 1e-6
    # latest ⏱ comment overrides the timer
    test_issue = issue(
        "DEC-1",
        ("2026-10-26T06:00:00Z", "Todo", ACTIVE),
        ("2026-10-26T08:00:00Z", ACTIVE, "Done"),
        logs=[("2026-10-26T09:00:00Z", "⏱ 3h — x"), ("2026-10-26T10:00:00Z", "⏱ 1,5h — fix")],
    )
    assert hours(test_issue)["DEC-1"] == (1.5, "comment")
    # Done but never In Progress: estimate fallback; not Done: 0
    test_issue = issue("DEC-1", ("2026-10-26T06:00:00Z", "Todo", "Done"), state=("Done", "completed"), est=3)
    assert hours(test_issue)["DEC-1"] == (3.0, "estimate")
    test_issue["state"] = {"name": "Todo", "type": "unstarted"}
    assert hours(test_issue)["DEC-1"] == (0.0, "-")
    # label 30dk: plan is 0.5 h, also as the Done fallback; other labels change nothing
    test_issue = issue(
        "DEC-1", ("2026-10-26T06:00:00Z", "Todo", "Done"), state=("Done", "completed"), est=1, labels=["30dk"]
    )
    assert planned(test_issue) == 0.5 and hours(test_issue)["DEC-1"] == (0.5, "estimate")
    assert planned(issue("DEC-1", est=1, labels=["teknik-lider"])) == 1
    # the label never touches measured time
    test_issue = issue(
        "DEC-1",
        ("2026-10-26T06:00:00Z", "Todo", ACTIVE),
        ("2026-10-26T08:00:00Z", ACTIVE, "Paused"),
        est=1,
        labels=["30dk"],
    )
    assert abs(hours(test_issue)["DEC-1"][0] - 2) < 1e-6
    # still running today, started 12:00 Bucharest, now 14:00
    test_issue = issue("DEC-1", ("2026-10-30T10:00:00Z", "Todo", ACTIVE))
    rows, flags = compute([test_issue], now)
    assert abs(rows[0][1] - 2) < 1e-6 and flags["running"] == ["DEC-1"]
    # DST: 24 Oct is still UTC+3, so 19:00Z = 22:00 local and the 23:00 cut gives 1 h; 26 Oct is UTC+2
    assert (TZ.utcoffset(datetime(2026, 10, 24, 12)), TZ.utcoffset(datetime(2026, 10, 26, 12))) == (
        timedelta(hours=3),
        timedelta(hours=2),
    )
    assert (
        datetime(2026, 7, 1, 6, tzinfo=utc).astimezone(TZ).hour == 9
        and datetime(2026, 12, 1, 6, tzinfo=utc).astimezone(TZ).hour == 8
    )
    test_issue = issue("DEC-1", ("2026-10-24T19:00:00Z", "Todo", ACTIVE), ("2026-10-24T21:00:00Z", ACTIVE, "Paused"))
    assert abs(hours(test_issue)["DEC-1"][0] - 1) < 1e-6
    print("ok")


def main():
    """Command line entry: print the hours table of one cycle, or run the self-check."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--cycle", type=int, default=1)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if args.test:
        selftest()
        return
    load_env()
    key = os.environ.get("LINEAR_API_KEY")
    if not key:
        sys.exit("Set LINEAR_API_KEY in .env (see .env.example)")
    report(fetch_issues(key, args.cycle), datetime.now(timezone.utc))


if __name__ == "__main__":
    main()
