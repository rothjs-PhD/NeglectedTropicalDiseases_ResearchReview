"""Offline refresh: Python 3.12, biopython 1.89 and numpy 2.3.5.
Run with panel name, MAFFT alignment FASTA (accession.version IDs), and
pipe-delimited map (taxon|accession.version|source interval) in alignment order.
"""
import json, sys
from collections import Counter
from pathlib import Path
import numpy as np
from Bio import AlignIO
from Bio.Phylo.TreeConstruction import DistanceMatrix, DistanceTreeConstructor

def calculate(panel, alignment, mapping):
    entries = [line.split('|') for line in Path(mapping).read_text().splitlines()]
    ids = [r[1] for r in entries]
    aln = AlignIO.read(alignment, 'fasta')
    assert ids == [r.id for r in aln] and len(set(ids)) == len(ids)
    alphabet = 'ACDEFGHIKLMNPQRSTVWY' if panel == 'Viruses' else 'ACGT'
    x = np.array([list(str(r.seq).upper()) for r in aln])
    ok = np.isin(x, list(alphabet))
    mask = ok.mean(axis=0) >= 0.90
    i,j = np.triu_indices(len(ids),1)
    valid = (ok[i] & ok[j])[:,mask]
    diff = valid & (x[i] != x[j])[:,mask]
    sites = valid.sum(axis=1)
    mismatches = diff.sum(axis=1)
    assert sites.min() >= 750
    def nj(distances):
        a = np.zeros((len(ids),len(ids)))
        a[j,i] = distances
        return DistanceTreeConstructor().nj(DistanceMatrix(ids,[r[:k+1].tolist() for k,r in enumerate(a)]))
    tree = nj(mismatches/sites)
    def split(node):
        side = {t.name for t in node.get_terminals()}
        return min(tuple(sorted(side)),tuple(sorted(set(ids)-side)))
    rng = np.random.default_rng(42)
    support = Counter()
    for _ in range(200):
        w = rng.multinomial(mask.sum(), np.full(mask.sum(),1/mask.sum()))
        sample = nj((diff @ w)/(valid @ w))
        support.update({split(n) for n in sample.get_nonterminals() if n != sample.root})
    clipped = 0
    for n in tree.find_clades():
        if (n.branch_length or 0) < 0:
            clipped += 1
            n.branch_length = 0.
    tree.root_at_midpoint()
    tree.ladderize()
    def node(n):
        length = round(max(0,n.branch_length or 0),9)
        if n.is_terminal():
            return [length,n.name]
        return [length,support[split(n)]/2,[node(c) for c in n.clades]]
    return dict(panel=panel,records=entries,columns=len(mask),retained=int(mask.sum()),
                pairs=np.stack([i,j,sites,mismatches],axis=1).tolist(),clipped=clipped,tree=node(tree.root))

if __name__ == '__main__':
    result = calculate(*sys.argv[1:])
    path = Path(__file__).resolve().parents[1]/'data'/'phylogeny'/(result['panel'].lower()+'.json')
    path.write_text(json.dumps(result,separators=(',',':'))+'\n')
