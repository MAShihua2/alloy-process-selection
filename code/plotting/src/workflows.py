"""Build the two language versions as editable vector artwork.
Python 3.10+ with PyQt5. Fonts: Arial, PingFang SC, STIX Two Math and Times New Roman.
Run via the project redraw.py entry point. Specimen states are schematic. Counts are checked against series_audit.csv.
"""
import csv,json,math,os,sys,re,unicodedata
from html import escape
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPdfWriter,QPageSize,QPageLayout,QPainter,QPen,QColor,QBrush,QFont,QFontMetricsF,QPainterPath
from PyQt5.QtCore import QPointF,QRectF,QSizeF,QMarginsF,Qt
app=QApplication([])
W=1200
H=380
mm=183
from nc_style import MUTED as sub, FEEDBACK as feedback, EVIDENCE as evidence, INITIAL as initial, GRID as rule, WHITE as white
LABEL_INK='#000000'
from nc_style import DENSITY_FILL as fb_fill, EVIDENCE_FILL as ev_fill
# Cool tones link the experiment, model and measured state. Warm tones
# identify the matched evidence branch and the trial-selection pointer.
cool=feedback
guide='#87AFC6'
pale='#A3BED1'
blue_wash='#E6F1F8'
rust_wash='#FCEDE7'
rust_rule='#E0AB9D'
def lang(e,c):return c if zh else e
def fmt(x):return f'{x:.2f}'
def init(code,name,height):
 global zh,svg,pdf,paint,groups,boxes,source,H
 zh=code=='ZH'; boxes=[]; groups=[];source=name;H=height
 title=lang('Sequential alloy process selection with two additional trials','两次追加试验下的合金工艺序贯选择')
 if 'S6' in source:title='Updating the predictive distribution for each candidate'
 svg=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="{mm}mm" height="{H*mm/W:.5f}mm" viewBox="0 0 {W} {H}">',f'<title>{title}</title>']
 pdf=QPdfWriter(source+'.pdf');pdf.setResolution(1440)
 pdf.setPageLayout(QPageLayout(QPageSize(QSizeF(mm,H*mm/W),QPageSize.Millimeter,source,QPageSize.ExactMatch),QPageLayout.Portrait,QMarginsF(0,0,0,0),QPageLayout.Millimeter))
 pdf.setTitle(title);pdf.setCreator('Alloy processing study')
 paint=QPainter(pdf);paint.setRenderHint(QPainter.Antialiasing);paint.setRenderHint(QPainter.TextAntialiasing)
 paint.scale(pdf.width()/W,pdf.height()/H)
def begin(k):
 groups.append(k);svg.append(f'<g id="{k}">')
def end():
 groups.pop();svg.append('</g>')
def style(c,w,fill,ds=None):
 pen=QPen(QColor(c),w);pen.setCapStyle(Qt.RoundCap);pen.setJoinStyle(Qt.RoundJoin)
 if ds:pen.setDashPattern([t/w for t in ds])
 paint.setPen(pen if c!='none' else Qt.NoPen)
 paint.setBrush(QBrush(QColor(fill)) if fill!='none' else Qt.NoBrush)
 return f'fill="{fill}" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"'+(' stroke-dasharray="'+' '.join(map(str,ds))+'"' if ds else '')
def rect(x,y,w,h,fill,c='none',lw=1,r=0):
 st=style(c,lw,fill);paint.drawRoundedRect(QRectF(x,y,w,h),r,r)
 svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" {st}/>')
def oval(x,y,rx,ry,fill,c='none',lw=1):
 st=style(c,lw,fill);paint.drawEllipse(QPointF(x,y),rx,ry)
 svg.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" {st}/>')
def circle(x,y,r,fill,c='none',lw=1):oval(x,y,r,r,fill,c,lw)
def path(points,c=sub,w=1.6,fill='none',close=False,ds=None):
 st=style(c,w,fill,ds);p=QPainterPath();p.moveTo(*points[0]);d='M%g,%g'%points[0]
 for q in points[1:]:
  if len(q)==2:p.lineTo(*q);d+=' L%g,%g'%q
  elif len(q)==6:p.cubicTo(*q);d+=' C%g,%g %g,%g %g,%g'%q
  elif len(q)==4:p.quadTo(*q);d+=' Q%g,%g %g,%g'%q
 if close:p.closeSubpath();d+=' Z'
 paint.drawPath(p);svg.append(f'<path d="{d}" {st}/>')
