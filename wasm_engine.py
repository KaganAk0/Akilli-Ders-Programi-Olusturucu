import json
import copy
import random

DAYS_FULL = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma"]

def get_level_subjects(level: str):
    lvl = level.lower()
    if "ilkokul" in lvl:
        return [
            {"code": "TRKÇ", "name": "TÜRKÇE", "score": 8, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "MAT", "name": "MATEMATİK", "score": 9, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "HYTB", "name": "HAYAT BİLGİSİ", "score": 6, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "FEN", "name": "FEN BİLİMLERİ", "score": 7, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "SOSY", "name": "SOSYAL BİLGİLER", "score": 6, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "İNG", "name": "İNGİLİZCE", "score": 6, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "DİN", "name": "DİN KÜLTÜRÜ VE AHLAK BİLGİSİ", "score": 4, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "GRS", "name": "GÖRSEL SANATLAR", "score": 2, "category": "sanat_spor", "preferred_block": 1, "linked_subject": ""},
            {"code": "MÜZ", "name": "MÜZİK", "score": 2, "category": "sanat_spor", "preferred_block": 1, "linked_subject": ""},
            {"code": "OYUN", "name": "OYUN VE FİZİKİ ETKİNLİKLER", "score": 2, "category": "sanat_spor", "preferred_block": 2, "linked_subject": ""},
        ]
    if "lise" in lvl:
        return [
            {"code": "TDED", "name": "TÜRK DİLİ VE EDEBİYATI", "score": 8, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "MAT", "name": "MATEMATİK", "score": 10, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "FİZ", "name": "FİZİK", "score": 9, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "KİM", "name": "KİMYA", "score": 9, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "BİY", "name": "BİYOLOJİ", "score": 8, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "TAR", "name": "TARİH", "score": 6, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "COĞ", "name": "COĞRAFYA", "score": 6, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "İNG", "name": "İNGİLİZCE", "score": 7, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "DİN", "name": "DİN KÜLTÜRÜ VE AHLAK BİLGİSİ", "score": 4, "category": "ana", "preferred_block": 2, "linked_subject": ""},
            {"code": "BED", "name": "BEDEN EĞİTİMİ VE SPOR", "score": 2, "category": "sanat_spor", "preferred_block": 2, "linked_subject": ""},
            {"code": "REHB", "name": "REHBERLİK VE YÖNLENDİRME", "score": 1, "category": "rehberlik", "preferred_block": 1, "linked_subject": ""},
        ]
    return [
        {"code": "TRKÇ", "name": "TÜRKÇE", "score": 8, "category": "ana", "preferred_block": 2, "linked_subject": ""},
        {"code": "MAT", "name": "MATEMATİK", "score": 9, "category": "ana", "preferred_block": 2, "linked_subject": ""},
        {"code": "FEN", "name": "FEN BİLİMLERİ", "score": 8, "category": "ana", "preferred_block": 2, "linked_subject": ""},
        {"code": "SOSY", "name": "SOSYAL BİLGİLER", "score": 6, "category": "ana", "preferred_block": 2, "linked_subject": ""},
        {"code": "İNKL", "name": "T.C. İNKILAP TARİHİ VE ATATÜRKÇÜLÜK", "score": 6, "category": "ana", "preferred_block": 2, "linked_subject": ""},
        {"code": "İNG", "name": "YABANCI DİL (İNGİLİZCE)", "score": 7, "category": "ana", "preferred_block": 2, "linked_subject": ""},
        {"code": "DİN", "name": "DİN KÜLTÜRÜ VE AHLAK BİLGİSİ", "score": 4, "category": "ana", "preferred_block": 2, "linked_subject": ""},
        {"code": "BED", "name": "BEDEN EĞİTİMİ VE SPOR", "score": 2, "category": "sanat_spor", "preferred_block": 2, "linked_subject": ""},
        {"code": "GRS", "name": "GÖRSEL SANATLAR", "score": 2, "category": "sanat_spor", "preferred_block": 1, "linked_subject": ""},
        {"code": "MÜZ", "name": "MÜZİK", "score": 2, "category": "sanat_spor", "preferred_block": 1, "linked_subject": ""},
        {"code": "BİL", "name": "BİLİŞİM TEKNOLOJİLERİ VE YAZILIM", "score": 4, "category": "ana", "preferred_block": 2, "linked_subject": ""},
        {"code": "TEKN", "name": "TEKNOLOJİ VE TASARIM", "score": 3, "category": "sanat_spor", "preferred_block": 2, "linked_subject": ""},
        {"code": "REHB", "name": "REHBERLİK VE YÖNLENDİRME", "score": 1, "category": "rehberlik", "preferred_block": 1, "linked_subject": ""},
        {"code": "SÇEV", "name": "SEÇMELİ ÇEVRE EĞİTİMİ VE İKLİM DEĞİŞİKLİĞİ", "score": 4, "category": "secmeli", "preferred_block": 2, "linked_subject": "FEN"},
        {"code": "SPOR", "name": "SEÇMELİ SPOR VE FİZİKİ ETKİNLİKLER", "score": 2, "category": "secmeli", "preferred_block": 2, "linked_subject": "BED"},
        {"code": "SKLT", "name": "SEÇMELİ KÜLTÜR VE MEDENİYETİMİZE YÖN VERENLER", "score": 4, "category": "secmeli", "preferred_block": 2, "linked_subject": "SOSY"},
        {"code": "SMAT", "name": "SEÇMELİ MATEMATİK VE BİLİM UYGULAMALARI", "score": 6, "category": "secmeli", "preferred_block": 2, "linked_subject": "MAT"},
    ]

