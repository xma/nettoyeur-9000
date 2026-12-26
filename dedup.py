import re
from difflib import SequenceMatcher
from collections import Counter, defaultdict
from calibre_plugins.library_cleaner.rules import BAD_RE, ROMAN_RE, strip_accents, norm, is_mono_pseudo, clean_title

def tome_sig(t):
    s = strip_accents((t or '').lower())
    nums = [n for n in re.findall(r'\d+', s) if not (len(n) == 4 and n.startswith(('18', '19', '20')))]
    return (tuple(nums), tuple(r.lower() for r in ROMAN_RE.findall(s)))

def author_tokens(auths):
    toks = []
    for a in auths:
        toks.extend(re.findall(r'[a-z0-9]+', strip_accents(a.lower())))
    return toks

def same_initials(t1, t2):
    if len(t1) < 2 or len(t2) < 2 or t1 == t2:
        return False
    for k in (1, 2):
        if len(t1) > k and len(t2) > k and t1[-k:] == t2[-k:] and len(t1[-1]) >= 3:
            if [w[0] for w in t1[:-k]] == [w[0] for w in t2[:-k]]:
                return True
    return False

def find_duplicates(db):
    acounts = Counter()
    books, buckets = [], defaultdict(list)
    for bid in db.all_book_ids():
        raw_t = db.field_for('title', bid)
        ct = clean_title(raw_t)
        auths = db.field_for('authors', bid)
        for a in auths:
            acounts[a] += 1
        toks = author_tokens(auths)
        anorm = tuple(sorted(norm(a) for a in auths))
        ser = db.field_for('series', bid)
        sidx = db.field_for('series_index', bid)
        b = {'id': bid, 'raw_t': raw_t, 'ct': ct, 'nct': norm(ct), 'auths': auths, 'anorm': anorm,
             'astr': ''.join(anorm), 'toks': toks, 'words': {w for w in toks if len(w) >= 2},
             'snorm': norm(ser) if ser else '', 'sidx': sidx, 'tsig': tome_sig(raw_t), 'fmts': db.formats(bid)}
        books.append(b)
        if len(b['nct']) >= 3:
            core = re.sub(r'^(?:les|le|la|l|des|de|du|un|une)', '', b['nct']) or b['nct']
            buckets[('t5', core[:5])].append(b)
        if b['snorm']:
            buckets[('ser', b['snorm'])].append(b)

    pairs = []
    seen_pairs = set()
    for grp in buckets.values():
        if not (1 < len(grp) <= 150):
            continue
        for i in range(len(grp)):
            for j in range(i + 1, len(grp)):
                b1, b2 = grp[i], grp[j]
                key = (min(b1['id'], b2['id']), max(b1['id'], b2['id']))
                if key in seen_pairs or b1['tsig'] != b2['tsig'] or (b1['snorm'] and b1['snorm'] == b2['snorm'] and b1['sidx'] != b2['sidx']):
                    continue
                seen_pairs.add(key)
                s1, s2 = b1['nct'], b2['nct']
                if not s1 or not s2:
                    continue
                ratio = SequenceMatcher(None, s1, s2).ratio()
                bad1 = len(b1['auths']) == 1 and bool(BAD_RE.match(b1['auths'][0].strip()))
                bad2 = len(b2['auths']) == 1 and bool(BAD_RE.match(b2['auths'][0].strip()))
                ok = False
                if b1['anorm'] and b1['anorm'] == b2['anorm'] and ratio >= 0.94:
                    ok = True
                elif (bad1 != bad2) and (ratio == 1.0 or (min(len(s1), len(s2)) >= 12 and (s1.startswith(s2) or s2.startswith(s1)))):
                    ok = True
                elif ratio >= 0.95:
                    w1, w2 = b1['words'], b2['words']
                    if w1 and w2 and b1['auths'] != b2['auths'] and (w1.issubset(w2) or w2.issubset(w1)):
                        ok = True
                    elif same_initials(b1['toks'], b2['toks']):
                        ok = True
                    elif b1['astr'] and b2['astr'] and b1['astr'] != b2['astr'] and SequenceMatcher(None, b1['astr'], b2['astr']).ratio() >= 0.80:
                        ok = True
                elif len(s1) >= 12 and 0.90 <= ratio < 0.95 and (is_mono_pseudo(b1['auths']) != is_mono_pseudo(b2['auths'])):
                    ok = True
                if ok:
                    pairs.append((b1, b2))
    return books, pairs, acounts


