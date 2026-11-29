"""Conservative, deterministic relevance ranking over skill display metadata.

This is lexical matching, not semantic NLP: synonyms, complex negation, quoted
instructions and unsegmented languages may need explicit selection. Two useful
overlapping terms (or an exact, specific one-word name) are the minimum evidence.
Only names/descriptions are read; skill paths, bodies and origins are not signals.
Matches must also reach 65% of the strongest score: weak incidental overlaps
should not append unrelated tools to a clear match. Equally strong complementary
matches survive. This relative heuristic can miss a weaker useful supplement;
metadata alone cannot establish domain compatibility or hidden prerequisites.
A distinctive mixed-case or acronym domain token shared by a display name and
description must appear in the request; ordinary words and unmarked domain names
remain ambiguous. This deliberately favors precision over recall.
"""
import math
import re
import unicodedata


_STOP = frozenset("""
a an the and or but if then than so as at by for from in into of on onto to with
this that these those it its is are was were be been being have has had do does
did can could may might must shall should will would i me my we our you your
they their them he she his her some any all each other such more most very
please help need want using use used make get give take include including
role persona audience task objective request instruction instructions context
acceptance criterion criteria correct answer return output format line lines
result results response respond deliverable deliverables expected ensure
engineer engineering assistant expert worker work working perform complete
write writing written create creating generate generating provide producing
review reviewing implement implementation build building skill skills tool tools
one two three only also just following required requirement requirements
""".split())
_LABEL = re.compile(
    r"(?im)(?<!\w)(role|persona|audience|task|objective|request|instructions|"
    r"constraints|return|output(?: format)?|format|acceptance(?: criteria)?|"
    r"definition of done|checks)\s*:\s*"
)
_SCAFFOLD = {"role", "persona", "audience", "return", "output", "output format",
             "format", "acceptance", "acceptance criteria", "definition of done", "checks"}
_NEGATIVE = re.compile(
    r"\b(?:do\s+not|don['’]t|must\s+not|should\s+not|never|avoid|exclude|"
    r"excluding|without|no|not(?!\s+only\b))\b", re.IGNORECASE
)
_RELATIVE_CONFIDENCE = 0.65


def _singular(token):
    # Deliberately light English plural normalization; preserve other scripts.
    if not token.isascii() or not token.isalpha() or len(token) < 4:
        return token
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith(("ches", "shes", "sses", "xes", "zzes")):
        return token[:-2]
    if token.endswith("s") and not token.endswith(("ss", "us", "is")):
        return token[:-1]
    return token


def _tokens(value):
    # Letter/mark categories preserve accents and Indic vowel signs. Separators,
    # including underscores and hyphens, become boundaries; numbers add no signal.
    text = unicodedata.normalize("NFKC", value).casefold()
    words, current = [], []
    for character in text + " ":
        if unicodedata.category(character)[0] in "LMN":
            current.append(character)
        elif current:
            word = _singular("".join(current))
            if word not in _STOP and any(char.isalpha() for char in word):
                words.append(word)
            current = []
    return words


def _without_scaffolding(prompt):
    labels = list(_LABEL.finditer(prompt))
    excluded = []
    for index, label in enumerate(labels):
        if label.group(1).casefold() not in _SCAFFOLD:
            continue
        end = labels[index + 1].start() if index + 1 < len(labels) else len(prompt)
        newline = prompt.find("\n", label.end(), end)
        excluded.append((label.start(), newline if newline >= 0 else end))
    for start, end in reversed(excluded):
        prompt = prompt[:start] + " " + prompt[end:]
    return prompt


def _prompt_terms(prompt):
    positive, negative = [], []
    # Scope a negative cue to its punctuation-delimited clause. This handles
    # ordinary "...; do not use X" constraints without pretending to parse prose.
    for clause in re.split(r"[\n;.!?,]+", _without_scaffolding(prompt)):
        marker = _NEGATIVE.search(clause)
        if marker:
            positive.extend(_tokens(clause[:marker.start()]))
            negative.append(_tokens(clause[marker.end():]))
        else:
            positive.extend(_tokens(clause))
    return positive, negative


def _contains(sequence, phrase):
    size = len(phrase)
    return bool(size) and any(sequence[index:index + size] == phrase
                              for index in range(len(sequence) - size + 1))


