"""Shared figure settings. Values in typographic points at 183 mm width."""
from pathlib import Path
import matplotlib as mpl
from matplotlib import font_manager
AVAILABLE = {font.name for font in font_manager.fontManager.ttflist}
SANS = next(name for name in ("Arial", "Liberation Sans", "DejaVu Sans") if name in AVAILABLE)
# Two base inks and their tints, shared by main and supplementary figures.
INK = '#142F42'
MUTED = '#405E72'
INITIAL = '#54778E'
FEEDBACK = '#305C7B'
EVIDENCE = '#A03C28'
TITLE = PANEL = '#000000'
DENSITY_FILL = '#C1DEEF'
EVIDENCE_FILL = '#F4CABC'
GRID = '#D7E4EC'
WHITE = '#FFFFFF'
WIDTH = 183 / 25.4
# Sequential scales, identical gain scale for Figs. 2e and 6c.
HIT_RAMP = ['#EFF7FB','#DAEDF7','#B1D6EB','#80B5D4','#5188AC',FEEDBACK]
GAIN_RAMP = ['#FEF4EF','#FBE3D8','#F5CDBA','#ECA98E','#CF7658',EVIDENCE]
RAMP = GAIN_RAMP


def cell_ink(rgba):
    """Choose a legible ink from the cell's actual relative luminance."""
    def linear(x):
        return x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4
    y = sum(w * linear(x) for w, x in zip((.2126, .7152, .0722), rgba[:3]))
    if y < .18:
        return WHITE
    return INK if y > .292 else '#03121C'


def configure():
    mpl.rcParams.update({
      'font.family':SANS, 'font.size':7.0, 'mathtext.fontset':'stixsans',
      'axes.labelsize':7.0,'axes.titlesize':7.5,'axes.titleweight':'bold',
      'axes.edgecolor':'black','axes.labelcolor':'black','axes.titlecolor':TITLE,'axes.linewidth':0.58,
      'axes.spines.top':False,'axes.spines.right':False,'axes.axisbelow':True,
      'text.color':'black','xtick.labelsize':6.7,'ytick.labelsize':6.7,
      'xtick.color':'black','ytick.color':'black','xtick.major.size':2.5,'ytick.major.size':2.5,
      'xtick.major.width':0.55,'ytick.major.width':0.55,'grid.color':GRID,'grid.linewidth':0.36,
      'legend.fontsize':6.8,'legend.frameon':False,'figure.facecolor':WHITE,'axes.facecolor':WHITE,
      'savefig.facecolor':WHITE,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none',
      'lines.markersize':4.2,'lines.linewidth':1., 'svg.hashsalt':'alloy-style-v7'})
def heading(fig,x,y,letter,title,offset=0.023):
    fig.text(x,y,letter,weight='bold',fontsize=9.0,color=PANEL,va='baseline')
    fig.text(x+offset,y,title,weight='bold',fontsize=7.8,color=TITLE,va='baseline')
def save(fig,output,name):
    out=Path(output)
    out.mkdir(parents=True,exist_ok=True)
    fig.savefig(out/(name+'.pdf'),metadata={'CreationDate':None,'ModDate':None})
    fig.savefig(out/(name+'.svg'),metadata={'Date':None})
