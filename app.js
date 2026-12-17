let pyodide = null;
let wasmReady = false;
let selectedTarget = null; // { kind, payload }
let pickedPalette = null;

function makeAbbr(name) {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (!parts.length) return "";
  if (parts.length === 1) return parts[0].slice(0, 4).toUpperCase();
  const f = parts[0][0].toUpperCase();
  const s = parts[1].toUpperCase();
  const cons = s.split("").filter(c => !"AEIİOÖUÜ".includes(c));
  return `${f}.${cons.length >= 3 ? cons.slice(0, 3).join("") : s.slice(0, 3)}`;
}

function defaultConfig() {
  const today = new Date().toLocaleDateString("tr-TR");
  const teachers = [
    { name: "MEHMET KAYA", abbr: "M.KAY", subjects: ["TRKÇ"], unavailable_days: [] },
    { name: "AYŞE DEMİRCİ", abbr: "A.DMR", subjects: ["MAT"], unavailable_days: [] },
    { name: "FATMA ŞAHİN", abbr: "F.ŞHN", subjects: ["FEN", "SÇEV"], unavailable_days: [] },
    { name: "ALİ YILDIZ", abbr: "A.YLD", subjects: ["SOSY"], unavailable_days: [] },
    { name: "ZEYNEP ÖZTÜRK", abbr: "Z.ÖZT", subjects: ["İNG", "REHB"], unavailable_days: [] },
    { name: "HASAN ÇELİK", abbr: "H.ÇLK", subjects: ["DİN"], unavailable_days: [] },
    { name: "EMRE ARSLAN", abbr: "E.ARS", subjects: ["BED", "SPOR"], unavailable_days: [] },
  ];
  const subjects = [
    { code: "TRKÇ", name: "TÜRKÇE", score: 8, category: "ana", preferred_block: 2, linked_subject: "" },
    { code: "MAT", name: "MATEMATİK", score: 9, category: "ana", preferred_block: 2, linked_subject: "" },
    { code: "FEN", name: "FEN BİLİMLERİ", score: 8, category: "ana", preferred_block: 2, linked_subject: "" },
    { code: "SOSY", name: "SOSYAL BİLGİLER", score: 6, category: "ana", preferred_block: 2, linked_subject: "" },
    { code: "İNG", name: "YABANCI DİL (İNGİLİZCE)", score: 7, category: "ana", preferred_block: 2, linked_subject: "" },
    { code: "DİN", name: "DİN KÜLTÜRÜ VE AHLAK BİLGİSİ", score: 4, category: "ana", preferred_block: 2, linked_subject: "" },
    { code: "BED", name: "BEDEN EĞİTİMİ VE SPOR", score: 2, category: "sanat_spor", preferred_block: 2, linked_subject: "" },
    { code: "GRS", name: "GÖRSEL SANATLAR", score: 2, category: "sanat_spor", preferred_block: 1, linked_subject: "" },
    { code: "MÜZ", name: "MÜZİK", score: 2, category: "sanat_spor", preferred_block: 1, linked_subject: "" },
    { code: "REHB", name: "REHBERLİK VE YÖNLENDİRME", score: 1, category: "rehberlik", preferred_block: 1, linked_subject: "" },
    { code: "SÇEV", name: "SEÇMELİ ÇEVRE EĞİTİMİ VE İKLİM DEĞİŞİKLİĞİ", score: 4, category: "secmeli", preferred_block: 2, linked_subject: "FEN" },
    { code: "SPOR", name: "SEÇMELİ SPOR VE FİZİKİ ETKİNLİKLER", score: 2, category: "secmeli", preferred_block: 2, linked_subject: "BED" },
  ];
  const assignments = [
    { subject_code: "TRKÇ", subject_name: "TÜRKÇE", weekly_hours: 6, teacher_name: "MEHMET KAYA", teacher_abbr: "M.KAY", room: "", meeting_place: "", is_exception: false },
    { subject_code: "MAT", subject_name: "MATEMATİK", weekly_hours: 5, teacher_name: "AYŞE DEMİRCİ", teacher_abbr: "A.DMR", room: "", meeting_place: "", is_exception: false },
    { subject_code: "FEN", subject_name: "FEN BİLİMLERİ", weekly_hours: 4, teacher_name: "FATMA ŞAHİN", teacher_abbr: "F.ŞHN", room: "", meeting_place: "", is_exception: false },
    { subject_code: "SOSY", subject_name: "SOSYAL BİLGİLER", weekly_hours: 3, teacher_name: "ALİ YILDIZ", teacher_abbr: "A.YLD", room: "", meeting_place: "", is_exception: false },
    { subject_code: "İNG", subject_name: "YABANCI DİL (İNGİLİZCE)", weekly_hours: 4, teacher_name: "ZEYNEP ÖZTÜRK", teacher_abbr: "Z.ÖZT", room: "", meeting_place: "", is_exception: false },
    { subject_code: "DİN", subject_name: "DİN KÜLTÜRÜ VE AHLAK BİLGİSİ", weekly_hours: 2, teacher_name: "HASAN ÇELİK", teacher_abbr: "H.ÇLK", room: "", meeting_place: "", is_exception: false },
    { subject_code: "BED", subject_name: "BEDEN EĞİTİMİ VE SPOR", weekly_hours: 2, teacher_name: "EMRE ARSLAN", teacher_abbr: "E.ARS", room: "", meeting_place: "", is_exception: false },
    { subject_code: "SÇEV", subject_name: "SEÇMELİ ÇEVRE EĞİTİMİ VE İKLİM DEĞİŞİKLİĞİ", weekly_hours: 2, teacher_name: "FATMA ŞAHİN", teacher_abbr: "F.ŞHN", room: "", meeting_place: "", is_exception: false },
    { subject_code: "SPOR", subject_name: "SEÇMELİ SPOR VE FİZİKİ ETKİNLİKLER", weekly_hours: 2, teacher_name: "EMRE ARSLAN", teacher_abbr: "E.ARS", room: "", meeting_place: "", is_exception: false },
  ];
  const grid = Array.from({ length: 5 }, () => Array.from({ length: 7 }, () => ({ subject_code: "", teacher_abbr: "", teacher_name: "" })));
  grid[0][0] = { subject_code: "TRKÇ", teacher_abbr: "M.KAY", teacher_name: "MEHMET KAYA" };
  grid[0][1] = { subject_code: "TRKÇ", teacher_abbr: "M.KAY", teacher_name: "MEHMET KAYA" };
  grid[0][2] = { subject_code: "MAT", teacher_abbr: "A.DMR", teacher_name: "AYŞE DEMİRCİ" };
  grid[0][3] = { subject_code: "MAT", teacher_abbr: "A.DMR", teacher_name: "AYŞE DEMİRCİ" };

  return {
    tc_text: "T.C.",
    district_text: "ÖRNEK İLÇE KAYMAKAMLIĞI",
    school_name: "ÖRNEK CUMHURİYET ORTAOKULU",
    city_district_line: "ANKARA - MERKEZ",
    principal_name: "Ahmet YILMAZ",
    principal_title: "Okul Müdürü",
    creation_date: today,
    style_id: 1,
    avoid_pe_overlap: true,
    block_three_consecutive: true,
    margin_top_mm: 10,
    margin_bottom_mm: 10,
    margin_left_mm: 10,
    margin_right_mm: 10,
    days: ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma"],
    time_slots: [
      { index: 1, start: "09:00", end: "09:40" },
      { index: 2, start: "09:55", end: "10:35" },
      { index: 3, start: "10:45", end: "11:25" },
      { index: 4, start: "11:40", end: "12:20" },
      { index: 5, start: "12:50", end: "13:30" },
      { index: 6, start: "13:40", end: "14:20" },
      { index: 7, start: "14:30", end: "15:10" },
    ],
    subjects,
    teachers,
    classes: [{ class_name: "5/A", homeroom_teacher: "MEHMET KAYA", grid, assignments }],
  };
}

