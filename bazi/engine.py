"""Tropical apparent solar longitude, Gregorian calendar and configurable BaZi conventions."""
from dataclasses import dataclass, asdict
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from functools import lru_cache
from itertools import combinations
import math
import copy
import astronomy
from lunar_python import Lunar

UTC = timezone.utc
STEMS = ("Jia", "Yi", "Bing", "Ding", "Wu", "Ji", "Geng", "Xin", "Ren", "Gui")
STEM_GLYPHS = "甲乙丙丁戊己庚辛壬癸"
ANIMALS = ("Rat", "Ox", "Tiger", "Rabbit", "Dragon", "Snake", "Horse", "Goat", "Monkey", "Rooster", "Dog", "Pig")
BRANCHES = ("Zi", "Chou", "Yin", "Mao", "Chen", "Si", "Wu", "Wei", "Shen", "You", "Xu", "Hai")
BRANCH_GLYPHS = "子丑寅卯辰巳午未申酉戌亥"
ELEMENTS = ("Wood", "Fire", "Earth", "Metal", "Water")
HIDDEN = ((9,), (5,9,7), (0,2,4), (1,), (4,1,9), (2,4,6), (3,5), (5,3,1), (6,8,4), (7,), (4,7,3), (8,0))
JIE = ("Li Chun", "Jing Zhe", "Qing Ming", "Li Xia", "Mang Zhong", "Xiao Shu", "Li Qiu", "Bai Lu", "Han Lu", "Li Dong", "Da Xue", "Xiao Han")
ZHONG = ("Yu Shui", "Chun Fen", "Gu Yu", "Xiao Man", "Xia Zhi", "Da Shu", "Chu Shu", "Qiu Fen", "Shuang Jiang", "Xiao Xue", "Dong Zhi", "Da Han")
SEASON = (4,2,0,0,2,1,1,2,3,3,2,4)
DEFAULT_RULES = {
    "branch_pairs": {
        "Six combination": [[0,1],[2,11],[3,10],[4,9],[5,8],[6,7]],
        "Clash": [[0,6],[1,7],[2,8],[3,9],[4,10],[5,11]],
        "Harm": [[0,7],[1,6],[2,5],[3,4],[8,11],[9,10]],
        "Break": [[0,9],[1,4],[2,11],[3,6],[5,8],[7,10]],
        "Punishment (pair)": [[0,3],[2,5],[5,8],[2,8],[1,10],[7,10],[1,7],[4,4],[6,6],[9,9],[11,11]],
    },
    "branch_triples": {
        "Three harmony": [[8,0,4],[11,3,7],[2,6,10],[5,9,1]],
        "Seasonal combination": [[2,3,4],[5,6,7],[8,9,10],[11,0,1]],
        "Three punishment": [[2,5,8],[1,7,10]],
    },
    "stem_pairs": {
        "Stem combination": [[0,5],[1,6],[2,7],[3,8],[4,9]],
        "Stem clash": [[0,6],[1,7],[2,8],[3,9]],
    },
    "weights": {"Six combination":2, "Clash":-3, "Harm":-2, "Break":-1,
                "Punishment (pair)":-2, "Three harmony":3, "Seasonal combination":2,
                "Three punishment":-3, "Stem combination":1, "Stem clash":-1}
}

