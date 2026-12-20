import re
from difflib import SequenceMatcher
from collections import Counter, defaultdict
from calibre_plugins.nettoyeur_9000.rules import BAD_RE, ROMAN_RE, strip_accents, norm, is_mono_pseudo, clean_title

def tome_sig(t):
    s = strip_accents((t or '').lower())
    nums = [n for n in re.findall(r'\d+', s) if not (len(n) == 4 and n.startswith(('18', '19', '20')))]
    return (tuple(nums), tuple(r.lower() for r in ROMAN_RE.findall(s)))

def author_tokens(auths):
    toks = []
    for a in auths: toks.extend(re.findall(r'[a-z0-9]+', strip_accents(a.lower())))
    return toks

def same_initials(t1, t2):
    if len(t1) < 2 or len(t2) < 2 or t1 == t2: return False
    for k in (1, 2):
        if len(t1) > k and len(t2) > k and t1[-k:] == t2[-k:] and len(t1[-1]) >= 3:
            if [w[0] for w in t1[:-k]] == [w[0] for w in t2[:-k]]: return True
    return False

def find_duplicates(db):
    acounts = Counter()
    books, buckets = [], defaultdict(list)
    for bid in db.all_book_ids():
        raw_t = db.field_for('title', bid)
        ct = clean_title(raw_t)
        auths = db.field_for('authors', bid)
        for a in auths: acounts[a] += 1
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
        if b['snorm']: buckets[('ser', b['snorm'])].append(b)

    pairs = []
    seen_pairs = set()
    for grp in buckets.values():
        if not (1 < len(grp) <= 150): continue
        for i in range(len(grp)):
            for j in range(i + 1, len(grp)):
                b1, b2 = grp[i], grp[j]
                key = (min(b1['id'], b2['id']), max(b1['id'], b2['id']))
                if key in seen_pairs or b1['tsig'] != b2['tsig']: continue
                seen_pairs.add(key)
                s1, s2 = b1['nct'], b2['nct']
                if not s1 or not s2: continue
                ratio = SequenceMatcher(None, s1, s2).ratio()
                bad1 = len(b1['auths']) == 1 and bool(BAD_RE.match(b1['auths'][0].strip()))
                bad2 = len(b2['auths']) == 1 and bool(BAD_RE.match(b2['auths'][0].strip()))
                ok = False
                if b1['anorm'] and b1['anorm'] == b2['anorm'] and ratio >= 0.94: ok = True
                elif (bad1 != bad2) and (ratio == 1.0 or (min(len(s1), len(s2)) >= 12 and (s1.startswith(s2) or s2.startswith(s1)))): ok = True
                elif ratio >= 0.95:
                    w1, w2 = b1['words'], b2['words']
                    if w1 and w2 and b1['auths'] != b2['auths'] and (w1.issubset(w2) or w2.issubset(w1)): ok = True
                    elif same_initials(b1['toks'], b2['toks']): ok = True
                    elif b1['astr'] and b2['astr'] and b1['astr'] != b2['astr'] and SequenceMatcher(None, b1['astr'], b2['astr']).ratio() >= 0.80: ok = True
                elif len(s1) >= 12 and 0.90 <= ratio < 0.95 and (is_mono_pseudo(b1['auths']) != is_mono_pseudo(b2['auths'])): ok = True
                if ok: pairs.append((b1, b2))
    return books, pairs, acounts
