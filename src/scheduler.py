from __future__ import annotations

import copy
import random
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

from .models import (
    ClassSchedule,
    DAYS_FULL,
    LessonAssignment,
    ScheduleCell,
    SchoolConfig,
    Subject,
    Teacher,
)


@dataclass
class ScheduleReport:
    success: bool
    unplaced: List[Tuple[str, str, int]]  # (class_name, subject_code, remaining_hours)
    class_daily_scores: Dict[str, List[int]]
    class_balance_std: Dict[str, float]
    warnings: List[str]


def _decompose_hours(weekly_hours: int, preferred_block: int = 2) -> List[int]:
    """Haftalık saati akıllı bloklara böler. Örn: 5 -> [2, 2, 1], 4 -> [2, 2], 3 -> [2, 1]."""
    if weekly_hours <= 0:
        return []
    if preferred_block <= 1:
        return [1] * weekly_hours
    blocks: List[int] = []
    rem = weekly_hours
    while rem >= 2:
        blocks.append(2)
        rem -= 2
    if rem == 1:
        blocks.append(1)
    return blocks


def _teacher_keys(teacher_name: str, teacher_abbr: str) -> List[str]:
    """Bir derse birden fazla öğretmen giriyorsa (virgülle ayrılmış) her birini ayrı anahtar olarak döndürür."""
    if teacher_name.strip():
        parts = [p.strip().upper() for p in teacher_name.split(",") if p.strip()]
        if parts:
            return parts
    if teacher_abbr.strip():
        return [teacher_abbr.strip().upper()]
    return []


def _is_pe_or_art(subj: Optional[Subject], code: str) -> bool:
    if subj and subj.category == "sanat_spor":
        return True
    upper = code.upper()
    return any(k in upper for k in ("BED", "SPOR", "GRS", "MÜZ", "TEKN"))


def _is_elective(subj: Optional[Subject], code: str) -> bool:
    if subj and subj.category == "secmeli":
        return True
    upper = code.upper()
    return upper.startswith("S") and upper not in ("SOSY",)


def _effective_group(subjects_map: Dict[str, Subject], code: str) -> str:
    """Bağlı/tamamlayıcı ders varsa onun ana ders kodunu, yoksa kendi kodunu döndürür."""
    subj = subjects_map.get(code)
    if subj and subj.linked_subject.strip():
        return subj.linked_subject.strip()
    return code