def line(x,y,a,b,c=rule,w=1.35,ds=None):path([(x,y),(a,b)],c,w,ds=ds)
def arrow(points,c=sub,w=1.8,l=10,ds=None):
 x,y=points[-1];a,b=points[-2][-2:];ang=math.atan2(y-b,x-a);u,v=math.cos(ang),math.sin(ang)
 path(points[:-1]+[(x-u*l*.82,y-v*l*.82)],c,w,ds=ds)
 path([(x,y),(x-u*l-v*l*.5,y-v*l+u*l*.5),(x-u*l+v*l*.5,y-v*l-u*l*.5)],'none',0,c,True)
def diamond(x,y,r,fill,c='none',lw=1):path([(x-r,y),(x,y-r),(x+r,y),(x,y+r)],c,lw,fill,True)
def tx(x,y,s,size=15.8,b=False,anc='start',mx=None,mathstyle=None):
 if isinstance(s,tuple):s=lang(*s)
 assert '\n' not in s
 # Compensate for the narrower manuscript figures before fitting the text to its column.
 size*=1.11 if "S6" in source else 1.075
 c=LABEL_INK
 iszh=any('\u3400'<=t<='\u9fff' for t in s)
 family='PingFang SC' if iszh else 'Arial'
 fonts='PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif' if iszh else 'Arial, Helvetica, sans-serif'
 if mathstyle:
  family='Times New Roman' if mathstyle=='i' else 'STIX Two Math'
  fonts=family+', Times New Roman, serif'
 font=QFont(family);font.setItalic(mathstyle=='i');font.setPixelSize(500);font.setWeight(QFont.DemiBold if iszh and b else QFont.Bold if b else QFont.Normal)
 font.setHintingPreference(QFont.PreferNoHinting)
 fm=QFontMetricsF(font);sw=fm.horizontalAdvance(s)*size/500
 if mx and sw>mx:
  size*=mx/sw;sw=mx
 if size<13.6 and not mathstyle:print('check size',source,round(size,2),s)
 left=x-({ 'middle':.5,'end':1,'start':0}[anc])*sw
 boxes.append([groups[-1],s,round(left,2),round(y-.79*size,2),round(left+sw,2),round(y+.18*size,2),round(size,2)])
 paint.save();paint.translate(left,y);paint.scale(size/500,size/500);paint.setFont(font);paint.setPen(QColor(c));paint.drawText(QPointF(0,0),s);paint.restore()
 stylefont='italic' if mathstyle=='i' else 'normal'
 svg.append(f'<text x="{x}" y="{y}" font-size="{size:.3f}" font-weight="{(600 if iszh else 700) if b else 400}" text-anchor="{anc}" font-family="{fonts}" font-style="{stylefont}" fill="{c}">{escape(s)}</text>')
 return sw
def textlines(x,y,strs,size=15.6,sp=20,anc='start',mx=None,b=False):
 if isinstance(strs,tuple):strs=lang(*strs)
 for j,s in enumerate(strs.split('|')):tx(x,y+sp*j,s,size,b,anc,mx)
def cent(x,y,s,size=15.6,b=False,mx=None):tx(x,y,s,size,b,'middle',mx)
def heading(x,y,letter,title,mx=None):
 tx(x,y,letter,19.0,True);tx(x+24,y,title,16.4,True,mx=mx)
def patch_cjk_cmap(file):
 # Some PingFang glyphs have two mappings. Keep copy/paste in unified Han.
 raw=file.read_bytes()
 def unify(match):
  n=int(match[1],16)
  if not 0x2F00<=n<=0x2FD5:return match[0]
  return ('<%04X>' % ord(unicodedata.normalize('NFKC',chr(n)))).encode()
 patched=re.sub(rb'beginbfrange.*?endbfrange',lambda m:re.sub(rb'<([0-9A-F]{4})>',unify,m[0]),raw,flags=re.S)
 assert len(patched)==len(raw)
 file.write_bytes(patched)