let cfg = (() => {
  try {
    const saved = localStorage.getItem("ders_programi_cfg");
    if (saved) return JSON.parse(saved);
  } catch (e) {}
  return defaultConfig();
})();
let curClassIdx = 0;

function saveLocal() {
  try { localStorage.setItem("ders_programi_cfg", JSON.stringify(cfg)); } catch (e) {}
}

async function initWasm() {
  const badge = document.getElementById("wasmBadge");
  try {
    pyodide = await loadPyodide();
    const code = await (await fetch("wasm_engine.py")).text();
    await pyodide.runPythonAsync(code);
    wasmReady = true;
    badge.textContent = "WASM (Python) Hazır";
  } catch (err) {
    badge.textContent = "JS Modu (Çevrimdışı)";
  }
}

function renderSingle() {
  const cls = cfg.classes[curClassIdx] || cfg.classes[0];
  if (!cls) return;

  const selCls = document.getElementById("selClass");
  selCls.innerHTML = cfg.classes.map((c, i) => `<option value="${i}" ${i === curClassIdx ? "selected" : ""}>${c.class_name}</option>`).join("");
  document.getElementById("selStyle").value = String(cfg.style_id);
  document.getElementById("mTop").value = cfg.margin_top_mm;
  document.getElementById("mBot").value = cfg.margin_bottom_mm;
  document.getElementById("mLeft").value = cfg.margin_left_mm;
  document.getElementById("mRight").value = cfg.margin_right_mm;

  const pal = document.getElementById("paletteList");
  pal.innerHTML = "";
  cls.assignments.forEach(a => {
    const div = document.createElement("div");
    div.className = "palette-item";
    div.draggable = true;
    div.textContent = `${a.subject_code} — ${a.teacher_abbr} (${a.teacher_name})`;
    const payload = { subject_code: a.subject_code, teacher_abbr: a.teacher_abbr, teacher_name: a.teacher_name };
    div.ondragstart = e => e.dataTransfer.setData("text/plain", JSON.stringify(payload));
    div.onclick = () => {
      pickedPalette = payload;
      document.querySelectorAll(".palette-item").forEach(el => el.classList.remove("active-pick"));
      div.classList.add("active-pick");
    };
    pal.appendChild(div);
  });

  const sheet = document.getElementById("a4Sheet");
  sheet.className = "a4-sheet" + (cfg.style_id === 2 ? " landscape" : "");
  sheet.style.padding = `${cfg.margin_top_mm}mm ${cfg.margin_right_mm}mm ${cfg.margin_bottom_mm}mm ${cfg.margin_left_mm}mm`;

  const totHours = cls.assignments.reduce((s, a) => s + Number(a.weekly_hours || 0), 0);

  if (cfg.style_id === 1) {
    let html = `
      <div class="meb-header">
        <div class="clickable" data-kind="tc">${cfg.tc_text}</div>
        <div class="clickable" data-kind="district">${cfg.district_text}</div>
        <div class="school clickable" data-kind="school">${cfg.school_name}</div>
      </div>
      <div class="meb-meta">
        <span class="clickable" data-kind="class_name">Sınıf : ${cls.class_name}</span>
        <span>Toplam Ders Saati: ${totHours}</span>
        <span class="clickable" data-kind="homeroom">Sınıf Öğretmeni : ${cls.homeroom_teacher}</span>
      </div>
      <table class="meb-table">
        <tr>
          <th style="width:13%">Ders\\Gün<br>Saat</th>
          ${cfg.time_slots.map((ts, pi) => `<th class="clickable" data-kind="time" data-idx="${pi}">(${ts.index})<br>${ts.start}<br>${ts.end}</th>`).join("")}
        </tr>`;
    cfg.days.forEach((d, di) => {
      html += `<tr><td style="text-align:left;padding-left:6px">${d}</td>`;
      cfg.time_slots.forEach((_, pi) => {
        const cell = (cls.grid[di] && cls.grid[di][pi]) || { subject_code: "", teacher_abbr: "" };
        html += `<td class="clickable drop-cell" data-kind="cell" data-d="${di}" data-p="${pi}">${cell.subject_code ? `${cell.subject_code}<br>${cell.teacher_abbr}` : ""}</td>`;
      });
      html += `</tr>`;
    });
    html += `</table>
      <div class="meb-footer">
        <span class="clickable" data-kind="date">Yukarıdaki dersler ${cfg.creation_date} tarihinde verilmiştir. Bilgilerinizi rica ederim.</span>
        <span class="clickable" style="text-align:center" data-kind="principal">${cfg.principal_name}<br>${cfg.principal_title}</span>
      </div>
      <table class="meb-table">
        <tr><th style="width:6%">S.No</th><th style="width:9%">Ders</th><th style="width:31%">Dersin Adı</th><th style="width:5%">Hs</th><th style="width:8%">Yer</th><th style="width:30%">Dersin Öğretmeni</th><th style="width:11%">Veli Gör. Yeri</th></tr>
        ${cls.assignments.map((a, i) => `<tr><td>${i + 1}</td><td>${a.subject_code}</td><td style="text-align:left">${a.subject_name}</td><td>${a.weekly_hours}</td><td>${a.room || ""}</td><td style="text-align:left">${a.teacher_name}</td><td>${a.meeting_place || ""}</td></tr>`).join("")}
      </table>`;
    sheet.innerHTML = html;
  } else if (cfg.style_id === 2) {
    const shortDays = ["Pa", "Sa", "Ça", "Pe", "Cu"];
    let html = `
      <div class="asc-top">
        <div class="asc-school clickable" data-kind="school">${cfg.city_district_line} / ${cfg.school_name}</div>
        <div class="asc-class clickable" data-kind="class_name">${cls.class_name}</div>
        <div style="width:180px"></div>
      </div>
      <table class="asc-table">
        <tr>
          <th style="width:8%"></th>
          ${cfg.time_slots.map((ts, pi) => `<th class="clickable" data-kind="time" data-idx="${pi}"><div style="font-size:15px">${ts.index}.Ders</div><div style="font-size:11px;font-weight:400">${ts.start} - ${ts.end}</div></th>`).join("")}
        </tr>`;
    cfg.days.forEach((_, di) => {
      html += `<tr><td style="font-size:22px">${shortDays[di] || ""}</td>`;
      let pi = 0;
      while (pi < cfg.time_slots.length) {
        const cell = (cls.grid[di] && cls.grid[di][pi]) || { subject_code: "", teacher_abbr: "" };
        let span = 1;
        if (cell.subject_code) {
          while (pi + span < cfg.time_slots.length && cls.grid[di][pi + span].subject_code === cell.subject_code && cls.grid[di][pi + span].teacher_abbr === cell.teacher_abbr) span++;
        }
        html += `<td colspan="${span}" class="clickable drop-cell" data-kind="cell" data-d="${di}" data-p="${pi}"><div class="asc-cell-inner"><div class="asc-code">${cell.subject_code || ""}</div><div class="asc-abbr">${cell.teacher_abbr || ""}</div></div></td>`;
        pi += span;
      }
      html += `</tr>`;
    });
    html += `</table><div style="font-size:11px;margin-top:6px" class="clickable" data-kind="date">Ders Planı Oluşturuldu: ${cfg.creation_date}</div>`;
    sheet.innerHTML = html;
  } else {
    const smap = Object.fromEntries(cfg.subjects.map(s => [s.code, s]));
    const cols = cfg.time_slots.length + 1;
    let html = `
      <div class="mod-banner">
        <div>
          <div style="font-size:11px;color:#cbd5e1" class="clickable" data-kind="district">${cfg.tc_text} • ${cfg.district_text}</div>
          <div style="font-size:17px;font-weight:700" class="clickable" data-kind="school">${cfg.school_name}</div>
          <div style="font-size:12px;color:#e2e8f0" class="clickable" data-kind="homeroom">Sınıf Öğretmeni: ${cls.homeroom_teacher} • Toplam: ${totHours} Saat</div>
        </div>
        <div class="mod-badge clickable" data-kind="class_name">${cls.class_name}</div>
      </div>
      <div class="mod-grid" style="grid-template-columns: 95px repeat(${cfg.time_slots.length}, 1fr)">
        <div class="mod-cell day">Gün / Saat</div>
        ${cfg.time_slots.map((ts, pi) => `<div class="mod-cell hdr clickable" data-kind="time" data-idx="${pi}">${ts.index}. Ders<br>${ts.start}-${ts.end}</div>`).join("")}`;
    cfg.days.forEach((d, di) => {
      html += `<div class="mod-cell day">${d}</div>`;
      cfg.time_slots.forEach((_, pi) => {
        const cell = (cls.grid[di] && cls.grid[di][pi]) || { subject_code: "", teacher_abbr: "" };
        const cat = smap[cell.subject_code]?.category || "ana";
        html += `<div class="mod-cell cat-${cat} clickable drop-cell" data-kind="cell" data-d="${di}" data-p="${pi}"><strong>${cell.subject_code || ""}</strong><span style="font-size:10px;color:#475569">${cell.teacher_abbr || ""}</span></div>`;
      });
    });
    html += `</div>
      <div class="meb-footer" style="margin-top:10px">
        <span class="clickable" data-kind="date">Düzenlenme Tarihi: ${cfg.creation_date}</span>
        <span class="clickable" data-kind="principal"><strong>${cfg.principal_name}</strong> • ${cfg.principal_title}</span>
      </div>`;
    sheet.innerHTML = html;
  }

  sheet.querySelectorAll(".clickable").forEach(el => {
    el.onclick = () => {
      const kind = el.dataset.kind;
      if (kind === "cell" && pickedPalette) {
        const d = Number(el.dataset.d), p = Number(el.dataset.p);
        cls.grid[d][p] = { ...pickedPalette };
        saveLocal();
        renderSingle();
        return;
      }
      sheet.querySelectorAll(".clickable").forEach(x => x.classList.remove("selected"));
      el.classList.add("selected");
      openInspector(el.dataset);
    };
    if (el.classList.contains("drop-cell")) {
      el.ondragover = e => e.preventDefault();
      el.ondrop = e => {
        e.preventDefault();
        try {
          const data = JSON.parse(e.dataTransfer.getData("text/plain"));
          cls.grid[Number(el.dataset.d)][Number(el.dataset.p)] = data;
          saveLocal();
          renderSingle();
        } catch (err) {}
      };
    }
  });
}

