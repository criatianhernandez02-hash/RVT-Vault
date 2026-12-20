#!/usr/bin/env python3
"""Read the vault and write Portal/portal-data.json for the Student Portal web page.

Run from the vault root:  python3 Portal/build_portal_data.py
Reads only Markdown files; never writes to notes.
"""
import json, re, sys, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "Portal" / "portal-data.json"

def frontmatter(text):
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    fm, body = text[3:end], text[end + 4:]
    data = {}
    for line in fm.splitlines():
        m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip()
        if v.startswith("[") and v.endswith("]"):
            v = [x.strip().strip('"\'') for x in v[1:-1].split(",") if x.strip()]
        else:
            v = v.strip('"\'')
        data[k] = v
    return data, body

def section(body, heading):
    m = re.search(r"^## " + re.escape(heading) + r"\s*$(.*?)(?=^## |\Z)", body, re.S | re.M)
    return m.group(1) if m else ""

def cards_from(text):
    cards = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("<!--") or s.startswith("#"):
            continue
        if "::" in s and not s.startswith("Format"):
            q, a = s.split("::", 1)
            cards.append({"q": q.strip(), "a": a.strip()})
        elif s == "?" and i > 0 and i + 1 < len(lines):
            q, a = lines[i - 1].strip(), lines[i + 1].strip()
            if q and a and "::" not in q:
                cards.append({"q": q, "a": a})
    return cards

notes = []
for p in ROOT.rglob("*.md"):
    rel = p.relative_to(ROOT).as_posix()
    if rel.startswith((".obsidian", "Templates", "Attachments", "Portal")) or rel in ("CLAUDE.md", "README.md"):
        continue
    text = p.read_text(encoding="utf-8", errors="replace")
    fm, body = frontmatter(text)
    notes.append((rel, p.stem, fm, body))

courses = {}
course_order = ["IVT", "FVT", "ILS", "BIO", "AP1", "AP2"]
sections = []
for rel, name, fm, body in notes:
    if fm.get("type") != "lecture":
        continue
    code = name.split(" ")[0]
    has_summary = bool(re.sub(r"<!--.*?-->", "", section(body, "Summary (three sentences, in my own words)"), flags=re.S).strip())
    own_cards = cards_from(section(body, "Flashcards"))
    notes_text = re.sub(r"<!--.*?-->", "", section(body, "Notes"), flags=re.S)
    notes_text = "\n".join(l for l in notes_text.splitlines() if not l.lstrip().startswith(">"))  # callouts are Claude's, not the owner's notes
    has_notes = bool(re.sub(r"^\s*-\s*$", "", notes_text, flags=re.M).strip())
    sections.append({
        "code": code, "name": name, "path": rel,
        "course": fm.get("course", ""), "lesson": int(fm.get("lesson", 0) or 0),
        "target": fm.get("target", ""), "status": fm.get("status", "seed"),
        "vtne_domain": fm.get("vtne_domain", ""), "summary": fm.get("summary", ""),
        "has_notes": has_notes, "has_summary": has_summary, "card_count": len(own_cards),
        "exam_ready": has_summary and len(own_cards) >= 5,
    })
    c = courses.setdefault(code, {"code": code, "name": fm.get("course", ""), "sections": 0, "passed": 0})
    if int(fm.get("lesson", 0) or 0) > 0:
        c["sections"] += 1
        if fm.get("status") == "evergreen":
            c["passed"] += 1
sections.sort(key=lambda s: (s["target"] or "9999", s["lesson"]))

domains, topics = {}, []
for rel, name, fm, body in notes:
    if not rel.startswith("02 Topics/") or fm.get("type") == "moc":
        continue
    d = fm.get("vtne_domain", "Unfiled")
    domains[d] = domains.get(d, 0) + 1
    topics.append({"name": name, "path": rel, "type": fm.get("type"), "domain": d,
                   "status": fm.get("status", "seed"), "summary": fm.get("summary", "")})

