"""Author the complete asset from the frozen ledger (local PIL only).

No previous render is an input. All text is measured in pixels; no elision,
character-count fitting, forced clipping, or hidden rows is permitted.
Grader execution uses main.py plus the checked-in generated asset, not PIL.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import math
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SIZE, SCALE = 1024, 3
FONT_DIR = Path('/usr/share/fonts/truetype/dejavu')
FONTS = {'regular': FONT_DIR/'DejaVuSans.ttf', 'bold': FONT_DIR/'DejaVuSans-Bold.ttf'}
C = dict(paper='#F4EFE2', ink='#101D30', navy='#0B1425', panel='#16253C',
         muted='#C0CED9', cyan='#33D2CD', amber='#FFB74D', coral='#FF7979',
         lime='#ADDF7D', violet='#BAA0FF', blue='#86B8FF', white='#F9FAFC', rule='#D4CEBE')
ACCENTS = ['coral','blue','amber','coral','cyan','blue','violet','cyan','violet','lime','amber','cyan','blue']
SCENES = {
'L01':'Mine terraces, camp and workers following a rescue route',
'L02':'Missile over damaged apartments and a closed crossing',
'L03':'Truck and trapped vehicle at a smoky tunnel mouth',
'L04':'Village houses, fire and residents leaving the buildings',
'L05':'Voters queuing beside a ballot box and a ballot being cast',
'L06':'Descending F-16, parachute and rescue boat on the sea',
'L07':'Speaker at a lectern beside a branching cyber network',
'L08':'State parliament, lectern and a row with three empty seats',
'L09':'Two delegates across a divided table below a Doha skyline',
'L10':'Thermometer, sun, dry hillside and fire-danger warning sign',
'L11':'Medal-winning shooter motif, target and leadership podium',
'L12':'Convoy car passing people and airborne stones',
'L13':'Military-base gate, empty chair, paperwork and preparation clock'}

@dataclass(frozen=True)
class Box:
    x: float
    y: float
    w: float
    h: float
    def list(self): return [self.x,self.y,self.x+self.w,self.y+self.h]

class Layout:
    def __init__(self):
        self.image=Image.new('RGB',(SIZE*SCALE,SIZE*SCALE),C['navy'])
        self.d=ImageDraw.Draw(self.image)
        self.elements=[]
        self.regions=[]
        self.story_records=[]
        self.scene_records=[]
        self.font_cache={}
    def font(self,size,weight='regular'):
        key=(size,weight)
        if key not in self.font_cache: self.font_cache[key]=ImageFont.truetype(str(FONTS[weight]),size*SCALE)
        return self.font_cache[key]
    def rect(self,b,fill,outline=None,width=1):
        p=[round(v*SCALE) for v in b.list()]
        self.d.rectangle(p,fill=fill,outline=outline,width=width*SCALE)
    def line(self,pts,fill,width=1):
        self.d.line([(round(x*SCALE),round(y*SCALE)) for x,y in pts],fill=fill,width=round(width*SCALE),joint='curve')
    def ellipse(self,b,fill,outline=None,width=1):
        self.d.ellipse([round(v*SCALE) for v in b.list()],fill=fill,outline=outline,width=width*SCALE)
    def polygon(self,pts,fill): self.d.polygon([(round(x*SCALE),round(y*SCALE)) for x,y in pts],fill=fill)
    def extent(self,s,font):
        bb=self.d.textbbox((0,0),s,font=font)
        return max(self.d.textlength(s,font=font),(bb[2]-bb[0]))/SCALE
    def wrap(self,s,font,width):
        if '\n' in s: raise AssertionError('Explicit newlines not allowed in ledger headline')
        lines=[]; current=''
        for word in s.split():
            assert self.extent(word,font)<=width, ('single word too wide',s,word,width)
            candidate=(current+' '+word).strip()
            if current and self.extent(candidate,font)>width:
                lines.append(current); current=word
            else: current=candidate
        if current: lines.append(current)
        assert ' '.join(lines)==s, ('text altered',s,lines)
        return lines
    def text(self,key,s,b,size=12,weight='regular',color=None,role='body',wrap=False,line_height=None,line_breaks=None):
        f=self.font(size,weight)
        lines=line_breaks or (self.wrap(s,f,b.w) if wrap else [s])
        assert ' '.join(lines)==s, ('authored breaks altered text',key,lines,s)
        line_height=line_height or size+3
        boxes=[]
        for i,value in enumerate(lines):
            bb=self.d.textbbox((0,0),value,font=f)
            w=(bb[2]-bb[0])/SCALE; h=(bb[3]-bb[1])/SCALE
            x=b.x; y=b.y+i*line_height
            actual=[x,y,x+w,y+h]
            assert self.extent(value,f)<=b.w+0.001, ('width overflow',key,value,self.extent(value,f),b.list())
            assert actual[2]<=b.x+b.w+0.001 and actual[3]<=b.y+b.h+0.001, ('height/width overflow',key,value,actual,b.list(),lines)
            self.d.text((round(x*SCALE)-bb[0],round(y*SCALE)-bb[1]),value,font=f,fill=color or C['paper'])
            boxes.append(actual)
        actual=[min(q[0] for q in boxes),min(q[1] for q in boxes),max(q[2] for q in boxes),max(q[3] for q in boxes)]
        self.elements.append(dict(id=key,kind='text',role=role,text=s,lines=lines,font_size_px=size,weight=weight,bbox=actual,line_boxes=boxes,container=b.list()))
        return self.elements[-1]
    def graphic(self,key,b): self.elements.append(dict(id=key,kind='illustration',bbox=b.list(),container=b.list()))
    def region(self,key,b): self.regions.append(dict(id=key,bbox=b.list()))
    def scene(self,sid,b,color):
        # Schematic drawings, not documentary reconstructions or external icons.
        # Every drawn primitive has measured bounds inside the unchanged cell.
        self.graphic(sid+'-scene',b)
        x,y=b.x,b.y
        primitives=[]
        def remember(kind,bb):
            assert b.x<=bb[0]<=bb[2]<=b.x+b.w and b.y<=bb[1]<=bb[3]<=b.y+b.h,(sid,kind,bb,b.list())
            primitives.append({'kind':kind,'bbox':bb})
        def ln(p,w=1.2,co=color):
            pts=[(x+a,y+v) for a,v in p]
            stroke=round(w*SCALE)/SCALE
            remember('line',[min(a for a,v in pts)-stroke/2,min(v for a,v in pts)-stroke/2,max(a for a,v in pts)+stroke/2,max(v for a,v in pts)+stroke/2])
            self.line(pts,co,w)
        def rc(a,v,w,h,co=color):
            bb=Box(x+a,y+v,w,h); remember('rect',bb.list()); self.rect(bb,co)
        def el(a,v,w,h,co=color):
            bb=Box(x+a,y+v,w,h); remember('ellipse',bb.list()); self.ellipse(bb,co)
        def poly(pts,co=color):
            points=[(x+a,y+v) for a,v in pts]
            remember('polygon',[min(a for a,v in points),min(v for a,v in points),max(a for a,v in points),max(v for a,v in points)])
            self.polygon(points,co)
        def person(a,v,co=C['paper']):
            el(a,v,3,3,co); ln([(a+1.5,v+4),(a+1.5,v+9)],1.2,co)
            ln([(a-1,v+6),(a+4,v+6)],1,co)
            ln([(a+1.5,v+9),(a-1,v+12)],1,co); ln([(a+1.5,v+9),(a+4,v+12)],1,co)
        if sid=='L01':
            poly([(2,19),(11,3),(20,19)],C['muted'])
            ln([(6,14),(14,14)],1,C['panel']); ln([(9,9),(13,9)],1,C['panel'])
            rc(17,10,13,9); poly([(16,10),(23,4),(31,10)])
            rc(22,13,3,6,C['panel']); person(32,11); person(24,16)
            ln([(3,26),(18,26),(19,23)],1.3); poly([(17,23),(21,22),(20,27)])
        elif sid=='L02':
            poly([(2,24),(2,12),(7,8),(12,13),(12,24)],C['muted']); rc(15,7,10,17)
            for a,v in [(5,14),(5,19),(18,10),(21,15)]: rc(a,v,2,2,C['panel'])
            ln([(33,2),(26,10)],2); poly([(25,7),(24,13),(30,12)])
            ln([(2,27),(39,27)],1,C['blue']); ln([(29,20),(37,25)],1.6,C['coral']); ln([(29,25),(37,20)],1.6,C['coral'])
        elif sid=='L03':
            poly([(2,26),(2,13),(7,5),(15,2),(27,2),(35,7),(40,15),(40,26)],C['muted'])
            poly([(6,26),(6,14),(11,8),(29,8),(36,15),(36,26)],C['navy'])
            rc(9,18,14,7); rc(10,15,7,5); el(11,24,3,3,C['ink']); el(20,24,3,3,C['ink'])
            rc(27,21,6,5,C['blue']); poly([(22,20),(19,13),(24,16),(25,9),(30,20)],C['coral'])
            el(24,3,5,4,C['muted']); el(30,4,5,4,C['muted'])
        elif sid=='L04':
            for a,v in [(2,12),(15,10),(29,13)]:
                rc(a,v,9,9,C['muted']); poly([(a-1,v),(a+4,v-5),(a+10,v)])
                rc(a+4,v+4,2,5,C['panel'])
            poly([(15,9),(14,3),(18,5),(21,1),(24,9)],C['coral'])
            person(7,15); person(30,16); ln([(15,27),(26,27)],1)
        elif sid=='L05':
            person(4,11); person(13,11)
            rc(23,14,16,13); poly([(22,14),(26,10),(36,10),(40,14)])
            rc(28,14,7,2,C['panel']); poly([(28,3),(35,5),(32,12),(25,10)],C['paper'])
            ln([(28,7),(30,9),(33,6)],1,C['ink']); ln([(2,28),(40,28)],1,C['muted'])
        elif sid=='L06':
            poly([(2,9),(13,10),(21,17),(12,15),(6,19),(7,12)])
            el(28,2,10,5,C['paper']); ln([(28,6),(33,12),(38,6)],1,C['paper']); el(32,11,2,3,C['paper'])
            poly([(25,20),(40,20),(36,25),(29,25)],C['muted']); rc(30,17,5,3,C['paper'])
            ln([(2,27),(10,25),(18,27),(25,26),(32,28),(40,27)],1,C['cyan'])
        elif sid=='L07':
            person(7,3); poly([(3,13),(18,13),(15,26),(6,26)],C['muted']); rc(8,17,5,4,C['panel'])
            for a,v in [(25,5),(37,10),(29,22)]:
                ln([(21,14),(a,v)],1); el(a-2,v-2,4,4)
            rc(18,11,6,6,C['paper']); ln([(31,3),(33,7)],1.5,C['coral'])
        elif sid=='L08':
            poly([(2,10),(17,2),(32,10)],C['muted']); rc(3,10,29,2)
            for a in (6,15,24): rc(a,14,3,8,C['muted'])
            rc(2,24,24,2,C['muted']); person(34,10)
            for a in (5,12,19):
                ln([(a,28),(a+4,28),(a+4,25)],1,C['amber'])
            rc(31,20,9,7)
        elif sid=='L09':
            for a,h in [(4,6),(13,9),(24,7),(34,5)]:
                poly([(a,10),(a+2,10-h),(a+5,10)],C['muted'])
            person(4,13); person(32,13)
            rc(12,19,7,3); rc(23,19,7,3); ln([(15,23),(15,28)],1); ln([(26,23),(26,28)],1)
            ln([(20,14),(22,17),(20,21),(22,25)],1,C['coral'])
        elif sid=='L10':
            el(29,2,9,9,C['amber']); poly([(2,26),(12,16),(23,24),(39,20),(40,28),(2,28)],C['muted'])
            rc(6,4,4,17,C['paper']); el(4,18,8,8,C['coral']); rc(7,7,2,15,C['coral'])
            poly([(17,6),(12,17),(23,17)],C['amber']); ln([(17,10),(17,13)],1,C['ink']); el(16.5,14,1,1,C['ink'])
            ln([(29,17),(29,26)],1,C['ink']); ln([(25,19),(29,22),(33,17)],1,C['ink'])
        elif sid=='L11':
            el(2,3,13,13,C['muted']); el(5,6,7,7,C['panel']); el(7,8,3,3)
            person(25,2); poly([(21,15),(39,15),(36,27),(24,27)])
            rc(27,19,6,4,C['panel']); poly([(10,16),(15,21),(19,16),(17,12),(13,12)],C['paper'])
            el(11,20,8,8,C['amber']); el(14,23,2,2,C['panel'])
        elif sid=='L12':
            person(3,2); person(32,1)
            poly([(3,20),(8,14),(27,14),(34,20),(39,20),(39,25),(3,25)],C['muted'])
            rc(10,16,15,4,C['panel']); el(8,23,5,5); el(29,23,5,5)
            for a,v in [(16,5),(23,9),(29,4)]: el(a,v,3,2)
            ln([(12,3),(15,5)],1); ln([(25,6),(27,7)],1)
        elif sid=='L13':
            rc(2,12,3,15,C['muted']); rc(18,12,3,15,C['muted']); rc(2,9,19,3)
            ln([(6,16),(17,16)],1); ln([(6,21),(17,21)],1)
            el(28,2,11,11,C['paper']); el(29,3,9,9,C['panel']); ln([(33.5,5),(33.5,8),(36,9)],1)
            rc(26,19,6,2,C['muted']); rc(26,15,2,5,C['muted']); ln([(26,22),(26,27)],1); ln([(32,22),(32,27)],1)
            rc(35,18,5,8,C['paper']); ln([(36,21),(39,21)],.7,C['ink']); ln([(36,24),(39,24)],.7,C['ink'])
        else:
            raise ValueError('No authored scene for '+sid)
        self.scene_records.append({'story_id':sid,'description':SCENES[sid],
                                   'container':b.list(),'primitives':primitives,
                                   'primitive_count':len(primitives),'bounds_failure_count':0,
                                   'documentary_reconstruction':False})
    def validate(self):
        failures=[]
        for el in self.elements:
            x0,y0,x1,y1=el['bbox']; cx0,cy0,cx1,cy1=el['container']
            if not (0<=x0<=x1<=SIZE and 0<=y0<=y1<=SIZE): failures.append(['canvas',el['id']])
            if not (cx0<=x0 and cy0<=y0 and x1<=cx1+0.001 and y1<=cy1+0.001): failures.append(['container',el['id']])
        collisions=[]
        for i,a in enumerate(self.elements):
            for b in self.elements[i+1:]:
                aa,bb=a['bbox'],b['bbox']
                if min(aa[2],bb[2])-max(aa[0],bb[0])>0.01 and min(aa[3],bb[3])-max(aa[1],bb[1])>0.01:
                    collisions.append([a['id'],b['id']])
        r_collisions=[]
        for i,a in enumerate(self.regions):
            for b in self.regions[i+1:]:
                aa,bb=a['bbox'],b['bbox']
                if min(aa[2],bb[2])>max(aa[0],bb[0]) and min(aa[3],bb[3])>max(aa[1],bb[1]): r_collisions.append([a['id'],b['id']])
        return failures,collisions,r_collisions

def publisher(item): return 'AP' if item['publisher']=='AP' else 'Reuters'

def build():
    ledger_path=ROOT/'research-ledger.json'
    data=json.loads(ledger_path.read_text())
    stories=data['stories']; leads=[x for x in stories if x['tier']=='lead']; briefs=[x for x in stories if x['tier']=='brief']
    accepted=[x for x in stories if x['verification_status']=='accepted']
    assert len(accepted)==38 and len(leads)==13 and len(briefs)==25
    assert len({x['story_id'] for x in stories})==38
    l=Layout()
    # Masthead, distinct columns, every label wholly within its measured box.
    l.rect(Box(0,0,1024,108),C['paper'])
    l.region('masthead',Box(0,0,1024,108))
    l.text('brand','NEWSROOM / WORLD IN ONE IMAGE',Box(16,8,492,17),13,'bold',C['ink'])
    l.text('date','05 DEC 2026',Box(16,31,492,49),53,'bold',C['ink'],role='date')
    l.text('date-basis','Event or first report on 5 Dec, in any time zone',Box(18,90,490,15),12,color=C['ink'])
    l.text('main-lead','PAKISTAN MINE RESCUE',Box(546,9,458,72),32,'bold',C['ink'],role='headline',wrap=True,line_height=35)
    l.text('main-source','L01 / 4 Dec attack / 5 Dec rescue: 950',Box(546,90,458,15),12,color=C['ink'])
    # The numerical strip is five separate cells, with real story-ID citations.
    for i,(num,label) in enumerate([('38','stories / 13 leads + 25 briefs'),('13','lead scenes / L01-L13'),('26','China deaths / L03'),('950','Pakistan rescued / L01'),('2.2 GW','power approvals / B22')]):
        x=16+i*200; b=Box(x,115,192,50); l.region('metric-'+str(i),b)
        if i: l.line([(x-5,118),(x-5,164)],'#31445D')
        l.text('metric-value-'+str(i),num,Box(x,117,192,26),28,'bold',C['amber'] if i in (2,3) else C['cyan'])
        l.text('metric-label-'+str(i),label,Box(x,150,192,15),12,color=C['muted'])
    for i,item in enumerate(leads):
        x=16+(i%4)*250; y=178+(i//4)*112; sid=item['story_id']; b=Box(x,y,242,106)
        l.region(sid,b); l.rect(b,C['panel']); l.rect(Box(x,y,242,3),C[ACCENTS[i]])
        l.scene(sid,Box(x+8,y+7,42,30),C[ACCENTS[i]])
        l.text(sid+'-source',sid+' / '+publisher(item),Box(x+61,y+9,171,17),12,'bold',C['muted'],role='publisher')
        tall=sid=='L13'
        title=l.text(sid+'-headline',item['image_headline'],Box(x+8,y+40,226,63 if tall else 43),18,'bold',C['paper'],role='headline',wrap=True,line_height=21 if tall else 22,line_breaks=item.get('image_headline_lines'))
        fact_box=Box(x+61,y+25,171,15) if tall else Box(x+8,y+88,226,16)
        l.text(sid+'-fact',item['image_fact'],fact_box,12,color=C['muted'])
        l.story_records.append({'story_id':sid,'tier':'lead','headline':item['image_headline'],'headline_element':title['id'],'crop':[x+6,y+38 if tall else y+36,x+236,y+105 if tall else y+85],'publisher':publisher(item),'source_url_in_ledger':item['source_url']})
    # A linked cartogram: ten consistently named region nodes with actual IDs.
    mx,my=266,514
    l.region('story-map',Box(mx,my,742,106)); l.rect(Box(mx,my,742,106),'#102F3A')
    l.text('map-title','STORY MAP / REGION -> LEDGER IDS',Box(mx+10,my+5,722,16),12,'bold',C['cyan'])
    nodes=[('N AMERICA','L13'),('LAT AM/CARIB','L12 / B15'),('EUROPE','L02 / L07 / L08'),('MIDDLE EAST','L06 / L09'),('AFRICA','L04 / L05'),('SOUTH ASIA','L01 / L11'),('EAST ASIA','L03 / B12'),('SE ASIA','B22 / B23'),('OCEANIA','L10 / B11'),('GLOBAL','B01 / B13 / B14')]
    for i,(region,ids) in enumerate(nodes):
        nx=mx+10+(i%5)*145; ny=my+29+(i//5)*39
        if i%5<4: l.line([(nx+3,ny+33),(nx+148,ny+33)],'#42656A')
        l.ellipse(Box(nx,ny,6,6),C['cyan'])
        l.text('map-region-'+str(i),region,Box(nx+11,ny-1,132,15),12,'bold',C['paper'])
        l.text('map-ids-'+str(i),ids,Box(nx+11,ny+17,132,15),12,color=C['muted'])
    l.text('brief-title','25 BRIEFS',Box(16,633,160,22),18,'bold',C['cyan'])
    l.text('verification-legend','CLAIM = attributed, not independently verified',Box(190,635,450,16),12,color=C['muted'])
    l.text('publisher-legend','Reuters / AP = Associated Press',Box(676,635,332,16),12,color=C['muted'])
    # Five independently bounded columns; all 25 titles are intact at >=18px.
    for i,item in enumerate(briefs):
        x=16+(i%5)*200; y=666+(i//5)*66; sid=item['story_id']; b=Box(x,y,192,62)
        l.region(sid,b); l.rect(b,C['paper']); l.rect(Box(x,y,3,62),C['cyan'])
        l.text(sid+'-source',sid+' / '+publisher(item),Box(x+8,y+3,176,15),12,'bold',C['ink'],role='publisher')
        title=l.text(sid+'-headline',item['image_headline'],Box(x+8,y+21,176,40),18,'regular',C['ink'],role='headline',wrap=True,line_height=21)
        l.story_records.append({'story_id':sid,'tier':'brief','headline':item['image_headline'],'headline_element':title['id'],'crop':[x+5,y+19,x+188,y+62],'publisher':publisher(item),'source_url_in_ledger':item['source_url']})
    l.text('footer','38 dated stories / 10 regions / Source URLs, support and date limits: research-ledger.json',Box(16,1005,992,16),12,color=C['muted'])
    failures,collisions,region_collisions=l.validate()
    qa={'schema':'measured-layout/3','size':[SIZE,SIZE],'render_scale':SCALE,'accepted_story_count':len(accepted),'lead_count':len(leads),'brief_count':len(briefs),'headline_min_font_px':18,'body_min_font_px':12,'text_elements':l.elements,'regions':l.regions,'story_records':l.story_records,'scene_records':l.scene_records,'bounds_failures':failures,'element_collisions':collisions,'region_collisions':region_collisions,'no_clipping':not failures,'no_overlaps':not collisions and not region_collisions,'no_text_truncation':all(' '.join(t['lines'])==t['text'] for t in l.elements if t['kind']=='text'),'headline_ids_preserved':sorted(r['story_id'] for r in l.story_records)==sorted(x['story_id'] for x in stories),'font_files':{k:{'filename':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for k,p in FONTS.items()},'ledger_sha256':hashlib.sha256(ledger_path.read_bytes()).hexdigest()}
    (ROOT/'qa/layout').mkdir(parents=True,exist_ok=True)
    (ROOT/'qa/layout/bounding-boxes.json').write_text(json.dumps(qa,indent=2)+'\n')
    assert not failures and not collisions and not region_collisions,(failures,collisions,region_collisions)
    final=l.image.resize((SIZE,SIZE),Image.Resampling.LANCZOS)
    out=ROOT/'assets/entry-polished.png'; out.parent.mkdir(exist_ok=True)
    final.save(out,format='PNG',optimize=False,compress_level=9)
    assert out.stat().st_size<=1048576
    overlay=final.copy(); od=ImageDraw.Draw(overlay)
    for t in l.elements: od.rectangle(t['bbox'],outline='#FF00FF' if t['kind']=='text' else '#00FF88',width=1)
    overlay.save(ROOT/'qa/layout/bounding-box-overlay.png',compress_level=9)
    asset={'asset':'assets/entry-polished.png','sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'bytes':out.stat().st_size,'size':[SIZE,SIZE],'ledger_sha256':qa['ledger_sha256'],'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'accepted_story_count':len(accepted),'lead_count':len(leads),'brief_count':len(briefs),'feature_title':'5 Dec 2026: 38 dated stories, 13 illustrated leads, linked regional story map and source-labeled briefs'}
    (ROOT/'assets/asset-manifest.json').write_text(json.dumps(asset,indent=2)+'\n')
    print(json.dumps({'asset':asset,'measured_elements':len(l.elements),'bounds_failures':failures,'collisions':collisions,'region_collisions':region_collisions},indent=2))

if __name__=='__main__': build()
