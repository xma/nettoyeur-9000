from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
import struct
from datetime import datetime, timezone
import html, os, zipfile
import re, unicodedata, html
from collections import Counter, defaultdict

BAD_RE = re.compile(r'^(?:team\s*alexandriz|alexandriz|dcp|b00k|v4v|gooner|d3ad|nogrp|sanet|mobilism|myanonamouse|mam|avaxhome|libgen|z-?library|anna\'?s\s*archive|inconnu(?:\(e\))?|unknown|anonymous|administrateur|admin|usager|user|owner|moi|winxp|pc|salutation|andro|fl|utilisateur|ta|jehan|737956)$', re.I)
GENERIC_FAKE_SER_RE = re.compile(r'^(?:documents?(?:\s*&\s*t\u00e9moignages?)?|essais?|romans?|policiers?|novels?|thrillers?|mysteries|folio|livre\s+de\s+poche|pocket|j\'ai\s+lu|penguin\s+classics|oxford\s+world\'?s\s+classics|vintage|bantam|harlequin|kindle\s+edition|\d[\d\.\-]{6,})$', re.I)
TAG_MAP = {
    'sf': 'Science-Fiction', 'science fiction': 'Science-Fiction', 'sci-fi': 'Science-Fiction', 'scifi': 'Science-Fiction',
    'genre:sciencefiction': 'Science-Fiction', 'genre : sf': 'Science-Fiction',
    'romans': 'Fiction', 'roman': 'Fiction', 'fiction': 'Fiction', 'general': 'Fiction',
    'literary': 'Literary Fiction', 'literary fiction': 'Literary Fiction', 'literature': 'Literature',
    'roman historique': 'Historical Fiction', 'histoire': 'History', 'history': 'History', 'historical': 'Historical Fiction', 'historical fiction': 'Historical Fiction',
    'roman fantastique': 'Fantasy', 'fantastique': 'Fantasy', 'fantasy': 'Fantasy',
    'policiers': 'Mystery & Thriller', 'polar': 'Mystery & Thriller', 'policier': 'Mystery & Thriller',
    'mystery': 'Mystery & Thriller', 'detective': 'Mystery & Thriller', 'crime': 'Mystery & Thriller', 'crime fiction': 'Mystery & Thriller',
    'thriller': 'Mystery & Thriller', 'thrillers': 'Mystery & Thriller', 'suspense': 'Mystery & Thriller',
    'biographie': 'Biography & Memoir', 'biography': 'Biography & Memoir', 'memoir': 'Biography & Memoir', 'autobiography': 'Biography & Memoir',
    'jeunesse': 'Young Adult', 'young adult': 'Young Adult', 'ya': 'Young Adult',
    'bande dessinee': 'Comics & Graphic Novels', 'bd': 'Comics & Graphic Novels', 'comics': 'Comics & Graphic Novels', 'graphic novel': 'Comics & Graphic Novels', 'graphic novels': 'Comics & Graphic Novels',
    'horreur': 'Horror', 'horror': 'Horror', 'romance': 'Romance',
    'essai': 'Non-Fiction', 'essais': 'Non-Fiction', 'non-fiction': 'Non-Fiction', 'nonfiction': 'Non-Fiction',
    'classique': 'Classics', 'classiques': 'Classics', 'classics': 'Classics',
    'cuisine': 'Cooking & Food', 'cooking': 'Cooking & Food', 'cookbook': 'Cooking & Food', 'cookbooks': 'Cooking & Food',
}
JUNK_TAG_RE = re.compile(r'^(?:from:|lang:|state:|length:|genre:|diffus\u00e9 par|team\s*alexandriz|alexandriz|dcp|b00k|v4v|gooner|d3ad|nogrp|sanet|mobilism|myanonamouse|libgen|z-?library|retail(?:\s*(?:epub|mobi|azw3?))?|fixed|repack|proper|unproofed|proofed|scanned|converted|non\s*lu|unread|to-?read|currently-?reading|rl\d+|epub|kepub|mobi|azw3?|pdf|ebooks?|ocr|calibre|kindle|kobo|nook|audible|kindle\s+unlimited|nyt\s+bestseller|new\s+york\s+times\s+bestseller|[a-z]{3}\d{6}|french|english|german|spanish|italian|fr$|en$|de$|es$|it$)', re.I)
ROMAN_RE = re.compile(r'\b(?:xvi?|xv|xiv|xiii|xii|xi|x|ix|viii|vii|vi|v|iv|iii|ii|i)\b', re.I)
SUFFIX_RE = re.compile(r'(?:\s*\((?:[^()]*(?:roman|nouvelle|r\u00e9cit|essai|thriller|policier|novel|tome|livre|book|part|vol|folio|poche|seuil|grasset|actes\s+sud|corrig|int\u00e9grale|retail|unabridged|\b(?:19|20)\d{2}\b)[^()]*)\))+\s*$|\s*[\s:\-,]+(?:roman|romans|nouvelles?|r\u00e9cit|essai|thriller|policier|a\s+novel|novel|novella|stories|short\s+stories|retail|unabridged|tome\s*\d+|livre\s*\d+|book\s*\d+|part\s*\d+|vol(?:ume)?\.?\s*\d+)\s*$', re.I)
PREFIX_RE = re.compile(r'^(?:det_|[A-Za-z\u00c0-\u00ff\'\s\.\-]+?\s*-\s*(?:T(?:ome)?|B(?:ook)?)?\s*\d+\s*-\s*|(?:T(?:ome|I)?|Book|Vol\.?)\s*\d*\s*[\-\u2013]\s*|\d+\s*-\s*)(.+)$', re.I)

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

