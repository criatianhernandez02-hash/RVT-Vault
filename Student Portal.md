---
type: moc
tags: [moc, rvt]
created: 2026-12-19
updated: 2026-12-19
summary: Live student portal inside the vault. Today's section, what is due and overdue, course progress, the VTNE knowledge map, flashcards, study logs and open questions, all computed from the notes by Dataview.
aliases: [Portal, Dashboard, Student Portal]
---
# 🦉 Student Portal

![[owl-mascot.png|140]]

Everything below is **live**: it reads the frontmatter of your notes every time you open this page, so finishing a section (set its `status` to `evergreen`) or adding a topic note updates the portal by itself. Nothing here needs editing by hand. The interactive web version is `Portal/index.html`; rebuild its data with `python3 Portal/build_portal_data.py` or ask Claude *"rebuild the portal"*.

> [!tip] One glance
> `$= const t = dv.date("today"); const s = dv.pages('"01 Courses"').where(p => p.type == "lecture" && p.lesson > 0); const late = s.where(p => p.status != "evergreen" && p.target && p.target < t); const done = s.where(p => p.status == "evergreen"); const next = s.where(p => p.status != "evergreen").sort(p => p.target)[0]; dv.el("span", `**${done.length}** of **${s.length}** sections passed · **${late.length}** overdue · now on **${next ? next.file.link : "nothing, all done"}**` + (late.length > 6 ? " · more than a week behind: tell Claude **\"re-plan\"** and the dates are rebuilt from today." : ""))`

## 📍 Today
The first section that is not yet passed, in pacing-plan order.

```dataview
TABLE WITHOUT ID
  file.link AS "Section",
  course AS "Course",
  dateformat(target, "EEE MMM d") AS "Target",
  choice(target < date(today), (date(today) - target).days + " days overdue", choice(target = date(today), "due today", "on track")) AS "Where it stands",
  status AS "Status"
FROM "01 Courses"
WHERE type = "lecture" AND lesson > 0 AND status != "evergreen"
SORT target ASC
LIMIT 1
```

**Tonight's plan** is in today's study log: open it with `Ctrl/Cmd + P` → *Open today's daily note*. The method for one section is [[How to Study a Section]]; the exam rule is in [[Semester 1 Pacing Plan]] (summary plus five cards first).

## 📅 Schedule
### Overdue
Target date passed and the section is not `evergreen`. Oldest first, because that is the one to do next.

```dataview
TABLE WITHOUT ID
  file.link AS "Section",
  dateformat(target, "EEE MMM d") AS "Was due",
  (date(today) - target).days AS "Days late",
  status AS "Status"
FROM "01 Courses"
WHERE type = "lecture" AND lesson > 0 AND status != "evergreen" AND target < date(today)
SORT target ASC
```

> [!warning]- If this list is longer than two sections
> The pacing plan's own rule: more than a week behind, tell Claude **"re-plan"**. Every target is recomputed from today at two sections a week, never later than Penn Foster's April 30, 2027. Nothing is lost by re-planning; the dates simply start describing reality again.

### Due in the next 7 days
```dataview
TABLE WITHOUT ID
  file.link AS "Section",
  dateformat(target, "EEE MMM d") AS "Target",
  course AS "Course"
FROM "01 Courses"
WHERE type = "lecture" AND lesson > 0 AND status != "evergreen" AND target >= date(today) AND target <= date(today) + dur(7 days)
SORT target ASC
```

### Coming up after that
```dataview
TABLE WITHOUT ID
  file.link AS "Section",
  dateformat(target, "EEE MMM d") AS "Target",
  course AS "Course"
FROM "01 Courses"
WHERE type = "lecture" AND lesson > 0 AND status != "evergreen" AND target > date(today) + dur(7 days)
SORT target ASC
LIMIT 6
```

### The weekly rhythm
| Mon · Tue | **Wed** | Thu · Fri | **Sat** | Sun |
| --- | --- | --- | --- | --- |
| Read and note section A | Review, then A's exam | Read and note section B | Review, B's exam, "summarize my week" | Off, catch up, or 30 min of old cards |

Full schedule, milestones and rules: [[Semester 1 Pacing Plan]].

## 🎓 Courses
Progress per course, counted from each section's `status`.