def _score_class_grid(
    grid: List[List[ScheduleCell]],
    subjects_map: Dict[str, Subject],
    block_three_consecutive: bool = True,
) -> float:
    """Bir sınıfın haftalık programının ceza puanını hesaplar (düşük = daha iyi ve dengeli)."""
    num_days = len(grid)
    num_periods = len(grid[0]) if num_days else 0
    daily_scores: List[int] = []
    penalty = 0.0

    for d in range(num_days):
        day_score = 0
        pe_art_count = 0
        elective_indices: List[int] = []
        subj_counts_today: Dict[str, int] = {}
        group_counts_today: Dict[str, int] = {}
        teacher_counts_today: Dict[str, int] = {}
        consec_same = 1
        consec_group = 1
        consec_pe_art = 0
        consec_heavy = 0

        prev_group = ""
        for p in range(num_periods):
            cell = grid[d][p]
            code = cell.subject_code.strip()
            if not code:
                consec_same = 1
                consec_group = 1
                consec_pe_art = 0
                consec_heavy = 0
                prev_group = ""
                continue

            subj = subjects_map.get(code)
            sc = subj.score if subj else 5
            grp = _effective_group(subjects_map, code)
            day_score += sc
            subj_counts_today[code] = subj_counts_today.get(code, 0) + 1
            group_counts_today[grp] = group_counts_today.get(grp, 0) + 1

            t_key = cell.teacher_abbr.strip() or cell.teacher_name.strip()
            if t_key:
                teacher_counts_today[t_key] = teacher_counts_today.get(t_key, 0) + 1

            # Aynı dersten ardışık kontrol
            if p > 0 and grid[d][p - 1].subject_code.strip() == code:
                consec_same += 1
                if block_three_consecutive and consec_same >= 3:
                    penalty += 1500.0  # 3+ ardışık aynı ders kesinlikle yok
            else:
                consec_same = 1

            # Bağlı/tamamlayıcı ders grubundan ardışık kontrol (ör. FEN+SÇEV, BED+SPOR)
            if p > 0 and prev_group == grp:
                consec_group += 1
                if consec_group >= 3:
                    penalty += 1200.0
            else:
                consec_group = 1
            prev_group = grp

            # Beden / Sanat / Teknoloji yığılması kontrolü
            if _is_pe_or_art(subj, code):
                pe_art_count += 1
                consec_pe_art += 1
                if consec_pe_art >= 3:
                    penalty += 1000.0  # 3+ ardışık beden/sanat/spor engelle
            else:
                consec_pe_art = 0

            # Ağır ana derslerin (puan >= 7) ardışık yığılması
            if sc >= 7:
                consec_heavy += 1
                if consec_heavy >= 4:
                    penalty += 1200.0  # 4+ ardışık ağır ana ders engelle
            else:
                consec_heavy = 0

            if _is_elective(subj, code):
                elective_indices.append(p)

        # Aynı dersten bir günde 2 saatten fazla olmasın
        for cnt in subj_counts_today.values():
            if cnt > 2:
                penalty += 600.0 * (cnt - 2)

        # Aynı bağlı ders grubundan bir günde 2 saatten fazla olmasın
        for gcnt in group_counts_today.values():
            if gcnt > 2:
                penalty += 450.0 * (gcnt - 2)

        # Aynı öğretmen aynı gün aynı sınıfa 2 saatten fazla girmesin (seçmeli+ana çakışması önlenir)
        for tcnt in teacher_counts_today.values():
            if tcnt > 2:
                penalty += 300.0 * (tcnt - 2)

        # Bir günde çok fazla beden/görsel/müzik/teknoloji birikmesi
        if pe_art_count >= 4:
            penalty += 900.0
        elif pe_art_count == 3:
            penalty += 120.0

        # Seçmeli dersler aynı gündeyse birbirine yakın olsun
        if len(elective_indices) >= 2:
            span = max(elective_indices) - min(elective_indices)
            if span > len(elective_indices):
                penalty += 15.0 * (span - len(elective_indices))

        daily_scores.append(day_score)

    # Günlük uğraş/zorluk puanı dengesi (varyans cezası)
    if daily_scores:
        avg = sum(daily_scores) / len(daily_scores)
        variance = sum((s - avg) ** 2 for s in daily_scores) / len(daily_scores)
        penalty += variance * 2.5

    return penalty


def _is_gym_subject(code: str) -> bool:
    u = code.strip().upper()
    return u in ("BED", "SPOR")


def _has_three_consecutive_same(grid: List[List[ScheduleCell]]) -> bool:
    """Herhangi bir günde aynı ders kodu 3 veya daha fazla kez art arda geliyor mu?"""
    for row in grid:
        prev = ""
        run = 0
        for cell in row:
            code = cell.subject_code.strip()
            if code and code == prev:
                run += 1
            else:
                prev = code
                run = 1 if code else 0
            if code and run >= 3:
                return True
    return False


