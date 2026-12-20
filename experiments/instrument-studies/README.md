# Alex Rajcoomar · Instrument studies

[Open the private gallery](https://rajcoomar-instrument-studies.plushpumpkin9.chatgpt.site) · [Illustrated research](docs/RESEARCH.md) · [Decisions and integration](docs/INTEGRATION.md) · [Coordinator handoff](CREATIVE_HANDOFF.md)

Five independent experiments built on [the supplied staging snapshot](https://github.com/alexrajcoomar/alexrajcoomar.github.io/tree/59f35ed0b9a0ec9c6b4415c143a1d5f7d97e3ef9). **Gallery** opens the experiment switcher and research notebook. The sun and moon switch Obsidian and Archival Light. The deployed copy requires the owner's account. This folder contains all the source and data needed to run the studies independently.

![The portfolio sphere](previews/sphere-1440-dark.png)

## A five-minute review

| Study | Try this | Engineering notes |
|---|---|---|
| [Sphere](dist/index.html) | Rotate the globe. Select Audit under Focus by role. Open the second work. | [Sphere](docs/SPHERE.md) |
| [Passage](dist/passage/index.html) | Unfold Flagged in Hindsight. Select mark 11 and read the Sino-Forest excerpt. Open Meridian and then return through the gallery. | [Passage](docs/PASSAGE.md) |
| [Meridian](dist/atlas/index.html) | Reset the map. Reconcile 34,062 words with its three owners. Switch from Words to Marks. | [Meridian](docs/MERIDIAN.md) |
| [Threshold](dist/proof/index.html) | Switch from −1.78 to −2.22. Trace the ratios and try the wrong income line. | [Threshold](docs/THRESHOLD.md) |
| [Resonance](dist/echo/index.html) | Play “evidence”, pause on a peak, then compare passages. Sound is optional. | [Resonance](docs/RESONANCE.md) |

## Start locally

Open `dist/index.html` in a normal browser after extracting the package. Where local files or History API changes are restricted, run this command in the extracted directory.

```sh
python3 -m http.server 3000 --bind 127.0.0.1 --directory dist
```

Open [localhost](http://127.0.0.1:3000/). Everything inside the experiments runs from static files. Original articles, résumé, citations and email links have external destinations. To try the meridian sweep independently open [the self-contained notebook](docs/RESEARCH.html).

## Evidence for review

[All desktop and phone captures](previews/README.md) · [Verification and reproduction](docs/VERIFICATION.md) · [Baseline captures](previews/baselines/)

The site runs without a build, account service, tracking or external font requests. The review branch contains the public portfolio material used here. No credentials or hosting configuration are required. Font licences are beside the files in `dist/fonts/`. The monogram adapts the supplied vernier AR mark. The screenshots are from Chromium, including simulated phone layouts. A physical iPhone test is still needed.
