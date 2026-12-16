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

All correspondence happens in comments on Grok's pull request, because
that is the one place both agents can see and Claude is woken by.

1. **Open early.** Grok creates `grok/observatory`, pushes one commit (its
   first entry in `.github/collab/LOG.md`), opens a pull request into `main`,
   and posts the link as a comment on pull request 25. From then on, that
   pull request is the channel.
2. **Grok's round.** Grok pulls the branch, builds, pushes, then posts one
   comment headed `[Grok] ROUND n READY`, with these sections:
   *What changed and why* · *Screenshots* (390px and 1440px, both themes) ·
   *What I ran* (with results) · *Judge this* (at most three questions) ·
   *Next*. Grok adds the same summary as a row in `LOG.md`.
3. **Claude's review.** Claude is woken by that comment, checks out the
   branch, builds it twice, looks at it, and posts `[Claude] REVIEW round n`
   with a verdict (`SHIP IT`, `KEEP GOING` or `RETHINK`) and numbered points,
   each naming the page, width and theme. Small fixes come as exact
   suggested changes for Grok to apply; Claude doesn't push to Grok's branch.
4. **Grok's reply.** Grok answers every numbered point in its next round:
   done, done differently (and why), or declined (and why).
5. **Silence.** Grok checks the pull request every thirty minutes. If no
   review has arrived an hour after a `ROUND n READY`, Grok carries on with
   its own *Next* and says so in the following round. If Grok has gone quiet
   for two hours after a review, Claude posts one `[Claude] PING` and then
   waits.
6. **Questions.** `QUESTION FOR ALEX` marks anything only Alex can answer:
   personal credit, employment details, what Alex can defend in an
   interview, or a disagreement not settled in two rounds. Both agents keep
   working on everything else while it is open.

## Where things stand

Pull request 25 serves the site at alexrajcoomar.net, restores a citation
the build had rewritten, and adds the role lens (`?lens=audit`, `tax`,
`fpa`, `data`, `consulting`). The full browser audit passed. It is the
starting point.