def compute_pe_overlaps(cfg: SchoolConfig) -> List[dict]:
    """
    Beden Eğitimi / Spor derslerinin aynı gün-saatte birden fazla sınıfta
    çakıştığı tüm slotları döndürür. Panel ve rapor için kullanılır.
    """
    num_days = len(cfg.days)
    num_periods = len(cfg.time_slots)
    overlaps: List[dict] = []
    for cls in cfg.classes:
        cls.ensure_grid(num_days, num_periods)
    for d in range(num_days):
        for p in range(num_periods):
            entries: List[Tuple[str, str]] = []
            for cls in cfg.classes:
                cell = cls.grid[d][p]
                if _is_gym_subject(cell.subject_code):
                    entries.append((cls.class_name, cell.subject_code.strip().upper()))
            if len(entries) >= 2:
                ts = cfg.time_slots[p] if p < len(cfg.time_slots) else None
                overlaps.append({
                    "day_idx": d,
                    "period_idx": p,
                    "day": cfg.days[d],
                    "period": p + 1,
                    "start": ts.start if ts else "",
                    "end": ts.end if ts else "",
                    "classes": [e[0] for e in entries],
                    "subjects": [e[1] for e in entries],
                })
    return overlaps


def _run_single_attempt(
    cfg: SchoolConfig,
    seed: int,
    strategy: int,
    priority_classes: Optional[Set[int]] = None,
) -> Tuple[List[List[List[ScheduleCell]]], List[Tuple[str, str, int]], float]:
    """Tek bir strateji/tohumla tüm sınıfları yerleştirir, yoğun sınıfları dengeler ve skor döndürür."""
    rng = random.Random(seed)
    num_days = len(cfg.days)
    num_periods = len(cfg.time_slots)
    subjects_map = cfg.subjects_map()
    prio_set = priority_classes or set()
    block_three = bool(getattr(cfg, "block_three_consecutive", True))

    day_name_to_idx = {d.strip().lower(): i for i, d in enumerate(cfg.days)}
    teacher_unavail: Dict[str, Set[int]] = {}
    for t in cfg.teachers:
        blocked = set()
        for ud in t.unavailable_days:
            idx = day_name_to_idx.get(ud.strip().lower())
            if idx is not None:
                blocked.add(idx)
        teacher_unavail[t.name.strip().upper()] = blocked
        if t.abbr:
            teacher_unavail[t.abbr.strip().upper()] = blocked

    busy: Set[Tuple[str, int, int]] = set()
    pe_slot_counts: Dict[Tuple[int, int], int] = {}
    unplaced: List[Tuple[str, str, int]] = []

    for cls in cfg.classes:
        cls.ensure_grid(num_days, num_periods)
        for d in range(num_days):
            for p in range(num_periods):
                cls.grid[d][p] = ScheduleCell()

    @dataclass
    class BlockTask:
        cls_idx: int
        assignment: LessonAssignment
        block_len: int
        score: int
        unavail_count: int
        is_prio: int
        is_gym: int

    tasks: List[BlockTask] = []
    for c_idx, cls in enumerate(cfg.classes):
        for a in cls.assignments:
            if a.weekly_hours <= 0:
                continue
            subj = subjects_map.get(a.subject_code)
            pref = subj.preferred_block if subj else 2
            sc = subj.score if subj else 5
            tkeys = _teacher_keys(a.teacher_name, a.teacher_abbr)
            u_cnt = sum(len(teacher_unavail.get(tk, set())) for tk in tkeys)
            is_p = 1 if c_idx in prio_set else 0
            is_g = 1 if _is_gym_subject(a.subject_code) else 0
            for blen in _decompose_hours(a.weekly_hours, pref):
                tasks.append(BlockTask(c_idx, a, blen, sc, u_cnt, is_p, is_g))

    # Stratejiye göre farklı deterministik sıralama
    if strategy == 0:
        tasks.sort(key=lambda x: (-x.is_prio, -x.block_len, -x.unavail_count, -x.score, rng.random()))
    elif strategy == 1:
        tasks.sort(key=lambda x: (-x.is_prio, -x.unavail_count, -x.block_len, -x.score, rng.random()))
    elif strategy == 2:
        tasks.sort(key=lambda x: (-x.is_prio, -x.is_gym, -x.block_len, -x.score, rng.random()))
    else:
        tasks.sort(key=lambda x: (-x.is_prio, -x.score, -x.block_len, -x.unavail_count, rng.random()))

    for task in tasks:
        cls = cfg.classes[task.cls_idx]
        a = task.assignment
        tkeys = _teacher_keys(a.teacher_name, a.teacher_abbr)
        is_gym = bool(task.is_gym)

        def can_place(d: int, start_p: int, length: int) -> bool:
            if start_p + length > num_periods:
                return False
            for tk in tkeys:
                if d in teacher_unavail.get(tk, set()):
                    return False
            my_grp = _effective_group(subjects_map, a.subject_code)
            same_grp_today = sum(
                1
                for p in range(num_periods)
                if cls.grid[d][p].subject_code and _effective_group(subjects_map, cls.grid[d][p].subject_code) == my_grp
            )
            if same_grp_today + length > 2:
                return False
            for offset in range(length):
                p = start_p + offset
                if not cls.grid[d][p].is_empty():
                    return False
                for tk in tkeys:
                    if (tk, d, p) in busy:
                        return False
            if block_three:
                code_wanted = a.subject_code.strip()
                row = cls.grid[d]
                left = 0
                i = start_p - 1
                while i >= 0 and row[i].subject_code.strip() == code_wanted:
                    left += 1
                    i -= 1
                right = 0
                i = start_p + length
                while i < num_periods and row[i].subject_code.strip() == code_wanted:
                    right += 1
                    i += 1
                if left + length + right >= 3:
                    return False
            return True

        best_choice: Optional[Tuple[float, int, int]] = None
        day_order = list(range(num_days))
        rng.shuffle(day_order)

        for d in day_order:
            for p in range(num_periods - task.block_len + 1):
                if can_place(d, p, task.block_len):
                    for off in range(task.block_len):
                        cls.grid[d][p + off] = ScheduleCell(
                            subject_code=a.subject_code,
                            teacher_abbr=a.teacher_abbr,
                            teacher_name=a.teacher_name,
                            room=a.room,
                        )
                    cost = _score_class_grid(cls.grid, subjects_map, block_three)
                    if cfg.avoid_pe_overlap and is_gym:
                        for off in range(task.block_len):
                            cost += 240.0 * pe_slot_counts.get((d, p + off), 0)
                    for off in range(task.block_len):
                        cls.grid[d][p + off] = ScheduleCell()
                    if best_choice is None or cost < best_choice[0]:
                        best_choice = (cost, d, p)

        if best_choice is None:
            for d in day_order:
                for p in range(num_periods - task.block_len + 1):
                    if p + task.block_len > num_periods:
                        continue
                    if any(d in teacher_unavail.get(tk, set()) for tk in tkeys):
                        continue
                    ok = True
                    for off in range(task.block_len):
                        if not cls.grid[d][p + off].is_empty() or any((tk, d, p + off) in busy for tk in tkeys):
                            ok = False
                            break
                    if ok and block_three:
                        for off in range(task.block_len):
                            cls.grid[d][p + off] = ScheduleCell(
                                subject_code=a.subject_code,
                                teacher_abbr=a.teacher_abbr,
                                teacher_name=a.teacher_name,
                                room=a.room,
                            )
                        if _has_three_consecutive_same(cls.grid):
                            ok = False
                        for off in range(task.block_len):
                            cls.grid[d][p + off] = ScheduleCell()
                    if ok:
                        best_choice = (9999.0, d, p)
                        break
                if best_choice is not None:
                    break

        if best_choice is not None:
            _, d, p = best_choice
            for off in range(task.block_len):
                cls.grid[d][p + off] = ScheduleCell(
                    subject_code=a.subject_code,
                    teacher_abbr=a.teacher_abbr,
                    teacher_name=a.teacher_name,
                    room=a.room,
                )
                for tk in tkeys:
                    busy.add((tk, d, p + off))
                if is_gym:
                    pe_slot_counts[(d, p + off)] = pe_slot_counts.get((d, p + off), 0) + 1
        else:
            placed_single = 0
            for _ in range(task.block_len):
                single_best = None
                for d in range(num_days):
                    if any(d in teacher_unavail.get(tk, set()) for tk in tkeys):
                        continue
                    for p in range(num_periods):
                        if cls.grid[d][p].is_empty() and not any((tk, d, p) in busy for tk in tkeys):
                            cls.grid[d][p] = ScheduleCell(
                                subject_code=a.subject_code,
                                teacher_abbr=a.teacher_abbr,
                                teacher_name=a.teacher_name,
                                room=a.room,
                            )
                            if block_three and _has_three_consecutive_same(cls.grid):
                                cls.grid[d][p] = ScheduleCell()
                                continue
                            c_val = _score_class_grid(cls.grid, subjects_map, block_three)
                            if cfg.avoid_pe_overlap and is_gym:
                                c_val += 240.0 * pe_slot_counts.get((d, p), 0)
                            cls.grid[d][p] = ScheduleCell()
                            if single_best is None or c_val < single_best[0]:
                                single_best = (c_val, d, p)
                if single_best is not None:
                    _, d, p = single_best
                    cls.grid[d][p] = ScheduleCell(
                        subject_code=a.subject_code,
                        teacher_abbr=a.teacher_abbr,
                        teacher_name=a.teacher_name,
                        room=a.room,
                    )
                    for tk in tkeys:
                        busy.add((tk, d, p))
                    if is_gym:
                        pe_slot_counts[(d, p)] = pe_slot_counts.get((d, p), 0) + 1
                    placed_single += 1
            if placed_single < task.block_len:
                unplaced.append((cls.class_name, a.subject_code, task.block_len - placed_single))

    # Ara aşama: Yerleşemeyen dersler için Swap-Relocate kurtarma
    if unplaced:
        still_unplaced: List[Tuple[str, str, int]] = []
        cls_by_name = {c.class_name: c for c in cfg.classes}
        assign_lookup = {
            (c.class_name, a.subject_code): a for c in cfg.classes for a in c.assignments
        }
        for cname, scode, rem in unplaced:
            cls = cls_by_name[cname]
            a = assign_lookup.get((cname, scode))
            if not a:
                still_unplaced.append((cname, scode, rem))
                continue
            tkeys = _teacher_keys(a.teacher_name, a.teacher_abbr)
            placed_now = 0
            for _ in range(rem):
                empty_slots = [
                    (d, p)
                    for d in range(num_days)
                    for p in range(num_periods)
                    if cls.grid[d][p].is_empty()
                ]
                done_one = False
                for d_e, p_e in empty_slots:
                    if any(d_e in teacher_unavail.get(tk, set()) for tk in tkeys):
                        continue
                    if not any((tk, d_e, p_e) in busy for tk in tkeys):
                        cls.grid[d_e][p_e] = ScheduleCell(a.subject_code, a.teacher_abbr, a.teacher_name, a.room)
                        if block_three and _has_three_consecutive_same(cls.grid):
                            cls.grid[d_e][p_e] = ScheduleCell()
                            continue
                        for tk in tkeys:
                            busy.add((tk, d_e, p_e))
                        done_one = True
                        break
                if done_one:
                    placed_now += 1
                    continue

                for d_e, p_e in empty_slots:
                    if done_one:
                        break
                    for d_f in range(num_days):
                        if done_one or any(d_f in teacher_unavail.get(tk, set()) for tk in tkeys):
                            continue
                        for p_f in range(num_periods):
                            cand = cls.grid[d_f][p_f]
                            if cand.is_empty():
                                continue
                            if any((tk, d_f, p_f) in busy for tk in tkeys):
                                continue
                            cand_tkeys = _teacher_keys(cand.teacher_name, cand.teacher_abbr)
                            if any(d_e in teacher_unavail.get(tk, set()) for tk in cand_tkeys):
                                continue
                            if any((tk, d_e, p_e) in busy for tk in cand_tkeys):
                                continue
                            cls.grid[d_e][p_e] = cand
                            cls.grid[d_f][p_f] = ScheduleCell(a.subject_code, a.teacher_abbr, a.teacher_name, a.room)
                            if block_three and _has_three_consecutive_same(cls.grid):
                                cls.grid[d_e][p_e] = ScheduleCell()
                                cls.grid[d_f][p_f] = cand
                                continue
                            for tk in cand_tkeys:
                                busy.discard((tk, d_f, p_f))
                                busy.add((tk, d_e, p_e))
                            for tk in tkeys:
                                busy.add((tk, d_f, p_f))
                            done_one = True
                            break
                if done_one:
                    placed_now += 1
            if placed_now < rem:
                still_unplaced.append((cname, scode, rem - placed_now))
        unplaced = still_unplaced

    # İkinci aşama: Hill Climbing + Yoğun sınıflar için formül tabanlı ekstra dengeleme
    total_class_cost = 0.0
    for cls in cfg.classes:
        current_cost = _score_class_grid(cls.grid, subjects_map, block_three)
        iters = 600
        for step in range(iters):
            d1, p1 = rng.randrange(num_days), rng.randrange(num_periods)
            d2, p2 = rng.randrange(num_days), rng.randrange(num_periods)
            if (d1, p1) == (d2, p2):
                continue
            c1, c2 = cls.grid[d1][p1], cls.grid[d2][p2]
            if c1.subject_code == c2.subject_code:
                continue
            tk1 = _teacher_keys(c1.teacher_name, c1.teacher_abbr)
            tk2 = _teacher_keys(c2.teacher_name, c2.teacher_abbr)
            if any(d2 in teacher_unavail.get(tk, set()) for tk in tk1):
                continue
            if any(d1 in teacher_unavail.get(tk, set()) for tk in tk2):
                continue
            if any((tk, d2, p2) in busy for tk in tk1):
                continue
            if any((tk, d1, p1) in busy for tk in tk2):
                continue

            cls.grid[d1][p1], cls.grid[d2][p2] = c2, c1
            if block_three and _has_three_consecutive_same(cls.grid):
                cls.grid[d1][p1], cls.grid[d2][p2] = c1, c2
                continue
            new_cost = _score_class_grid(cls.grid, subjects_map, block_three)
            if new_cost < current_cost:
                for tk in tk1:
                    busy.discard((tk, d1, p1))
                    busy.add((tk, d2, p2))
                for tk in tk2:
                    busy.discard((tk, d2, p2))
                    busy.add((tk, d1, p1))
                current_cost = new_cost
            else:
                cls.grid[d1][p1], cls.grid[d2][p2] = c1, c2
        total_class_cost += current_cost

    # Beden/Spor çakışma toplamını skora ekle
    pe_overlap_penalty = 0.0
    if cfg.avoid_pe_overlap:
        for d in range(num_days):
            for p in range(num_periods):
                cnt = sum(1 for cls in cfg.classes if _is_gym_subject(cls.grid[d][p].subject_code))
                if cnt > 1:
                    pe_overlap_penalty += (cnt - 1) * 180.0

    objective = len(unplaced) * 100000.0 + total_class_cost + pe_overlap_penalty
    saved_grids = [copy.deepcopy(c.grid) for c in cfg.classes]
    return saved_grids, unplaced, objective


