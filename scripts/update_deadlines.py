"""Refresh only recognized organizer dates. Preserve each source independently on failure."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from html import unescape
from urllib.request import urlopen
import json
import re

DOCS = Path(__file__).resolve().parents[1] / "docs"
GHIT = {"scrp":"Screening", "htlp":"Hit-to-Lead", "pdp":"Product Development", "trp":"Target Research"}
SOURCES = {key: ("GHIT " + name, "https://www.ghitfund.org/applyforfunding/" + key) for key,name in GHIT.items()}
SOURCES.update({
    "grc": ("Tropical Infectious Diseases GRC", "https://www.grc.org/tropical-infectious-diseases-conference/2027/"),
    "astmh": ("ASTMH", "https://astmh.org/annual-meeting/past-meeting"),
})
MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
DAY = MONTH + r" \d{1,2}, 20\d{2}"
RANGE = rf"({MONTH}) (\d{{1,2}}) *[-–] *(?:({MONTH}) )?(\d{{1,2}}), (20\d{{2}})"

def iso(s):
    return datetime.strptime(s, "%B %d, %Y").date().isoformat()

def parse(key, raw):
    s = " ".join(unescape(re.sub("<[^>]+>", " ", raw)).split())
    events = []
    def add(uid, kind, label, start, end=None):
        if end and end < start:
            raise ValueError("Reversed range")
        events.append(dict(id=key+"-"+uid,kind=kind,label=label,start=start,end=end or start))
    def meeting(m, label, uid):
        mo,a,mo2,b,y = m.groups()[-5:]
        add(uid+y,"Meeting",label,iso(f"{mo} {a}, {y}"),iso(f"{mo2 or mo} {b}, {y}"))
    if key == "astmh":
        for m in re.finditer(r"(20\d\d) Annual Meeting "+RANGE,s):
            if m[1] == m[6] and int(m[1]) >= 2027:
                meeting(m,"ASTMH Annual Meeting","meeting")
    elif key == "grc":
        deadline = re.search(r"Applications for this meeting must be submitted by ("+DAY+")",s)
        when = re.search(RANGE,s.split("Apply Now")[0]) or re.search(RANGE,s)
        if not deadline or not when or when[5]!="2027" or when[1]!="January":
            raise ValueError("Check meeting or deadline")
        add("apply2027","Conference deadline","Tropical Infectious Diseases GRC · application",iso(deadline[1]))
        meeting(when,"Tropical Infectious Diseases GRC","meeting")
        seminar = re.search(r"Tropical Infectious Diseases \(GRS\) "+RANGE,s)
        if not seminar:
            raise ValueError("Check seminar dates")
        meeting(seminar,"Tropical Infectious Diseases seminar","seminar")
    else:
        if "no open RFP for the "+GHIT[key]+" Platform" in s:
            return []
        code = re.search(r"GHIT-RFP-[A-Za-z]+-(20\d\d-\d{3})",s)[1]
        dates = s.split("Key RFP Milestone Dates",1)[1].split("See Past RFP")[0]
        fields = [("Application Document","application")] if "Application Document Submission deadline" in dates else [("Intent to Apply","intent to apply"),("Full Proposal Due","full proposal")]
        for field,label in fields:
            match = re.search(field+r" (?:Submission deadline:|No later than) (\d{1,2}:\d\d [ap]m) (?:\(JST\) )?on ("+DAY+r")",dates,re.I)
            if not match or not re.search("JST|Japan Standard Time",dates[match.start():match.end()+30]):
                raise ValueError("Unknown deadline format")
            t = datetime.strptime(match[2]+" "+match[1],"%B %d, %Y %I:%M %p")
            add(code+"-"+label.replace(" ","-"),"Grant deadline",f"GHIT {GHIT[key]} {code} · {label}",t.isoformat()+"+09:00")
    if not events or len(set(e["id"] for e in events)) != len(events):
        raise ValueError("Missing or duplicate dates")
    return events

def ical(records, stamp):
    lines=["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//NTD Research Atlas//Opportunities//EN","X-WR-CALNAME:NTD Research Atlas"]
    for key,r in records.items():
        for e in r["events"]:
            lines.extend(["BEGIN:VEVENT","UID:"+e["id"]+"@rothjs-phd.github.io","DTSTAMP:"+stamp,"SEQUENCE:"+str(r["revision"]),
                          "SUMMARY:"+e["label"],"URL:"+r["url"]])
            if "T" in e["start"]:
                at=datetime.fromisoformat(e["start"]).astimezone(timezone.utc)
                lines.append("DTSTART:"+at.strftime("%Y%m%dT%H%M%SZ"))
            else:
                lines.extend(["DTSTART;VALUE=DATE:"+e["start"].replace("-",""),
                              "DTEND;VALUE=DATE:"+(date.fromisoformat(e["end"])+timedelta(days=1)).strftime("%Y%m%d")])
            lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    result=bytearray()
    for line in lines:
        count=0
        for char in line:
            b=char.encode()
            if count+len(b)>75:
                result.extend(b"\r\n ")
                count=1
            result.extend(b)
            count+=len(b)
        result.extend(b"\r\n")
    return result

def fetch(key):
    with urlopen(SOURCES[key][1],timeout=25) as response:
        return response.read(5000000).decode("utf-8","replace")

def refresh(read=fetch):
    path=DOCS/"deadlines.json"
    now=datetime.now(timezone.utc)
    stamp=now.strftime("%Y%m%dT%H%M%SZ")
    records=json.loads(path.read_text()) if path.exists() else {}
    previous = json.dumps({k:v["events"] for k,v in records.items()})
    for key,(name,url) in SOURCES.items():
        old=records.get(key,{})
        try:
            events=parse(key,read(key))
            revision=old.get("revision",0)+int(events!=old.get("events"))
            records[key]=dict(name=name,url=url,checked=now.date().isoformat(),stale=False,events=events,revision=revision)
        except Exception as exc:
            print(f"::warning::{key} needs review ({type(exc).__name__})")
            if not old:
                raise
            old["stale"]=True
    feed=ical(records,stamp)
    path.write_text(json.dumps(records,indent=2,ensure_ascii=False)+"\n")
    if previous != json.dumps({k:v["events"] for k,v in records.items()}) or not (DOCS/"deadlines.ics").exists():
        (DOCS/"deadlines.ics").write_bytes(feed)

if __name__=="__main__":
    refresh()