FIRST_NAMES_SWAP = {
    'jean', 'pierre', 'paul', 'jacques', 'michel', 'andre', 'andree', 'philippe', 'alain', 'bernard',
    'marie', 'anne', 'sophie', 'claire', 'jeanne', 'francois', 'francoise', 'nicolas', 'laurent', 'eric',
    'stephane', 'christophe', 'patrick', 'daniel', 'danielle', 'marc', 'luc', 'david', 'thomas', 'julien',
    'olivier', 'thierry', 'bruno', 'christian', 'gerard', 'claude', 'henri', 'louis', 'charles', 'robert',
    'john', 'james', 'william', 'michael', 'richard', 'george', 'edward', 'stephen', 'peter', 'mark',
    'sarah', 'emily', 'anna', 'laura', 'elisabeth', 'elizabeth', 'catherine', 'nathalie', 'isabelle', 'sylvie',
    'barbara', 'agatha', 'isaac', 'arthur', 'frank', 'herbert', 'philip', 'ray', 'ursula', 'robin', 'terry',
    'neil', 'douglas', 'dan', 'kim', 'stanley', 'orson', 'scott', 'walter', 'alfred', 'jules', 'victor', 'emile',
    'alexandre', 'georges', 'albert', 'marcel', 'antoine', 'guillaume', 'maxime', 'alexis', 'romain', 'vincent',
    'fouad', 'primo', 'osamu', 'will', 'mohamed', 'nelson', 'candy', 'yann', 'maggie', 'camilla', 'shane',
}

def clean_authors(auths):
    out = []
    for a in auths:
        raw_s = html.unescape(a)
        chunks = re.split(r'\s*[|;]\s*|\s+-\s+|\s+(?:et|and)\s+', raw_s, flags=re.I) if ('|' in raw_s or ';' in raw_s or ' - ' in raw_s or re.search(r'\s+(?:et|and)\s+', raw_s, re.I)) else [raw_s]
        for part in chunks:
            part = re.sub(r'\s*\((?:Auteur|Traducteur|Dr)\)\s*$', '', part.strip(), flags=re.I)
            part = re.sub(r'\s+de\s+l\'acad\u00e9mie\s+Goncourt$', '', part, flags=re.I)
            if '(' not in part:
                part = part.replace(')', '')
            if ')' not in part:
                part = part.replace('(', '')
            part = re.sub(r'\b([A-Za-zÀ-ÿ])\.([A-Za-zÀ-ÿ])\.', r'\1. \2.', part).strip()
            words = part.split()
            if len(words) == 2 and ',' not in part:
                w0, w1 = strip_accents(words[0]).lower(), strip_accents(words[1]).lower()
                if w1 in FIRST_NAMES_SWAP and w0 not in FIRST_NAMES_SWAP and len(w0) >= 3:
                    part = f"{words[1]} {words[0]}"
            if part and part not in out:
                out.append(part)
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


