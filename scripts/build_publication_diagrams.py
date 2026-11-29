"""Render current analysis and public-app distribution diagrams without analysis."""
from pathlib import Path
import os
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'tmp/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,FancyArrowPatch


def canvas(title,note,height=9):
    fig,ax=plt.subplots(figsize=(14,height))
    fig.subplots_adjust(left=.02,right=.98,top=.88,bottom=.03)
    ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
    fig.suptitle(title,y=.97,fontsize=20,color='#19354a')
    fig.text(.5,.915,note,ha='center',fontsize=11,color='#5b7181')
    return fig,ax


def box(ax,x,y,w,h,label,private=False):
    ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=.012',
        facecolor='#fbf0dc' if private else '#edf5f8',edgecolor='#ad8a4a' if private else '#638397',linewidth=1.2))
    ax.text(x,y,label,ha='center',va='center',fontsize=11,color='#19354a',linespacing=1.45)


def arrow(ax,a,b):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=15,color='#708b9e',linewidth=1.3))


def save(fig,root,name):
    target=Path(root)/'docs/appendix/diagrams';target.mkdir(parents=True,exist_ok=True)
    preview=Path(root)/'outputs/publication_candidate_2026-11-29';preview.mkdir(parents=True,exist_ok=True)
    svg=target/(name+'.svg')
    with plt.rc_context({'svg.fonttype':'none'}):fig.savefig(svg,facecolor='white',bbox_inches='tight')
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
    fig.savefig(preview/(name+'.png'),dpi=180,facecolor='white',bbox_inches='tight')
    plt.close(fig)


def build(root=ROOT):
    fig,ax=canvas('Current experiment-to-app workflow','Six animals, three per condition; twelve physical sections; HK1 and PFKP analysed separately',10)
    box(ax,.5,.95,.92,.065,'Numerical marker exports and original instructions stay local; raw inputs are ignored by Git',True)
    box(ax,.17,.79,.285,.13,'Verify hashes and section identity\nRegister 15 measured panels\nExclude repeat exports once')
    box(ax,.5,.79,.285,.13,'One canonical PLA population\nUnique joint-marker linkage only\nUnknown matches stay unknown')
    box(ax,.83,.79,.285,.13,'Saved 2D transforms\nPreserve native coordinates\nBounding-box midpoint proxies')
    for x in [.17,.5,.83]:arrow(ax,(x,.905),(x,.868))
    box(ax,.5,.59,.92,.13,'32 supported section-bin measurements\nCounts/sums: empty bins contribute assumed zero. Object statistics: required data and denominators must exist.\nPartner-object populations remain separate; no invented tissue masks or physical calibration.')
    for x in [.17,.5,.83]:arrow(ax,(x,.715),(x,.67))
    box(ax,.5,.405,.92,.105,'Average section values equally within each condition; report measurement-specific N\nCompare Running minus Homecage, percent change or log2 fold change; undefined ratios stay undefined')
    arrow(ax,(.5,.51),(.5,.47))
    box(ax,.17,.225,.285,.13,'Four interactive 2D views\nFinest supported detail\nLight/dark interface only')
    box(ax,.5,.225,.285,.13,'Windows and marker combinations\nPer-animal values and support\nTables below maps; provenance')
    box(ax,.83,.225,.285,.13,'8K PNG and vector SVG\nVisible-bin and section tables\nNo added biological replicates')
    for x in [.17,.5,.83]:arrow(ax,(x,.34),(x,.305))
    box(ax,.5,.055,.92,.065,'Executed notebook, selected derived caches and portable offline app; coverage remains uncertain')
    for x in [.17,.5,.83]:arrow(ax,(x,.145),(x,.1))
    save(fig,root,'current_analysis_flow')
    fig,ax=canvas('Local inputs to the public portable Explorer','Raw source files stay local. Published app, figures and selected caches contain derived measurements.',8)
    box(ax,.2,.82,.33,.19,'Raw CSVs, microscopy and PDFs\ndata/ and source-input folders\nIgnored by Git; not in the app ZIP',True)
    box(ax,.73,.82,.43,.19,'Public code and selected derived caches\nValidated calculations and saved results\nSample metadata, coordinates and figures')
    arrow(ax,(.38,.82),(.495,.82))
    box(ax,.25,.49,.39,.18,'Build the full offline index.html\nExact saved measurements and UI\nLoose HTML remains local/untracked')
    box(ax,.75,.49,.39,.18,'Package COMET_Explorer.zip\nOnly index.html + separate hash manifest\nCompressed app is below the Git file limit')
    arrow(ax,(.73,.71),(.25,.6));arrow(ax,(.46,.49),(.54,.49))
    box(ax,.25,.15,.39,.18,'GitHub public repository\nLatest code, guides and diagrams\nSelected derived results + portable ZIP')
    box(ax,.75,.15,.39,.18,'Download / clone, validate and unpack\nMac launcher or Python server extracts\nOpen the same HTML offline')
    arrow(ax,(.75,.38),(.25,.26));arrow(ax,(.46,.15),(.54,.15))
    save(fig,root,'distribution_flow')


if __name__=='__main__':build()
