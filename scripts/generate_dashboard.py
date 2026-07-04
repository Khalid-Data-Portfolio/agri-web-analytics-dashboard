from __future__ import annotations

import csv
import json
import math
import random
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DASHBOARD_DIR = ROOT / "dashboard"

random.seed(20260615)

PAGES = [
    ("/", "الرئيسية", 1.0),
    ("/plants-crops", "المحاصيل والنباتات", 0.74),
    ("/insects", "الحشرات", 0.52),
    ("/pesticides", "المبيدات", 0.49),
    ("/fertilizers", "الاسمدة", 0.43),
    ("/soil-irrigation", "التربة والري", 0.39),
    ("/plant-elements", "العناصر الغذائية", 0.34),
    ("/calendar", "التقويم الزراعي", 0.31),
    ("/program-planner", "مخطط البرنامج", 0.27),
    ("/diagnosis", "تشخيص الصور", 0.46),
]

EVENTS = [
    ("page_view", 1.00),
    ("search", 0.18),
    ("cta_click", 0.24),
    ("content_expand", 0.20),
    ("bookmark", 0.08),
    ("form_submit", 0.04),
]

CROPS = ["Tomato", "Potato", "Pepper", "Corn", "Grape", "Cotton"]
DIAGNOSES = [
    ("Healthy", 0.86),
    ("Leaf blight", 0.78),
    ("Powdery mildew", 0.81),
    ("Nutrient deficiency", 0.74),
    ("Rust", 0.76),
    ("Pest damage", 0.72),
]


def weighted_choice(items):
    total = sum(weight for _, weight in items)
    pick = random.random() * total
    upto = 0
    for value, weight in items:
        upto += weight
        if upto >= pick:
            return value
    return items[-1][0]


def generate_events(days: int = 45):
    start = date.today() - timedelta(days=days - 1)
    rows = []
    diagnosis_rows = []
    user_pool = [f"anon_{i:04d}" for i in range(1, 1251)]

    for day_index in range(days):
        current = start + timedelta(days=day_index)
        weekday_factor = 0.82 if current.weekday() in (4, 5) else 1.0
        campaign_factor = 1.28 if day_index >= days - 14 else 1.0
        seasonal_wave = 1 + 0.12 * math.sin(day_index / 5)
        daily_sessions = int(random.gauss(360, 42) * weekday_factor * campaign_factor * seasonal_wave)

        for session_num in range(max(170, daily_sessions)):
            user_id = random.choice(user_pool)
            session_id = f"{current:%Y%m%d}_{session_num:05d}_{random.randint(10, 99)}"
            pages_in_session = random.randint(1, 4)

            for _ in range(pages_in_session):
                page_path = weighted_choice([(path, weight) for path, _, weight in PAGES])
                page_name = next(name for path, name, _ in PAGES if path == page_path)
                rows.append(
                    {
                        "date": current.isoformat(),
                        "anonymous_user_id": user_id,
                        "session_id": session_id,
                        "page_path": page_path,
                        "page_name": page_name,
                        "event_name": "page_view",
                        "event_count": 1,
                    }
                )

                for event_name, probability in EVENTS[1:]:
                    adjusted_probability = probability
                    if page_path == "/diagnosis":
                        adjusted_probability *= 1.55
                    if random.random() < adjusted_probability:
                        rows.append(
                            {
                                "date": current.isoformat(),
                                "anonymous_user_id": user_id,
                                "session_id": session_id,
                                "page_path": page_path,
                                "page_name": page_name,
                                "event_name": event_name,
                                "event_count": 1,
                            }
                        )

                if page_path == "/diagnosis" and random.random() < 0.62:
                    crop = random.choice(CROPS)
                    diagnosis, base_confidence = weighted_choice(DIAGNOSES), None
                    base_confidence = dict(DIAGNOSES)[diagnosis]
                    confidence = max(0.42, min(0.98, random.gauss(base_confidence, 0.09)))
                    status = "successful" if confidence >= 0.70 and random.random() > 0.08 else "needs_review"
                    image_id = f"img_{len(diagnosis_rows) + 1:06d}"
                    diagnosis_rows.append(
                        {
                            "date": current.isoformat(),
                            "image_id": image_id,
                            "anonymous_user_id": user_id,
                            "crop_type": crop,
                            "predicted_diagnosis": diagnosis,
                            "confidence": round(confidence, 3),
                            "diagnosis_status": status,
                        }
                    )
                    rows.append(
                        {
                            "date": current.isoformat(),
                            "anonymous_user_id": user_id,
                            "session_id": session_id,
                            "page_path": "/diagnosis",
                            "page_name": "تشخيص الصور",
                            "event_name": "image_upload",
                            "event_count": 1,
                        }
                    )
                    rows.append(
                        {
                            "date": current.isoformat(),
                            "anonymous_user_id": user_id,
                            "session_id": session_id,
                            "page_path": "/diagnosis",
                            "page_name": "تشخيص الصور",
                            "event_name": "diagnosis_result",
                            "event_count": 1,
                        }
                    )

    return rows, diagnosis_rows