AUTHOR_PARTICLES = {"de", "du", "des", "van", "von", "der", "den", "da", "del", "di", "la", "le", "les"}
ALIEN_AUTH_RE = re.compile(r"(?:\b(minist[eè]re|inspection\s+du\s+travail|d[eé]partemental|syndicat|secr[eé]tariat|pr[eé]fecture)\b|^(kindle|amazon|calibre|microsoft|adobe|apple|unknown|inconnu|auteur inconnu)$)", re.I)
ALIEN_TITLE_RE = re.compile(r"\b(accord national|convention collective|d[eé]cret\s+n°|arr[eê]t[eé]\s+du\b|circulaire\s+n°|guide d['’]utilisation\s+(?:du|de|des|pour)\b|comit[eé] de concertation|projet d'accord|propri[eé]t[eé] titre|votre kindle)\b", re.I)

def clean_author_case(name):
    if not name or len(name) > 45 or "|" in name: return name
    out = []
    for i, p in enumerate(name.split(" ")):
        fsub = []
        for tok in re.split(r"([-'])", p):
            if not tok or tok in ("-", "'") or (len(tok.rstrip(".")) == 1 and tok.isupper()):
                fsub.append(tok)
            elif (tok.isupper() or tok.islower()) and len(tok) >= 2 and any(c.isalpha() for c in tok) and not any(c.isdigit() for c in tok):
                fsub.append(tok.lower() if (i > 0 and tok.lower() in AUTHOR_PARTICLES) else tok.capitalize())
            else:
                fsub.append(tok)
        out.append("".join(fsub))
    return " ".join(out)

def find_alien_books(db):
    aliens = []
    author_counts = defaultdict(int)
    for bid in db.all_book_ids():
        for a in (db.field_for('authors', bid) or ()):
            na_item = norm(a)
            if na_item:
                author_counts[na_item] += 1
    established_authors = {na_item for na_item, cnt in author_counts.items() if cnt >= 2 and len(na_item) >= 6 and not re.search(r'\b(a|d|de|le|la|les|un|une|des|du|dans|sur|pour|lettre|tome|livre)\b', na_item)}
    for bid in db.all_book_ids():
        title = db.field_for('title', bid) or ''
        auths = db.field_for('authors', bid) or ()
        astr = ', '.join(auths)
        nt = norm(title)
        na = norm(astr)
        same_ta = bool(title and astr and nt == na)
        swapped_ta = bool(nt and ' ' in title.strip() and nt in established_authors and nt != na and not any(norm(a) in established_authors for a in auths))
        is_non_book = any(len(a) > 65 for a in auths) or any(ALIEN_AUTH_RE.search(a.strip()) for a in auths) or bool(ALIEN_TITLE_RE.search(title))
        if is_non_book:
            aliens.append(('alien', bid, astr, title))
        elif same_ta or swapped_ta:
            aliens.append(('swapped', bid, astr, title))
    return aliens


STYLE_RE = re.compile(r"<style[^>]*>.*?</style>", re.I | re.S)
TAG_HTML_RE = re.compile(r"<[^>]+>")
OCR_GLITCH_RE = re.compile(r"[A-Za-zÀ-ÿ][~|^`¤§¬¦][A-Za-zÀ-ÿ0-9]|[A-Za-zÀ-ÿ]{2,}[!@#$%*+=][A-Za-zÀ-ÿ]{2,}|[A-Za-zÀ-ÿ]\d[A-Za-zÀ-ÿ]{2,}")

STYLE_RE = re.compile(r"<style[^>]*>.*?</style>", re.I | re.S)
TAG_HTML_RE = re.compile(r"<[^>]+>")
OCR_GLITCH_RE = re.compile(r"[A-Za-zÀ-ÿ][~|^`¤§¬¦][A-Za-zÀ-ÿ0-9]|[A-Za-zÀ-ÿ]{2,}[!@#$%*+=][A-Za-zÀ-ÿ]{2,}|[A-Za-zÀ-ÿ]\d[A-Za-zÀ-ÿ]{2,}")
FR_STOP_RE = re.compile(r"\b(le|la|les|des|une|dans|pour|avec|sur|sans|sous|entre|chez|vers|aux|du|au|est|sont|mais|ou|donc|or|ni|car|que|qui|quoi|dont|où|il|elle|ils|elles|nous|vous|je|tu|pas|plus|comme|tout|tous|cette|ces)\b", re.I)
EN_STOP_RE = re.compile(r"\b(the|of|and|with|from|into|for|about|that|this|have|had|was|were|are|his|her|their|they|she|he|you|not|but|what|which|when|where|who)\b", re.I)
OPF_DATE_RE = re.compile(r"<dc:date[^>]*>\s*(\d{4})", re.I)
COPY_DATE_RE = re.compile(r"(?:©|copyright|d[ée]p[ôo]t\s+l[ée]gal|paru\s+en|[ée]ditions?[^0-9]{0,25})\D{0,15}((?:18|19|20)\d{2})", re.I)
TITLE_YEAR_RE = re.compile(r"\b((?:18|19|20)\d{2})\b")
DESC_DATE_RE = re.compile(r"(?:paru\s+en|publi[ée]\s+en|[ée]dition\s+de|copyright|©)\s*((?:18|19|20)\d{2})", re.I)

