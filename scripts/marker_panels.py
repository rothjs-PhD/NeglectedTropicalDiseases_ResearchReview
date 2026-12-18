"""Draw the versioned sequence-distance analysis. Taxonomy never determines a join."""
import csv
import json
from pathlib import Path
from html import escape as esc
from itertools import combinations
from math import isfinite

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT/'docs'/'figures'
MARKERS = {'Eukaryota':'18S rRNA', 'Bacteria':'16S rRNA', 'Viruses':'Flavivirus NS5 protein'}
REASONS = {
    'Onchocerca volvulus':'18S fragment too short',
    'Ancylostoma ceylanicum':'18S fragment too short',
    'Sarcoptes scabiei':'No vetted 18S record in this analysis',
    'Naja naja':'No vetted 18S record in this analysis',
    'Brugia timori':'No vetted 18S record in this analysis',
    'Rabies lyssavirus':'Outside the flavivirus comparison',
    'Chikungunya virus':'Outside the flavivirus comparison',
}

def render(panel, data):
    stem = panel.lower()
    d = json.loads((ROOT/'data'/'phylogeny'/(stem+'.json')).read_text())
    records = d['records']
    rows = {r['taxon']:r for r in data if r['panel']==panel}
    names = {a:n for n,a,_ in records}
    assert len(names)==len(records) and set(names.values())<=rows.keys()
    missing = sorted(rows.keys()-set(names.values()))
    labels = {a:('DENV-'+str(i+1) if n=='Dengue virus' else n) for i,(n,a,_) in enumerate(records)}
    nearest = {k:1. for k in names}
    assert [(i,j) for i,j,_,_ in d['pairs']]==list(combinations(range(len(records)),2))
    with (DEST/(stem+'-distances.csv')).open('w',newline='') as f:
        out = csv.writer(f)
        out.writerow(['taxon_a','accession_a','taxon_b','accession_b','compared_sites','differences','p_distance','identity_percent'])
        for i,j,count,diff in d['pairs']:
            assert 0 <= diff <= count <= d['retained'] and count >= 750
            a,b = records[i][1],records[j][1]
            p = diff/count
            out.writerow([labels[a],a,labels[b],b,count,diff,round(p,9),round(100*(1-p),5)])
            for k in (a,b): nearest[k]=min(nearest[k],p)
    with (DEST/(stem+'-records.csv')).open('w',newline='') as f:
        out=csv.writer(f)
        out.writerow(['atlas_taxon','label','marker','accession','interval_zero_based_half_open','record_url'])
        for n,a,c in records:
            out.writerow([n,labels[a],MARKERS[panel],a,c,'https://www.ncbi.nlm.nih.gov/nuccore/'+a])
        for n in missing: out.writerow([n,n,REASONS.get(n,'Unplaced'),'','',''])
    # A midpoint within a terminal edge creates a complementary clade
    # containing every other tip. Its split is trivial, not 0% support.
    def informative(n):
        return len(n)>2 and n is not d['tree'] and not (
            n in d['tree'][2] and any(len(c)==2 for c in d['tree'][2]))
    def nwk(n):
        label = labels[n[1]].replace(' ','_') if len(n)==2 else '('+','.join(map(nwk,n[2]))+')'+(str(n[1]) if informative(n) else '')
        return label+':'+str(n[0])
    (DEST/(stem+'.nwk')).write_text(nwk(d['tree'])+';\n')
    def extent(n):
        assert isfinite(n[0]) and n[0]>=0
        return n[0]+(max(map(extent,n[2])) if len(n)>2 else 0)
    scale=427/extent(d['tree'])
    height=174+len(names)*33+(58+len(missing)*33 if missing else 0)+(48 if panel=='Viruses' else 0)
    parts=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1140 {height}" width="1140" height="{height}" role="img" aria-label="{MARKERS[panel]} neighbor-joining tree" font-family="Arial,sans-serif">', '<rect width="100%" height="100%" fill="white"/>']
    def label(x,y,s,size=16,color='#213f42',weight=400):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}">{esc(s)}</text>')
    def line(x,y,u,v,color='#274f55',style=''):
        parts.append(f'<line x1="{x:.3f}" y1="{y}" x2="{u:.3f}" y2="{v}" stroke="{color}" stroke-width="1.8" {style}/>')
    label(22,31,MARKERS[panel]+'   /   '+str(len(names))+' sequences',22,weight=700)
    label(22,57,f"Neighbor joining   ·   {d['retained']:,} retained columns   ·   200 bootstrap replicates",15)
    label(22,85,'Solid ≥70% support or terminal branch     Dashed <70%',14,'#526b72')
    for x,s in [(480,'ORGANISM'),(792,'ACCESSION'),(977,'BEST MATCH')]:label(x,85,s,14,'#526b72',700)
    seen=[]
    def draw(n,start):
        x=start+n[0]*scale
        if len(n)==2:
            a=n[1]
            y=112+len(seen)*33
            seen.append(a)
            line(x,y,465,y,'#c1d1d2','stroke-dasharray="1 4"')
            parts.append(f'<circle cx="{x:.3f}" cy="{y}" r="3" fill="#16756d"/>')
            label(480,y+6,labels[a],18,weight=700 if rows[names[a]]['status']=='WHO NTD' else 400)
            label(792,y+6,a,16,'#4a606b')
            label(977,y+6,f'{100*(1-nearest[a]):.2f}%',17)
        else:
            yy=[draw(c,x) for c in n[2]]
            y=(min(yy)+max(yy))/2
            line(x,min(yy),x,max(yy))
        if n is not d['tree']:
            weak=informative(n) and n[1]<70
            line(start,y,x,y,'#927040' if weak else '#274f55','stroke-dasharray="4 3"' if weak else '')
        return y
    draw(d['tree'],22)
    assert sorted(seen)==sorted(names)
    y=112+len(seen)*33
    line(22,y,22+.05*scale,y)
    label(22,y+23,'0.05 distance units',14)
    label(480,y+8,'Best match = highest pairwise identity in this panel',15)
    y+=48
    if panel=='Viruses':
        label(22,y,'DENV-1 through DENV-4 share one profile',16)
        label(480,y,'Dengue virus',18)
        y+=48
    if missing:
        label(22,y,'UNPLACED   /   No comparable sequence included',16,'#80522b',700)
        for n in missing:
            y+=33
            label(22,y,REASONS.get(n,'Awaiting marker review'),16)
            label(480,y,n,18)
    return '\n'.join(parts+['</svg>'])

