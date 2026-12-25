# -*- coding: utf-8 -*-
"""Canadian spelling, in one place: program, organized, colour.

`canadian(word)` returns the Canadian form of a word that is spelled the
British or the American way, or None when the word stands. Check 25 reads
every page with it. The words a quotation, an official name or a title keeps
as they were published are declared, page by page and with the reason, under
"quoted_spelling" in content/declared.json; the six run records are kept as
written and are not read.
"""
import html, re

# words that end like the -ise family and are spelled so everywhere
KEEP = re.compile(r"^(?:" + "|".join([
    r"(?:re|dis|en|under|over|sub|mis|un|non)?(?:franch|enterpr|surpr|rev|superv|exerc|advert|compr|prem|prom|"
    r"merchand|expert|excis|disgu|comprom|improv|telev|dev|adv|appra|circumc|surm|chast|desp|inc)is(?:e|es|ed|ing|er|ers|ation|al|als|ement)s?",
    r"(?:a|sun|moon|high|up|un)?ris(?:e|es|ing|er|ers|en)",
    r"\w*(?:rais|prais|nois|pois|crui?s|bruis|lous|hous|caus|paus|claus|eas|leas|teas|cours|hors|nurs|purs|clos|los|os|chos|dos|"
    r"expos|propos|suppos|compos|dispos|impos|purpos|thes|thos|whos|us)(?:e|es|ed|ing|er|ers)",
    r"\w*wise", r"practis\w*", r"revis\w*", r"entrepris\w*", r"superv\w*", r"devis\w*", r"televis\w*", r"advis\w*",
    r"wis(?:e|er|est|ely)", r"(?:im)?precise\w*", r"concise\w*", r"paradise\w*", r"treatises?", r"demise[sd]?",
    r"excise[sd]?", r"analyses", r"paralyses", r"catalyses", r"dialyses", r"crises", r"bases", r"mis(?:e|er|ers)",
    r"tennis\w*", r"french\w*", r"disc\w*", r"rejoic\w*", r"premis\w*", r"promis\w*", r"mortise\w*", r"anise",
    r"cerise", r"chemise", r"reprise[sd]?", r"valise", r"marquise", r"turquoise", r"tortoise", r"porpoise",
    r"bourgeoisie", r"louise", r"denise", r"elise", r"disguis\w*"]) + r")$", re.I)

OTHER = dict(p.split(">") for p in """
programme>program programmes>programs artefact>artifact artefacts>artifacts judgement>judgment judgements>judgments
analyse>analyze analysed>analyzed analysing>analyzing analyser>analyzer paralyse>paralyze paralysed>paralyzed
catalyse>catalyze catalysed>catalyzed sceptical>skeptical sceptic>skeptic sceptics>skeptics scepticism>skepticism
ageing>aging whilst>while learnt>learned maths>math tyre>tire tyres>tires kerb>curb cosy>cozy aluminium>aluminum
enquiry>inquiry enquiries>inquiries fertiliser>fertilizer fertilisers>fertilizers licencing>licensing
behavior>behaviour behaviors>behaviours behavioral>behavioural center>centre centers>centres centered>centred
centering>centring color>colour colors>colours colored>coloured coloring>colouring colorful>colourful
colorless>colourless favor>favour favors>favours favored>favoured favoring>favouring favorite>favourite
favorites>favourites favorable>favourable unfavorable>unfavourable disfavors>disfavours dishonored>dishonoured
honor>honour honors>honours honored>honoured labor>labour vigor>vigour rigor>rigour gray>grey grays>greys
modeled>modelled modeling>modelling labeled>labelled labeling>labelling unlabeled>unlabelled relabeling>relabelling
fueled>fuelled unraveling>unravelling traveled>travelled traveling>travelling canceled>cancelled canceling>cancelling
signaled>signalled totaled>totalled totaling>totalling defense>defence defenses>defences offense>offence
offenses>offences pretense>pretence neighbor>neighbour neighbors>neighbours neighboring>neighbouring rumor>rumour
rumors>rumours harbor>harbour theater>theatre theaters>theatres catalog>catalogue catalogs>catalogues
installment>instalment installments>instalments enrollment>enrolment fulfill>fulfil fulfills>fulfils
fulfillment>fulfilment skillful>skilful
""".split())
_ISE = re.compile(r"^([a-z]{3,}?)is(e|ed|es|ing|er|ers|able|ation|ations|ational)$", re.I)
# words a script or a stylesheet owns: they are not prose there
CODE_WORDS = {"color", "colors", "colored", "center", "centers", "centered", "centering", "behavior", "gray", "grays"}


def canadian(word):
    low = word.lower()
    new = OTHER.get(low)
    if new is None:
        m = _ISE.match(low)
        if not m or KEEP.match(low):
            return None
        new = m.group(1) + "iz" + m.group(2)
    if word.isupper() and len(word) > 1:
        return new.upper()
    return new[0].upper() + new[1:] if word[0].isupper() else new


SHOWN = ("alt", "aria-label", "title", "placeholder", "content", "summary", "label",
         "data-t", "data-b", "data-o", "data-c", "data-tip", "data-label", "data-note", "data-say")
_ATTR = re.compile(r'([\w:-]+)\s*=\s*("([^"]*)"|\'([^\']*)\')')


def reads(raw):
    """Every word of a page a reader can meet, as (position, word, where):
    text, a shown attribute, or the prose inside a script. Names, addresses
    and stylesheets are not words."""
    out, at = [], 0
    for m in re.finditer(r"<!--.*?-->|<(script|style)\b[^>]*>.*?</\1>|<[^>]+>", raw, re.S | re.I):
        out += [(at + w.start(), w.group(0), "text") for w in re.finditer(r"[A-Za-z]+", raw[at:m.start()])]
        t, s = m.group(0), m.start()
        if m.group(1):
            if m.group(1).lower() == "script":
                for w in re.finditer(r"(?<![\w$.\-])[A-Za-z]+(?![\w$(\-]|\s*[:=]\s)", t):
                    if w.group(0).lower() not in CODE_WORDS:
                        out.append((s + w.start(), w.group(0), "script"))
        elif not t.startswith("<!--"):
            for a in _ATTR.finditer(t):
                if a.group(1).lower() in SHOWN:
                    k = 3 if a.group(3) is not None else 4
                    out += [(s + a.start(k) + w.start(), w.group(0), "attribute") for w in re.finditer(r"[A-Za-z]+", a.group(k))]
        at = m.end()
    out += [(at + w.start(), w.group(0), "text") for w in re.finditer(r"[A-Za-z]+", raw[at:])]
    return out


def foreign(raw):
    """The words of a page that a Canadian spells another way."""
    raw = re.sub(r"&([A-Za-z]+);", lambda m: "&" + "#" * len(m.group(1)) + ";", raw)
    return [(i, w, canadian(w), where) for i, w, where in reads(raw) if canadian(w)]