def _inspect_single_epub(item):
    bid, ep_path, need_lang, need_date = item
    glitches = []
    sample = ''
    yr = None
    try:
        with zipfile.ZipFile(ep_path) as z:
            names = z.namelist()
            htmls = [n for n in names if n.endswith(('html', 'htm', 'xhtml'))]
            ocr_sample = ''
            for idx_h, h in enumerate(htmls[:4]):
                with z.open(h) as fp:
                    raw = STYLE_RE.sub(' ', fp.read(6000).decode('utf-8', 'ignore'))
                    clean_h = html.unescape(TAG_HTML_RE.sub(' ', raw))
                    if idx_h < 3 and len(ocr_sample) < 3500:
                        ocr_sample += ' ' + clean_h
                    if len(sample) < 3500:
                        sample += ' ' + clean_h
                if len(sample) >= 3500 and idx_h >= 2:
                    break
            glitches = OCR_GLITCH_RE.findall(' '.join(ocr_sample.split())[:3500])
            if need_date:
                opf = next((n for n in names if n.endswith('.opf')), None)
                if opf:
                    m = OPF_DATE_RE.search(z.read(opf).decode('utf-8', 'ignore'))
                    if m and 1450 <= int(m.group(1)) <= 2037:
                        yr = int(m.group(1))
                if not yr:
                    s_htmls = sorted(htmls)
                    dtxt = sample
                    for h in s_htmls[-2:]:
                        if h not in htmls[:4]:
                            with z.open(h) as fp:
                                dtxt += ' ' + html.unescape(TAG_HTML_RE.sub(' ', fp.read(4000).decode('utf-8', 'ignore')))
                    m = COPY_DATE_RE.search(dtxt)
                    if m and 1800 <= int(m.group(1)) <= 2037:
                        yr = int(m.group(1))
    except Exception:
        pass
    return bid, glitches, sample[:3000], yr

def scan_epubs_parallel(db):
    tasks = []
    meta = {}
    for bid in db.all_book_ids():
        langs = db.field_for('languages', bid)
        need_lang = bool(langs and 'eng' in langs)
        pub = db.field_for('pubdate', bid)
        need_date = not (pub and pub.year >= 1450)
        title = db.field_for('title', bid) or ''
        auths = ', '.join(db.field_for('authors', bid) or ())
        desc = db.field_for('comments', bid) or ''
        meta[bid] = (title, auths, need_lang, need_date, desc)
        if 'EPUB' in db.formats(bid):
            ep = db.format_abspath(bid, 'EPUB')
            if ep and os.path.exists(ep):
                tasks.append((bid, ep, need_lang, need_date))

    epub_res = {}
    workers = min(8, max(2, os.cpu_count() or 4))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for bid, glitches, sample, yr in ex.map(_inspect_single_epub, tasks):
            epub_res[bid] = (glitches, sample, yr)

    broken, lang_upd, pub_upd = [], {}, {}
    for bid, (title, auths, need_lang, need_date, desc) in meta.items():
        glitches, sample, yr = epub_res.get(bid, ([], '', None))
        if len(glitches) >= 5:
            broken.append((len(glitches), bid, auths, title, glitches[:4]))
        if need_lang:
            txt = title + ' ' + sample
            f, e = len(FR_STOP_RE.findall(txt)), len(EN_STOP_RE.findall(txt))
            if not (e >= 15 and e > f * 3):
                lang_upd[bid] = ('fra',)
        if need_date:
            if not yr:
                m_t = TITLE_YEAR_RE.search(title)
                if m_t and 1800 <= int(m_t.group(1)) <= 2037:
                    yr = int(m_t.group(1))
            if not yr and desc:
                md = DESC_DATE_RE.search(TAG_HTML_RE.sub(' ', desc))
                if md and 1800 <= int(md.group(1)) <= 2037:
                    yr = int(md.group(1))
            if yr:
                pub_upd[bid] = datetime(yr, 1, 1, 12, 0, tzinfo=timezone.utc)
    broken.sort(reverse=True)
    return broken, lang_upd, pub_upd

