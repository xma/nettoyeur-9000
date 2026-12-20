import re, unicodedata, html
from collections import Counter, defaultdict

BAD_RE = re.compile(r'^(team\s*alexandriz|alexandriz|inconnu(\(e\))?|unknown|administrateur|admin|usager|moi|winxp|salutation|andro|fl|utilisateur|ta|jehan|737956)$', re.I)
GENERIC_FAKE_SER_RE = re.compile(r'^(?:documents?(?:\s*&\s*t\u00e9moignages?)?|essais?|romans?|policiers?|folio|livre\s+de\s+poche|pocket|j\'ai\s+lu|\d[\d\.\-]{6,})$', re.I)
TAG_MAP = {
    'sf': 'Science-Fiction', 'science fiction': 'Science-Fiction', 'sci-fi': 'Science-Fiction',
    'genre:sciencefiction': 'Science-Fiction', 'genre : sf': 'Science-Fiction',
    'romans': 'Roman', 'fiction': 'Roman', 'general': 'Roman', 'literary': 'Roman', 'literature': 'Roman',
    'roman historique': 'Historique', 'histoire': 'Historique', 'roman fantastique': 'Fantastique',
    'policiers': 'Policier', 'polar': 'Policier',
}
JUNK_TAG_RE = re.compile(r'^(?:from:|lang:|state:|length:|genre:|diffus\u00e9 par|team\s*alexandriz|alexandriz|non\s*lu|rl\d+|epub|ebook|ocr|calibre|french|fr$)', re.I)
ROMAN_RE = re.compile(r'\b(?:xvi?|xv|xiv|xiii|xii|xi|x|ix|viii|vii|vi|v|iv|iii|ii|i)\b', re.I)
SUFFIX_RE = re.compile(r'(?:\s*\([^()]+\))+\s*$|\s*[\s:\-,]+(?:roman|romans|nouvelles?|r\u00e9cit|essai|thriller|policier|tome\s*\d+|livre\s*\d+|vol\.?\s*\d+)\s*$', re.I)
PREFIX_RE = re.compile(r'^(?:det_|[A-Za-z\u00c0-\u00ff\'\s\.\-]+?\s*-\s*(?:T(?:ome)?\s*)?\d+\s*-\s*|T(?:ome|I)?\s*\d*\s*[\-\u2013]\s*|\d+\s*-\s*)(.+)$', re.I)

def strip_accents(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s or '') if unicodedata.category(c) != 'Mn')

def norm(s):
    return re.sub(r'[^a-z0-9]', '', strip_accents(html.unescape(s or '').lower()))

def is_mono_pseudo(auths, acounts=None):
    if len(auths) != 1: return False
    a = html.unescape(auths[0]).strip()
    if ' ' in a: return False
    return (acounts.get(auths[0], 0) <= 2) if acounts else True

def clean_title(t):
    t = html.unescape(t or '').strip()
    m_inv = re.match(r'^(.+?),\s*(Le|La|Les|L\'|Un|Une)$', t)
    if m_inv: t = (m_inv.group(2) + ('' if m_inv.group(2).endswith("'") else ' ') + m_inv.group(1)).strip()
    t = re.sub(r'^det_', '', t, flags=re.I)
    t = SUFFIX_RE.sub('', t)
    m_pre = PREFIX_RE.match(t)
    if m_pre and len(norm(m_pre.group(1))) >= 5: t = m_pre.group(1).strip()
    return t

def clean_authors(auths):
    out = []
    for a in auths:
        for part in re.split(r'\s*\|\s*', html.unescape(a)):
            part = re.sub(r'\s*\((?:Auteur|Traducteur|Dr)\)\s*$', '', part.strip(), flags=re.I)
            part = re.sub(r'\s+de\s+l\'acad\u00e9mie\s+Goncourt$', '', part, flags=re.I)
            if part and part not in out: out.append(part)
    return tuple(out) if out else auths

def analyze_series_dynamic(db):
    scounts, s_idxs, ser_groups = Counter(), defaultdict(set), defaultdict(Counter)
    for bid in db.all_book_ids():
        s = db.field_for('series', bid)
        if s:
            scounts[s] += 1; s_idxs[s].add(db.field_for('series_index', bid))
            core = re.sub(r'^(?:les|le|la|l|the)', '', norm(s)) or norm(s)
            ser_groups[core][s] += 1
    canon_map = {}
    for variants in ser_groups.values():
        if len(variants) > 1:
            best = max(variants.keys(), key=lambda x: (x != strip_accents(x), variants[x], x[0].isupper()))
            for v in variants:
                if v != best: canon_map[v] = best
    s_fix = {}
    for bid in db.all_book_ids():
        s = db.field_for('series', bid)
        if not s: continue
        auths = db.field_for('authors', bid)
        anorms = {norm(a) for a in auths} | {norm(a.split()[-1]) for a in auths if a.split() and len(norm(a.split()[-1])) >= 5}
        if GENERIC_FAKE_SER_RE.match(s.strip()) or (norm(s) in anorms and s_idxs[s] <= {1.0}):
            s_fix[bid] = None
        elif s in canon_map:
            s_fix[bid] = canon_map[s]
    return s_fix
