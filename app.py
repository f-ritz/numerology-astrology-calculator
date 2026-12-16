"""Native Windows-style offline BaZi workbench (Tk/ttk)."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import date, time, timedelta, datetime
from pathlib import Path
import json
import threading
import queue
from bazi.engine import *
from bazi.reports import *
from bazi import __version__

class Inputs(ttk.LabelFrame):
    def __init__(self,parent,title,default="2000-01-07"):
        super().__init__(parent,text=title,padding=7)
        self.date=tk.StringVar(value=default); self.time=tk.StringVar(value="12:00")
        self.zone=tk.StringVar(value="Asia/Shanghai"); self.lon=tk.StringVar(value="116.4074")
        self.unknown=tk.BooleanVar(value=False)
        for i,(label,var,width) in enumerate((("Date (YYYY-MM-DD)",self.date,12),("Time (HH:MM)",self.time,7),
                                               ("IANA zone or offset",self.zone,21),("Longitude E+",self.lon,10))):
            ttk.Label(self,text=label).grid(row=0,column=i,sticky="w",padx=3)
            ttk.Entry(self,textvariable=var,width=width).grid(row=1,column=i,sticky="ew",padx=3)
        ttk.Checkbutton(self,text="Unknown time",variable=self.unknown).grid(row=1,column=4,padx=6)
    def get(self,settings,rules):
        return chart(date.fromisoformat(self.date.get()),None if self.unknown.get() else time.fromisoformat(self.time.get()),
                     self.zone.get().strip(),float(self.lon.get()) if self.lon.get().strip() else None,settings,rules)

class Grid(ttk.Frame):
    def __init__(self,parent,columns,widths=None):
        super().__init__(parent)
        self.headers=columns
        self.tree=ttk.Treeview(self,columns=list(range(len(columns))),show="headings",selectmode="browse")
        for i,n in enumerate(columns):
            self.tree.heading(i,text=n)
            self.tree.column(i,width=widths[i] if widths else 140,minwidth=70,stretch=True)
        y=ttk.Scrollbar(self,orient="vertical",command=self.tree.yview)
        x=ttk.Scrollbar(self,orient="horizontal",command=self.tree.xview)
        self.tree.configure(yscrollcommand=y.set,xscrollcommand=x.set)
        self.tree.grid(row=0,column=0,sticky="nsew"); y.grid(row=0,column=1,sticky="ns"); x.grid(row=1,column=0,sticky="ew")
        self.rowconfigure(0,weight=1); self.columnconfigure(0,weight=1)
        self.rows=[]
    def fill(self,rows):
        self.rows=list(rows); self.tree.delete(*self.tree.get_children())
        for row in self.rows: self.tree.insert("","end",values=row)

class App:
    def __init__(self,root):
        self.root=root; root.title(f"Chinese Astrology Calculator | {__version__}")
        root.geometry("1240x830"); root.minsize(900,660)
        style=ttk.Style()
        if "vista" in style.theme_names(): style.theme_use("vista")
        style.configure("Treeview",rowheight=25)
        self.rules=copy.deepcopy(DEFAULT_RULES)
        self.data=None; self.exports={}; self.busy=False; self.q=queue.Queue()
        self.settings_year=tk.StringVar(value="Li Chun"); self.settings_day=tk.StringVar(value="Midnight")
        self.solar=tk.BooleanVar(); self.fold=tk.StringVar(value="0")
        self.status=tk.StringVar(value="Ready | all computations local")
        menu=tk.Menu(root); fm=tk.Menu(menu,tearoff=False)
        fm.add_command(label="Save input profile...",command=lambda:self.guard(self.save_profile))
        fm.add_command(label="Open input profile...",command=lambda:self.guard(self.load_profile))
        fm.add_separator()
        fm.add_command(label="Export active tab to JSON...",command=lambda:self.guard(lambda:self.export("json")))
        fm.add_command(label="Export active tab to CSV...",command=lambda:self.guard(lambda:self.export("csv")))
        fm.add_command(label="Export active tab to PDF...",command=lambda:self.guard(lambda:self.export("pdf")))
        fm.add_separator(); fm.add_command(label="Exit",command=root.destroy)
        menu.add_cascade(label="File",menu=fm)
        hm=tk.Menu(menu,tearoff=False); hm.add_command(label="About",command=lambda:messagebox.showinfo("About",
            "Chinese Astrology Calculator "+__version__+"\nOffline Four Pillars workbench.\nCalendar computations are deterministic. Interpretive scores are configurable heuristics, not validated predictions."))
        menu.add_cascade(label="Help",menu=hm); root.config(menu=menu)
        top=ttk.Frame(root,padding=8); top.pack(fill="x")
        self.a=Inputs(top,"Primary chart"); self.a.pack(side="left",fill="x",expand=True)
        ttk.Button(top,text="Calculate natal",command=lambda:self.guard(self.natal)).pack(side="right",padx=8)
        self.tabs=ttk.Notebook(root); self.tabs.pack(fill="both",expand=True,padx=8,pady=4)
        self.pages={}
        for name in ("Natal Chart","Luck Pillars","Annual Forecast","Compatibility","Electional Search","Calendar","Rules & Settings"):
            p=ttk.Frame(self.tabs,padding=8); self.tabs.add(p,text=name); self.pages[name]=p
        ttk.Label(root,textvariable=self.status,relief="sunken",anchor="w",padding=4).pack(fill="x",side="bottom")
        self.build_natal(); self.build_luck(); self.build_annual(); self.build_compat()
        self.build_elect(); self.build_calendar(); self.build_rules()
        self.guard(self.natal)
        self.root.after(100,self.poll)

    def settings(self):
        return Settings(self.settings_year.get(),self.settings_day.get(),self.solar.get(),int(self.fold.get()))
    def primary(self):
        return self.a.get(self.settings(),self.rules)
    def guard(self,fn):
        try:
            if self.busy: raise ValueError("An electional search is running.")
            fn()
        except Exception as e: messagebox.showerror("Calculation error",str(e))
    def register(self,tab,data,headers,rows,sections):
        self.exports[tab]=(data,headers,list(rows),sections)
    def export(self,fmt):
        tab=self.tabs.tab(self.tabs.select(),"text")
        if tab not in self.exports: raise ValueError("Calculate this tab before exporting.")
        d,h,r,s=self.exports[tab]
        p=filedialog.asksaveasfilename(defaultextension="."+fmt,filetypes=[(fmt.upper(),"*."+fmt)])
        if not p:return
        if fmt=="json":write_json(p,d)
        elif fmt=="csv":write_csv(p,h,r)
        else:write_pdf(p,tab,s)
        self.status.set("Exported "+Path(p).name)
    def save_profile(self):
        p=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON","*.json")])
        if not p:return
        def fields(x):return {"date":x.date.get(),"time":x.time.get(),"zone":x.zone.get(),"lon":x.lon.get(),"unknown":x.unknown.get()}
        write_json(p,{"primary":fields(self.a),"secondary":fields(self.b),"settings":self.settings(),"rules":self.rules})
    def load_profile(self):
        p=filedialog.askopenfilename(filetypes=[("JSON","*.json")])
        if not p:return
        d=json.loads(Path(p).read_text(encoding="utf-8")); s=Settings(**d["settings"]); validate_settings(s)
        r=validate_rules(d["rules"])
        for x,k in ((self.a,"primary"),(self.b,"secondary")):
            if k in d:
                for field in ("date","time","zone","lon","unknown"):getattr(x,field).set(d[k][field])
        self.settings_year.set(s.year_boundary);self.settings_day.set(s.day_boundary);self.solar.set(s.solar_time);self.fold.set(str(s.fold))
        self.rules=r;self.show_rules();self.natal()
    def build_natal(self):
        p=self.pages["Natal Chart"]
        self.pillars=ttk.Frame(p); self.pillars.pack(fill="x")
        self.summary=tk.StringVar();ttk.Label(p,textvariable=self.summary,wraplength=1100,justify="left").pack(fill="x",pady=8)
        ef=ttk.LabelFrame(p,text="Five elements / weighted hidden stems (heuristic)",padding=6);ef.pack(fill="x")
        self.bars={}
        for i,e in enumerate(ELEMENTS):
            ttk.Label(ef,text=e).grid(row=i,column=0,sticky="w")
            v=tk.DoubleVar();t=tk.StringVar();ttk.Progressbar(ef,variable=v,maximum=100).grid(row=i,column=1,sticky="ew",padx=8)
            ttk.Label(ef,textvariable=t,width=10).grid(row=i,column=2);self.bars[e]=(v,t)
        ef.columnconfigure(1,weight=1)
        self.natal_grid=Grid(p,("Interaction","Positions","Rule weight"),[210,370,90]);self.natal_grid.pack(fill="both",expand=True,pady=7)
    def natal(self):
        c=self.primary(); self.data=c
        for x in self.pillars.winfo_children():x.destroy()
        for i,k in enumerate(("Hour","Day","Month","Year")):
            f=ttk.LabelFrame(self.pillars,text=k+(" | Day Master" if k=="Day" else ""),padding=10)
            f.grid(row=0,column=i,sticky="nsew",padx=3);self.pillars.columnconfigure(i,weight=1)
            if k not in c["pillars"]:ttk.Label(f,text="Unknown").pack();continue
            p=c["pillars"][k];d=p.data(c["day_master"])
            ttk.Label(f,text=p.glyph,font=("Microsoft YaHei UI",26)).pack()
            ttk.Label(f,text=p.label,wraplength=210).pack()
            ttk.Label(f,text=d["ten_god"]).pack()
            ttk.Separator(f).pack(fill="x",pady=5)
            for h in d["hidden"]:ttk.Label(f,text=h["glyph"]+" "+h["stem"]+" | "+h["ten_god"]).pack()
        for e,v in c["elements"].items():self.bars[e][0].set(v);self.bars[e][1].set(f"{v:.2f}%")
        self.summary.set(f"UTC {c['utc'].isoformat()} | Clock {c['clock'].isoformat()} | Day master {STEMS[c['day_master']]} | Support index {c['strength']['index']:.1f} ({c['strength']['classification']}; heuristic)\n"
                         +" | ".join(c["warnings"] or ["No boundary warnings generated."]))
        self.natal_grid.fill((r["type"],r["positions"],r["weight"]) for r in c["interactions"])
        rows=[]
        for k,p in c["pillars"].items():
            d=p.data(c["day_master"]);rows.append((k,p.label,p.glyph,d["ten_god"],"; ".join(h["stem"]+" "+h["ten_god"] for h in d["hidden"])))
        self.register("Natal Chart",c,("Pillar","Label","Glyphs","Ten God","Hidden Stems"),rows,natal_sections(c))
        self.status.set("Natal chart calculated | "+self.a.date.get())
    def controls(self,p):
        f=ttk.Frame(p);f.pack(fill="x",pady=(0,6));return f
    def entry(self,f,label,var,width=12):
        ttk.Label(f,text=label).pack(side="left",padx=(4,2));ttk.Entry(f,textvariable=var,width=width).pack(side="left",padx=3)
    def button(self,f,text,fn):ttk.Button(f,text=text,command=lambda:self.guard(fn)).pack(side="left",padx=6)
    def build_luck(self):
        p=self.pages["Luck Pillars"];f=self.controls(p)
        self.direction=tk.StringVar(value="Forward");self.luck_count=tk.StringVar(value="12")
        ttk.Label(f,text="Direction").pack(side="left")
        ttk.Combobox(f,textvariable=self.direction,state="readonly",values=("Forward","Backward","Male traditional","Female traditional"),width=19).pack(side="left")
        self.entry(f,"Count",self.luck_count,5);self.button(f,"Calculate",self.luck)
        self.luck_summary=tk.StringVar();ttk.Label(p,textvariable=self.luck_summary,wraplength=1050).pack(fill="x",pady=5)
        self.luck_grid=Grid(p,("Cycle","Start age","Approximate start","Pillar","Ten God","Natal interactions"),[70,90,120,210,130,360]);self.luck_grid.pack(fill="both",expand=True)
    def luck(self):
        c=self.primary();r=luck_pillars(c,self.direction.get(),int(self.luck_count.get()))
        rows=[]
        for x in r["rows"]:
            hits=interactions(c["pillars"],{"Luck":x["pillar"]},self.rules)
            x["interactions"]=hits
            rows.append((x["number"],x["age"],x["start"],x["pillar"].label,x["ten_god"],self.hittext(hits)))
        self.luck_summary.set(f"{r['direction']} | {r['days_to_jie']:.5f} days to {r['edge']} | Start age {r['start_age']:.4f} (3 days = 1 year; approximate Gregorian conversion)")
        self.luck_grid.fill(rows);self.register("Luck Pillars",r,self.luck_grid.headers,rows,[("LUCK PILLARS",[self.luck_summary.get()]+[" | ".join(map(str,x)) for x in rows])])
    @staticmethod
    def hittext(hits):return "; ".join(x["type"]+" ("+x["positions"]+")" for x in hits)
    def build_annual(self):
        p=self.pages["Annual Forecast"];f=self.controls(p)
        self.annual_start=tk.StringVar(value=str(date.today().year));self.annual_end=tk.StringVar(value=str(min(2099,date.today().year+30)))
        self.entry(f,"From",self.annual_start,6);self.entry(f,"To",self.annual_end,6);self.button(f,"Calculate",self.annual)
        ttk.Label(p,text="Rule totals are descriptive weights, not probabilities or guaranteed outcomes.").pack(anchor="w")
        self.annual_grid=Grid(p,("Year","Boundary (local)","Pillar","Ten God","Weight","Natal interactions"),[60,190,200,120,70,420]);self.annual_grid.pack(fill="both",expand=True)
    def annual(self):
        c=self.primary();d=list(annual(c,int(self.annual_start.get()),int(self.annual_end.get()),self.rules))
        rows=[(x["year"],x["boundary"],x["pillar"].label,x["ten_god"],x["score"],self.hittext(x["interactions"])) for x in d]
        self.annual_grid.fill(rows);self.register("Annual Forecast",d,self.annual_grid.headers,rows,[("ANNUAL PILLARS",[" | ".join(map(str,x)) for x in rows])])
    def build_compat(self):
        p=self.pages["Compatibility"];self.b=Inputs(p,"Secondary chart",default="2000-01-08");self.b.pack(fill="x",pady=5)
        f=self.controls(p);self.button(f,"Compare",self.compat)
        self.compat_summary=tk.StringVar();ttk.Label(p,textvariable=self.compat_summary,wraplength=1100).pack(fill="x",pady=5)
        self.compat_grid=Grid(p,("Interaction","Positions","Weight"),[210,500,90]);self.compat_grid.pack(fill="both",expand=True)
    def compat(self):
        a=self.primary();b=self.b.get(self.settings(),self.rules);hits=interactions(a["pillars"],b["pillars"],self.rules)
        total=sum(x["weight"] for x in hits)
        self.compat_summary.set("A: "+", ".join(p.label for p in a["pillars"].values())+"\nB: "+", ".join(p.label for p in b["pillars"].values())+
                                f"\nRaw rule sum: {total:g} (not a compatibility probability; counts depend on available pillars)")
        rows=[(x["type"],x["positions"],x["weight"]) for x in hits];self.compat_grid.fill(rows)
        self.register("Compatibility",{"A":a,"B":b,"interactions":hits,"score":total},self.compat_grid.headers,rows,natal_sections(a)+natal_sections(b)+[("CROSS CHART INTERACTIONS",[self.compat_summary.get()]+[" | ".join(map(str,x)) for x in rows])])
    def build_elect(self):
        p=self.pages["Electional Search"];f=self.controls(p)
        self.e_start=tk.StringVar(value=date.today().isoformat());self.e_end=tk.StringVar(value=(date.today()+timedelta(days=30)).isoformat())
        self.e_hours=tk.StringVar(value="0,2,4,6,8,10,12,14,16,18,20,22")
        self.entry(f,"From",self.e_start);self.entry(f,"To",self.e_end);self.entry(f,"Hours",self.e_hours,31);self.button(f,"Search",self.elect)
        ttk.Label(p,text="Ranks candidate local times using editable cross-chart weights. Not an event-specific auspiciousness judgment.").pack(anchor="w")
        self.elect_grid=Grid(p,("Date","Time","Rule sum","Year","Month","Day","Hour","Interactions"),[105,65,80,120,120,120,120,330]);self.elect_grid.pack(fill="both",expand=True)
    def elect(self):
        c=self.primary();s=self.settings();r=copy.deepcopy(self.rules)
        start=date.fromisoformat(self.e_start.get());end=date.fromisoformat(self.e_end.get())
        hours=tuple(dict.fromkeys(int(x.strip()) for x in self.e_hours.get().split(",")))
        tz=self.a.zone.get().strip();lon=float(self.a.lon.get()) if self.a.lon.get().strip() else None
        self.busy=True;self.status.set("Calculating electional search...")
        def run():
            try:
                d=sorted(election(c,start,end,tz,lon,s,r,hours),key=lambda x:(-x["score"],x["date"],x["time"]))
                self.q.put(("election",d))
            except Exception as e:self.q.put(("error",str(e)))
        threading.Thread(target=run,daemon=True).start()
    def poll(self):
        try:
            kind,d=self.q.get_nowait();self.busy=False
            if kind=="error":self.status.set("Search failed");messagebox.showerror("Search failed",d)
            else:
                rows=[(x["date"],x["time"],x["score"],*(x["pillars"][k].label for k in ("Year","Month","Day","Hour")),self.hittext(x["interactions"])) for x in d]
                self.elect_grid.fill(rows)
                self.register("Electional Search",d,self.elect_grid.headers,rows,[("RANKED CANDIDATES (RULE SUM)",[" | ".join(map(str,x)) for x in rows])])
                self.status.set(f"Search complete | {len(rows)} candidate times")
        except queue.Empty:pass
        self.root.after(100,self.poll)
    def build_calendar(self):
        p=self.pages["Calendar"];f=self.controls(p)
        self.cal_year=tk.StringVar(value=str(date.today().year));self.entry(f,"Year",self.cal_year,6);self.button(f,"Generate calendar",self.calendar)
        self.calendar_summary=tk.StringVar();ttk.Label(p,textvariable=self.calendar_summary).pack(anchor="w")
        self.term_grid=Grid(p,("Solar term","Type","UTC","Local"),[160,100,230,230]);self.term_grid.pack(fill="both",expand=True,pady=4)
        self.calendar_grid=Grid(p,("Date","Year pillar","Month pillar","Day pillar","Boundary notes"),[110,190,190,190,320]);self.calendar_grid.pack(fill="both",expand=True)
    def calendar(self):
        y=int(self.cal_year.get())
        if not 1900<=y<=2099:raise ValueError("Calendar range 1900–2099")
        s=self.settings();tz=self.a.zone.get().strip();z=parse_zone(tz);lon=float(self.a.lon.get()) if self.a.lon.get().strip() else None
        terms=all_terms(y);termrows=[(n,k,t.isoformat(),t.astimezone(z).isoformat()) for t,n,k in terms];self.term_grid.fill(termrows)
        self.calendar_summary.set(f"Chinese New Year: {chinese_new_year(y)} | Daily columns evaluated at 12:00 local; inspect solar terms for exact changes.")
        d=date(y,1,1); rows=[]
        while d.year==y:
            c=chart(d,None,tz,lon,s,self.rules);p=c["pillars"]
            notes="; ".join(x[1] for x in terms if x[0].astimezone(z).date()==d)
            rows.append((d.isoformat(),p["Year"].label,p["Month"].label,p["Day"].label,notes));d+=timedelta(days=1)
        self.calendar_grid.fill(rows)
        self.register("Calendar",{"terms":termrows,"days":rows,"cny":chinese_new_year(y)},self.calendar_grid.headers,rows,
                      [("SOLAR TERMS",[" | ".join(x) for x in termrows]),("DAILY PILLARS",[" | ".join(x) for x in rows])])
    def build_rules(self):
        p=self.pages["Rules & Settings"];f=self.controls(p)
        ttk.Label(f,text="Year boundary").pack(side="left")
        ttk.Combobox(f,textvariable=self.settings_year,state="readonly",values=("Li Chun","Chinese New Year"),width=18).pack(side="left",padx=4)
        ttk.Label(f,text="Day boundary").pack(side="left")
        ttk.Combobox(f,textvariable=self.settings_day,state="readonly",values=("Midnight","23:00 Rat hour"),width=17).pack(side="left",padx=4)
        ttk.Checkbutton(f,text="True solar time",variable=self.solar).pack(side="left",padx=5)
        ttk.Label(f,text="DST fold").pack(side="left")
        ttk.Combobox(f,textvariable=self.fold,state="readonly",values=("0","1"),width=3).pack(side="left")
        ttk.Label(p,text="Stems 0–9: Jia ... Gui. Branches 0–11: Rat ... Pig. Multiple rule hits are retained; edit weights independently.").pack(anchor="w",pady=5)
        f=self.controls(p);self.button(f,"Apply edited JSON",self.apply_rules);self.button(f,"Load rules",self.load_rules);self.button(f,"Save rules",self.save_rules);self.button(f,"Reset defaults",self.reset_rules)
        t=ttk.Frame(p);t.pack(fill="both",expand=True);self.rule_text=tk.Text(t,wrap="none",font=("Consolas",10),undo=True)
        y=ttk.Scrollbar(t,command=self.rule_text.yview);self.rule_text.configure(yscrollcommand=y.set);y.pack(side="right",fill="y");self.rule_text.pack(fill="both",expand=True);self.show_rules()
    def show_rules(self):self.rule_text.delete("1.0","end");self.rule_text.insert("1.0",json.dumps(self.rules,indent=2))
    def apply_rules(self):
        self.rules=validate_rules(json.loads(self.rule_text.get("1.0","end")));self.exports.clear();self.natal();self.status.set("Rules applied; recalculate other tabs.")
    def reset_rules(self):self.rules=copy.deepcopy(DEFAULT_RULES);self.show_rules();self.apply_rules()
    def load_rules(self):
        p=filedialog.askopenfilename(filetypes=[("JSON","*.json")])
        if p:self.rules=validate_rules(json.loads(Path(p).read_text(encoding="utf-8")));self.show_rules();self.apply_rules()
    def save_rules(self):
        r=validate_rules(json.loads(self.rule_text.get("1.0","end")));p=filedialog.asksaveasfilename(defaultextension=".json")
        if p:write_json(p,r)

if __name__=="__main__":
    import sys
    if "--self-test" in sys.argv:
        c=chart(date(2024,2,10),time(12),"Asia/Shanghai")
        assert c["pillars"]["Year"].glyph=="甲辰"
        print("Self-test OK")
    else:
        root=tk.Tk();app=App(root);root.mainloop()
