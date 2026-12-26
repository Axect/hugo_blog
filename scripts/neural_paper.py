"""Rebuild data/neural.json and static/neural/paper/*.webp from arXiv:2612.40083v1.

Usage: python3 scripts/neural_paper.py [path/to/paper-v1.pdf]

"""
from pathlib import Path
import sys
from interactive_paper import build

ROOT = Path(__file__).resolve().parents[1]
PDF = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / 'ai_tmp/neural-essay-20261225/paper-v1.pdf'
DATA = ROOT / 'data/neural.json'
OUT = ROOT / 'static/neural/paper'
# id: (page, first words, last words[, mark phrases[, options]])
# Mark phrases split the excerpt into sequential highlights; by default the whole excerpt is marked.
# `mask` paints out words on the excerpt's lines that lie outside it.
CUES = {
    'intro': (1, 'Autoregressive neural samplers build', 'one spin at a time,'),
    'self': (6, 'The sampler is trained without target samples', 'its own samples alone,'),
    'free': (20, 'The training criterion is the dimensionless', 'variational free energy of the model'),
    'reverse': (20, 'The dimensionless free energy of the target', 'the reverse KL divergence'),
    'joint': (20, 'A single temperature-conditioned model', 'jointly at several temperatures'),
    'row': (4, 'Label the elements of a cycle', 'alternately on the two sides of element 1'),
    'klbound': (15, 'No model with reach r can bring', 'below this positive value.'),
    'diagonal': (19, 'In diagonal order, F–J', '227 − 36 = 191, respectively.'),
    'coupling': (8, 'and divide by 4', 'directly with coupling'),
    'ranges': (7, 'the deviation in each of the five', 'same target (Appendix E.6).'),
    'measuredkl': (12, 'There the ESS and the estimated', '0.046 for seed 137.'),
    'susceptibility': (13, 'agree with the Wolff values within 1.3', 'combined standard errors at every size.'),
    'magnet': (2, 'Each spin σ', 'least two elements.'),
    'pi': (2, 'An autoregressive model fixes', 'one at a time.'),
    'pastfuture': (3, 'At step t, sites before', 'form the future.'),
    'spatial': (3, 'A sequential conditional differs', 'all other spins are fixed.'),
    'sequential': (3, 'fixes only the past', 'the future σ4'),
    'induced': (3, 'Summing over the future spin', 'from the original Hamiltonian.'),
    'cancel': (3, 'reappears as the denominator', 'product of the two conditionals.'),
    'panelA': (3, 'drops out of the left spatial', 'the right sequential conditional'),
    'panelB': (3, 'The window covers', 'R(π) = 3 (orange).'),
    'panelC': (3, 'In the folded order,', 'bonded only to spins already generated.'),
    'ringorder': (4, 'At the last step of Fig.', 'no future to sum over,'),
    'ringfold': (4, 'In Fig. 1(c),', 'already generated σ2 and σ4,'),
    'effective': (3, 'On a general lattice, too,', 'the effective past.'),
    'screen': (3, 'Conditioning on these spins', 'out the rest of the past'),
    'count': (5, 'The size of the effective past alone', 'in the effective past.'),
    'width': (5, 'the maximum size of the effective past', 'both quantities to 31.'),
    'longest': (4, 'Such cancellation is impossible', 'a longest bond.'),
    'sufficient': (4, 'The effective past therefore', 'steps. In Fig. 1(c),', ['The effective past therefore lies within the most recent R(π) steps.']),
    'temp': (4, 'The threshold is set by', 'not by thermal correlations.'),
    'reach': (3, 'Each conditional is a normalized', 'of the generation chain.'),
    'short': (4, 'For r < R(π), a distributional', 'cannot remove (Appendix B).'),
    'enough': (4, 'For r ≥ R(π), the representational', 'training are not guaranteed.'),
    'law': (4, 'target (1) can be represented', 'if and only if r ≥ R(π).'),
    'assume': (4, 'a finite lattice, let the', 'two single-spin terms.'),
    'open': (4, 'With open boundaries,', 'the longest span, L.'),
    'periodic': (4, 'With boundaries periodic in', 'becomes the threshold.'),
    'order': (4, 'Changing only the order,', 'also changes the threshold.'),
    'fold': (13, 'On periodic square lattices,', 'to the minimum 2L − 1.'),
    'distance': (17, 'row and column displacement', '(minimum-image convention).'),
    'sort': (17, 'The lattice distance to the base site', 'order of (d, −i, −j).'),
    'right': (17, 'within a shell visits rows', 'with j > 0 first.'),
    'optimal': (17, 'folded-shell order satisfies', 'for every integer L ≥ 3.'),
    'bias': (7, 'We use the term hidden bias', 'in standard observables.', None, {'mask': True}),
    'lost': (8, 'In the r = R − 1 models of', 'one for snake.'),
    'retained': (8, 'In the r = R models, by contrast', 'spins in the same block.'),
    'detour': (10, 'The induced interaction therefore helps', 'both missing bonds.'),
    'volume': (11, 'For the raster order on the periodic', 'N = L 3 at large L,'),
    'area': (11, 'On cubic lattices with even', 'O(L 2 ) = O(N 2/3 )'),
    'numbers': (11, 'The threshold falls from 448', 'to 217 at L = 12,'),
    'train': (12, 'Their ESS is at least 0.9', 'range 0.1 ≤ β ≤ 0.5'),
    'end': (13, 'For finite-state systems with only', 'if and only if r ≥ R(π).'),
    'cost': (2, 'For untrained single-layer models', 'relative to raster.'),
    'speed': (27, 'The time ratio of the two orders', 'and 15 at L = 128.'),
    'epoch': (27, 'They are 5.2 s', 'at L = 32 (a factor of 2.5).'),
    'span': (3, 'Two sites that are neighbors', 'far apart on the chain.'),
    'limit': (2, 'The reach must extend to', 'generation order stretches furthest.'),
    'group': (4, 'It groups the sites', 'and folds each shell.',
              ['It groups the sites at equal lattice distance from a base site into distance shells,']),
    'outward': (4, 'It groups the sites', 'and folds each shell.',
                ['generates the shells from the nearest outward,']),
    'folding': (4, 'It groups the sites', 'and folds each shell.', ['and folds each shell.']),
    'hidden': (13, 'Below it, every bond spanning', 'miss this structural error.'),
    'accuracy': (13, 'What reach suffices at', 'finite accuracy?'),
    'oldest': (2, 'a contiguous window must reach', 'to an ungenerated one.'),
    'probe': (2, 'Mixed differences of the model', 'without reference samples.'),
    'exponents': (13, 'All four effective exponent estimates', 'combined standard errors.'),
    'correction': (13, 'Without importance weights,', 'needed at this size.'),
    'exceptions': (13, 'In two of six trained', 'threshold on the same target.'),
    'intervention': (13, 'At criticality, reweighting', 'by about 0.07 each.'),
}


if __name__ == '__main__':
    build(PDF, CUES, OUT, DATA)