def _domain_anchors(name, description):
    """Find visibly distinctive named-domain tokens repeated in both fields.

    This does not infer brands or detect every domain. Mixed-case identifiers and
    all-capital acronyms are only hints, and can suppress a useful generic skill.
    """
    def marked_words(value):
        words = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", value), re.UNICODE)
        return { _singular(word.casefold()) for word in words
                 if word.isascii() and word.isalpha() and len(word) >= 2
                 and ((word.isupper() and len(word) >= 2)
                      or (any(c.islower() for c in word) and
                          any(c.isupper() for c in word[1:]))) }
    return marked_words(name) & marked_words(description)


def rank_skills(prompt: str, entries: list[dict]) -> list[dict]:
    """Return metadata copies with score, matched_terms and a brief reason.

    False ``auto_selectable`` excludes an entry. Ties use the stable skill ID.
    Duplicate names (NFKC-normalized and case-folded) or nonempty hashes form groups; the
    strongest member wins, including transitive duplicate cache relationships.
    Inputs are never modified, and this function performs no external actions.
    """
    positive, negatives = _prompt_terms(prompt)
    prompt_set = set(positive)
    if not prompt_set:
        return []
    candidates = []
    frequency = {}
    for entry in entries:
        if entry.get("auto_selectable") is False:
            continue
        name = _tokens(entry.get("name", ""))
        description = _tokens(entry.get("description", ""))
        terms = set(name + description)
        candidates.append((entry, name, description, terms))
        for term in terms:
            frequency[term] = frequency.get(term, 0) + 1
    matches = []
    for entry, name, description, terms in candidates:
        overlap = prompt_set & terms
        anchors = _domain_anchors(entry.get("name", ""), entry.get("description", ""))
        # Domain-specific metadata must have a requested anchor. This is an
        # applicability gate, not a boost for unrelated generic overlap.
        if anchors and not (anchors & prompt_set):
            continue
        if anchors and any(anchors & set(clause) for clause in negatives):
            continue
        # A specific one-word display name is an explicit lexical request.
        raw_name_words = re.findall(r"[^\W_]+", entry.get("name", ""), re.UNICODE)
        exact_single = len(name) == len(raw_name_words) == 1 and name[0] in prompt_set
        if len(overlap) < 2 and not exact_single:
            continue
        if name and any(_contains(clause, name) for clause in negatives):
            continue
        name_overlap = overlap & set(name)
        phrase = len(name) >= 2 and _contains(positive, name)
        # IDF mildly favors distinguishing vocabulary. Evidence count dominates;
        # names and complete phrases receive transparent, bounded bonuses.
        score = sum(1 + math.log((1 + len(candidates)) / (1 + frequency[term]))
                    for term in overlap)
        score += 1.5 * len(name_overlap) + (4 if phrase else 0) + (2 if exact_single else 0)
        matched = sorted(overlap)
        reason = ("Specific name phrase" if phrase else "Exact skill name" if exact_single
                  else "Multiple metadata terms") + ": " + ", ".join(matched[:6])
        if anchors:
            reason += "; requested domain: " + ", ".join(sorted(anchors & prompt_set)[:3])
        matches.append({**entry, "score": round(score, 6), "matched_terms": matched,
                        "reason": reason})
    matches.sort(key=lambda entry: (-entry["score"], str(entry.get("id", ""))))
    # Union duplicate keys before choosing winners so input ordering and cache
    # chains cannot change which strongest member survives.
    parents = list(range(len(matches)))

    def root(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    seen = {}
    for index, entry in enumerate(matches):
        keys = []
        if entry.get("name"):
            keys.append(("name", unicodedata.normalize("NFKC", entry["name"]).casefold()))
        if entry.get("sha256"):
            keys.append(("hash", entry["sha256"]))
        for key in keys:
            if key in seen:
                parents[root(index)] = root(seen[key])
            else:
                seen[key] = index
    winners = set()
    group_hashes = {}
    for index, entry in enumerate(matches):
        if entry.get('sha256'):
            group_hashes.setdefault(root(index), set()).add(entry['sha256'])
    ranked = []
    for index, entry in enumerate(matches):
        group = root(index)
        if group not in winners:
            winners.add(group)
            if len(group_hashes.get(group, ())) > 1:
                entry['reason'] += '; duplicate name with differing content: inspect or assign explicitly'
            ranked.append(entry)
    if not ranked:
        return []
    confidence_floor = ranked[0]["score"] * _RELATIVE_CONFIDENCE
    return [entry for entry in ranked if entry["score"] >= confidence_floor]