function openInspector(ds) {
  const box = document.getElementById("inspectorBox");
  const cls = cfg.classes[curClassIdx];
  const k = ds.kind;
  if (k === "cell") {
    const d = Number(ds.d), p = Number(ds.p);
    const c = cls.grid[d][p];
    box.innerHTML = `
      <div class="field-row"><label>Ders Kodu</label><input id="iSubj" value="${c.subject_code}" /></div>
      <div class="field-row"><label>Öğretmen Kısa</label><input id="iAbbr" value="${c.teacher_abbr}" /></div>
      <div style="display:flex;gap:6px;margin-top:6px">
        <button class="btn btn-primary" onclick="applyCell(${d},${p})">Güncelle</button>
        <button class="btn" onclick="clearCell(${d},${p})">Temizle</button>
      </div>`;
  } else if (k === "time") {
    const idx = Number(ds.idx);
    const ts = cfg.time_slots[idx];
    box.innerHTML = `
      <div class="field-row"><label>Başlangıç</label><input id="iStart" value="${ts.start}" /></div>
      <div class="field-row"><label>Bitiş</label><input id="iEnd" value="${ts.end}" /></div>
      <button class="btn btn-primary" onclick="applyTime(${idx})">Saati Güncelle</button>`;
  } else {
    const map = {
      tc: ["Üst Başlık", cfg.tc_text, v => cfg.tc_text = v],
      district: ["Kaymakamlık", cfg.district_text, v => cfg.district_text = v],
      school: ["Okul Adı", cfg.school_name, v => cfg.school_name = v],
      class_name: ["Sınıf Adı", cls.class_name, v => cls.class_name = v],
      homeroom: ["Sınıf Öğretmeni", cls.homeroom_teacher, v => cls.homeroom_teacher = v],
      date: ["Oluşturulma Tarihi", cfg.creation_date, v => cfg.creation_date = v],
      principal: ["Okul Müdürü", cfg.principal_name, v => cfg.principal_name = v],
    };
    const [lbl, val] = map[k] || ["Değer", ""];
    box.innerHTML = `
      <div class="field-row"><label>${lbl}</label><input id="iMeta" value="${val}" /></div>
      <button class="btn btn-primary" onclick="applyMeta('${k}')">Uygula</button>`;
  }
}

