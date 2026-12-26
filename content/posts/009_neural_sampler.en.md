---
title: "How much does AI need to remember?"
slug: neural-sampler
layout: interactive
arxiv: "2612.40083"
version: v1
experience: neural
preview: neural
images: ["/neural/share-en.png"]
topic: "Physics notes · Neural samplers"
kicker: "One paper, one blackboard"
headline: "How much<br>does AI need<br>to <em>remember?</em>"
datasets:
  paper-data: neural
  sample-data: lecture_samples
  math-data: lecture_math
date: 2026-12-25T09:00:00+08:00
description: "Two tiny magnets sit side by side. How can an AI forget one before it reaches the other?"
tags: [physics, machine learning]
---

{{< experiment magnet 01 "The magnet" >}}
## One rule for a whole world

Imagine a sheet of tiny magnets. Each points up or down. Neighbors prefer to point the same way, but heat keeps shaking things up.

**Switch between cold and hot.** Dark tiles point up, light tiles down. Pause and flip a single tile. Which other tiles feel the change directly? On this sheet, opposite edges touch, so even a corner has four neighbors.

Physicists call this the **Ising model**. They often need many snapshots of a magnet in equilibrium. Some patterns are much more likely than others. The challenge is to draw each pattern with the right probability.

For a central spin s, the four bonds contribute −J s hᵢ, where hᵢ is the sum of its neighbors. Normalize the two Boltzmann weights and draw a new value for s. Repeating this heat-bath update at randomly chosen sites at fixed temperature approaches the equilibrium distribution. Successive samples may remain correlated.

Cold favors alignment. Heat favors disorder. Near the transition, patches appear on many scales, even though each spin directly interacts only with its neighbors. The typical distance over which spins fluctuate together is called the correlation length. On an infinite sheet it diverges at the critical point. Our little sheet is finite, and it can take a long time to settle.
{{< /experiment >}}

## Learning without target samples

Local updates revisit an existing configuration. An autoregressive sampler starts from an empty lattice and draws each spin once. A network approximates the sequential conditional probabilities. Their product defines the model distribution q.

Samples from q estimate the dimensionless variational free energy L = ⟨βH + ln q⟩. Substituting the Boltzmann distribution into reverse KL gives D_KL(q ∥ p) = L + ln Z ≥ 0. At fixed temperature the offset is independent of the model, so lowering L requires neither Z nor target samples. The paper trains one network across temperatures. How much of the past must that network see?

{{< experiment unfold 02 "The blind spot" >}}
## Next door, four steps away

A language model writes one token at a time. Our neural sampler chooses a direction for one magnet, or **spin**, at a time. It assigns probabilities to up and down, then draws one.

The generation order π assigns each site x a unique turn t. Conversely, xₜ = π⁻¹(t) is the site drawn at turn t. For any order, the chain rule factors the joint probability into the product of the probabilities for each spin given its past.

Consider a four-spin Ising ring with no external field and K = J/(kT). Fix spins 2 and 4. The spatial conditional obeys **p(σ₃ | σ₁, σ₂, σ₄) = p(σ₃ | σ₂, σ₄)**. Flipping spin 1 has no effect on spin 3.

Generate the spins in order 1, 2, 3, 4 instead. At turn 3 we must sum over the two values of spin 4. The sequential conditional is **p(σ₃ | σ₁, σ₂) ∝ exp(Kσ₂σ₃ + K′σ₁σ₃)** with K′ = ½ ln cosh(2K). Summing over the future induces an effective coupling between non-neighbors.

The numbers on this open grid are turns, not spin values. The **memory window** (reach, *r*) counts consecutive past turns. Start immediately before the gold tile and count backward. Don’t count the gold tile itself.

**Find 7, then look straight up.** A window of 3 covers turns 4, 5 and 6. Neighbor 3 is four steps back: 7 − 3 = 4. It just misses the window.

Press **Unfold**. The sites move, but every link keeps its endpoints. Now increase memory from 3 to 4. What happens to the dashed red links?

A broken link means that the model cannot express that direct interaction. It does not mean the two spins stop moving together. We’ll come back to this distinction.
{{< /experiment >}}

Cut the chain just before the current turn. Past spins bonded to the current or a future spin form the **effective past**. Fixing these spins screens out the rest of the past. A contiguous window must extend back to the earliest of them. On the periodic 16 × 16 lattice the effective past contains at most 32 spins in both row orders, but the required reach is 240 for raster and 32 for folded rows.

> **The longest link sets the memory requirement.**
>
> Count the steps between each pair of neighbors in the sequence. The largest count is the shortest window that allows an exact model.

{{< experiment puzzle 03 "The ordering puzzle" >}}
## Same magnet. Different memory.

Bring back the wrapping edges. In row order, sites 1 and 13 are neighbors across the seam. Suddenly the minimum window is 12.

**First, break the four-way tie.** Swap an outlined tile with one in the middle. Can you reduce the number of longest links, then bring the longest span below 12? Switch off wrapping to see how much the seam matters.

Try **Folded shell** with wrapping on. Start at one site and visit the rings of equally distant sites around it, folding each ring into an order that keeps neighbors close. The minimum window drops to **7**. Not a single physical interaction changed.