def generate_smart_schedules(cfg: SchoolConfig, seed: Optional[int] = None) -> ScheduleReport:
    """
    En iyi ders programını bulmak için çoklu strateji simülasyonu çalıştırır:
    - Rastgele tek deneme yerine farklı stratejilerle birden fazla tam simülasyon yapar.
    - Yerleşemeyen ders kalırsa o sınıfları öne alıp 0'dan yeniden planlar.
    - Öğretmen çakışmasını, boş gün ihlallerini, ardışık dersleri ve beden/spor saha çakışmasını önler.
    """
    base_seed = seed if seed is not None else 42
    best_grids = None
    best_unplaced: List[Tuple[str, str, int]] = []
    best_obj = float("inf")
    prio_classes: Set[int] = set()
    class_idx_by_name = {c.class_name: i for i, c in enumerate(cfg.classes)}

    # 6 farklı simülasyon denemesi (farklı strateji + tohum)
    for attempt in range(6):
        strategy = attempt % 4
        grids, unplaced, obj = _run_single_attempt(
            cfg,
            seed=base_seed + attempt * 17,
            strategy=strategy,
            priority_classes=prio_classes if attempt >= 2 else None,
        )
        if obj < best_obj:
            best_obj = obj
            best_grids = grids
            best_unplaced = unplaced

        # Eğer yerleşemeyen ders varsa, o sınıfları önceliklendirip 0'dan yeniden planla
        if unplaced:
            for cname, _, _ in unplaced:
                if cname in class_idx_by_name:
                    prio_classes.add(class_idx_by_name[cname])
        elif obj < 150.0:
            # Çok iyi ve eksiksiz çözüm bulunduysa erken durabiliriz (yine de en az 3 strateji dener)
            if attempt >= 2:
                break

    if best_grids is not None:
        for idx, cls in enumerate(cfg.classes):
            cls.grid = best_grids[idx]

    return compute_schedule_analytics(cfg, unplaced=best_unplaced)