cards = []
for rel, name, fm, body in notes:
    tags = fm.get("tags", [])
    if isinstance(tags, str):
        tags = [tags]
    if "#flashcards" in body or any(str(t).startswith("flashcards") for t in tags):
        for c in cards_from(body):
            c["source"] = name
            cards.append(c)

logs = []
for rel, name, fm, body in notes:
    if fm.get("type") != "study-log":
        continue
    m = re.search(r"\*\*Minutes studied:\*\*\s*(\d+)", body)
    plan = re.search(r"> \[!todo\] Tonight's plan.*?\n((?:>.*\n?)+)", body)
    owner_lines = [l for l in section(body, "What I studied").splitlines() + section(body, "Confusing points").splitlines()
                   if l.strip() and not l.strip().startswith("<!--") and not re.match(r"^- \*\*[^*]+:\*\*\s*(\[\[ \]\])?\s*(· target date from \[\[Semester 1 Pacing Plan\]\]:\s*)?$", l.strip()) and l.strip() != "-"]
    logs.append({"date": name, "path": rel, "course": fm.get("course", ""),
                 "minutes": int(m.group(1)) if m else None,
                 "has_owner_entry": bool(owner_lines),
                 "plan": plan.group(1).strip() if plan else ""})
logs.sort(key=lambda l: l["date"], reverse=True)

q_text = re.sub(r"<!--.*?-->", "", next((body for rel, name, fm, body in notes if name == "Questions for Claude"), ""), flags=re.S)
open_qs = [l.strip()[6:].strip() for l in section(q_text, "Open questions").splitlines() if l.strip().startswith("- [ ]") and l.strip()[5:].strip()]
answered = [l.strip()[6:].strip() for l in section(q_text, "Answered").splitlines() if l.strip().startswith("- [x]")]

career = [{"name": name, "summary": fm.get("summary", ""), "path": rel}
          for rel, name, fm, body in notes if rel.startswith("06 Career and Interests/") and fm.get("type") != "moc"]
resources = [{"name": name, "summary": fm.get("summary", ""), "path": rel}
             for rel, name, fm, body in notes if rel.startswith("04 Resources/")]

VTNE = [("Animal Care and Nursing", 20), ("Pharmacy and Pharmacology", 13), ("Surgical Nursing", 13), ("Anesthesia", 13),
        ("Laboratory Procedures", 9), ("Dentistry", 7), ("Emergency and Critical Care", 7), ("Pain Management and Analgesia", 7),
        ("Diagnostic Imaging", 6), ("Communication and Professional Support", 5)]

lessons = {}
for lj in sorted((ROOT / "Portal" / "lessons").glob("*.json")):
    try:
        meta = json.loads(lj.read_text(encoding="utf-8"))
        if meta.get("note") and meta.get("id"):
            lessons[meta["note"]] = {"id": meta["id"], "title": meta.get("title", ""), "minutes": meta.get("estimated_minutes", 0), "url": "lessons/" + meta["id"] + "/"}
    except Exception:
        pass

data = {
    "lessons": lessons,
    "generated": datetime.date.today().isoformat(),
    "semester": {"start": "2026-11-09", "plan_finish": "2027-03-24", "penn_foster_end": "2027-04-30"},
    "courses": [courses[c] for c in course_order if c in courses],
    "sections": sections,
    "vtne_domains": [{"domain": d, "weight": w, "notes": domains.get(d, 0)} for d, w in VTNE],
    "supporting_areas": [{"area": a, "notes": domains.get(a, 0)} for a in ("Anatomy and Physiology", "Exotic Animal Medicine")],
    "topics": topics, "cards": cards, "logs": logs,
    "questions": {"open": open_qs, "answered": answered},
    "career": career, "resources": resources,
}
OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
(ROOT / "Portal" / "portal-data.js").write_text("window.PORTAL_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
print(f"wrote {OUT.relative_to(ROOT)}: {len(sections)} sections, {len(topics)} topics, {len(cards)} cards, {len(logs)} logs")