def finish():
 assert not groups
 svg.append('</svg>');paint.end()
 if zh:patch_cjk_cmap(Path(source+'.pdf'))
 Path(source+'.svg').write_text('\n'.join(svg))
 for i,(grp,t,l,y,r,b,s) in enumerate(boxes):
  if l<0 or r>W or y<0 or b>H:print('overflow',t)
  for gg,tt,ll,yy,rr,bb,ss in boxes[:i]:
   if min(bb,b)-max(yy,y)>1 and min(rr,r)-max(ll,l)>1: print('text overlap',t,tt)
 print(source,len(boxes),'live labels, pt range',round(min(a[-1] for a in boxes)*mm/W*72/25.4,2),round(max(a[-1] for a in boxes)*mm/W*72/25.4,2))
 base=Path(source).stem
 Path('work').mkdir(exist_ok=True)
 Path('work/'+base+'.json').write_text(json.dumps(boxes,ensure_ascii=False))
def rr(x,y,s,size=15.2,b=False,mx=None):tx(x,y,s,size,b,'end',mx)
# Geometry is expressed in 1/1200 of the double-column width.
def lab(x,y,t,w=330):cent(x,y,t,16.65,True,w)
def desc(x,y,t,w=330,s=15.15):textlines(x,y,t,s,20,'middle',w)
def ar(x,y,u,v,c=cool,stroke=1.7): arrow([(x,y),(u,v)],c,stroke,9.2)
def joint(x,y):circle(x,y,2.7,cool)
def letter(x,y,s,title):
 tx(x,y,s,20.8,True)
 tx(x+27,y,title,18.0,True)
def framed_panel(s,top,bottom,title):
 # Use a separate frame for each step of Fig. 1. Centre a dash on every
 # corner, so that the PDF and editable SVG have the same closed corners.
 left,right=3,1197
 colour='#828282'
 width=2.55
 begin('frame-'+s)
 for x,y,dx,dy in [(left,top,right-left,0),(left,bottom,right-left,0),
                    (left,top,0,bottom-top),(right,top,0,bottom-top)]:
  length=dx+dy
  period=length/round(length/22)
  dash=.56*period
  gap=period-dash
  pen=QPen(QColor(colour),width)
  pen.setCapStyle(Qt.FlatCap)
  pen.setDashPattern([dash/width,gap/width])
  pen.setDashOffset(dash/(2*width))
  paint.setPen(pen)
  paint.drawLine(QPointF(x,y),QPointF(x+dx,y+dy))
  svg.append(f'<line x1="{x}" y1="{y}" x2="{x+dx}" y2="{y+dy}" stroke="{colour}" stroke-width="{width}" stroke-dasharray="{dash:.5f} {gap:.5f}" stroke-dashoffset="{dash/2:.5f}"/>')
 end()
 tx(11,top+23,'('+s+')',19.6,True)
 tx(47,top+23,title,17.8,True)
def specimen(x,y,w,h,fg=feedback,solid=False):
 # Plan view of a tensile coupon. The narrow centre is the gauge length.
 a,b=w/2,h/2
 q=[(x-a,y-b),(x-a*.7,y-b),(x-a*.39,y-b,x-a*.55,y-b*.45,x-a*.25,y-b*.45),
 (x+a*.25,y-b*.45),(x+a*.55,y-b*.45,x+a*.39,y-b,x+a*.70,y-b),(x+a,y-b),
 (x+a,y+b),(x+a*.7,y+b),(x+a*.39,y+b,x+a*.55,y+b*.45,x+a*.25,y+b*.45),
 (x-a*.25,y+b*.45),(x-a*.55,y+b*.45,x-a*.39,y+b,x-a*.7,y+b),(x-a,y+b)]
 path(q,fg,1.65,fg if solid else white,True)
def verify_counts():
 rows=list(csv.DictReader(open((Path(__file__).resolve().parents[3] / 'data/series_audit.csv'),encoding='utf-8-sig')))
 assert {r['group'].split('/')[0] for r in rows}=={'Borg','Wang','LPBF'}
 assert len(rows)==43 and sum(int(r['routes']) for r in rows)==254 and min(int(r['routes']) for r in rows)>=3
 assert sum(int(r['matched'])>0 for r in rows)==5
 assert sum(int(r['matched']) for r in rows)==8
 assert sum(r['R11_second']!=r['R5_second'] for r in rows)==4
 assert sum(int(r['R11_retained'])==1 for r in rows)==22
 assert sum(int(r['R11_retained'])==2 for r in rows)==21
 assert sum(int(r['R11_hit']) for r in rows)==34
 assert all((int(r['remaining'])+2)==int(r['routes']) for r in rows)
 assert all(r['R11_second']==r['R5_second'] for r in rows if int(r['matched'])==0)
