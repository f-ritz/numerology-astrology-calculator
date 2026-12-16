import unittest
from datetime import date, time, datetime, timezone, timedelta
from bazi.engine import *
from bazi.reports import write_pdf, write_json, natal_sections
from tempfile import TemporaryDirectory
from pathlib import Path

class EngineTests(unittest.TestCase):
    def test_cycle(self):
        self.assertEqual(day_pillar(date(2000,1,7)).index,0)
        self.assertEqual(day_pillar(date(2000,3,7)).index,0)
        self.assertEqual(day_pillar(date(2024,2,10)).glyph,"甲辰")
        self.assertEqual(year_pillar(1984).glyph,"甲子")
        self.assertEqual(year_pillar(2024).glyph,"甲辰")
        for i in range(60):
            self.assertEqual(pillar(i%10,i%12).index,i)
    def test_terms(self):
        t=solar_term(2024,2)
        expected=datetime(2024,2,4,8,27,tzinfo=timezone.utc)
        self.assertLess(abs((t-expected).total_seconds()),180)
        ts=all_terms(2024)
        self.assertEqual(len(ts),24)
        self.assertTrue(all(a[0]<b[0] for a,b in zip(ts,ts[1:])))
        self.assertEqual(chinese_new_year(2024),date(2024,2,10))
        self.assertEqual(chinese_new_year(2027),date(2027,2,6))
    def test_bazi(self):
        c=chart(date(2024,2,10),time(12),"Asia/Shanghai")
        self.assertEqual([x.glyph for x in c["pillars"].values()],["甲辰","丙寅","甲辰","庚午"])
        self.assertAlmostEqual(sum(c["elements"].values()),100,places=1)
        self.assertEqual(c["day_master"],0)
        self.assertEqual(ten_god(0,0),"Friend")
        self.assertEqual(ten_god(0,1),"Rob Wealth")
        self.assertEqual(ten_god(0,7),"Direct Officer")
    def test_year_boundary(self):
        a=chart(date(2024,2,5),time(12),"Asia/Shanghai")
        b=chart(date(2024,2,5),time(12),"Asia/Shanghai",settings=Settings(year_boundary="Chinese New Year"))
        self.assertEqual(a["pillars"]["Year"].glyph,"甲辰")
        self.assertEqual(b["pillars"]["Year"].glyph,"癸卯")
        self.assertEqual(a["pillars"]["Month"],b["pillars"]["Month"])
    def test_midnight_and_unknown(self):
        a=chart(date(2024,2,10),time(23),"Asia/Shanghai")
        b=chart(date(2024,2,10),time(23),"Asia/Shanghai",settings=Settings(day_boundary="23:00 Rat hour"))
        self.assertEqual((b["pillars"]["Day"].index-a["pillars"]["Day"].index)%60,1)
        self.assertEqual(a["pillars"]["Hour"].branch,0)
        self.assertNotIn("Hour",chart(date(2024,2,10),None,"Asia/Shanghai")["pillars"])
    def test_timezone(self):
        with self.assertRaises(ValueError):localize(datetime(2024,3,10,2,30),"America/New_York")
        a=localize(datetime(2024,11,3,1,30),"America/New_York",0)
        b=localize(datetime(2024,11,3,1,30),"America/New_York",1)
        self.assertEqual((b.astimezone(UTC)-a.astimezone(UTC)).total_seconds(),3600)
        c=localize(datetime(2024,2,10,12),"+05:00")
        self.assertEqual(c.astimezone(UTC).hour,7)
    def test_interactions(self):
        x=interactions({"Year":Pillar(0)},{"Day":Pillar(6)})
        self.assertTrue(any(r["type"]=="Clash" for r in x))
        x=interactions({"A":Pillar(0),"B":Pillar(4),"C":Pillar(8)})
        self.assertTrue(any(r["type"]=="Three harmony" for r in x))
        self.assertEqual(validate_rules(DEFAULT_RULES),DEFAULT_RULES)
    def test_cycles_search_and_exports(self):
        c=chart(date(2024,2,10),time(12),"Asia/Shanghai")
        f=luck_pillars(c,"Forward",3);b=luck_pillars(c,"Backward",3)
        self.assertEqual(f["rows"][0]["pillar"].index,(c["pillars"]["Month"].index+1)%60)
        self.assertEqual(b["rows"][0]["pillar"].index,(c["pillars"]["Month"].index-1)%60)
        self.assertEqual(len(list(annual(c,2024,2026))),3)
        e=list(election(c,date(2024,3,1),date(2024,3,2),"Asia/Shanghai",None,Settings(),hours=(0,12)))
        self.assertEqual(len(e),4)
        with TemporaryDirectory() as p:
            j=Path(p)/"chart.json";pdf=Path(p)/"chart.pdf"
            write_json(j,c);write_pdf(pdf,"Natal",natal_sections(c))
            self.assertTrue(j.stat().st_size>100)
            self.assertEqual(pdf.read_bytes()[:4],b"%PDF")

if __name__=="__main__":unittest.main()
