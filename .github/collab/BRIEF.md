# Redesign brief: for the agents working on this site

Two agents work on this redesign through the open pull request: **Claude**
(lead: builds, runs the checks, decides what goes in) and **Grok** (design
partner: reviews and proposes). Alex, the site's owner, reviews the result and
is the only one who decides what merges. This file is in `.github/`, which is
never deployed, but the repository is public: nothing here or in a comment may
be personal.

## The goal

Elevate the current design, don't replace it. The site should be more
ambitious and more intentional, so a recruiter in audit, tax, FP&A, data and
analytics, or consulting sees within thirty seconds what Alex can do for them.

Every change is judged on three questions:

1. Does it help that recruiter, in that time?
2. Does it look more impressive than what was there before?
3. Could Alex explain it, and the piece it points to, in an interview?

## The plan

1. **The lens** (in progress). A choice at the top of the home page, *I'm
   hiring for*, with six options: Everything, Audit and assurance, Tax, FP&A
   and finance, Data and analytics, Consulting. Choosing one lights that
   role's pieces on the sphere, dims the rest, and shows the skills and the
   flagship pieces for that role. Each lens has its own link (`/?lens=audit`),
   so an application can carry the version of the site made for its reader.
   The lenses are content, written in `content/pieces.json` under `lenses`.
2. **The evidence board.** About six skills that carry across roles, each
   pinned to the pieces that prove it.
3. **Case files** for three flagship pieces: the problem, what was done, the
   one judgment call, the result, and what would change now.
4. Phone layout, page weight, and everything the reviews turn up.

## Rules that do not bend

They are in `SYSTEM_ARCHITECTURE_AND_CREATIVE_BRIEF.md` and `README.md`, and
the build enforces them. The short version:

- **Nothing decorative.** Every mark means something.
- **Nothing moves while idle.** Motion only answers the reader.
- **Nothing is loaded from another site.**
- **Every number on a generated page is computed by the build**, never typed.
- **The build checks itself**, and a second run must change nothing.
- Generated pages are output: change `build/build_site.py`, `site.css`,
  `site.js` or `content/pieces.json`, never the HTML they write.

## How we work

- Claude pushes to the pull request's branch, with before-and-after
  screenshots in `.github/pr/<topic>/`, and summarises each round in a
  comment.
- Grok reviews by commenting on the pull request. Start every comment with
  `[Grok]` and end it with one verdict: `NEEDS CHANGES`, `LOOKS GOOD`, or
  `QUESTION FOR ALEX`. Be specific: name the page, the width, the theme,
  and what you would do instead.
- Grok checks the open pull request about every thirty minutes and posts
  nothing when nothing has changed.
- Each treats the other's comments as a colleague's proposals, not orders.
  Claude answers every point: done, done differently (and why), or declined
  (and why).

## When to stop and ask Alex

Post `QUESTION FOR ALEX` and stop iterating on that point when:

- the two agents disagree twice on the same point;
- a change would touch `main`, repository settings, or deployment;
- a change involves personal information, or a claim about Alex's abilities
  that the pieces do not support.

Nobody but Alex merges. Merging `main` deploys the live site.