def _decompose(hrs, pref):
    if hrs <= 0: return []
    if pref <= 1: return [1] * hrs
    out = []
    while hrs >= 2:
        out.append(2)
        hrs -= 2
    if hrs == 1: out.append(1)
    return out

def _eff_grp(smap, code):
    s = smap.get(code)
    if s and s.get("linked_subject"):
        return s["linked_subject"]
    return code

def _has_three_consec(grid):
    for row in grid:
        prev = ""
        run = 0
        for c in row:
            code = c.get("subject_code", "").strip()
            if code and code == prev:
                run += 1
            else:
                prev = code
                run = 1 if code else 0
            if code and run >= 3:
                return True
    return False


def _would_make_three_consec(grid, d, start_p, length, code):
    row = grid[d]
    left = 0
    i = start_p - 1
    while i >= 0 and row[i].get("subject_code", "").strip() == code:
        left += 1
        i -= 1
    right = 0
    i = start_p + length
    while i < len(row) and row[i].get("subject_code", "").strip() == code:
        right += 1
        i += 1
    return left + length + right >= 3

def _score_grid(grid, smap, block_three=True):
    num_days = len(grid)
    num_p = len(grid[0]) if num_days else 0
    scores = []
    pen = 0.0
    for d in range(num_days):
        ds = 0
        pe_cnt = 0
        g_cnt = {}
        s_cnt = {}
        prev_g = ""
        cs, cg, cp, ch = 1, 1, 0, 0
        for p in range(num_p):
            c = grid[d][p]
            code = c.get("subject_code", "").strip()
            if not code:
                cs, cg, cp, ch, prev_g = 1, 1, 0, 0, ""
                continue
            subj = smap.get(code, {})
            sc = int(subj.get("score", 5))
            grp = _eff_grp(smap, code)
            ds += sc
            if p > 0 and prev_g == grp:
                cg += 1
                if cg >= 3: pen += 1200.0
            else:
                cg = 1
            prev_g = grp
            if p > 0 and grid[d][p-1].get("subject_code", "").strip() == code:
                cs += 1
                if block_three and cs >= 3: pen += 1500.0
            else:
                cs = 1
            s_cnt[code] = s_cnt.get(code, 0) + 1
            g_cnt[grp] = g_cnt.get(grp, 0) + 1
            if subj.get("category") == "sanat_spor" or code in ("BED", "SPOR", "GRS", "MÜZ", "TEKN"):
                pe_cnt += 1
                cp += 1
                if cp >= 3: pen += 1000.0
            else:
                cp = 0
            if sc >= 7:
                ch += 1
                if ch >= 4: pen += 1200.0
            else:
                ch = 0
        for v in s_cnt.values():
            if v > 2: pen += 600.0 * (v - 2)
        for v in g_cnt.values():
            if v > 2: pen += 450.0 * (v - 2)
        if pe_cnt >= 4: pen += 900.0
        scores.append(ds)
    if scores:
        avg = sum(scores) / len(scores)
        pen += (sum((x - avg) ** 2 for x in scores) / len(scores)) * 2.5
    return pen