def resources(panel,prefix='',selected=None):
    stem=panel.lower()
    files=[('Pairwise identities',stem+'-distances.csv'),('NCBI accessions',stem+'-records.csv'),
           ('Newick tree',stem+'.nwk'),('Full-size figure','ntd_'+stem+'.svg')]
    links=' &nbsp; · &nbsp; '.join(f'<a href="{prefix}figures/{path}" target="_blank" rel="noopener">{label}</a>' for label,path in files)
    return comparison(stem,selected)+f'<p>{links}</p>'+"""<details><summary>How to read these distances</summary>
    <p>Each panel compares one marker. The horizontal scale estimates differences per aligned site.
    Vertical spacing and dotted guides carry no distance information. The midpoint is a display choice.
    It does not identify an ancestor. The CSV gives the observed identity for every pair.</p>
    <p>One versioned NCBI record per tip. 18S and 16S compare nucleotides. NS5 compares amino acids
    for the four dengue serotypes and yellow fever. The other viruses lack a comparable flavivirus NS5.
    No distances span panels. Unplaced profiles have no inferred branch.</p>
    <p><a href="https://pubmed.ncbi.nlm.nih.gov/23329690/">MAFFT 7.505</a> (L-INS-i) aligned each panel.
    Columns needed unambiguous residues in at least 90% of records. Within each pair, gaps and ambiguous
    sites were excluded. Distance is the fraction of differing sites without a multiple-hit correction.
    <a href="https://pubmed.ncbi.nlm.nih.gov/3447015/">Neighbor joining</a> estimates branches from these distances.
    Negative estimates were set to zero. Dashed internal edges have less than 70% support in 200 column
    bootstrap replicates. Newick internal labels give percentages for unrooted splits.</p>
    <p>Single markers can miss species differences or misplace deep branches. Equal sequences and
    zero-length edges do not resolve species order. These trees cannot measure whole-genome identity,
    divergence time or drug susceptibility.</p></details>"""

def comparison(stem,selected):
    d=json.loads((ROOT/'data'/'phylogeny'/(stem+'.json')).read_text())
    choices=[('DENV-'+str(i+1) if n=='Dengue virus' else n) for i,(n,_,_) in enumerate(d['records'])]
    first=next((i for i,r in enumerate(d['records']) if r[0]==selected),0)
    other=min((diff/sites,-sites,j if first==i else i)
              for i,j,sites,diff in d['pairs'] if first in (i,j))[2] if selected else 1
    intro='Compare markers'
    if selected and d['records'][first][0]!=selected:
        intro='Unplaced profile · compare other records'
    elif selected:
        intro='Compare markers · closest match preselected'
    def select(idx):
        options=''.join(f'<option value="{i}"'+(' selected' if i==(first,other)[idx] else '')+'>'+esc(name)+'</option>'
                        for i,name in sorted(enumerate(choices),key=lambda item:item[1]))
        return f'<select style="max-width:100%;padding:6px" aria-label="Sequence {idx+1}">{options}</select>'
    pairs=json.dumps({f'{i}-{j}':[n,m] for i,j,n,m in d['pairs']},separators=(',',':'))
    return (f'<div data-pairs="{esc(pairs)}" style="padding:12px;background:#edf6f3;margin:10px 0">'
            f'<strong>{intro}</strong> &nbsp; {select(0)} and {select(1)}'
            '<output style="display:block;margin-top:8px" aria-live="polite"></output>'
            """<script>
    (() => {
      const box=document.currentScript.parentElement, pairs=JSON.parse(box.dataset.pairs);
      const [a,b]=box.querySelectorAll('select'), out=box.querySelector('output');
      function update(){
        const key=[+a.value,+b.value].sort((x,y)=>x-y).join('-');
        if(!pairs[key]){out.textContent='Choose two different records.';return;}
        const [sites,diff]=pairs[key];
        out.textContent=((sites-diff)*100/sites).toFixed(3)+'% identity · '+diff+
          ' differences across '+sites+' comparable sites'+(diff===0?' · This marker cannot distinguish the pair.':'');
      }
      box.addEventListener('change',update);
      update();
    })();
    </script></div>""")