def find_broken_ocr(db):
    return scan_epubs_parallel(db)[0]

def fix_book_languages(db):
    return scan_epubs_parallel(db)[1]

def fix_missing_pubdates(db):
    return scan_epubs_parallel(db)[2]

def _has_palmdoc_drm(path):
    try:
        with open(path, 'rb') as f:
            head = f.read(512)
        if len(head) >= 0x52:
            rec0 = int.from_bytes(head[0x4E:0x52], 'big')
            if len(head) >= rec0 + 0x0E:
                return int.from_bytes(head[rec0 + 0x0C : rec0 + 0x0E], 'big') != 0
    except Exception:
        return True
    return False

def find_redundant_mobi(db):
    to_remove = {}
    for bid in db.all_book_ids():
        fmts = set(db.formats(bid))
        if 'EPUB' not in fmts:
            continue
        cand = []
        for fmt in ('MOBI', 'PRC'):
            if fmt in fmts:
                fp = db.format_abspath(bid, fmt)
                if fp and os.path.exists(fp) and not _has_palmdoc_drm(fp):
                    cand.append(fmt)
        if cand:
            to_remove[bid] = cand
    return to_remove


def _canon_series_key(s):
    s = unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()
    s = re.sub(r"^(le|la|les|l|the|a|an|un|une)\b[\s'’-]*", '', s)
    return re.sub(r'[^a-z0-9]', '', s)

def find_series_merges(db):
    counts = Counter()
    for bid in db.all_book_ids():
        s = db.field_for('series', bid)
        if s:
            counts[s] += 1
    buckets = defaultdict(list)
    for s, cnt in counts.items():
        k = _canon_series_key(s)
        if k:
            buckets[k].append((cnt, s))
    rename_map = {}
    for items in buckets.values():
        if len(items) > 1:
            items.sort(key=lambda x: (-x[0], -len(x[1]), x[1]))
            target = items[0][1]
            for _, src in items[1:]:
                rename_map[src] = target
    upd = {}
    for bid in db.all_book_ids():
        s = db.field_for('series', bid)
        if s in rename_map:
            upd[bid] = rename_map[s]
    return upd, rename_map


def find_duplicate_series_indices(db):
    by_ser = defaultdict(list)
    for bid in db.all_book_ids():
        s = db.field_for('series', bid)
        if s:
            by_ser[s].append((db.field_for('series_index', bid), bid, db.field_for('title', bid) or ''))
    conflicts = []
    for s, items in sorted(by_ser.items()):
        cnt = Counter(idx for idx, _, _ in items)
        dups = sorted(idx for idx, c in cnt.items() if c > 1)
        if dups:
            conflicts.append((s, dups, items))
    return conflicts


def _clean_pub_display(s):
    s = re.sub(r'[\u200e\u200f\u2005\xa0]+', ' ', s).strip()
    s = re.sub(r'^©\s*', '', s)
    s = re.sub(r'^(?:[ée]ditions?|[ée]d\.?|groupe|librairie)\s+', '', s, flags=re.I)
    s = re.sub(r'\s*\((?:[ée]ditions?|[ée]diteur)\)\s*$', '', s, flags=re.I)
    s = re.sub(r'(?:,\s*S\.?A\.?)?(?:,\s*Paris)?\s*[\.,]?\s*$', '', s, flags=re.I)
    s = re.sub(r'\s+', ' ', s).strip()
    if s.isupper() and len(s) > 4:
        s = s.title()
    return s

def _canon_pub_key(s):
    s = re.sub(r'\b(\d+)\s*[xX/\-]\s*(\d+)\b', r'\1\2', s)
    s = unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()
    s = re.sub(r'\b(editions?|ed|publishing|press|librairie|groupe|france|paris|sa|editeur)\b', ' ', s)
    return re.sub(r'[^a-z0-9]', '', s)

def _is_valid_isbn(raw):
    s = re.sub(r'[^0-9Xx]', '', raw).upper()
    if len(s) == 10:
        tot = sum((10 - i) * (10 if c == 'X' else int(c)) for i, c in enumerate(s) if c.isdigit() or (i == 9 and c == 'X'))
        return tot % 11 == 0
    if len(s) == 13 and s.isdigit():
        tot = sum((1 if i % 2 == 0 else 3) * int(c) for i, c in enumerate(s))
        return tot % 10 == 0
    return False