On a periodic 128 × 128 grid, sampling took about 1/15 of the time and used 1/34 of the peak allocated memory with folded shell instead of rows. This benchmark used untrained single-layer models, each at its own minimum window. It measures generation cost, not training speed or accuracy.

We timed training separately. One epoch fell from 40.9 to 16.1 seconds at 32 × 32 but rose slightly from 2.0 to 2.2 seconds at 8 × 8. Smaller grids need not benefit. See Fig. 9 and Appendix F.5.

For a finite set of spins with finitely many states and finite energies, take the actual pair interactions of the target distribution. Let π give each site its position. The longest span is <strong>R(π) = max |π(i) − π(j)|</strong> over interacting pairs. A sampler conditioned only on the last r spins can represent the exact distribution if and only if <strong>r ≥ R(π)</strong>, when each conditional can be any probability function of that window. This does not guarantee that a particular network will learn it. Memory here counts consecutive spins, not bytes or model parameters.

In the log of the sampler’s probability, every term involves just one new spin and its window. If two spins never share a term, there can be no direct interaction between them. Conversely, if every bond fits, no earlier spin outside the window touches the present or future directly. With the window fixed, contributions from the more distant past cancel when computing the next conditional. See the paper, Section II.
{{< /experiment >}}

<div id="shell" data-lab="shell"></div>

## What if we heat it up?

The patches in the first experiment grow and shrink. Yet on that 16 × 16 sheet, the first and last rows are neighbors. Reading across each row puts them 15 × 16 = **240 steps** apart, hot or cold.

For fixed bonds and a fixed order, **the minimum window for exact representation stays the same at every finite positive temperature**. How well a trained model approximates the distribution can still change dramatically.

{{< experiment xray 04 "The hidden bias" >}}
## When the average looks right

Suppose a model reproduces the average energy. Can we trust that it learned the interactions that produced it?

**Make a prediction, then compare the maps.** The Hamiltonian is the rule that assigns energy to a pattern. We can read the rule back from the probabilities the AI learned. An extra interaction can help keep spins aligned even across a missing link.

Here’s how to investigate. Hold every other spin fixed. Flip one of the pair. Does the effect on the model’s log probability depend on which way the other spin points? You can ask the model itself, without needing a collection of correct snapshots.

A direct interaction outside the window vanishes by construction. The surprising part was what stayed: at each system’s primary test temperature, every target bond inside the window remained detectable in all 426 two-dimensional models. That was a result of training, not a guarantee of the architecture. A detectable interaction need not have the right strength.

Normalized effective sample size (ESS) measures how evenly samples contribute after weighting. A value near 1 means the measured weights are similar, not that every bond is correct. Below the minimum window an Ising model reached 0.949. At or above it a clock model scored 0.897. For the clock models we selected the lower validation loss of two runs per seed. With first runs alone, ESS at the minimum ranged from 0.54 to 0.98. A single ESS cutoff cannot separate the groups across the three systems.
{{< /experiment >}}

## How often was the error hidden?

Usually the deviations were larger below threshold. In 218 of 222 such models, energy was lower, the Binder cumulant higher, and long-wave fluctuations weaker. Of six models missing only one or two bonds, **two** had deviations in all five observables within the respective ranges of 51 models with sufficient reach on the same target.

A biased sampler can still be useful. If it gives every possible pattern a positive probability, we can correct averages by reweighting its samples. The correction may need many samples if some important patterns are very rare. It fixes estimates, not the missing interactions.

> **A convincing snapshot can hide a missing law.**
>
> The same geometry that tells us where to look for an error also tells us how to design a better sampler.

{{< experiment cube 05 "Into three dimensions" >}}
## From a volume to a surface

A cube adds another direction for neighbors to drift apart in the sequence. **Rotate the cube and switch orders.** Find the oldest spin that still matters to a spin yet to come. Watch how far back the sampler must look to keep it.

For a periodic cube with 12 spins along each edge, there are 1,728 spins. Reading through it row by row requires a window of **1,584**. The Karakhanyan-Riordan order needs **217**.

As the cube grows, the first window grows like its volume. The second grows like the area of a surface. This is a result about the window, not a claim that the entire simulation takes only surface-sized work.

For the 12³ Ising model with the first spin fixed, we trained two networks with a memory window of 217. Each could take temperature as an input. Both achieved normalized ESS of at least 0.9 at all 11 test temperatures. At the bulk critical point the values were 0.910 and 0.909. This experiment is distinct from the geometry calculated in the cube.
{{< /experiment >}}

## Did it capture the fluctuations?

Near a phase transition, small changes can have large effects. To test how those fluctuations grew with size, we compared the neural samples with a traditional simulation called the Wolff algorithm. We corrected the neural results by giving more weight to patterns the sampler produced too rarely and less to those it produced too often.

The correction mattered. Without it, at size 12 the neural samples overestimated susceptibility by 1.4% to 2.1% at the five temperatures closest to criticality in the scan.

How much must this sampler remember to **represent the distribution exactly**? Draw the interactions, choose an order, and measure the longest link. You can do that before training. How much less you can remember for a given margin of error is still an open question.
