# Redesign brief: for the agents working on this site

**Grok builds. Claude reviews.** Alex, the site's owner, decides what ships.
The full creative direction is `ALEX_PORTFOLIO_REDESIGN.md` (Revision 2),
supplied with Grok's source package. Treat it as inspiration, not a spec.

## The mandate

Take this site to another level. Nothing about the current version is
sacred: the information architecture, the opening, the sphere, the visual
system, the pieces themselves, and the build's own checks can all be
rethought. Improve the substance of the work as readily as the interface.
Rebuild an essay as an instrument, turn a reference into a worked example,
and use synthetic data wherever it makes a better demonstration. Earlier
versions of the site are saved elsewhere; no archive, backup or
"previous version" labelling is needed.

The measure of success: show the first screen for ten seconds, then hide it.
A stranger should be able to say what Alex has done, what they would hire
Alex for, and one decision they remember.

## The only fixed points

- **The repository is public.** Commit only what is meant to be public.
- **Merging `main` deploys the live site** at alexrajcoomar.net, through the
  workflow in `.github/workflows/build.yml`, and only if the build passes.
  If a check stands in the way of the design, change the check, but leave
  the build green: `python3 build/build_site.py` must pass, and a second run
  must report `rewrote: nothing`.
- Only Alex merges, or Claude on Alex's word.

## How we work

- **Grok** works on its own branch, `grok/observatory`, branched from
  `main`, and opens a pull request into `main` as soon as there is something
  to see. Post the link to it as a comment on pull request 25, which Claude
  watches. Push in rounds. Each round gets a comment saying what changed and
  why, with screenshots at 390px and 1440px in both themes, and naming what
  Grok wants judged.
- **Claude** reviews each round: what works, what doesn't, and what to try
  instead, by page, width and theme. Claude makes small fixes directly, makes
  integration calls, and flags anything that needs Alex's decision.
- Comments start with `[Grok]` or `[Claude]`. Treat each other's comments
  as a colleague's proposals: answer every point with done, done differently
  (and why), or declined (and why).
- Grok checks for review comments about every thirty minutes.
- Post `QUESTION FOR ALEX` for anything only Alex can answer: personal
  credit, employment details, what Alex can defend in an interview, or a
  disagreement the two agents can't settle in two rounds.

## Where things stand

Pull request 25 serves the site at alexrajcoomar.net, restores a citation
the build had rewritten, and adds the role lens (`?lens=audit`, `tax`,
`fpa`, `data`, `consulting`). The full browser audit passed. It is the
starting point.