# A process ID denotes a route, never a replicate. The five-route walk is schematic.
IDS='SABCD'
def mark(x,y):
 path([(x-6,y),(x+6,y),(x,y+7.6)],'none',0,evidence,True)
def trialstrip(x,y,known,selected='',space=39,ww=28):
 for j,k in enumerate(IDS):
  pos=x+space*(j-2)
  hot=k==selected
  col=evidence if hot else feedback if k in known else initial
  specimen(pos,y,ww,ww*.4,col,k in known)
  if hot:mark(pos,y-20)
  cent(pos,y+26,k,15.5,hot or (known=='SBD' and k in known))
def strong(x,y,t,m=330):cent(x,y,t,16.2,True,m)
def cap(x,y,t,w=330,size=14.8):desc(x,y,t,w,size)
def go(a,b,c,d,clr=feedback):arrow([(a,b),(c,d)],clr,2.1,10)
def mathtext(x,y,t,size=18,m='i',anc='start'):
 return tx(x,y,t,size,False,anc,None,m)
def curve(x,y,lo,hi):
 line(x,y,x,y-hi,feedback,1.22);line(x,y,x+lo,y,feedback,1.22)
def material_inputs():
 begin('Composition')
 x,y=62,137
 # Staggered projected lattice, three distinct site occupancies.
 for r in range(4):
  for j in range(4):
   cx=x-36+21*j+10.5*(r%2);cy=y-28+18.2*r
   for dx,dy in [(21,0),(10.5,18.2),(-10.5,18.2)]:
    if x-38<=cx+dx<=x+38 and cy+dy<=y+29:
     line(cx,cy,cx+dx,cy+dy,pale,1.1)
 for r,row in enumerate(['0010','2100','0102','1000']):
  for j,t in enumerate(row):
   cx=x-36+21*j+10.5*(r%2);cy=y-28+18.2*r
   circle(cx,cy,7.2,[fb_fill,feedback,evidence][int(t)],evidence if t=='2' else cool,1.22)
 cent(x,204,('Composition','合金成分'),14.7)
 end()
 begin('Processing-history')
 x,y=140,171;curve(x,y,90,74)
 thermal=[(x+4,y-4),(x+15,y-64),(x+39,y-64),(x+41,y-24,x+47,y-13,x+52,y-10),(x+59,y-40),(x+78,y-40),(x+80,y-17,x+84,y-8,x+87,y-4)]
 path(thermal+[(x+87,y-1),(x+4,y-1)],'none',0,fb_fill,True)
 path(thermal,feedback,2.45)
 for dx,dy in [(15,64),(39,64),(59,40),(78,40)]:line(x+dx,y-dy+2,x+dx,y-2,initial,1,[2,2])
 mathtext(x-6,y-64,'T',16.4,'i','end')
 mathtext(x+86,y+16,'t',14.9)
 cent(x+42,204,('Processing','工艺历程'),14.7)
 end()
 begin('Tensile-response')
 x,y=258,171;curve(x,y,92,74)
 tensile=[(x+1,y-1),(x+12,y-43),(x+14,y-47,x+20,y-47,x+23,y-51),(x+51,y-77,x+63,y-68,x+80,y-53)]
 path(tensile+[(x+80,y-1)],'none',0,fb_fill,True);path(tensile,feedback,2.45)
 tx(x+19,y-26,'YS',14,False)
 line(x+22,y-39,x+16,y-44,sub,1)
 tx(x+55,y-5,'EF',14,False)
 line(x+1,y-47,x+15,y-47,initial,1.12,[2,2]);circle(x+15,y-47,3,evidence)
 line(x+80,y-53,x+80,y-1,initial,1.08,[3,3]);circle(x+80,y-53,3,white,evidence,1.9)
 mathtext(x-5,y-63,'σ',17,'i','end');mathtext(x+88,y+16,'ε',16)
 cent(x+45,204,('Tensile test','拉伸响应'),14.7)
 end()