def write_csv(path: Path, rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def build_summary(events: list[dict], diagnoses: list[dict]):
    page_stats = defaultdict(lambda: {"visits": 0, "interactions": 0, "users": set(), "sessions": set()})
    page_daily = defaultdict(lambda: {"visits": 0, "interactions": 0, "users": set(), "sessions": set()})
    trend = defaultdict(lambda: {"visits": 0, "interactions": 0, "users": set(), "diagnoses": 0, "successful": 0})
    event_mix = Counter()
    event_daily = Counter()
    diagnosis_crop_daily = defaultdict(lambda: {"diagnoses": 0, "successful": 0})

    for row in events:
        count = int(row["event_count"])
        day = row["date"]
        page_name = row["page_name"]
        page = page_stats[page_name]
        page["users"].add(row["anonymous_user_id"])
        page["sessions"].add(row["session_id"])
        daily_page = page_daily[(day, page_name)]
        daily_page["users"].add(row["anonymous_user_id"])
        daily_page["sessions"].add(row["session_id"])
        trend[day]["users"].add(row["anonymous_user_id"])
        if row["event_name"] == "page_view":
            page["visits"] += count
            daily_page["visits"] += count
            trend[day]["visits"] += count
        else:
            page["interactions"] += count
            daily_page["interactions"] += count
            trend[day]["interactions"] += count
            event_mix[row["event_name"]] += count
            event_daily[(day, row["event_name"])] += count

    for row in diagnoses:
        trend[row["date"]]["diagnoses"] += 1
        crop_day = diagnosis_crop_daily[(row["date"], row["crop_type"])]
        crop_day["diagnoses"] += 1
        if row["diagnosis_status"] == "successful":
            trend[row["date"]]["successful"] += 1
            crop_day["successful"] += 1

    total_visits = sum(p["visits"] for p in page_stats.values())
    total_interactions = sum(p["interactions"] for p in page_stats.values())
    users = len({row["anonymous_user_id"] for row in events})
    success_count = sum(1 for row in diagnoses if row["diagnosis_status"] == "successful")
    diagnosis_success_rate = success_count / len(diagnoses) if diagnoses else 0

    return {
        "generated_at": date.today().isoformat(),
        "source_note": "Synthetic privacy-safe web analytics modeled after public GA4-style event data. No client records, IP addresses, emails, or real images are included.",
        "metrics": {
            "visits": total_visits,
            "interactions": total_interactions,
            "users": users,
            "diagnoses": len(diagnoses),
            "diagnosis_success_rate": diagnosis_success_rate,
        },
        "pages": [
            {
                "page_name": name,
                "visits": values["visits"],
                "interactions": values["interactions"],
                "users": len(values["users"]),
                "sessions": len(values["sessions"]),
                "interaction_rate": values["interactions"] / values["visits"] if values["visits"] else 0,
            }
            for name, values in sorted(page_stats.items(), key=lambda item: item[1]["visits"], reverse=True)
        ],
        "page_daily": [
            {
                "date": day,
                "page_name": page_name,
                "visits": values["visits"],
                "interactions": values["interactions"],
                "users": len(values["users"]),
                "sessions": len(values["sessions"]),
            }
            for (day, page_name), values in sorted(page_daily.items())
        ],
        "trend": [
            {
                "date": day,
                "visits": values["visits"],
                "interactions": values["interactions"],
                "users": len(values["users"]),
                "diagnoses": values["diagnoses"],
                "success_rate": values["successful"] / values["diagnoses"] if values["diagnoses"] else 0,
            }
            for day, values in sorted(trend.items())
        ],
        "event_mix": [{"event_name": name, "count": count} for name, count in event_mix.most_common()],
        "event_daily": [
            {"date": day, "event_name": event_name, "count": count}
            for (day, event_name), count in sorted(event_daily.items())
        ],
        "diagnosis_by_crop": [
            {
                "crop_type": crop,
                "diagnoses": count,
                "successful": sum(
                    1 for row in diagnoses if row["crop_type"] == crop and row["diagnosis_status"] == "successful"
                ),
            }
            for crop, count in Counter(row["crop_type"] for row in diagnoses).most_common()
        ],
        "diagnosis_crop_daily": [
            {
                "date": day,
                "crop_type": crop,
                "diagnoses": values["diagnoses"],
                "successful": values["successful"],
            }
            for (day, crop), values in sorted(diagnosis_crop_daily.items())
        ],
    }


def render_html(summary: dict) -> str:
    payload = json.dumps(summary, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>لوحة تحليلات الموقع الزراعي</title>
  <style>
    :root {{
      --bg: #f6f7f4;
      --panel: #ffffff;
      --ink: #1b2420;
      --muted: #65716b;
      --line: #dfe5df;
      --green: #177a55;
      --blue: #2867b2;
      --amber: #b06a00;
      --red: #b94141;
      --shadow: 0 18px 45px rgba(31, 46, 38, .09);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", Tahoma, Arial, sans-serif;
      background: var(--bg);
      color: var(--ink);
    }}
    header {{
      padding: 26px 32px 20px;
      background: #10291f;
      color: #fff;
    }}
    .shell {{ max-width: 1240px; margin: 0 auto; }}
    .topline {{ display: flex; align-items: flex-start; justify-content: space-between; gap: 18px; flex-wrap: wrap; }}
    h1 {{ margin: 0 0 8px; font-size: clamp(26px, 3vw, 42px); line-height: 1.12; letter-spacing: 0; }}
    .subtitle {{ margin: 0; color: #c9d9d1; max-width: 760px; line-height: 1.7; }}
    .badge {{
      border: 1px solid rgba(255,255,255,.25);
      border-radius: 8px;
      padding: 10px 12px;
      color: #d9ebe3;
      white-space: nowrap;
      font-size: 13px;
    }}
    main {{ padding: 24px 32px 36px; }}
    .filters {{
      display: grid;
      grid-template-columns: 1.2fr 1fr 1fr;
      gap: 12px;
      margin-bottom: 16px;
    }}
    label {{ font-size: 13px; color: var(--muted); display: grid; gap: 6px; }}
    select, input {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      padding: 11px 12px;
      color: var(--ink);
      font: inherit;
    }}
    .kpis {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
      margin: 18px 0;
    }}
    .kpi {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 18px;
      box-shadow: var(--shadow);
      min-height: 126px;
    }}
    .kpi span {{ display: block; color: var(--muted); font-size: 13px; margin-bottom: 10px; }}
    .kpi strong {{ display: block; font-size: clamp(25px, 3vw, 38px); letter-spacing: 0; }}
    .kpi small {{ display: block; color: var(--muted); margin-top: 10px; line-height: 1.5; }}
    .grid {{
      display: grid;
      grid-template-columns: 1.25fr .75fr;
      gap: 16px;
      align-items: start;
    }}
    section {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: var(--shadow);
      padding: 18px;
      min-width: 0;
    }}
    .section-title {{
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 14px;
    }}
    h2 {{ margin: 0; font-size: 18px; letter-spacing: 0; }}
    .hint {{ color: var(--muted); font-size: 12px; }}
    canvas {{ width: 100%; height: 310px; display: block; }}
    .wide {{ grid-column: 1 / -1; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
    th, td {{ padding: 12px 10px; border-bottom: 1px solid var(--line); text-align: right; }}
    th {{ color: var(--muted); font-weight: 600; font-size: 12px; }}
    tr:last-child td {{ border-bottom: 0; }}
    .bar-cell {{ min-width: 120px; }}
    .mini-bar {{ height: 8px; background: #edf1ee; border-radius: 999px; overflow: hidden; }}
    .mini-bar i {{ display: block; height: 100%; background: var(--green); border-radius: inherit; }}
    .notes {{
      margin-top: 16px;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.7;
    }}
    @media (max-width: 880px) {{
      header, main {{ padding-inline: 18px; }}
      .filters, .grid, .kpis {{ grid-template-columns: 1fr; }}
      .badge {{ white-space: normal; }}
      canvas {{ height: 260px; }}
    }}
  </style>
</head>
<body>
  <header>
    <div class="shell topline">
      <div>
        <h1>لوحة تحليلات الموقع الزراعي</h1>
        <p class="subtitle">نموذج احترافي آمن يقيس الزيارات، التفاعلات، المستخدمين، ونسبة نجاح تشخيص الصور دون استخدام بيانات العميل أو أسرار المشروع.</p>
      </div>
      <div class="badge" id="freshness"></div>
    </div>
  </header>
  <main>
    <div class="shell">
      <div class="filters">
        <label>الصفحة
          <select id="pageFilter"><option value="all">كل الصفحات</option></select>
        </label>
        <label>من تاريخ
          <input id="fromDate" type="date">
        </label>
        <label>الى تاريخ
          <input id="toDate" type="date">
        </label>
      </div>

      <div class="kpis">
        <div class="kpi"><span>اجمالي الزيارات</span><strong id="kpiVisits"></strong><small>Page views خلال الفترة المحددة</small></div>
        <div class="kpi"><span>اجمالي التفاعلات</span><strong id="kpiInteractions"></strong><small>نقرات، بحث، حفظ، رفع صور، ونتائج تشخيص</small></div>
        <div class="kpi"><span>المستخدمون الفريدون</span><strong id="kpiUsers"></strong><small>معرفات مجهولة وليست بيانات شخصية</small></div>
        <div class="kpi"><span>نجاح تشخيص الصور</span><strong id="kpiSuccess"></strong><small id="kpiSuccessNote"></small></div>
      </div>

      <div class="grid">
        <section>
          <div class="section-title"><h2>اتجاه الزيارات والتفاعلات</h2><span class="hint">يومي</span></div>
          <canvas id="trendChart" width="900" height="360"></canvas>
        </section>
        <section>
          <div class="section-title"><h2>توزيع التفاعلات</h2><span class="hint">حسب نوع الحدث</span></div>
          <canvas id="eventChart" width="520" height="360"></canvas>
        </section>
        <section class="wide">
          <div class="section-title"><h2>اداء الصفحات</h2><span class="hint">مرتبة حسب الزيارات</span></div>
          <table>
            <thead>
              <tr>
                <th>الصفحة</th>
                <th>الزيارات</th>
                <th>التفاعلات</th>
                <th>المستخدمون</th>
                <th>معدل التفاعل</th>
                <th></th>
              </tr>
            </thead>
            <tbody id="pageRows"></tbody>
          </table>
        </section>
        <section class="wide">
          <div class="section-title"><h2>تشخيص الصور حسب المحصول</h2><span class="hint">النجاح = تشخيص بثقة كافية ولا يحتاج مراجعة</span></div>
          <canvas id="diagnosisChart" width="900" height="330"></canvas>
        </section>
      </div>
      <p class="notes" id="sourceNote"></p>
    </div>
  </main>
  <script>
    const summary = {payload};
    const fmt = new Intl.NumberFormat('ar-EG');
    const pct = (value) => `${{Math.round(value * 1000) / 10}}%`;
    const colors = ['#177a55', '#2867b2', '#b06a00', '#7c4d9e', '#b94141', '#4b7f83'];

    const pageFilter = document.getElementById('pageFilter');
    const fromDate = document.getElementById('fromDate');
    const toDate = document.getElementById('toDate');
    const allDates = summary.trend.map(d => d.date);

    document.getElementById('freshness').textContent = `تم التوليد: ${{summary.generated_at}}`;
    document.getElementById('sourceNote').textContent = summary.source_note;
    summary.pages.forEach(page => {{
      const option = document.createElement('option');
      option.value = page.page_name;
      option.textContent = page.page_name;
      pageFilter.appendChild(option);
    }});
    fromDate.value = allDates[0];
    toDate.value = allDates[allDates.length - 1];

    function inRange(row) {{
      return row.date >= fromDate.value && row.date <= toDate.value;
    }}

    function drawAxes(ctx, width, height, padding) {{
      ctx.strokeStyle = '#dfe5df';
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(padding, padding);
      ctx.lineTo(padding, height - padding);
      ctx.lineTo(width - padding, height - padding);
      ctx.stroke();
    }}

    function lineChart(canvas, rows) {{
      const ctx = canvas.getContext('2d');
      const width = canvas.width;
      const height = canvas.height;
      const p = 42;
      ctx.clearRect(0, 0, width, height);
      drawAxes(ctx, width, height, p);
      const maxValue = Math.max(...rows.flatMap(r => [r.visits, r.interactions]), 1);
      const x = (i) => p + (i * (width - p * 2)) / Math.max(rows.length - 1, 1);
      const y = (v) => height - p - (v / maxValue) * (height - p * 2);
      [['visits', '#177a55'], ['interactions', '#2867b2']].forEach(([key, color]) => {{
        ctx.beginPath();
        rows.forEach((row, i) => {{
          const px = x(i);
          const py = y(row[key]);
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }});
        ctx.strokeStyle = color;
        ctx.lineWidth = 3;
        ctx.stroke();
      }});
      ctx.fillStyle = '#65716b';
      ctx.font = '13px Segoe UI';
      ctx.fillText('زيارات', width - 104, 24);
      ctx.fillStyle = '#177a55';
      ctx.fillRect(width - 126, 15, 14, 5);
      ctx.fillStyle = '#65716b';
      ctx.fillText('تفاعلات', width - 190, 24);
      ctx.fillStyle = '#2867b2';
      ctx.fillRect(width - 212, 15, 14, 5);
    }}

    function barChart(canvas, rows, labelKey, valueKey, stackedKey) {{
      const ctx = canvas.getContext('2d');
      const width = canvas.width;
      const height = canvas.height;
      const p = 46;
      ctx.clearRect(0, 0, width, height);
      drawAxes(ctx, width, height, p);
      const maxValue = Math.max(...rows.map(r => r[valueKey]), 1);
      const barWidth = (width - p * 2) / rows.length * 0.62;
      rows.forEach((row, i) => {{
        const x = p + i * ((width - p * 2) / rows.length) + barWidth * 0.3;
        const h = (row[valueKey] / maxValue) * (height - p * 2);
        const y = height - p - h;
        ctx.fillStyle = colors[i % colors.length];
        ctx.fillRect(x, y, barWidth, h);
        if (stackedKey) {{
          const successH = (row[stackedKey] / row[valueKey]) * h;
          ctx.fillStyle = 'rgba(255,255,255,.55)';
          ctx.fillRect(x, y, barWidth, h - successH);
        }}
        ctx.save();
        ctx.translate(x + barWidth / 2, height - 14);
        ctx.rotate(-0.52);
        ctx.fillStyle = '#65716b';
        ctx.font = '12px Segoe UI';
        ctx.textAlign = 'right';
        ctx.fillText(row[labelKey], 0, 0);
        ctx.restore();
      }});
    }}

    function donutChart(canvas, rows) {{
      const ctx = canvas.getContext('2d');
      const width = canvas.width;
      const height = canvas.height;
      const cx = width / 2;
      const cy = height / 2 - 16;
      const radius = Math.min(width, height) * 0.31;
      const total = rows.reduce((sum, row) => sum + row.count, 0);
      let start = -Math.PI / 2;
      ctx.clearRect(0, 0, width, height);
      rows.forEach((row, i) => {{
        const end = start + (row.count / total) * Math.PI * 2;
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.arc(cx, cy, radius, start, end);
        ctx.closePath();
        ctx.fillStyle = colors[i % colors.length];
        ctx.fill();
        start = end;
      }});
      ctx.beginPath();
      ctx.arc(cx, cy, radius * .58, 0, Math.PI * 2);
      ctx.fillStyle = '#fff';
      ctx.fill();
      ctx.fillStyle = '#1b2420';
      ctx.font = 'bold 22px Segoe UI';
      ctx.textAlign = 'center';
      ctx.fillText(fmt.format(total), cx, cy + 7);
      ctx.font = '12px Segoe UI';
      ctx.fillStyle = '#65716b';
      ctx.fillText('تفاعل', cx, cy + 27);
      ctx.textAlign = 'right';
      rows.slice(0, 5).forEach((row, i) => {{
        ctx.fillStyle = colors[i % colors.length];
        ctx.fillRect(width - 28, height - 88 + i * 18, 10, 10);
        ctx.fillStyle = '#65716b';
        ctx.fillText(`${{row.event_name}}: ${{fmt.format(row.count)}}`, width - 34, height - 79 + i * 18);
      }});
    }}

    function update() {{
      const selectedPage = pageFilter.value;
      const pageRowsRaw = summary.page_daily.filter(row =>
        inRange(row) && (selectedPage === 'all' || row.page_name === selectedPage)
      );
      const pageMap = new Map();
      pageRowsRaw.forEach(row => {{
        if (!pageMap.has(row.page_name)) {{
          pageMap.set(row.page_name, {{ page_name: row.page_name, visits: 0, interactions: 0, users: 0, sessions: 0 }});
        }}
        const page = pageMap.get(row.page_name);
        page.visits += row.visits;
        page.interactions += row.interactions;
        page.users += row.users;
        page.sessions += row.sessions;
      }});

      const pages = Array.from(pageMap.values())
        .map(page => ({{ ...page, interaction_rate: page.visits ? page.interactions / page.visits : 0 }}))
        .sort((a, b) => b.visits - a.visits);
      const trendRows = summary.trend.filter(inRange);
      const eventMap = new Map();
      summary.event_daily.filter(inRange).forEach(row => {{
        eventMap.set(row.event_name, (eventMap.get(row.event_name) || 0) + row.count);
      }});
      const eventRows = Array.from(eventMap.entries()).map(([event_name, count]) => ({{ event_name, count }})).sort((a, b) => b.count - a.count);
      const cropMap = new Map();
      summary.diagnosis_crop_daily.filter(row => inRange(row) && (selectedPage === 'all' || selectedPage === 'تشخيص الصور')).forEach(row => {{
        if (!cropMap.has(row.crop_type)) cropMap.set(row.crop_type, {{ crop_type: row.crop_type, diagnoses: 0, successful: 0 }});
        const crop = cropMap.get(row.crop_type);
        crop.diagnoses += row.diagnoses;
        crop.successful += row.successful;
      }});
      const cropRows = Array.from(cropMap.values()).sort((a, b) => b.diagnoses - a.diagnoses);
      const totals = pages.reduce((acc, page) => {{
        acc.visits += page.visits;
        acc.interactions += page.interactions;
        acc.users += page.users;
        return acc;
      }}, {{ visits: 0, interactions: 0, users: 0 }});
      const diagnosisTotals = cropRows.reduce((acc, crop) => {{
        acc.diagnoses += crop.diagnoses;
        acc.successful += crop.successful;
        return acc;
      }}, {{ diagnoses: 0, successful: 0 }});
      const successRate = diagnosisTotals.diagnoses ? diagnosisTotals.successful / diagnosisTotals.diagnoses : 0;
      const isFullRange = fromDate.value === allDates[0] && toDate.value === allDates[allDates.length - 1];
      const exactPage = summary.pages.find(page => page.page_name === selectedPage);
      const displayedUsers = isFullRange && selectedPage === 'all'
        ? summary.metrics.users
        : isFullRange && exactPage
          ? exactPage.users
          : selectedPage === 'all'
            ? trendRows.reduce((sum, row) => sum + row.users, 0)
            : totals.users;

      document.getElementById('kpiVisits').textContent = fmt.format(totals.visits);
      document.getElementById('kpiInteractions').textContent = fmt.format(totals.interactions);
      document.getElementById('kpiUsers').textContent = fmt.format(displayedUsers);
      document.getElementById('kpiSuccess').textContent = diagnosisTotals.diagnoses ? pct(successRate) : 'لا يوجد';
      document.getElementById('kpiSuccessNote').textContent = `${{fmt.format(diagnosisTotals.diagnoses)}} صورة تشخيص ضمن الفلتر`;

      lineChart(document.getElementById('trendChart'), trendRows.length ? trendRows : [{{ visits: 0, interactions: 0 }}]);
      donutChart(document.getElementById('eventChart'), eventRows.length ? eventRows : [{{ event_name: 'لا يوجد', count: 1 }}]);
      barChart(document.getElementById('diagnosisChart'), cropRows.length ? cropRows : [{{ crop_type: 'لا يوجد', diagnoses: 0, successful: 0 }}], 'crop_type', 'diagnoses', 'successful');

      const maxVisits = Math.max(...pages.map(page => page.visits), 1);
      document.getElementById('pageRows').innerHTML = pages.map(page => `
        <tr>
          <td><strong>${{page.page_name}}</strong></td>
          <td>${{fmt.format(page.visits)}}</td>
          <td>${{fmt.format(page.interactions)}}</td>
          <td>${{fmt.format(page.users)}}</td>
          <td>${{pct(page.interaction_rate)}}</td>
          <td class="bar-cell"><div class="mini-bar"><i style="width:${{(page.visits / maxVisits) * 100}}%"></i></div></td>
        </tr>
      `).join('');
    }}

    [pageFilter, fromDate, toDate].forEach(el => el.addEventListener('change', update));
    update();
  </script>
</body>
</html>
"""


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    events, diagnoses = generate_events()
    write_csv(DATA_DIR / "web_events_synthetic.csv", events)
    write_csv(DATA_DIR / "image_diagnosis_synthetic.csv", diagnoses)
    summary = build_summary(events, diagnoses)
    (DATA_DIR / "dashboard_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (DASHBOARD_DIR / "index.html").write_text(render_html(summary), encoding="utf-8")
    print(json.dumps(summary["metrics"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