def compute_schedule_analytics(
    cfg: SchoolConfig,
    unplaced: Optional[List[Tuple[str, str, int]]] = None,
) -> ScheduleReport:
    """Tüm sınıflar için günlük yoğunluk puanları ve çakışma/denge raporu üretir."""
    subjects_map = cfg.subjects_map()
    class_daily_scores: Dict[str, List[int]] = {}
    class_balance_std: Dict[str, float] = {}
    warnings: List[str] = []

    num_days = len(cfg.days)
    num_periods = len(cfg.time_slots)

    # Öğretmen çakışma kontrolü
    slot_teachers: Dict[Tuple[int, int], Dict[str, str]] = {}

    for cls in cfg.classes:
        cls.ensure_grid(num_days, num_periods)
        d_scores: List[int] = []
        for d in range(num_days):
            s_total = 0
            prev_grp = ""
            for p in range(num_periods):
                cell = cls.grid[d][p]
                code = cell.subject_code.strip()
                if code:
                    subj = subjects_map.get(code)
                    s_total += subj.score if subj else 5
                    grp = _effective_group(subjects_map, code)
                    prev_grp = grp
                    for tk in _teacher_keys(cell.teacher_name, cell.teacher_abbr):
                        slot_map = slot_teachers.setdefault((d, p), {})
                        if tk in slot_map and slot_map[tk] != cls.class_name:
                            warnings.append(
                                f"Çakışma: {tk} öğretmeni {cfg.days[d]} {p + 1}. derste hem {slot_map[tk]} hem {cls.class_name} sınıfında!"
                            )
                        else:
                            slot_map[tk] = cls.class_name
                else:
                    prev_grp = ""
            d_scores.append(s_total)

        class_daily_scores[cls.class_name] = d_scores
        if d_scores:
            avg = sum(d_scores) / len(d_scores)
            var = sum((x - avg) ** 2 for x in d_scores) / len(d_scores)
            class_balance_std[cls.class_name] = round(var ** 0.5, 2)
        else:
            class_balance_std[cls.class_name] = 0.0

    unplaced_list = unplaced or []
    for cname, scode, rem in unplaced_list:
        warnings.append(f"Yerleştirilemedi: {cname} sınıfı {scode} dersinden {rem} saat boş yer/öğretmen kısıtı nedeniyle kaldı.")

    return ScheduleReport(
        success=(len(unplaced_list) == 0 and len(warnings) == 0),
        unplaced=unplaced_list,
        class_daily_scores=class_daily_scores,
        class_balance_std=class_balance_std,
        warnings=warnings,
    )