def a():
 begin('a-Initial-model')
 framed_panel('a',3,229,('Historical data and first-trial selection','历史数据与首测工艺选择'))
 strong(182,65,('Published experiments','已发表的实验记录'))
 material_inputs()
 line(364,131,379,131,cool,1.4);joint(379,131)
 for yy in (80,183):arrow([(379,131),(379,yy),(402,yy)],cool,1.35,7.8)
 begin('Individual-records')
 strong(530,65,('Initial property model','初始性能预测模型'))
 cap(530,91,('Exclude target and related studies|Keep the fitted model fixed','排除目标及关联来源|拟合后固定模型'),250)
 ar(666,80,712,80,feedback,2.1)
 cent(840,65,('Predicted properties','初始预测性能'),16.3,True)
 cap(840,91,('Yield strength and elongation|Yield strength only for Wang','屈服强度与断裂延伸率|Wang 仅预测屈服强度'),245)
 end()
 begin('Series')
 strong(530,156,('Comparable routes','可比工艺组'))
 cap(530,187,('Same alloy and series|Comparable tensile tests','同一合金、同一系列|拉伸条件可比'),238)
 ar(666,183,712,183,feedback,2.1)
 strong(840,156,('Example series (S measured)','示例中仅 S 已测'))
 trialstrip(840,183,'S',space=42,ww=28)
 path([(966,80),(987,80),(987,183),(966,183)],cool,1.45)
 joint(987,131)
 go(987,131,1025,131)
 strong(1108,65,('First trial','首测'))
 mark(1108,88);specimen(1108,113,53,20,evidence)
 cent(1108,149,'B',16.6,True)
 cap(1108,177,('Highest initial|predicted score','初始预测|综合分最高'),151)
 end()
 end()
def observed():
 begin('Two-observed-errors')
 # Both arrows run from the model prediction to the measured value.
 for j,(name,ci,u,v) in enumerate([(('Start','起点'),'S',229,156),(('Trial 1','首测'),'B',153,253)]):
  y=373+j*46
  specimen(32,y,32,12.5,feedback,True)
  tx(58,y+5,lang(*name)+' ('+ci+')',15.3)
  sgn=1 if v>u else -1
  line(137,y,272,y,pale,1.05)
  arrow([(u,y),(v-8*sgn,y)],feedback,2.1,8)
  circle(u,y,5.6,white,initial,2.1)
  circle(v,y,5.8,feedback)
 end()
def hist():
 begin('Historical-process-pairs')
 line(12,453,272,453,rule,1.12)
 strong(142,482,('Errors in historical pairs','历史工艺对的误差变化'))
 x1,x2=62,224
 y1,y2,y3,y4=537,506,570,561
 line(x1,y1,x2,y2,feedback,2.25)
 line(x1,y3,x2,y4,initial,1.65,[5,4])
 for u,o,p in [(x1,y1,y3),(x2,y2,y4)]:
  line(u,o,u,p,guide,1.18)
  circle(u,p,5.1,white,initial,1.95);circle(u,o,5.3,feedback)
 for x,d,o,p,lbl in [(x1,-1,y1,y3,'i'),(x2,1,y2,y4,'j')]:
  path([(x+d*9,o),(x+d*14,o),(x+d*14,p),(x+d*9,p)],cool,1.18)
  mathtext(x+d*28-5,(o+p)/2+4,'r',18)
  mathtext(x+d*28+2,(o+p)/2+8,lbl,14.25)
 cent(x1,602,('Route i','工艺 i'),14.8,False);cent(x2,602,('Route j','工艺 j'),14.8,False)
 mathtext(117,602,'r',18.2)
 mathtext(125,606,'j',14.2)
 mathtext(137,602,'−',17.5,'r')
 mathtext(156,602,'r',18.2)
 mathtext(164,606,'i',14.2)
 end()