window.applyCell = (d, p) => {
  const cls = cfg.classes[curClassIdx];
  cls.grid[d][p].subject_code = document.getElementById("iSubj").value.trim();
  cls.grid[d][p].teacher_abbr = document.getElementById("iAbbr").value.trim();
  saveLocal(); renderSingle();
};
window.clearCell = (d, p) => {
  cfg.classes[curClassIdx].grid[d][p] = { subject_code: "", teacher_abbr: "", teacher_name: "" };
  saveLocal(); renderSingle();
};
window.applyTime = idx => {
  cfg.time_slots[idx].start = document.getElementById("iStart").value.trim();
  cfg.time_slots[idx].end = document.getElementById("iEnd").value.trim();
  saveLocal(); renderSingle();
};
window.applyMeta = k => {
  const v = document.getElementById("iMeta").value.trim();
  const cls = cfg.classes[curClassIdx];
  if (k === "tc") cfg.tc_text = v;
  else if (k === "district") cfg.district_text = v;
  else if (k === "school") cfg.school_name = v;
  else if (k === "class_name") cls.class_name = v;
  else if (k === "homeroom") cls.homeroom_teacher = v;
  else if (k === "date") cfg.creation_date = v;
  else if (k === "principal") cfg.principal_name = v;
  saveLocal(); renderSingle();
};