def clean_publishers_and_isbns(db):
    counts = Counter()
    for bid in db.all_book_ids():
        p = db.field_for('publisher', bid)
        if p:
            counts[p] += 1
    buckets = defaultdict(list)
    for p, cnt in counts.items():
        k = _canon_pub_key(p)
        if k:
            buckets[k].append((cnt, p))
    rename_pub = {}
    for items in buckets.values():
        if len(items) > 1:
            items.sort(key=lambda x: (-x[0], len(_clean_pub_display(x[1])), x[1]))
            target = _clean_pub_display(items[0][1])
            for _, src in items:
                if src != target:
                    rename_pub[src] = target
    pub_upd = {}
    id_upd = {}
    isbn_fixed = 0
    isbn_purged = 0
    for bid in db.all_book_ids():
        p = db.field_for('publisher', bid)
        if not p:
            continue
        ps = p.strip()
        if not re.search(r'[A-Za-zÀ-ÿ0-9]', ps) or re.fullmatch(r'[A-Za-zÀ-ÿ0-9][,\.\-_:;/]+', ps):
            pub_upd[bid] = None
        elif p in rename_pub:
            pub_upd[bid] = rename_pub[p]
        ids = dict(db.field_for('identifiers', bid) or {})
        if 'isbn' in ids:
            raw = ids['isbn']
            m = re.search(r'(97[89]\d{10})', raw)
            if not _is_valid_isbn(raw) and m and _is_valid_isbn(m.group(1)):
                ids['isbn'] = m.group(1)
                id_upd[bid] = ids
                isbn_fixed += 1
            elif _is_valid_isbn(raw):
                norm = re.sub(r'[^0-9Xx]', '', raw).upper()
                if norm != raw:
                    ids['isbn'] = norm
                    id_upd[bid] = ids
                    isbn_fixed += 1
            else:
                del ids['isbn']
                id_upd[bid] = ids
                isbn_purged += 1
    # Rattacher les variantes '<Editeur connu> <Sous-collection>' a l'editeur racine et sauver la sous-collection en tag
    known_pubs = {rename_pub.get(p, p): cnt for p, cnt in counts.items() if cnt >= 5 and len(p.strip()) >= 4}
    subcoll_tags = {}
    for bid in db.all_book_ids():
        p = pub_upd.get(bid, db.field_for('publisher', bid))
        if not p:
            continue
        for root_p in sorted(known_pubs, key=len, reverse=True):
            if p != root_p and p.lower().startswith(root_p.lower() + ' '):
                coll = p[len(root_p):].strip(' -–:/')
                if len(coll) >= 4:
                    pub_upd[bid] = root_p
                    cur_t = list(db.field_for('tags', bid) or [])
                    if coll not in cur_t:
                        cur_t.append(coll)
                        subcoll_tags[bid] = cur_t
                break
    return pub_upd, subcoll_tags, id_upd, isbn_fixed, isbn_purged


TAG_NOISE_RE = re.compile(
    r"^(?:ebook|ebooks|epub|pdf|mobi|fran[çc]ais|french|anglais|english|inconnu|unknown|"
    r"general|g[ée]n[ée]ral|divers|autre|autres|livre|livres|calibre|a_poster|det_|vofr:readinfr)$",
    re.I,
)
TAG_ISO_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")
TAG_META_PREFIX_RE = re.compile(r"^(?:titre original|date originale|traducteur|cycle|interest|collection)\s*:", re.I)
TAG_PURE_NUM_RE = re.compile(r"^[\d\s\-\.\*=/]+$")
TAG_BIO_DATES_RE = re.compile(r"\(\d{4}\s*[-–]\s*\d{4}\)$|^\d{4}\s*[-–]\s*\d{4}$")

def _norm_alnum(s):
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode())

