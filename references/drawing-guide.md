# Drawing and wording guide

## Look
Letter landscape, thin black border, bold caps title top left, gray footer with address, parcel, owner, date and "Sheet N of M". White background and plenty of space. The engine sets all of this.

Color carries meaning and stays the same on every sheet: red demolition, green new work, blue plumbing, purple electrical, orange dryer or kitchen exhaust and area of work, slate fan duct, gray existing or context.

## Scale
- Use a standard scale: 1/4, 3/8, 1/2 or 3/4 inch to the foot. `fit_scale()` picks the largest that fits.
- Put a scale label and a scale bar on every plan. Dimension text comes from the geometry, so do not type over it.
- Label schematics "not to scale" (isometric, location plan, framing detail).

## Tags and notes
- D1... demolition, C1... construction, P plumbing, E electrical, V venting. Each D and C tag appears on the plan and in the notes.
- **Remove** = gone for good. **Relocate** = reinstalled elsewhere. **Replace** = swapped for a new item. Use the same verb on every sheet.
- A demolition note says what happens and points to where the item ends up: "Relocate ceiling light (C4)."
- Cutting an opening is demolition; what goes in it is construction. Keep both notes and link them.
- Add "Verify and reroute any wiring or plumbing in the removed wall."

## Wording
- Short and definite. Drop "approximately", "desired", "intended", "(verify)" and "~". One general note covers it: "Field-verify all dimensions before work."
- No bid language: "contractor to", "not in contract", "conceptual", "not for construction".
- State a fact once. If the scope or a drawing already says it, leave it out of the notes, unless it is one a reviewer looks for on the cover.
- One name per thing. If two items are alike, give each its own name ("north window", "south window") and use it everywhere, never just "the existing window".
- Name code editions on the cover; leave out section numbers. A wrong section number earns a correction, a missing one does not.
- Write fractions as 34-1/2". Stacked fractions such as three-quarters are misread as "34" by text extraction and by automated reviewers. The engine converts them.
- Scope: one short paragraph. What is combined or removed, what moves and to where, what is added, "Details on sheets 2-N."

## General notes that earn their place
1. Owner-builder basis, and licensed contractors for plumbing, electrical and mechanical work.
2. Which walls are not load-bearing, and per what sheet.
3. Header at each new opening.
4. Exhaust terminations, one note each if they are separate.
5. GFCI and AFCI protection as required.
6. Smoke and CO alarms: what exists, verified before final.
7. Field-verify dimensions.

## Layout checks to do by hand
- Swing every door through its full arc against counters, cabinet doors and appliances. State the clear distance.
- Appliances: allow space behind and between, and room for lids and doors to open.
- Center or align lights and fans on purpose; a fan slightly off the line of lights looks like a mistake.
- Switch on the latch side of the door. Show what each switch controls.
- A valve in a cabinet must be reachable by opening the door, no tools, and labeled.
- Prefer a register in a wall or cabinet toe-kick to one that furniture will cover.
- Run ducts the shortest way with the fewest bends, leaving equipment from the side that faces the vent.
