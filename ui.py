import os, shutil, sqlite3, time
from collections import defaultdict
from qt.core import QDialog, QVBoxLayout, QTabWidget, QWidget, QTextEdit, QPushButton, QMessageBox
from calibre.gui2.actions import InterfaceAction
from calibre_plugins.nettoyeur_9000.rules import BAD_RE, TAG_MAP, JUNK_TAG_RE, norm, strip_accents, is_mono_pseudo, clean_title, clean_authors, clean_author_case, find_alien_books, find_broken_ocr, fix_book_languages, fix_missing_pubdates, find_redundant_mobi, find_series_merges, find_duplicate_series_indices, clean_publishers_and_isbns, clean_library_tags, upgrade_covers_from_epub, clean_comments_and_recycle_asins, polish_publishers_and_small_covers, analyze_series_dynamic
from calibre_plugins.nettoyeur_9000.dedup import find_duplicates, find_author_merges

class Nettoyeur9000Action(InterfaceAction):
    name = 'Nettoyeur 9000'
    action_spec = ('Nettoyeur 9000', 'edit-clear.png', 'Nettoyeur 9000 : Edition Universelle', None)
    def genesis(self): self.qaction.triggered.connect(self.show_dialog)

    def show_dialog(self):
        db = self.gui.current_db.new_api
        dlg = QDialog(self.gui); dlg.setWindowTitle('Nettoyeur 9000 — Edition Universelle'); dlg.resize(820, 560)
        lay = QVBoxLayout(dlg); tabs = QTabWidget(); lay.addWidget(tabs)
        w1 = QWidget(); l1 = QVBoxLayout(w1); log1 = QTextEdit(readOnly=True); l1.addWidget(log1)
        t_fix = {b: clean_title(db.field_for('title', b)) for b in db.all_book_ids() if clean_title(db.field_for('title', b)) != db.field_for('title', b)}
        a_fix = {b: tuple(clean_author_case(x) for x in clean_authors(db.field_for('authors', b))) for b in db.all_book_ids() if tuple(clean_author_case(x) for x in clean_authors(db.field_for('authors', b))) != db.field_for('authors', b)}
        aliens = find_alien_books(db)
        broken_ocr = find_broken_ocr(db)
        lang_fix = fix_book_languages(db)
        pub_fix = fix_missing_pubdates(db)
        ser_upd, ser_map = find_series_merges(db)
        ser_dups = find_duplicate_series_indices(db)
        pub_clean, subcoll_tags, isbn_upd, isbn_fix_cnt, isbn_purge_cnt = clean_publishers_and_isbns(db)
        if subcoll_tags:
            for b_id, t_list in subcoll_tags.items():
                base_t = list(tags_upd.get(b_id, db.field_for('tags', b_id) or []))
                for t_item in t_list:
                    if t_item not in base_t:
                        base_t.append(t_item)
                tags_upd[b_id] = base_t
        tags_upd, tag_merges = clean_library_tags(db)
        cov_upd = upgrade_covers_from_epub(db)
        pub_pol, cov_pol = polish_publishers_and_small_covers(db)
        pub_clean.update(pub_pol)
        cov_upd.update(cov_pol)
        comm_upd, amz_id_upd, amz_recycled = clean_comments_and_recycle_asins(db)
        mobi_del = find_redundant_mobi(db) if self.chk_mobi.isChecked() else {}
        id_fix = {}
        for bid in db.all_book_ids():
            ids = db.field_for('identifiers', bid) or {}
            new_ids = {k: re.sub(r'\.(epub|pdf|mobi)$', '', v, flags=re.I) for k, v in ids.items()}
            if new_ids != ids: id_fix[bid] = new_ids
        books, pairs, acounts = find_duplicates(db)
        a_merges = find_author_merges(db)
        preview = [f"{s} -> {d}" for s, d in list(a_merges.items())[:25]] + [f"[{', '.join(a['auths'])}] {a['id']} '{a['raw_t']}' <-> {b['id']} '{b['raw_t']}'" for a, b in pairs[:30]]
        ocr_lines = [f"[OCR CASSÉ] {bid} ({astr}) : {t} — {cnt} glitches {ex}" for cnt, bid, astr, t, ex in broken_ocr[:15]]
        alien_lines = [f"[ALIEN] {bid} ({astr}) : {t}" for bid, astr, t in aliens[:15]]
        log1.setPlainText(f"Titres : {len(t_fix)} | Auteurs nettoyés : {len(a_fix)} | Auteurs fusionnés : {len(a_merges)} | Paires doublons : {len(pairs)} | Intrus : {len(aliens)} | OCR cassés : {len(broken_ocr)} | Langues : {len(lang_fix)} | Dates : {len(pub_fix)} | Séries fusionnées : {len(ser_map)} | Conflits tomes : {len(ser_dups)} | Éditeurs : {len(pub_clean)} | ISBN : {isbn_fix_cnt + isbn_purge_cnt} | Tags : {len(tags_upd)} | Couvertures HD : {len(cov_upd)} | Résumés : {len(comm_upd)} (IDs recyclés : {amz_recycled}) | MOBI/PRC redondants : {sum(len(v) for v in mobi_del.values())}\n\n" + "\n".join(ocr_lines + alien_lines + preview))
        b1 = QPushButton('1. Sauvegarder & Appliquer Nettoyage Integral'); l1.addWidget(b1)
        def run1():
            shutil.copy2(os.path.join(db.library_path, 'metadata.db'), os.path.join(db.library_path, f'metadata.db.bak_{int(time.time())}'))
            if t_fix: db.set_field('title', t_fix)
            if lang_fix: db.set_field('languages', lang_fix)
            if pub_fix: db.set_field('pubdate', pub_fix)
            if ser_upd: db.set_field('series', ser_upd)
            if pub_clean: db.set_field('publisher', pub_clean)
            if isbn_upd: db.set_field('identifiers', isbn_upd)
            if tags_upd: db.set_field('tags', tags_upd)
            if cov_upd: db.set_cover(cov_upd)
            if comm_upd: db.set_field('comments', comm_upd)
            if amz_id_upd: db.set_field('identifiers', amz_id_upd)
            if id_fix: db.set_field('identifiers', id_fix)
            if mobi_del: db.remove_formats(mobi_del)
            if a_merges:
                for bid in db.all_book_ids():
                    cur = a_fix.get(bid, db.field_for('authors', bid))
                    nxt = tuple(dict.fromkeys(a_merges.get(a, a) for a in cur))
                    if nxt != db.field_for('authors', bid): a_fix[bid] = nxt
            if a_fix: db.set_field('authors', a_fix)
            parent = {b['id']: b['id'] for b in books}
            def find(x):
                while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
                return x
            for a, b in pairs:
                ra, rb = find(a['id']), find(b['id'])
                if ra != rb: parent[ra] = rb
            clusters = defaultdict(list)
            for b in books: clusters[find(b['id'])].append(b)
            to_del = set()
            for grp in clusters.values():
                if len(grp) <= 1: continue
                grp.sort(key=lambda x: (not (len(x['auths'])==1 and BAD_RE.match(x['auths'][0])), not is_mono_pseudo(x['auths'], acounts), max((acounts[a] for a in x['auths']), default=0), 'KEPUB' in x['fmts'], x['raw_t'] != strip_accents(x['raw_t']), len(x['fmts']), -x['id']), reverse=True)
                keep = grp[0]['id']
                for dup in grp[1:]:
                    for fmt in db.formats(dup['id']):
                        if fmt not in db.formats(keep): db.add_format(keep, fmt, db.format(dup['id'], fmt, as_file=True), run_hooks=False)
                    to_del.add(dup['id'])
            if to_del: db.remove_books(to_del)
            self.gui.library_view.model().refresh()
            QMessageBox.information(dlg, 'Nettoyeur 9000', f"Termine (backup cree) : {len(t_fix)} titres, {len(a_fix)} auteurs, {len(to_del)} doublons fusionnes !")
        b1.clicked.connect(run1); tabs.addTab(w1, '1. Titres, Auteurs & Doublons')
        w2 = QWidget(); l2 = QVBoxLayout(w2); log2 = QTextEdit(readOnly=True); l2.addWidget(log2)
        s_fix = analyze_series_dynamic(db)
        tag_fix = {}
        for bid in db.all_book_ids():
            tags = db.field_for('tags', bid)
            if tags:
                nt, seen = [], set()
                for tg in tags:
                    ts = tg.strip()
                    if ts and not JUNK_TAG_RE.match(ts) and TAG_MAP.get(ts.lower(), ts).lower() not in seen:
                        mp = TAG_MAP.get(ts.lower(), ts); seen.add(mp.lower()); nt.append(mp)
                if tuple(nt) != tags: tag_fix[bid] = tuple(nt)
        log2.setPlainText(f"Series detectees dynamiquement a nettoyer/unifier : {len(s_fix)}\nFiches tags a assainir : {len(tag_fix)}")
        b2 = QPushButton('2. Unifier les Series & Assainir les Tags'); l2.addWidget(b2)
        def run2():
            if s_fix: db.set_field('series', s_fix)
            if tag_fix: db.set_field('tags', tag_fix)
            self.gui.library_view.model().refresh()
            QMessageBox.information(dlg, 'Nettoyeur 9000', f"{len(s_fix)} series et {len(tag_fix)} fiches tags assainies !")
        b2.clicked.connect(run2); tabs.addTab(w2, '2. Series & Tags')
        w3 = QWidget(); l3 = QVBoxLayout(w3); log3 = QTextEdit(readOnly=True); l3.addWidget(log3)
        kdb = '/Volumes/KOBOeReader/.kobo/KoboReader.sqlite'
        log3.setPlainText(f"Kobo detectee : {'OUI' if os.path.exists(kdb) else 'NON (Branchez en USB)'}\n\nSauvegarde KoboReader.sqlite et restaure les statuts Terminé / En cours.")
        b3 = QPushButton('3. Sauvegarder Kobo & Restaurer Statuts Terminé'); l3.addWidget(b3)
        def run3():
            if not os.path.exists(kdb): return QMessageBox.warning(dlg, 'Kobo', 'Liseuse Kobo non detectee.')
            bak = os.path.expanduser(f'~/KoboReader.sqlite.bak_{int(time.time())}'); shutil.copy2(kdb, bak)
            cb = sqlite3.connect(f'file:{bak}?mode=ro', uri=True)
            rmap = {norm(t): (st, pct, dt, pos) for t, st, pct, dt, pos in cb.execute("SELECT Title, ReadStatus, ___PercentRead, DateLastRead, ChapterIDBookmarked FROM content WHERE ContentType='6' AND ReadStatus>0") if norm(t)}
            cb.close(); ck = sqlite3.connect(kdb); cur = ck.cursor(); upd = 0
            for cid, t, st in list(cur.execute("SELECT ContentID, Title, ReadStatus FROM content WHERE ContentType='6'")):
                if norm(t) in rmap and (st or 0) == 0:
                    cur.execute("UPDATE content SET ReadStatus=?, ___PercentRead=?, DateLastRead=COALESCE(?,DateLastRead), ChapterIDBookmarked=COALESCE(?,ChapterIDBookmarked) WHERE ContentID=?", (*rmap[norm(t)], cid)); upd += 1
            ck.commit(); ck.close()
            QMessageBox.information(dlg, 'Nettoyeur 9000', f"Kobo mise a jour (backup cree) : {upd} statuts Terminé restaures !")
        b3.clicked.connect(run3); tabs.addTab(w3, '3. Liseuse Kobo')
        dlg.exec()