def weight():
 begin('Process-similarity')
 # The two measured routes are on the left. Each of the other three
 # routes is horizontally aligned with both of its predicted densities.
 x0,x1=350,527
 rows=[391,490,589]
 for i,y in enumerate([412,554]):
  for j,v in enumerate(rows):
   z=abs(i*2-j)
   colour=[feedback,'#6198BB','#ABCEE1'][z]
   w=[5.2,2.95,1.6][z]
   path([(x0+18,y),(x0+76,y,x1-76,v,x1-18,v)],colour,w)
 for i,y in enumerate([412,554]):
  specimen(x0,y,37,14,feedback,True)
  cent(x0,y-16,'SB'[i],16.0,True)
 for j,y in enumerate(rows):
  specimen(x1,y,36,14,cool)
  cent(566,y+5.7,'ACD'[j],17.0,True)
 end()
def literature():
 begin('External-comparison')
 rect(12,655,1176,122,rust_wash)
 line(12,655,869,655,rust_rule,1.15)
 line(908,655,1188,655,rust_rule,1.15)
 line(12,777,1188,777,rust_rule,1.15)
 cent(139,686,('Independent study','独立文献对照'),16.45,True)
 cap(139,716,('Ti–6Al–4V example (Fig. 5)','Ti–6Al–4V 实例（图 5）'),259,15.25)
 cent(78,746,('As built','成形态'),15.4)
 ar(119,740,155,740,evidence,1.8)
 cent(202,746,('HIP','热等静压'),15.4)
 ar(254,725,299,725,evidence,1.85)
 cent(422,686,('Reported changes','文献报告的性能变化'),16.45,True)
 for i,t in enumerate([('Yield strength','屈服强度'),('Elongation at fracture','断裂延伸率')]):
  yy=710+30*i;delta=1-2*i
  loc=508 if not zh else 475
  rr(loc-21,yy+5,t,15.25,False)
  arrow([(loc,yy-9*delta),(loc,yy+9*delta)],evidence,2.1,8.5)
 ar(537,725,580,725,evidence,1.85)
 cent(731,686,('Match tested and untested routes','匹配已测与未测工艺'),16.45,True,291)
 cap(731,711,('Alloy, prior processing, treatment|and tensile test conditions','核对合金、前序工艺、处理参数|及拉伸试验条件'),278,15.15)
 cent(731,755,('Use the direction or size of change','采用性能变化方向或幅度'),15.3,False,284)
 path([(853 if zh else 869,750),(889,750),(889,594)],evidence,2.15)
 circle(889,594,3.7,evidence)
 end()
 begin('Series-with-matched-evidence')
 rows=list(csv.DictReader(open((Path(__file__).resolve().parents[3] / 'data/series_audit.csv'),encoding='utf-8-sig')))
 cent(1060,686,('Matches in 5 of 43 series','匹配到文献的系列（5/43）'),16.45,True,254)
 for j,key in enumerate(('Borg','Wang','LPBF')):
  y=709+21*j
  selection=sorted([r for r in rows if r['group'].startswith(key+'/')],key=lambda r:r['group'])
  count=sum(int(r['matched'])>0 for r in selection)
  assert (count,len(selection))==[(1,8),(2,13),(2,22)][j]
  tx(935,y+5,key,14.9,False)
  for i,r in enumerate(selection):
   x=991+6.8*i
   if int(r['matched'])>0:rect(x-2.45,y-6.7,4.9,13.4,evidence)
   else:rect(x-2.15,y-4.4,4.3,8.8,pale)
  rr(1181,y+5,f'{count}/{len(selection)}',14.95,False)
 end()
def bell(cx,bl,w,m,s,h,c,stroke=2,dash=None,tint=None):
 pts=[(cx+w*(k/100-.5),bl-h*math.exp(-.5*((k/100-m)/s)**2)) for k in range(101)]
 if tint:
  path(pts+[(cx+w/2,bl),(cx-w/2,bl)],'none',0,tint,True)
  line(cx+w*(m-.5),bl+3.6,cx+w*(m-.5),bl-5.2,c,1.52)
 path(pts,c,stroke,ds=dash)
