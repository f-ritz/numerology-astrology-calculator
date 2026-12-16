"""Deterministic plain-text / CSV / JSON / printable PDF exports."""
import csv
import json
import textwrap
from pathlib import Path
from .engine import serialize, STEMS, ELEMENTS

def write_json(path, data):
    Path(path).write_text(json.dumps(serialize(data),ensure_ascii=False,indent=2),encoding="utf-8")

def write_csv(path, headers, rows):
    with open(path,"w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f); w.writerow(headers); w.writerows(rows)

def write_pdf(path,title,sections):
    # Courier is standard PDF font; use transliterations rather than unsupported CJK.
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    c=canvas.Canvas(str(path),pagesize=letter)
    c.setTitle(title)
    w,h=letter
    page=0
    def clean(s):
        return str(s).replace("—","-").replace("–","-").replace("°"," deg").encode("ascii","replace").decode()
    def header():
        nonlocal page
        page+=1
        c.setLineWidth(.7); c.rect(32,32,w-64,h-64); c.rect(36,36,w-72,h-72)
        c.setFont("Courier-Bold",12); c.drawString(48,h-57,"CHINESE ASTROLOGY CALCULATOR")
        c.setFont("Courier",9); c.drawString(48,h-73,clean(title)[:85])
        c.drawString(48,45,f"CALCULATION RECORD | PAGE {page:03d}")
        return h-94
    y=header()
    for heading,lines in sections:
        if y<90: c.showPage(); y=header()
        c.setFont("Courier-Bold",10); c.drawString(48,y,clean(heading)[:85]); y-=15
        for line in lines:
            for fragment in textwrap.wrap(clean(line),width=92,replace_whitespace=False) or [""]:
                if y<65: c.showPage(); y=header()
                c.setFont("Courier",9); c.drawString(48,y,fragment); y-=12
        y-=10
    c.save()

def natal_sections(c):
    s=c["settings"]
    lines=[f"Local: {c['local'].isoformat()} | UTC: {c['utc'].isoformat()}",
           f"Calculation clock: {c['clock'].isoformat()} | Longitude: {c['longitude']}",
           f"Year: {s.year_boundary} | Day: {s.day_boundary} | Solar time: {s.solar_time}",
           f"Day master: {STEMS[c['day_master']]} ({ELEMENTS[c['day_master']//2]})"]
    ps=[]
    for k,p in c["pillars"].items():
        d=p.data(c["day_master"])
        ps.append(f"{k}: {p.label} | {d['ten_god']}")
        ps.append("  Hidden: "+", ".join(h["stem"]+" / "+h["ten_god"] for h in d["hidden"]))
    return [("INPUT AND CONVENTIONS",lines),("FOUR PILLARS",ps),
            ("FIVE ELEMENTS (WEIGHTED HEURISTIC)",[f"{k}: {v:.2f}%" for k,v in c["elements"].items()]),
            ("DAY MASTER SUPPORT (HEURISTIC)",[f"{k}: {v}" for k,v in c["strength"].items()]),
            ("NATAL INTERACTIONS",[f"{r['type']}: {r['positions']}" for r in c["interactions"]] or ["None under selected rules"]),
            ("BOUNDARIES AND NOTES",[f"Previous Jie: {c['prev_jie'][1]} {c['prev_jie'][0].isoformat()}",
                                     f"Next Jie: {c['next_jie'][1]} {c['next_jie'][0].isoformat()}"]+c["warnings"])]