function renderMulti() {
  document.getElementById("mSchool").value = cfg.school_name;
  document.getElementById("mDistrict").value = cfg.district_text;
  document.getElementById("mPrincipal").value = cfg.principal_name;
  document.getElementById("mDate").value = cfg.creation_date;
  document.getElementById("chkAvoidPe").checked = !!cfg.avoid_pe_overlap;
  document.getElementById("chkBlockThree").checked = cfg.block_three_consecutive !== false;
  renderPeOverlapPanel();

  const tbT = document.getElementById("tblTeachersBody");
  tbT.innerHTML = cfg.teachers.map((t, i) => `
    <tr>
      <td><input value="${t.name}" onchange="cfg.teachers[${i}].name=this.value;cfg.teachers[${i}].abbr=makeAbbr(this.value);saveLocal()" /></td>
      <td><input value="${t.subjects.join(', ')}" onchange="cfg.teachers[${i}].subjects=this.value.split(',').map(x=>x.trim()).filter(Boolean);saveLocal()" /></td>
      <td><input value="${(t.unavailable_days||[]).join(', ')}" onchange="cfg.teachers[${i}].unavailable_days=this.value.split(',').map(x=>x.trim()).filter(Boolean);saveLocal()" /></td>
      <td><button class="btn" onclick="cfg.teachers.splice(${i},1);saveLocal();renderMulti()">Sil</button></td>
    </tr>`).join("");

  const tbS = document.getElementById("tblSubjectsBody");
  tbS.innerHTML = cfg.subjects.map((s, i) => `
    <tr>
      <td><input value="${s.code}" onchange="cfg.subjects[${i}].code=this.value;saveLocal()" /></td>
      <td><input value="${s.name}" onchange="cfg.subjects[${i}].name=this.value;saveLocal()" /></td>
      <td><input type="number" min="1" max="10" value="${s.score}" onchange="cfg.subjects[${i}].score=Number(this.value);saveLocal()" /></td>
      <td><input value="${s.linked_subject||''}" onchange="cfg.subjects[${i}].linked_subject=this.value.toUpperCase();saveLocal()" /></td>
    </tr>`).join("");

  const selMC = document.getElementById("selMultiClass");
  selMC.innerHTML = cfg.classes.map((c, i) => `<option value="${i}" ${i === curClassIdx ? "selected" : ""}>${c.class_name}</option>`).join("");

  const cls = cfg.classes[curClassIdx] || cfg.classes[0];
  const tbA = document.getElementById("tblAssignBody");
  if (cls) {
    tbA.innerHTML = cls.assignments.map((a, i) => {
      const pool = a.is_exception ? cfg.teachers : cfg.teachers.filter(t => t.subjects.includes(a.subject_code) || !t.subjects.length);
      const list = pool.length ? pool : cfg.teachers;
      return `
        <tr>
          <td><input value="${a.subject_code}" onchange="cfg.classes[curClassIdx].assignments[${i}].subject_code=this.value;saveLocal();renderMulti()" /></td>
          <td><input type="number" min="1" max="15" value="${a.weekly_hours}" onchange="cfg.classes[curClassIdx].assignments[${i}].weekly_hours=Number(this.value);saveLocal()" /></td>
          <td>
            <select onchange="cfg.classes[curClassIdx].assignments[${i}].teacher_name=this.value;cfg.classes[curClassIdx].assignments[${i}].teacher_abbr=makeAbbr(this.value);saveLocal()">
              ${list.map(t => `<option ${t.name === a.teacher_name ? "selected" : ""}>${t.name}</option>`).join("")}
            </select>
          </td>
          <td style="text-align:center"><input type="checkbox" ${a.is_exception ? "checked" : ""} onchange="cfg.classes[curClassIdx].assignments[${i}].is_exception=this.checked;saveLocal();renderMulti()" /></td>
        </tr>`;
    }).join("");
  }
}