def matrix():
 begin('Candidate-distributions')
 # A shared scale for all six plots. The hollow pin is the initial
 # prediction. A short perpendicular mark shows each updated mean.
 x1,x2=707,1071;w=222
 for j,k in enumerate('ACD'):
  base=414+j*99
  p=[.58,.48,.275][j]
  mu=[.34,.42,.433][j];sd=[.106,.15,.127][j];hh=6.32/sd
  for step,cx in enumerate([x1,x2]):
   if j==2 and step:
    bell(cx,base,w,.665,.108,6.32/.108,evidence,2.75,tint=ev_fill)
    bell(cx,base,w,mu,sd,hh,feedback,1.95,[5,4])
   else:
    bell(cx,base,w,mu,sd,hh,feedback,2.35,tint=fb_fill)
   line(cx-w/2,base,cx+w/2,base,initial,1.1)
   if step==0:
    xp=cx+w*(p-.5)
    line(xp,base-53,xp,base,initial,1.6)
    circle(xp,base-53,5.1,white,initial,2.05)
  kc=evidence if j==2 else feedback
  cent(890,base-33,('Matched','已匹配') if j==2 else ('No match','未匹配'),15,j==2)
  arrow([(846,base-18),(934,base-18)],kc,2.1 if j==2 else 1.45,9)
 end()
def b():
 begin('b-Updates')
 framed_panel('b',244,788,('Updating predictions for untested routes','未测工艺的预测更新'))
 for kind,t in [(0,('Initial prediction','初始预测')),(1,('Measured','实测性能')),(2,('After feedback','实测反馈后')),(3,('Reweighted','文献更新后'))]:
  x=([714,837,953,1084] if zh else [636,790,911,1070])[kind]
  if kind==0:circle(x,262.5,5.1,white,initial,2)
  elif kind==1:circle(x,262.5,5.2,feedback)
  else:line(x-9,262.5,x+10,262.5,[feedback,evidence][kind-2],3.3)
  tx(x+(16 if kind<2 else 21),268,t,15.0,False)
 for x,width,t,d in [
   (142,263,('Prediction errors','已测工艺的预测误差'),('Measured minus predicted','实测值减去初始预测值')),
   (437,270,('Transferring corrections','误差校正'),('Weight by process similarity','按工艺相似性加权')),
   (707,257,('Measurement feedback','实测反馈'),('Mean and uncertainty (schematic)','均值和不确定性（示意）')),
   (1071,231,('Literature evidence','文献证据'),('Reweight only if matched','仅对匹配工艺重新加权'))]:
  cent(x,307,t,16.65,True,width)
  cent(x,330,d,14.95,False,width)
 observed();hist();weight();matrix()
 path([(278,397),(293,397),(293,545),(278,545)],cool,1.28)
 joint(293,482);ar(293,482,332,482,feedback,1.8)
 tx(13,637,('Uncertainty depends on process distances and historical error covariance.','根据工艺距离和历史误差协方差估计预测不确定性。'),14.6,False)
 for x in (707,1071):
  cent(x-24,637,('Property value','性能值'),14.55,False)
  ar(x+36,632,x+88,632,sub,1.1)
 literature()
 end()
def objective(x,y,k):
 # Limit sets use the labels in the schematic above.
 start=x-[61,78,61][k]
 p=start
 p+=mathtext(p,y,'arg max',19.6,'r')
 limits=['i ∈ {A, B, C, D}','i ∈ {A, C, D}','i ∈ {S, B, D}']
 mathtext(.5*(start+p),y+19,limits[k],14.25,'r','middle')
 p+=10
 if k==1:p+=mathtext(p,y,'𝔼[',19.65,'r')
 p+=mathtext(p,y,'U',20.1)+.6
 p+=mathtext(p,y,'(',19.7,'r')
 p+=mathtext(p,y,['p','Y','y'][k],19.4)
 p+=mathtext(p,y+4,'i',13.7)
 mathtext(p+1,y,')]' if k==1 else ')',19.7,'r')