```dataview
TABLE WITHOUT ID
  key AS "Course",
  length(filter(rows.status, (s) => s = "evergreen")) + " / " + length(rows) AS "Passed",
  "<progress value='" + length(filter(rows.status, (s) => s = "evergreen")) + "' max='" + length(rows) + "'></progress>" AS "Progress",
  dateformat(min(rows.target), "MMM d") + " → " + dateformat(max(rows.target), "MMM d") AS "Window"
FROM "01 Courses"
WHERE type = "lecture" AND lesson > 0
GROUP BY course
SORT min(rows.target) ASC
```

Course maps: [[Introduction to Veterinary Technology MOC]] · [[Foundations of Veterinary Technology MOC]] · [[Information Literacy MOC]] · [[Introduction to Biology for Veterinary Technicians MOC]] · [[Animal Anatomy and Physiology 1 MOC]] · [[Animal Anatomy and Physiology 2 MOC]] · all of them in [[Courses MOC]].

## 🧠 What I need to learn
The VTNE is 150 scored questions across ten domains. The weight is how much of the exam each domain is worth; the notes column is how much of it you have written down so far. Thin rows with heavy weights are where study time pays most.

| Domain | Weight | Map |
| --- | --: | --- |
| Animal Care and Nursing | 20 % | [[Animal Care and Nursing MOC]] |
| Pharmacy and Pharmacology | 13 % | [[Pharmacy and Pharmacology MOC]] |
| Surgical Nursing | 13 % | [[Surgical Nursing MOC]] |
| Anesthesia | 13 % | [[Anesthesia MOC]] |
| Laboratory Procedures | 9 % | [[Laboratory Procedures MOC]] |
| Dentistry | 7 % | [[Dentistry MOC]] |
| Emergency and Critical Care | 7 % | [[Emergency and Critical Care MOC]] |
| Pain Management and Analgesia | 7 % | [[Pain Management and Analgesia MOC]] |
| Diagnostic Imaging | 6 % | [[Diagnostic Imaging MOC]] |
| Communication and Professional Support | 5 % | [[Communication and Professional Support MOC]] |

### Topic notes you have, by domain (live)
```dataview
TABLE WITHOUT ID
  key AS "VTNE domain",
  length(rows) AS "Notes",
  rows.file.link AS "Topic notes"
FROM "02 Topics"
WHERE type != "moc"
GROUP BY vtne_domain
SORT length(rows) DESC
```

Supporting areas: [[Anatomy and Physiology MOC]] · [[Exotic Animal Medicine MOC]]. Full map with item counts and the official outline: [[Topics MOC]].

## 🃏 Flashcards
Every note that carries `#flashcards` cards. Review them with the Spaced Repetition plugin (flashcard icon in the left ribbon) or ask Claude *"quiz me on …"*.

```dataview
TABLE WITHOUT ID
  file.link AS "Note",
  type AS "Type",
  dateformat(updated, "MMM d") AS "Updated"
FROM #flashcards AND !"Templates"
SORT updated DESC
```

Sets and the card format: [[Flashcards MOC]].

## 📓 Study log
The last ten days. Claude writes *Tonight's plan* into each one at 5:45 PM; the rest of the note is yours.

```dataview
TABLE WITHOUT ID
  file.link AS "Day",
  course AS "Course"
FROM "05 Study Log"
SORT file.name DESC
LIMIT 10
```

## ❓ Open questions
Anything here gets answered inside the vault when you say *"answer my questions"*.

![[Questions for Claude#Open questions]]

## 🧭 Reference shelf
- [[How to Study a Section]] · [[Semester 1 Pacing Plan]] · [[Normal Values]] · [[Drug Dosage Calculations]] · [[Medical Terminology Glossary]] · [[Reading List]]
- 🐎 [[Career and Interests MOC]] · [[Equine VTS Pathway]]
- Things to say to Claude: *"what's due"* · *"re-plan"* · *"quiz me on <topic>"* · *"make flashcards from `[[a note]]`"* · *"summarize my week"* · *"find gaps in <course>"* · *"rebuild the portal"*

## Related maps
- [[Home]] · [[Courses MOC]] · [[Topics MOC]] · [[Flashcards MOC]]
