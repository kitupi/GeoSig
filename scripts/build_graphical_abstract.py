"""Build the IVC graphical abstract from archived figure coordinates; no matching."""
from pathlib import Path
import re
import hashlib
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'manuscript/submission'
OUT.mkdir(parents=True, exist_ok=True)
SOURCE = ROOT / 'manuscript/figures/real_localization_paths.tex'
text = SOURCE.read_text()
# The first archived scope is Bone-18, with complete contour, truth, prediction.
scope = text.split(r'\end{scope}')[0]
paths = []
for style, body in re.findall(r'\\draw\[([^]]+)\]\s*(.*?);', scope, re.S):
    points = re.findall(r'\((-?\d+\.\d+),(-?\d+\.\d+)\)', body)
    if points:
        paths.append((style, [(float(x), float(y)) for x, y in points]))
assert len(paths) == 3, 'Expected complete contour, truth and prediction'
blue, orange, ink = '#0072B2', '#D55E00', '#203044'
plt.rcParams.update({'font.family':'DejaVu Sans', 'pdf.fonttype':42})
fig = plt.figure(figsize=(13.28,5.31), facecolor='white')
fig.text(.035,.91,'GeoSig',fontsize=28,weight='bold',color=ink)
fig.text(.205,.915,'Class shortlisting from isolated contour fragments',fontsize=20,color=ink)
for x in [.27,.69]:
    fig.add_artist(plt.Line2D([x,x],[.17,.81],transform=fig.transFigure,color='#d6dde5',lw=1))
fig.text(.035,.79,'INPUT',fontsize=17,weight='bold',color=blue)
fig.text(.30,.79,'CLASS SHORTLIST',fontsize=17,weight='bold',color=blue)
fig.text(.72,.79,'SEPARATE SPATIAL AUDIT',fontsize=16,weight='bold',color=orange)
ax = fig.add_axes([.045,.34,.18,.39])
xy = paths[1][1]
ax.plot(*zip(*xy),color=blue,lw=3)
ax.set_aspect('equal'); ax.axis('off')
fig.text(.035,.27,'Unknown position,\ndirection and scale',fontsize=18,color=ink,va='top')
fig.text(.245,.51,'→',fontsize=25,color=blue)
fig.text(.30,.67,'70 classes → 35 retained',fontsize=22,weight='bold',color=ink)
grid=fig.add_axes([.31,.40,.34,.20]);grid.set_xlim(0,14);grid.set_ylim(0,5);grid.axis('off')
for i in range(70):
    grid.add_patch(Rectangle((i%14,4-i//14),.84,.78,facecolor=blue if i<35 else '#e1e6ec',lw=0))
fig.text(.30,.32,'95.61% true-class retention',fontsize=21,weight='bold',color=blue)
fig.text(.30,.27,'MPEG-7 · 3,780 conditions\nDifferent gallery and query images',fontsize=18,color=ink,va='top')
ax=fig.add_axes([.75,.38,.19,.33])
for (style,xy),color,lw,ls in zip(paths,['#929da8',blue,orange],[1.2,2.2,2.2],['-','-','--']):
    ax.plot(*zip(*xy),color=color,lw=lw,ls=ls)
ax.set_aspect('equal');ax.axis('off')
fig.text(.72,.32,'90.24% accepted',fontsize=18,weight='bold',color=orange)
fig.text(.72,.27,'Same-origin reference\n3,779 valid hypotheses\np95 ≤ 2% (exploratory)',fontsize=18,color=ink,va='top')
fig.text(.035,.045,'Example: Bone-18, 35% contour. Blue: query. Orange: prediction.',fontsize=18,color=ink)
fig.savefig(OUT/'graphical_abstract.pdf')
fig.savefig(OUT/'graphical_abstract.png',dpi=150)
plt.close(fig)
(OUT/'graphical_abstract_provenance.json').write_text(json.dumps({
 'source':str(SOURCE.relative_to(ROOT)), 'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
 'geometry':'First archived scope: Bone-18.gif, fraction 0.35, applied scale 1; display-normalized coordinates',
 'grid':'Schematic fixed class budget, not per-class scores or the example ranking',
 'class_retention':{'success':3614,'conditions':3780,'protocol':'Disjoint-gallery MPEG-7, all three fractions and scales'},
 'spatial_acceptance':{'success':3410,'valid':3779,'protocol':'Same-origin MPEG-7 oracle audit, complete support, normalized p95 <= 0.02'},
 'note':'Counts are recorded manuscript results. No experiment or matcher executed.',
 'ai_assistance':'ChatGPT/Codex assisted code and layout; geometry derived from archived coordinates, not synthesized.'
},indent=2)+'\n')