@dataclass(frozen=True)
class Pillar:
    index: int
    def __post_init__(self):
        object.__setattr__(self, "index", self.index % 60)
    @property
    def stem(self): return self.index % 10
    @property
    def branch(self): return self.index % 12
    @property
    def element(self): return ELEMENTS[self.stem // 2]
    @property
    def polarity(self): return "Yang" if self.stem % 2 == 0 else "Yin"
    @property
    def animal(self): return ANIMALS[self.branch]
    @property
    def glyph(self): return STEM_GLYPHS[self.stem] + BRANCH_GLYPHS[self.branch]
    @property
    def label(self): return f"{STEMS[self.stem]} {BRANCHES[self.branch]} ({self.polarity} {self.element} {self.animal})"
    def data(self, dm=None):
        return {"index":self.index,"glyph":self.glyph,"stem":STEMS[self.stem],
                "branch":BRANCHES[self.branch],"animal":self.animal,"element":self.element,
                "polarity":self.polarity,"label":self.label,
                "ten_god":ten_god(dm,self.stem) if dm is not None else None,
                "hidden":[{"stem":STEMS[s],"glyph":STEM_GLYPHS[s],"element":ELEMENTS[s//2],
                           "ten_god":ten_god(dm,s) if dm is not None else None} for s in HIDDEN[self.branch]]}

@dataclass(frozen=True)
class Settings:
    year_boundary: str = "Li Chun"
    day_boundary: str = "Midnight"
    solar_time: bool = False
    fold: int = 0

def validate_settings(s):
    if s.year_boundary not in ("Li Chun","Chinese New Year"): raise ValueError("Invalid year boundary")
    if s.day_boundary not in ("Midnight","23:00 Rat hour"): raise ValueError("Invalid day boundary")
    if s.fold not in (0,1): raise ValueError("DST fold must be 0 or 1")

def pillar(stem, branch):
    for i in range(60):
        if i%10==stem%10 and i%12==branch%12: return Pillar(i)
    raise ValueError("Incompatible stem and branch polarity")

def ten_god(dm, stem):
    same = (dm%2 == stem%2)
    relation = (stem//2 - dm//2) % 5
    return (("Friend","Rob Wealth"),("Eating God","Hurting Officer"),
            ("Indirect Wealth","Direct Wealth"),("Seven Killings","Direct Officer"),
            ("Indirect Resource","Direct Resource"))[relation][0 if same else 1]

def parse_zone(tz):
    # Fixed offset for historical civil time when IANA records are unsuitable.
    if tz.startswith(("+","-")):
        if len(tz)!=6 or tz[3]!=":": raise ValueError("Fixed offset format: +05:00")
        h,m=int(tz[1:3]),int(tz[4:6])
        if h>23 or m>59: raise ValueError("Invalid fixed offset")
        return timezone(timedelta(minutes=(h*60+m)*(1 if tz[0]=="+" else -1)))
    return ZoneInfo(tz)

def localize(naive, tz, fold=0):
    if naive.tzinfo is not None: raise ValueError("Expected local wall time")
    z=parse_zone(tz)
    aware=naive.replace(tzinfo=z,fold=fold)
    if aware.astimezone(UTC).astimezone(z).replace(tzinfo=None)!=naive:
        raise ValueError("Nonexistent local time (DST transition); select another time")
    return aware

def solar_longitude(t):
    t=t.astimezone(UTC)
    a=astronomy.Time.Make(t.year,t.month,t.day,t.hour,t.minute,t.second+t.microsecond/1e6)
    return astronomy.SunPosition(a).elon % 360

@lru_cache(maxsize=10000)
def solar_term(year, ordinal):
    """24 terms in Gregorian year order: Xiao Han (285 deg) through Dong Zhi (270 deg).
    Solve apparent longitude by bisection; numerical precision is not physical accuracy."""
    if not 0 <= ordinal < 24: raise ValueError("Term index must be 0..23")
    target=(285+15*ordinal)%360
    guess=datetime(year,1,5,tzinfo=UTC)+timedelta(days=ordinal*365.2422/24)
    lo,hi=guess-timedelta(days=5),guess+timedelta(days=5)
    def diff(t): return (solar_longitude(t)-target+180)%360-180
    if diff(lo)>0 or diff(hi)<0: raise RuntimeError("Solar term root not bracketed")
    while (hi-lo).total_seconds()>0.5:
        mid=lo+(hi-lo)/2
        if diff(mid)<0: lo=mid
        else: hi=mid
    return lo+(hi-lo)/2

def jie_records(year):
    # Gregorian January starts with Xiao Han, February with Li Chun.
    return [(solar_term(year,2*i),JIE[(i-1)%12],(i-1)%12) for i in range(12)]

def all_terms(year):
    return [(solar_term(year,i), (JIE if i%2==0 else ZHONG)[(i//2-1)%12],
             "Jie" if i%2==0 else "Zhong Qi") for i in range(24)]

@lru_cache(maxsize=250)
def chinese_new_year(year):
    # Published lunar-calendar algorithm; use civil date at the input location by convention.
    s=Lunar.fromYmd(year,1,1).getSolar()
    return date(s.getYear(),s.getMonth(),s.getDay())

def eot_minutes(t):
    """NOAA fractional-year approximation; true solar time near boundaries is uncertain."""
    d=t.timetuple().tm_yday
    days=366 if date(t.year,12,31).timetuple().tm_yday==366 else 365
    g=2*math.pi/days*(d-1+(t.hour-12+t.minute/60)/24)
    return 229.18*(0.000075+0.001868*math.cos(g)-0.032077*math.sin(g)
                   -0.014615*math.cos(2*g)-0.040849*math.sin(2*g))

def solar_clock(aware, longitude):
    if longitude is None or not math.isfinite(longitude) or not -180<=longitude<=180:
        raise ValueError("True solar time requires longitude between -180 and +180 degrees")
    u=aware.astimezone(UTC)
    return u.replace(tzinfo=None)+timedelta(minutes=4*longitude+eot_minutes(u))

def day_pillar(day):
    # 2000-01-07 is Jia Zi (JDN 2451551; (JDN + 49) mod 60).
    return Pillar((day-date(2000,1,7)).days)

def year_pillar(y): return Pillar(y-1984)

def chart(day, time, tz, longitude=None, settings=Settings(), rules=None):
    validate_settings(settings)
    if not 1900<=day.year<=2099: raise ValueError("Supported birth dates: 1900–2099")
    known=time is not None
    naive=datetime.combine(day,time if known else datetime.strptime("12:00","%H:%M").time())
    aware=localize(naive,tz,settings.fold)
    u=aware.astimezone(UTC)
    solar_year=u.year if u>=solar_term(u.year,2) else u.year-1
    display_year=solar_year if settings.year_boundary=="Li Chun" else day.year-(day<chinese_new_year(day.year))
    yr=year_pillar(display_year)
    # Month stem always derives from Li Chun year stem, not optional civil CNY year.
    jies=sorted(sum((jie_records(y) for y in (u.year-1,u.year,u.year+1)),[]))
    last=max(x for x in jies if x[0]<=u)
    nxt=min(x for x in jies if x[0]>u)
    m=last[2]
    mo=pillar((2*(year_pillar(solar_year).stem%5)+2+m)%10,(2+m)%12)
    clock=solar_clock(aware,longitude) if settings.solar_time else naive
    d=clock.date()
    if settings.day_boundary=="23:00 Rat hour" and clock.hour==23: d+=timedelta(days=1)
    dp=day_pillar(d)
    hb=((clock.hour+1)//2)%12
    hp=pillar((2*(dp.stem%5)+hb)%10,hb) if known else None
    ps={"Year":yr,"Month":mo,"Day":dp}
    if hp is not None: ps["Hour"]=hp
    warnings=[]
    if not known:
        warnings.append("Birth time unknown: noon used for year/month/day calculations; hour pillar omitted; luck start is approximate.")
        # Local day can include a solar term or solar-time day boundary.
        start=localize(datetime.combine(day,datetime.min.time()),tz,settings.fold).astimezone(UTC)
        end=localize(datetime.combine(day+timedelta(days=1),datetime.min.time()),tz,settings.fold).astimezone(UTC)
        if any(start<=t<end for t,_,_ in jies): warnings.append("Birth day contains a Jie boundary: month/year pillar may differ.")
        if settings.solar_time or settings.day_boundary!="Midnight":
            warnings.append("Day pillar may differ at the unknown birth time under selected clock convention.")
    if settings.solar_time: warnings.append("Equation of time is approximate; inspect births close to hour/day boundaries.")
    if settings.year_boundary!="Li Chun": warnings.append("CNY year boundary is a civil-date alternative; month pillar still uses Li Chun year.")
    if any(abs((u-t).total_seconds())<120 for t,_,_ in jies): warnings.append("Within two minutes of a solar-term boundary; confirm ephemeris/time accuracy.")
    if known and min((clock.minute*60+clock.second),3600-(clock.minute*60+clock.second))<120:
        warnings.append("Within two minutes of a clock-hour boundary; verify birth time if relevant.")
    return {"pillars":ps,"day_master":dp.stem,"utc":u,"clock":clock,
            "local":aware,"known_time":known,"timezone":tz,"longitude":longitude,"settings":settings,
            "solar_year":solar_year,"display_year":display_year,"prev_jie":last,"next_jie":nxt,
            "warnings":warnings,"elements":element_balance(ps),
            "strength":strength(ps),"interactions":interactions(ps,rules=rules)}

def element_balance(ps):
    counts=[0.0]*5
    for p in ps.values():
        counts[p.stem//2]+=1
        hs=HIDDEN[p.branch]
        weights={1:(1,),2:(.7,.3),3:(.6,.3,.1)}[len(hs)]
        for stem,w in zip(hs,weights): counts[stem//2]+=w
    total=sum(counts)
    return {e:round(v/total*100,2) for e,v in zip(ELEMENTS,counts)}

def strength(ps):
    balance=element_balance(ps)
    dm=ps["Day"].stem//2
    support=balance[ELEMENTS[dm]]+balance[ELEMENTS[(dm-1)%5]]
    season=SEASON[ps["Month"].branch]
    # Transparent illustrative heuristic, NOT traditional structure/useful-god determination.
    adjustment=10 if season in (dm,(dm-1)%5) else -10
    value=max(0,min(100,support+adjustment))
    return {"support_percent":round(support,2),"season_element":ELEMENTS[season],
            "season_adjustment":adjustment,"index":round(value,2),
            "classification":"Supportive" if value>=60 else "Low support" if value<40 else "Mixed",
            "method":"Heuristic: resource + peer share, plus/minus 10 seasonal points; no transformation or useful-god claim"}

def validate_rules(r):
    if not isinstance(r,dict): raise ValueError("Rule file must be a JSON object")
    for section,n,limit in (("branch_pairs",2,12),("branch_triples",3,12),("stem_pairs",2,10)):
        if not isinstance(r.get(section),dict): raise ValueError("Missing "+section)
        for name,patterns in r[section].items():
            if not isinstance(name,str) or not isinstance(patterns,list): raise ValueError("Invalid rule group")
            for p in patterns:
                if not isinstance(p,list) or len(p)!=n or any(type(i)!=int or not 0<=i<limit for i in p):
                    raise ValueError("Invalid indices in "+name)
    if not isinstance(r.get("weights"),dict): raise ValueError("Missing weights")
    for k,v in r["weights"].items():
        if not isinstance(k,str) or type(v) not in (int,float) or not math.isfinite(v): raise ValueError("Invalid weight")
    return copy.deepcopy(r)

def interactions(a,b=None,rules=None,triples=True):
    rules=DEFAULT_RULES if rules is None else rules
    a=[(("A " if b is not None else "")+k,v,0) for k,v in a.items()]
    entries=a if b is None else a+[("B "+k,v,1) for k,v in b.items()]
    out=[]
    def add(kind,items,pattern):
        out.append({"type":kind,"positions":" / ".join(x[0] for x in items),
                    "pattern":pattern,"weight":rules["weights"].get(kind,0)})
    for x,y in combinations(entries,2):
        if b is not None and x[2]==y[2]: continue
        for section,attr in (("branch_pairs","branch"),("stem_pairs","stem")):
            q=sorted((getattr(x[1],attr),getattr(y[1],attr)))
            for name,patterns in rules[section].items():
                if any(q==sorted(p) for p in patterns): add(name,(x,y),q)
    if triples:
        for group in combinations(entries,3):
            if b is not None and len(set(x[2] for x in group))==1: continue
            q=sorted(x[1].branch for x in group)
            for name,patterns in rules["branch_triples"].items():
                if any(q==sorted(p) for p in patterns): add(name,group,q)
    return out

def luck_pillars(c,direction="Forward",count=12):
    if direction not in ("Forward","Backward","Male traditional","Female traditional"): raise ValueError("Invalid direction")
    if not 1<=count<=20: raise ValueError("Luck pillar count must be 1–20")
    if direction in ("Male traditional","Female traditional"):
        forward=(c["pillars"]["Year"].stem%2==0)==(direction=="Male traditional")
    else: forward=direction=="Forward"
    edge=c["next_jie"] if forward else c["prev_jie"]
    days=abs((edge[0]-c["utc"]).total_seconds())/86400
    start_age=days/3
    start=c["utc"]+timedelta(days=start_age*365.2425)
    rows=[]
    for i in range(count):
        p=Pillar(c["pillars"]["Month"].index+(i+1)*(1 if forward else -1))
        rows.append({"number":i+1,"age":round(start_age+10*i,3),
                     "start":(start+timedelta(days=i*3652.425)).astimezone(c["local"].tzinfo).date().isoformat(),
                     "pillar":p,"ten_god":ten_god(c["day_master"],p.stem)})
    return {"direction":"Forward" if forward else "Backward","edge":edge[1],"days_to_jie":days,
            "start_age":start_age,"rows":rows}

def annual(c,start,end,rules=None):
    if not 1900<=start<=end<=2099: raise ValueError("Annual years must be 1900–2099")
    for y in range(start,end+1):
        p=year_pillar(y)
        boundary=solar_term(y,2).astimezone(c["local"].tzinfo).isoformat() if c["settings"].year_boundary=="Li Chun" else chinese_new_year(y).isoformat()
        hits=interactions(c["pillars"],{"Year":p},rules)
        yield {"year":y,"boundary":boundary,"pillar":p,"ten_god":ten_god(c["day_master"],p.stem),
               "interactions":hits,"score":sum(x["weight"] for x in hits)}

def election(c,start,end,tz,longitude,settings,rules=None,hours=(0,2,4,6,8,10,12,14,16,18,20,22)):
    if not 1900<=start.year<=end.year<=2099 or not 0<=(end-start).days<=365:
        raise ValueError("Election range: 1–366 days within 1900–2099")
    if not hours or any(type(h)!=int or not 0<=h<24 for h in hours): raise ValueError("Hours must be 0–23")
    from datetime import time
    for i in range((end-start).days+1):
        d=start+timedelta(days=i)
        for h in hours:
            try: target=chart(d,time(h),tz,longitude,settings,rules)
            except ValueError as e:
                if "Nonexistent local time" in str(e): continue
                raise
            hits=interactions(c["pillars"],target["pillars"],rules)
            yield {"date":d.isoformat(),"time":f"{h:02}:00","pillars":target["pillars"],
                   "score":sum(x["weight"] for x in hits),"interactions":hits,
                   "warnings":target["warnings"]}

def serialize(x):
    if isinstance(x,Pillar): return x.data()
    if isinstance(x,Settings): return asdict(x)
    if isinstance(x,(date,datetime)): return x.isoformat()
    if isinstance(x,dict): return {k:serialize(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)): return [serialize(v) for v in x]
    return x
