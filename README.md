# permit-plan-set

A [Claude Code](https://claude.com/claude-code) skill that helps a homeowner or owner-builder prepare a permit plan set for an interior remodel: eligibility questions, intake, to-scale drawings, a simulated plan review, and versioned revisions as a letter-size PDF.

## Install

```bash
git clone https://github.com/obrienmikej/permit-plan-set.git ~/.claude/skills/permit-plan-set
pip install reportlab
```

Then in Claude Code, describe the remodel (e.g. "I want to remodel the hall bath and pull the permit") or type `/permit-plan-set`.

## Try the example

```bash
python3 ~/.claude/skills/permit-plan-set/assets/example_project.py /tmp/plan-example
```

This draws a fictional hall bath. It reports one item to fix, the missing scan of the original house plan. That is intentional: it shows how placeholders are flagged.

## Requirements

- Python 3 with `reportlab`
- For page previews, one of: `pdftoppm` (Poppler), Swift with PDFKit (macOS), or PyMuPDF

Keep real project files (addresses, parcel numbers, plans, forms) outside this folder.

> Drafting help only. Not engineering, architectural or legal advice, and not a guarantee of permit approval. Verify all requirements with your building department.
