"""Do identical work once.

The build checks the pages, prints what it found on three of them and checks
again until nothing moves, so most of what a round reads is what the round
before it read. A function marked @remember keeps its answer under the exact
arguments it was given, the full text included, for as long as this process
lives. Change one character and it is worked out again. Every caller gets its
own copy, so nothing a check does to an answer can reach the next one.
"""
import copy
import functools


def remember(fn=None, key=None):
    if fn is None:
        return lambda f: remember(f, key)
    seen = {}

    @functools.wraps(fn)
    def once(*args, **kw):
        k = key(*args, **kw) if key else (args, tuple(sorted(kw.items())))
        if k not in seen:
            seen[k] = fn(*args, **kw)
        return copy.deepcopy(seen[k])
    return once