def clean_library_tags(db):
    author_keys = set()
    for bid in db.all_book_ids():
        auths = db.field_for('authors', bid) or ()
        for a in auths:
            k = _norm_alnum(a)
            if len(k) >= 6:
                author_keys.add(k)

    def _transform_tag(t):
        t = t.strip().strip('[]').strip()
        if not t or len(t) <= 1 or len(t) > 55:
            return []
        if (TAG_NOISE_RE.match(t) or TAG_ISO_TS_RE.match(t) or TAG_META_PREFIX_RE.match(t)
                or TAG_PURE_NUM_RE.match(t) or TAG_BIO_DATES_RE.search(t)):
            return []
        if _norm_alnum(t) in author_keys:
            return []
        m_g = re.match(r'^genre\s*:\s*(.+)$', t, re.I)
        if m_g:
            t = m_g.group(1).strip()
        t = re.sub(r'^\d+\s+pages?\s+', '', t, flags=re.I)
        t = re.sub(r'\s+(?:97[89]\d{10}|\d{9}[\dXx]|B0[A-Z0-9]{8})\s*\*?$', '', t).strip()
        if not t or len(t) <= 1 or TAG_PURE_NUM_RE.match(t):
            return []
        if t.lower() in ('polar', 'roman historique', 'roman'):
            return [t[:1].upper() + t[1:].lower()]
        return [t]

    cleaned_per_book = {}
    freq = Counter()
    for bid in db.all_book_ids():
        orig = list(db.field_for('tags', bid) or [])
        new_list = []
        for raw in orig:
            for res in _transform_tag(raw):
                if res not in new_list:
                    new_list.append(res)
                    freq[res] += 1
        cleaned_per_book[bid] = new_list

    buckets = defaultdict(list)
    for tag, cnt in freq.items():
        k = _norm_alnum(tag)
        if len(k) > 4 and k.endswith('s') and k != 'americans':
            k = k[:-1]
        if k:
            buckets[k].append((cnt, sum(1 for c in tag if ord(c) > 127), tag))

    canon_map = {}
    for items in buckets.values():
        if len(items) > 1:
            items.sort(key=lambda x: (-x[0], -x[1], x[2]))
            target = items[0][2]
            for _, _, src in items[1:]:
                canon_map[src] = target

    tags_upd = {}
    for bid in db.all_book_ids():
        orig = list(db.field_for('tags', bid) or [])
        final = []
        for t in cleaned_per_book[bid]:
            t2 = canon_map.get(t, t)
            if t2 not in final:
                final.append(t2)
        if final != orig:
            tags_upd[bid] = final
    return tags_upd, len(canon_map)


def _real_img_size(head):
    if head.startswith(b'\x89PNG\r\n\x1a\n') and len(head) >= 24:
        return struct.unpack('>II', head[16:24])
    if head.startswith(b'\xff\xd8'):
        i, best = 2, None
        while i + 9 < len(head):
            if head[i] != 0xff:
                break
            marker = head[i + 1]
            if marker in (0xc0, 0xc1, 0xc2):
                h, w = struct.unpack('>HH', head[i + 5 : i + 9])
                if not best or w * h > best[0] * best[1]:
                    best = (w, h)
            if marker in (0xd9, 0xda):
                break
            seg_len = struct.unpack('>H', head[i + 2 : i + 4])[0]
            i += 2 + seg_len
        return best
    return None

def upgrade_covers_from_epub(db):
    upgraded = {}
    for bid in db.all_book_ids():
        if 'EPUB' not in db.formats(bid):
            continue
        ep = db.format_abspath(bid, 'EPUB')
        if not ep or not os.path.exists(ep) or not zipfile.is_zipfile(ep):
            continue
        cpath = os.path.join(os.path.dirname(ep), 'cover.jpg')
        cur_area = 0
        if db.field_for('has_cover', bid):
            if not os.path.exists(cpath) or os.path.getsize(cpath) >= 15360:
                continue
            with open(cpath, 'rb') as f:
                dims = _real_img_size(f.read(131072))
            if not dims or (dims[0] >= 300 and dims[1] >= 450):
                continue
            cur_area = dims[0] * dims[1]
        try:
            with zipfile.ZipFile(ep) as z:
                best = None
                for n in z.namelist():
                    if n.lower().endswith(('.jpg', '.jpeg', '.png')):
                        with z.open(n) as zf:
                            d = _real_img_size(zf.read(131072))
                        if d and d[0] * d[1] > cur_area * 1.5 and d[0] >= 300 and d[1] >= 400:
                            if not best or d[0] * d[1] > best[1][0] * best[1][1]:
                                best = (n, d)
                if best:
                    upgraded[bid] = z.read(best[0])
        except Exception:
            pass
    return upgraded


AMZ_URL_RE = re.compile(
    r"\s*(?:<a\b[^>]*>)?\s*https?://(?:www\.)?amazon\.[a-z\.]+/[^\s<\"']*/dp/([0-9A-Z]{10})(?:[^\s<\"']*)\s*(?:</a>)?\s*",
    re.I,
)
STYLE_BLOCK_RE = re.compile(r"<style\b[^>]*>.*?</style>|<!--.*?-->", re.I | re.S)
ATTR_STRIP_RE = re.compile(r"<(p|div|span|font|b|strong|i|em|br)\b[^>]*>", re.I)