def c():
 begin('c-Decision-sequence')
 framed_panel('c',800,1039,('Sequential testing and final selection','两次追加试验与最终保留'))
 line(397 if not zh else 265,810,397 if not zh else 265,824,pale,1.18)
 tx(414 if not zh else 282,823,('Trial 1 retained in 22 series, trial 2 in 21','22 个系列保留首测工艺，21 个系列保留二测工艺'),14.85,False,mx=317 if not zh else 439)
 for i,(t,co) in enumerate([(('Measured','已测'),feedback),(('Untested','未测'),initial),(('Selected for testing','本轮选中'),evidence)]):
  x=([860,970,1085] if zh else [755,887,1019])[i]
  if i==2:mark(x,813)
  else:specimen(x,818,28,11.2,co,i==0)
  tx(x+23,823,t,15.0,False)
 X=[133,443,753,1063]
 Y=895
 for i,(x,t) in enumerate(zip(X,[('Known start','已知起点'),('First trial','首测'),('Second trial','二测'),('Final selection','最终保留')])):
  strong(x,853,t,260)
  trialstrip(x,Y,['S','S','SB','SBD'][i],['','B','D',''][i],space=44,ww=32)
  if i>0:objective(x+1,996,i-1)
 for x in X[:3]:arrow([(x+122,Y),(x+188,Y)],feedback,2.2,10)
 for x,t in zip(X,[('Only S is revealed','仅 S 的实测值已知'),('Highest predicted score','初始预测综合分最高'),('Highest expected score','期望综合分最高'),('Keep the best of S, B and D','保留实测综合分最高者')]):
  cent(x,957,t,15.45,False)
 cap(X[0],992,('S has the lowest score|in the complete series','S 为完整系列中|实测综合分最低的工艺'),245,15.2)
 end()
def supplement():
 # Operations and contrasts follow equations in the main and supplementary methods.
 init('EN','figures/figS6',606)
 def title(j,t):
  letter(10,[24,227,408][j],'abc'[j],t)
 def block(x,y,t,detail,color=feedback,w=329):
  if x==1015 or (x==600 and y>400):
   # Highlight only the outputs and mutually exclusive update paths.
   height=65 if detail.count('|')==0 else 88
   rect(x-w/2-8,y-24,w+16,height,rust_wash if color==evidence else blue_wash)
  cent(x,y,t,16.55,True,w)
  textlines(x,y+25,detail,15.1,20.5,'middle',w)
 begin('a-Mean')
 title(0,'Predictive mean for an untested route')
 block(182,67,'Observed errors','Measured minus predicted at S and trial 1')
 block(182,142,'Historical pairs','Learn how the error changes with processing')
 path([(356,76),(376,76),(376,150),(356,150)],cool,1.25)
 ar(376,113,420,113,feedback,2.0)
 block(600,87,'Transfer the correction','Weight by process similarity|Shrink with sparse data or extrapolation',feedback,336)
 ar(780,113,833,113,feedback,2.0)
 block(1015,87,'Updated mean','Add the correction to the initial prediction|Set negative estimates to zero',feedback,325)
 end()
 line(10,193,1190,193,pale,1.35)
 begin('b-Covariance')
 title(1,'Predictive covariance for the same route')
 block(182,272,'Historical errors','Estimate shared and route-specific variation|Use out-of-sample predictions')
 ar(356,297,420,297,feedback,2.0)
 block(600,272,'Condition on the measured routes','Use distances in process space|Account for measurement noise',feedback)
 ar(780,297,833,297,feedback,2.0)
 block(1015,272,'Updated covariance','Estimate uncertainty in each property|Retain correlations between properties',feedback)
 end()
 line(10,374,1190,374,pale,1.35)
 begin('c-Second-trial')
 title(2,'Second-trial selection with or without a matched comparison')
 cent(182,461,'Candidate distribution',16.55,True)
 bell(182,532,144,.5,.134,48,feedback,2.1,tint=fb_fill);line(110,532,254,532,initial,1)
 cent(182,561,'Updated mean and covariance',15.1,False)
 line(303,508,355,508,feedback,1.6);joint(355,508)
 arrow([(355,508),(355,461),(408,461)],feedback,2.1,9)
 arrow([(355,508),(355,555),(408,555)],evidence,2.1,9)
 block(600,452,'No matched comparison','Keep the distribution after feedback',feedback,336)
 block(600,533,'Matched comparison','Reweight using the direction or magnitude|of the reported property change',evidence,347)
 path([(791,461),(824,461),(824,508)],feedback,1.8)
 path([(791,555),(824,555),(824,508)],evidence,1.8)
 ar(824,508,870,508,feedback,1.9)
 block(1037,482,'Select one route','Rank all untested routes by their|expected composite score',feedback,301)
 end()
 finish()

if __name__=='__main__':
 Path('figures').mkdir(exist_ok=True)
 verify_counts()
 for code in (['EN','ZH'] if '--zh' in sys.argv else ['EN']):
  init(code,'figures/fig1'+('_ZH' if code=='ZH' else ''),1042);a();b();c();finish()
 supplement()
