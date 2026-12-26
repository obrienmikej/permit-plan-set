---
name: permit-plan-set
description: Create, revise and pre-review a permit plan set (PDF drawings) for a homeowner or owner-builder remodel, plus the application and affidavit drafts that go with it. Produces a versioned letter-size set with cover sheet, demolition and construction plans, electrical/plumbing/venting plan, elevations, schedules, clearance plan, framing detail and reference sheet, all drawn to scale. Use this whenever the user wants plans or drawings for a building permit, wants to act as their own general contractor, asks what a permit submittal needs, wants a plan set checked the way a county reviewer would, pastes reviewer or plan-check comments, or is starting a remodel (bath, kitchen, laundry, closet, basement, moving a wall or door) that will need a permit, even if they never say "plan set".
---

# Permit plan set

Turns a homeowner's remodel idea into a plan set a permit counter can review. The user is usually a homeowner acting as owner-builder: write in plain words, do the drafting and arithmetic yourself, and leave them the decisions, measurements and signatures.

Files:
- `scripts/planset.py`: drawing engine. Its docstrings are the API. Do not draw over an old PDF; patched PDFs keep the hidden old text and drift out of alignment.
- `scripts/render.py`: PDF to PNG, for looking at your work.
- `assets/example_project.py`: a complete fictional project. Copy it as the starting point.
- `references/intake.md`: read at the start of a project.
- `references/drawing-guide.md`: read before drawing or rewording notes.
- `references/review.md`: read before a review, or when the user pastes review comments.

Requires Python 3 with `reportlab`.

## 1. Settle eligibility first

Before drawing, find out whether this person can pull this permit. It can stop the whole project, and it is cheap to ask. Check the state exemption and the local application form (they can differ), whether the home is a primary residence, second home or rental, and which other agencies must sign off. Give the user a short email or call script for the building department and suggest getting the answer in writing. Drawing can continue while they wait, because a licensed contractor can use the same set if the answer is no.

Look rules up for the project's own jurisdiction every time. Say which points came from a source you opened and which are from memory.

## 2. Collect the facts

Use `references/intake.md`. Search the user's files first for old plans, listing floor plans, photos and earlier versions, then ask only for what is missing, in one list.

Two facts must come from the user or a document, never from you:
- **Whether a wall is load-bearing.** Record the source. If it is bearing or unknown, the header and supports need an engineer or the building department; do not use the flat 2x4 detail.
- **Measurements.** A number scaled from a "not to scale" drawing is a guess. Tell the user which ones to tape. When a field measurement arrives, it replaces the drawn one on every sheet.

## 3. Choose the sheets

Include what a reviewer needs to approve the work, and nothing that only helps a bidder.

| Sheet | Include when |
|---|---|
| Cover: project block, scope, general notes, index, location plan with alarms | Always |
| Demolition plan and construction plan, side by side | Anything is removed or moved |
| Electrical, plumbing and venting plan | Any of those trades is touched |
| Elevation of each wall with hookups or cabinets, with a schedule | Heights matter |
| Clearances and door swing; door framing detail | A door, fixture or appliance is placed; an opening is cut |
| Plumbing isometric | Drains move, or the county lists it |
| Original house plan, relevant walls marked | A "not load-bearing" claim relies on it |

Leave out existing-condition photos, 3D renders, price breakdowns and "not in contract" notes. Additions, decks, bearing-wall changes and exterior work usually also need a site plan or an engineer; say so early.

## 4. Draw

1. Copy `assets/example_project.py` into the project folder and replace every value. Keep room size, openings and fixture positions as constants at the top so one edit updates all sheets.
2. Set `PLANSET` or the path line so the script finds `scripts/`.
3. Run it. `save()` writes the next `_vN.pdf`, archives the matching source, and prints two lists. Clear **MUST FIX** and **CHECK**, or be able to say why an item stays.
4. Render and look at every page. The checks catch overlaps, bad sheet references and unmatched tags; they cannot see that a layout is wrong, a label is ambiguous or a door hits a cabinet.

While iterating, write to a scratch folder so only finished versions reach the user's folder.

## 5. Review as the county would

Before calling a set ready, run the review in `references/review.md` and report it as a table: finding, severity, fix, who resolves it. Say it is a simulated review. When the user pastes someone else's review, check each point against the drawings before accepting it.

## 6. Revise

The user will send many small changes. For each one:
- Apply it everywhere it appears: plan, notes, schedule, elevation, cover and scope. One item described two ways is the most common reviewer comment.
- If it conflicts with another sheet, or would create a code or safety problem, say so before drawing and recommend one option.
- When a change is approved, save a new version. Never overwrite an old one.
- Reply with the file link, what changed by sheet, and what still blocks submission. Mention a blocker once per version, not in every message.

When asked "is this necessary?", answer yes or no first, then why. If the user decides to keep or drop something, that settles it.

## 7. Submittal package

Download the current application and affidavit from the agency, keep the blank originals, and fill drafts with the same facts as the cover. Leave signatures, initials, dates and witness lines to the user: they are sworn statements. If the user tells you to add their initials, do only that and note that the agency may want ink. Use a round, defensible valuation; keep the breakdown aside in case it is asked for.

Finish with a short list: what is ready, what the user must supply, who to call. Print at 100%, not "fit to page", or the scales will be wrong.

## Limits

This is drafting help, not engineering or a guarantee of approval. Do not add a stamp, license number or professional title the user does not have, and do not state something as verified when it was assumed.