def clean_comments_and_recycle_asins(db):
    comm_upd = {}
    id_upd = {}
    recycled = 0
    for bid in db.all_book_ids():
        raw = db.field_for('comments', bid)
        if not raw:
            continue
        txt = raw
        m_amz = AMZ_URL_RE.search(txt)
        if m_amz:
            code = m_amz.group(1).upper()
            ids = dict(db.field_for('identifiers', bid) or {})
            if _is_valid_isbn(code) and 'isbn' not in ids:
                ids['isbn'] = code
                id_upd[bid] = ids
                recycled += 1
            elif code.startswith('B0') and 'amazon' not in ids:
                ids['amazon'] = code
                id_upd[bid] = ids
                recycled += 1
            txt = AMZ_URL_RE.sub(' ', txt)
        if re.search(r'MsoNormal|<style\b|font-family\s*:|margin-(?:top|bottom)\s*:|<!--|class="?Mso', txt, re.I):
            txt = STYLE_BLOCK_RE.sub('', txt)
            txt = ATTR_STRIP_RE.sub(
                lambda m: '<br>' if m.group(1).lower() == 'br' else ('<p>' if m.group(1).lower() in ('p', 'div') else ''),
                txt,
            )
            txt = re.sub(r'</(?:div|span|font)>', lambda m: '</p>' if 'div' in m.group(0).lower() else '', txt, flags=re.I)
            txt = re.sub(r'<p>\s*</p>', '', txt, flags=re.I)
        plain = ' '.join(TAG_HTML_RE.sub(' ', html.unescape(txt)).split()).strip()
        if len(plain) < 15:
            comm_upd[bid] = None
        elif txt.strip() != raw.strip():
            comm_upd[bid] = txt.strip()
    return comm_upd, id_upd, recycled

SELF_PUB_RE = re.compile(
    r"^\s*\(?\s*(?:auto[\s\-]?[ée]dit(?:ion|[ée])|self[\s\-]?(?:published|publishing|edited)|"
    r"createspace(?:\s+independent\s+publishing\s+platform)?|kindle\s+direct\s+publishing|kdp)\s*\)?\s*$",
    re.I,
)
PUB_NOISE_RE = re.compile(r"\s*(?:\((?:https?://[^)]+|fait\s+par[^)]+|ebook\s+de[^)]+)\)|/\s*epub-online)\s*$", re.I)

def polish_publishers_and_small_covers(db):
    counts = Counter()
    for bid in db.all_book_ids():
        p = db.field_for('publisher', bid)
        if p:
            counts[p] += 1
    majors = [p for p, c in counts.items() if c >= 5 and len(p.strip()) >= 5]
    fuzzy_map = {}
    for p, c in counts.items():
        if c < 5 and len(p.strip()) >= 6:
            nk = _canon_pub_key(p)
            for m in majors:
                mk = _canon_pub_key(m)
                if nk and mk and nk != mk and abs(len(nk) - len(mk)) <= 2 and SequenceMatcher(None, nk, mk).ratio() >= 0.88:
                    fuzzy_map[p] = m
                    break
    pub_upd, cov_upd = {}, {}
    for bid in db.all_book_ids():
        p = (db.field_for('publisher', bid) or '').strip()
        if p:
            cleaned = PUB_NOISE_RE.sub('', p).strip()
            if re.fullmatch(r'\d{4}', cleaned):
                pub_upd[bid] = None
            elif SELF_PUB_RE.match(cleaned):
                au = db.field_for('authors', bid) or ()
                if au:
                    pub_upd[bid] = au[0]
            elif cleaned in fuzzy_map:
                pub_upd[bid] = fuzzy_map[cleaned]
            elif cleaned != p:
                pub_upd[bid] = cleaned
        if 'EPUB' in db.formats(bid) and not db.field_for('has_cover', bid):
            ep = db.format_abspath(bid, 'EPUB')
            csz = 0
            if ep and zipfile.is_zipfile(ep):
                try:
                    with zipfile.ZipFile(ep) as z:
                        cs = [(z.getinfo(n).file_size, n) for n in z.namelist() if n.lower().endswith(('.jpg', '.jpeg', '.png')) and 'cover' in os.path.basename(n).lower() and 'back' not in os.path.basename(n).lower()]
                        if cs and max(cs)[0] > max(csz * 2, 20480):
                            cov_upd[bid] = z.read(max(cs)[1])
                except Exception:
                    pass
    return pub_upd, cov_upd