def run_smart_schedule_wasm(cfg_json: str) -> str:
    cfg = json.loads(cfg_json)
    days = cfg.get("days", DAYS_FULL)
    num_days = len(days)
    num_p = len(cfg.get("time_slots", []))
    smap = {s["code"]: s for s in cfg.get("subjects", [])}
    avoid_pe = bool(cfg.get("avoid_pe_overlap", True))
    block_three = bool(cfg.get("block_three_consecutive", True))

    day_map = {d.strip().lower(): i for i, d in enumerate(days)}
    unavail = {}
    for t in cfg.get("teachers", []):
        b = {day_map[u.strip().lower()] for u in t.get("unavailable_days", []) if u.strip().lower() in day_map}
        unavail[t["name"].strip().upper()] = b

    best_obj = float("inf")
    best_classes = None
    best_unplaced = []

    for attempt in range(6):
        rng = random.Random(42 + attempt * 17)
        classes = copy.deepcopy(cfg.get("classes", []))
        for cs in classes:
            cs["grid"] = [[{"subject_code": "", "teacher_abbr": "", "teacher_name": ""} for _ in range(num_p)] for _ in range(num_days)]

        busy = set()
        pe_slots = {}
        unplaced = []
        tasks = []
        for ci, cs in enumerate(classes):
            for a in cs.get("assignments", []):
                hrs = int(a.get("weekly_hours", 0))
                if hrs <= 0: continue
                subj = smap.get(a["subject_code"], {})
                pref = int(subj.get("preferred_block", 2))
                sc = int(subj.get("score", 5))
                tn = a.get("teacher_name", "").strip().upper()
                uc = len(unavail.get(tn, set()))
                for bl in _decompose(hrs, pref):
                    tasks.append((ci, a, bl, sc, uc))

        tasks.sort(key=lambda x: (-x[2], -x[4], -x[3], rng.random()))
        for ci, a, bl, sc, uc in tasks:
            cs = classes[ci]
            tn = a.get("teacher_name", "").strip().upper()
            is_gym = a["subject_code"].upper() in ("BED", "SPOR")
            grp = _eff_grp(smap, a["subject_code"])
            best_c = None
            d_ord = list(range(num_days))
            rng.shuffle(d_ord)
            for d in d_ord:
                if d in unavail.get(tn, set()): continue
                same_g = sum(1 for p in range(num_p) if cs["grid"][d][p]["subject_code"] and _eff_grp(smap, cs["grid"][d][p]["subject_code"]) == grp)
                if same_g + bl > 2: continue
                for p in range(num_p - bl + 1):
                    if block_three and _would_make_three_consec(cs["grid"], d, p, bl, a["subject_code"].strip()):
                        continue
                    if all(not cs["grid"][d][p+o]["subject_code"] and (tn, d, p+o) not in busy for o in range(bl)):
                        for o in range(bl):
                            cs["grid"][d][p+o] = {"subject_code": a["subject_code"], "teacher_abbr": a.get("teacher_abbr", ""), "teacher_name": a.get("teacher_name", "")}
                        cost = _score_grid(cs["grid"], smap, block_three)
                        if avoid_pe and is_gym:
                            cost += sum(240.0 * pe_slots.get((d, p+o), 0) for o in range(bl))
                        for o in range(bl):
                            cs["grid"][d][p+o] = {"subject_code": "", "teacher_abbr": "", "teacher_name": ""}
                        if best_c is None or cost < best_c[0]:
                            best_c = (cost, d, p)
            if best_c:
                _, d, p = best_c
                for o in range(bl):
                    cs["grid"][d][p+o] = {"subject_code": a["subject_code"], "teacher_abbr": a.get("teacher_abbr", ""), "teacher_name": a.get("teacher_name", "")}
                    if tn: busy.add((tn, d, p+o))
                    if is_gym: pe_slots[(d, p+o)] = pe_slots.get((d, p+o), 0) + 1
            else:
                unplaced.append((cs["class_name"], a["subject_code"], bl))

        tot_cost = 0.0
        for cs in classes:
            cur = _score_grid(cs["grid"], smap, block_three)
            for _ in range(300):
                d1, p1 = rng.randrange(num_days), rng.randrange(num_p)
                d2, p2 = rng.randrange(num_days), rng.randrange(num_p)
                if (d1, p1) == (d2, p2): continue
                c1, c2 = cs["grid"][d1][p1], cs["grid"][d2][p2]
                t1, t2 = c1.get("teacher_name", "").upper(), c2.get("teacher_name", "").upper()
                if d2 in unavail.get(t1, set()) or d1 in unavail.get(t2, set()): continue
                if (t1 and (t1, d2, p2) in busy) or (t2 and (t2, d1, p1) in busy): continue
                cs["grid"][d1][p1], cs["grid"][d2][p2] = c2, c1
                if block_three and _has_three_consec(cs["grid"]):
                    cs["grid"][d1][p1], cs["grid"][d2][p2] = c1, c2
                    continue
                nc = _score_grid(cs["grid"], smap, block_three)
                if nc < cur:
                    if t1: busy.discard((t1, d1, p1)); busy.add((t1, d2, p2))
                    if t2: busy.discard((t2, d2, p2)); busy.add((t2, d1, p1))
                    cur = nc
                else:
                    cs["grid"][d1][p1], cs["grid"][d2][p2] = c1, c2
            tot_cost += cur

        obj = len(unplaced) * 100000.0 + tot_cost
        if obj < best_obj:
            best_obj = obj
            best_classes = classes
            best_unplaced = unplaced

    cfg["classes"] = best_classes or cfg.get("classes", [])
    report = {}
    for cs in cfg["classes"]:
        ds = []
        for d in range(num_days):
            st = 0
            pg = ""
            for p in range(num_p):
                cd = cs["grid"][d][p]["subject_code"]
                if cd:
                    st += int(smap.get(cd, {}).get("score", 5))
                    g = _eff_grp(smap, cd)
                    pg = g
                else:
                    pg = ""
            ds.append(st)
        report[cs["class_name"]] = ds
    return json.dumps({"cfg": cfg, "report": report, "unplaced": best_unplaced}, ensure_ascii=False)