COMMON_FIRST_NAMES = {
    'jean', 'pierre', 'paul', 'jacques', 'michel', 'andre', 'andree', 'philippe', 'alain', 'bernard',
    'marie', 'anne', 'sophie', 'claire', 'jeanne', 'francois', 'francoise', 'nicolas', 'laurent', 'eric',
    'stephane', 'christophe', 'patrick', 'daniel', 'danielle', 'marc', 'luc', 'david', 'thomas', 'julien',
    'olivier', 'thierry', 'bruno', 'christian', 'gerard', 'claude', 'henri', 'louis', 'charles', 'robert',
    'john', 'james', 'william', 'michael', 'richard', 'george', 'edward', 'stephen', 'peter', 'mark',
    'sarah', 'emily', 'anna', 'laura', 'elisabeth', 'elizabeth', 'catherine', 'nathalie', 'isabelle', 'sylvie',
    'barbara', 'agatha', 'isaac', 'arthur', 'frank', 'herbert', 'philip', 'ray', 'ursula', 'robin', 'terry',
    'neil', 'douglas', 'dan', 'kim', 'stanley', 'orson', 'scott', 'walter', 'alfred', 'jules', 'victor', 'emile',
    'alexandre', 'georges', 'albert', 'marcel', 'antoine', 'guillaume', 'maxime', 'alexis', 'romain', 'vincent',
}

def find_author_merges(db):
    rows = [(db.get_item_id('authors', n), n, len(db.books_for_field('authors', db.get_item_id('authors', n)))) for n in db.all_field_names('authors')]
    def toks(s):
        return re.findall(r'[a-z0-9]+', strip_accents(s.lower()))
    def score(it):
        aid, n, cnt = it
        t = toks(n)
        clean_punct = not bool(re.search(r'[()\[\]{}/\\|<>:;!?*#@$%^&+=]', n))
        not_inverted = (',' not in n) and not (len(t) == 2 and t[-1] in COMMON_FIRST_NAMES and t[0] not in COMMON_FIRST_NAMES)
        spaced_initials = not bool(re.search(r'\.[A-Za-zÀ-ÿ]', n))
        has_middle_init = len(t) >= 3 and len(t[0]) >= 3
        return (
            clean_punct,
            not_inverted and not n.endswith('.'),
            bool(t and len(t[0]) > 1),
            has_middle_init,
            spaced_initials,
            n != strip_accents(n),
            not n.islower() and not n.isupper(),
            cnt,
            -aid,
        )
    exact, canon, merges = defaultdict(list), [], {}
    for r in rows:
        k = tuple(sorted(toks(r[1])))
        if k:
            exact[k].append(r)
    for grp in exact.values():
        best = max(grp, key=score)
        canon.append(best)
        for it in grp:
            if it[0] != best[0]:
                merges[it[1]] = best[1]
    by_last = defaultdict(list)
    for it in canon:
        t = toks(it[1])
        if len(t) >= 2 and len(t[-1]) >= 4:
            by_last[t[-1]].append((it, t))
    for items in by_last.values():
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                it1, t1 = items[i]
                it2, t2 = items[j]
                f1, f2 = t1[:-1], t2[:-1]
                ok = False
                if len(f1) == len(f2) and any(len(w) == 1 for w in f1 + f2) and all(a[0] == b[0] and (len(a) == 1 or len(b) == 1 or a == b) for a, b in zip(f1, f2)):
                    ok = True
                elif len(f1) != len(f2) and len(f1[0]) >= 3 and f1[0] == f2[0] and 'et' not in f1 + f2:
                    ok = True
                if ok:
                    best, loser = (it1, it2) if score(it1) >= score(it2) else (it2, it1)
                    merges[loser[1]] = best[1]
    return merges
