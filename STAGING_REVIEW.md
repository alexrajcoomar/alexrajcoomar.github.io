# Staging review: Phase 7

Branch: `grok/staging`
Defect-fix commit: `67fd56b`
Baseline: `origin/main` at `793bcf4`
Date: 20 December 2026

This branch keeps the production shell and extends it. Research documents, calculations, and source files stay as production wrote them, apart from build cache keys.

## Assessment

Main already counts its corpus, holds figures to recorded inputs, and carries a hiring role through the core pages. Staging adds a Planisphere, a re-performable statement, and a home panel that puts Open first and Skills on the first screen.

The Phase 7 audit by Claude Fable 5.2 found defects in that extension: a merge that had not yet taken main's latest carry work, fragment links that reloaded, Planisphere state that flipped on resize, an antipode clamp that pulled rim marks inward, a home panel that sat below the fold, a pinch release lurch, and a check id that collided with main. Those are fixed on this branch.

## What staging adds

- Planisphere: the same sphere unfolded to a Lambert azimuthal equal-area disc.
- Re-perform: a reader can add the three origin counts and see the printed total foot.
- Role carry through Home, Work, Selected, Resume, About, and Atlas, with session memory only.
- Recorded findings with Trace the claim, including the Sino-Forest Beneish flags.

## What stays production

- The headline, the Obsidian and Archival Light faces, the sphere, and the counted statement.
- Piece interiors, the editor, and the Search Console file.
- The build checks, including main's check 62.

## Limitations

- Main has no Planisphere and no Re-perform, so those comparisons show main's tour or statement beside staging's new controls.
- The falsification record on this branch is older than the current build code, so the controls register prints untested until a full `python3 build/negatives.py` run is recorded.
- Staging notes are excluded from the publish rsync. They stay in the repository for review.

## How to review locally

```
python3 build/build_site.py
python3 build/build_site.py
python3 build/emdash.py
python3 -m http.server 8765
```

Open Home with `?lens=audit`, Atlas with `?plan=1`, and Selected with `?lens=audit`. Check 1440 and 390, both faces, Skip to content, Re-perform, and Planisphere reload.