function computePeOverlaps() {
  const gym = new Set(["BED", "SPOR"]);
  const overlaps = [];
  const days = cfg.days || [];
  const slots = cfg.time_slots || [];
  const classes = cfg.classes || [];
  for (let d = 0; d < days.length; d++) {
    for (let p = 0; p < slots.length; p++) {
      const entries = [];
      classes.forEach(cls => {
        const cell = (cls.grid && cls.grid[d] && cls.grid[d][p]) || null;
        const code = cell && cell.subject_code ? cell.subject_code.trim().toUpperCase() : "";
        if (gym.has(code)) entries.push({ cls: cls.class_name, code });
      });
      if (entries.length >= 2) {
        overlaps.push({
          day: days[d],
          period: p + 1,
          start: slots[p].start || "",
          end: slots[p].end || "",
          classes: entries.map(e => e.cls),
          subjects: entries.map(e => e.code),
        });
      }
    }
  }
  return overlaps;
}

function renderPeOverlapPanel() {
  const box = document.getElementById("peOverlapPanel");
  if (!box) return;
  const overlaps = computePeOverlaps();
  if (!overlaps.length) {
    box.innerHTML = '<p style="font-size:12px;color:#64748b">Şu anda farklı sınıfların beden/spor dersleri aynı gün-saatte çakışmıyor.</p>';
    return;
  }
  const rows = overlaps.map(ov => `
    <tr>
      <td>${ov.day}</td>
      <td>${ov.period}</td>
      <td>${ov.start} - ${ov.end}</td>
      <td>${ov.classes.join(", ")}</td>
      <td>${ov.subjects.join(", ")}</td>
    </tr>`).join("");
  box.innerHTML = `
    <p style="font-size:12px;color:#475569">Toplam ${overlaps.length} farklı gün-saatte Beden Eğitimi / Spor dersi çakışıyor.</p>
    <table class="data-table">
      <thead><tr><th>Gün</th><th>Ders No</th><th>Saat</th><th>Çakışan Sınıflar</th><th>Dersler</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
}

async function runWasmScheduler() {
  const out = document.getElementById("wasmReport");
  if (!wasmReady) {
    out.textContent = "Pyodide WASM henüz yükleniyor, birkaç saniye sonra tekrar deneyin...";
    return;
  }
  out.textContent = "6 stratejili akıllı simülasyon çalışıyor...";
  cfg.avoid_pe_overlap = document.getElementById("chkAvoidPe").checked;
  cfg.block_three_consecutive = document.getElementById("chkBlockThree").checked;
  pyodide.globals.set("cfg_json_in", JSON.stringify(cfg));
  const resStr = await pyodide.runPythonAsync("run_smart_schedule_wasm(cfg_json_in)");
  const res = JSON.parse(resStr);
  cfg = res.cfg;
  saveLocal();
  const lines = Object.entries(res.report).map(([k, arr]) => `[${k}] Günlük Uğraş Puanları: ${arr.join(", ")}`);
  if (res.unplaced.length) lines.push("Yerleşmeyenler: " + JSON.stringify(res.unplaced));
  else lines.push("Tüm sınıflar çakışmasız ve dengeli yerleştirildi!");
  const overlaps = computePeOverlaps();
  if (overlaps.length) lines.push(`Beden/Spor çakışması: ${overlaps.length} gün-saat. Detaylar panelde.`);
  out.textContent = lines.join("\n");
  renderSingle();
  renderMulti();
}

window.addEventListener("DOMContentLoaded", () => {
  initWasm();
  renderSingle();
  renderMulti();

  document.getElementById("btnTabSingle").onclick = () => {
    document.getElementById("singleView").classList.remove("panel-hidden");
    document.getElementById("multiView").classList.add("panel-hidden");
    document.getElementById("btnTabSingle").classList.add("active");
    document.getElementById("btnTabMulti").classList.remove("active");
    renderSingle();
  };
  document.getElementById("btnTabMulti").onclick = () => {
    document.getElementById("multiView").classList.remove("panel-hidden");
    document.getElementById("singleView").classList.add("panel-hidden");
    document.getElementById("btnTabMulti").classList.add("active");
    document.getElementById("btnTabSingle").classList.remove("active");
    renderMulti();
  };

  document.getElementById("selClass").onchange = e => { curClassIdx = Number(e.target.value); renderSingle(); };
  document.getElementById("selMultiClass").onchange = e => { curClassIdx = Number(e.target.value); renderMulti(); };
  document.getElementById("selStyle").onchange = e => { cfg.style_id = Number(e.target.value); saveLocal(); renderSingle(); };
  ["mTop", "mBot", "mLeft", "mRight"].forEach((id, idx) => {
    const keys = ["margin_top_mm", "margin_bottom_mm", "margin_left_mm", "margin_right_mm"];
    document.getElementById(id).onchange = e => { cfg[keys[idx]] = Math.max(5, Math.round(Number(e.target.value))); saveLocal(); renderSingle(); };
  });

  document.getElementById("btnSaveSchool").onclick = () => {
    cfg.school_name = document.getElementById("mSchool").value.trim();
    cfg.district_text = document.getElementById("mDistrict").value.trim();
    cfg.principal_name = document.getElementById("mPrincipal").value.trim();
    cfg.creation_date = document.getElementById("mDate").value.trim();
    saveLocal();
    alert("Okul bilgileri kaydedildi.");
  };

  document.getElementById("btnBulkClasses").onclick = () => {
    const g = prompt("Sınıf Seviyesi (ör. 8):", "8");
    if (!g) return;
    const src = cfg.classes[curClassIdx];
    for (let c = 65; c <= 70; c++) {
      const name = `${g}/${String.fromCharCode(c)}`;
      if (!cfg.classes.some(x => x.class_name === name)) {
        cfg.classes.push({
          class_name: name,
          homeroom_teacher: "",
          grid: Array.from({ length: 5 }, () => Array.from({ length: 7 }, () => ({ subject_code: "", teacher_abbr: "", teacher_name: "" }))),
          assignments: JSON.parse(JSON.stringify(src ? src.assignments : [])),
        });
      }
    }
    saveLocal(); renderMulti();
  };

  document.getElementById("btnLoadLevel").onclick = async () => {
    if (!wasmReady) return;
    const lvl = document.getElementById("selLevel").value;
    pyodide.globals.set("lvl_in", lvl);
    const sJson = await pyodide.runPythonAsync("json.dumps(get_level_subjects(lvl_in), ensure_ascii=False)");
    cfg.subjects = JSON.parse(sJson);
    saveLocal(); renderMulti();
  };

  document.getElementById("btnAddTeacher").onclick = () => {
    cfg.teachers.push({ name: "YENİ ÖĞRETMEN", abbr: "Y.ÖĞR", subjects: [], unavailable_days: [] });
    saveLocal(); renderMulti();
  };
  document.getElementById("btnRunWasm").onclick = runWasmScheduler;
  document.getElementById("btnPePanel").onclick = () => {
    const panel = document.getElementById("peOverlapPanel");
    panel.classList.toggle("panel-hidden");
    if (!panel.classList.contains("panel-hidden")) renderPeOverlapPanel();
  };

  document.getElementById("btnExportPdf").onclick = () => window.print();
  document.getElementById("btnExportPng").onclick = async () => {
    const canvas = await html2canvas(document.getElementById("a4Sheet"), { scale: 2 });
    const a = document.createElement("a");
    a.download = `${cfg.classes[curClassIdx].class_name.replace("/", "-")}.png`;
    a.href = canvas.toDataURL("image/png");
    a.click();
  };
  document.getElementById("btnExportXlsx").onclick = () => {
    const wb = XLSX.utils.book_new();
    cfg.classes.forEach(cs => {
      const rows = [["Gün / Saat", ...cfg.time_slots.map(t => `${t.index}.Ders (${t.start}-${t.end})`)]];
      cfg.days.forEach((d, di) => {
        rows.push([d, ...cfg.time_slots.map((_, pi) => {
          const c = cs.grid[di][pi];
          return c.subject_code ? `${c.subject_code} (${c.teacher_abbr})` : "";
        })]);
      });
      XLSX.utils.book_append_sheet(wb, XLSX.utils.aoa_to_sheet(rows), cs.class_name.replace("/", "-").slice(0, 31));
    });
    XLSX.writeFile(wb, "ders_programlari.xlsx");
  };
  document.getElementById("btnExportJson").onclick = () => {
    const blob = new Blob([JSON.stringify(cfg, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.download = "ders_programi.json";
    a.href = URL.createObjectURL(blob);
    a.click();
  };
  document.getElementById("fileJson").onchange = e => {
    const f = e.target.files[0];
    if (!f) return;
    const reader = new FileReader();
    reader.onload = ev => { cfg = JSON.parse(ev.target.result); saveLocal(); renderSingle(); renderMulti(); };
    reader.readAsText(f);
  };
});
