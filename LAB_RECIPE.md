# Lab recipe: testing anyon statistics on a Y-junction with cold atoms
**Simulation study, no lab data.** Source: Kwan et al., Science 386, 1055 (2024), read as arXiv 2306.01737v1.
Every number is **[P]** from the paper, **[A]** my assumption, or **[S]** my simulation.

**Verdict: the full test is not realistic with the paper's method.** Its phase acts only when an atom hops onto an *occupied* site. Strongly
repelling atoms never do that, so A goes to 0. A 4-site test at U = 2J could work if the junction is built, but it tests the paper's on-site
phase, not an exchange of two atoms through the junction.

**Recipe (4 sites).** Two 87Rb atoms; tilt 800 Hz per site, U0/h = 210 Hz, J/h = 10.6 Hz, τ = ħ/J = 15.0 ms [P]. Start with one atom on the
start arm and one on the junction; α = ±0.5, U = 2J, hold 1.3τ = 20 ms [A]. Alternate +α and −α. Keep pictures with exactly two atoms; pairs on
one site image as empty [P], which costs 35% of runs [S]. A = [Dn(+α) − Dn(−α)] / 2, where Dn = atoms on arm 1 − atoms on arm 2.

## 1. U needed [S]
| Phase | 4 sites | 7 sites |
|---|---|---|
| Paper's | best −0.18 at 2.4J; −0.04 at 20J; then 0 | best +0.21 at 2.1J; −0.02 at 20J; then 0 |
| Full Y-anyon (also depends on another arm) | 90% of hard-core A (0.68) from 7.6J | 90% of 0.61 from 83J |

The paper shows effective U only from −6J to 6J [P].

## 2–3. Errors, and runs per setting for 3σ / 5σ (paper's phase, U = 2J) [S]
| Error | Size | 4 sites | 7 sites, 4τ |
|---|---|---|---|
| none | | A = −0.178; 100 / 277 | A = +0.211; 128 / 354 |
| atom loss | keeps 95% at 0, 60% at 4τ [P] | 122 / 339 | 213 / 590 |
| detection | 1% misread per site [A] | 104 / 289 | 137 / 381 |
| disorder | tilt 3 Hz = 0.28J [P]; random 0.1J [A] | 110 / 306 | **1,823 / 5,063** |
| timing | 0.05τ; J 2% [P] | 107 / 297 | 145 / 403 |
| phase | 0.05π [A] | 103 / 285 | 152 / 420 |
| U; dephasing | 0.4J; 0.44 s [P] | 107 / 296; 114 / 316 | 210 / 583; 284 / 789 |
| **all** | | **A = −0.151 ± 0.024; 188 / 521** | **lost: wrong sign in 40% of cases** |

**Disorder kills first, mainly the tilt error.** Seven sites need the tilt to 1.5 Hz, twice as good as the paper; more runs cannot fix it.
Four sites tolerate 2.25 times the disorder used here. The full phase at U = 20J with all errors gives 0.38 ± 0.19 on 4 sites and is lost on 7.

## 4. Nulls and fakes [S]
A stays zero at finite U for bosons, fermions, one atom, and a plain magnetic phase. For bosons and fermions this is automatic, because
the ± settings are then the same experiment. Dn alone is not zero at α = 1 (up to 0.68). **These can fake the signal:**
1. **The on-site phase itself:** A ≠ 0 with no exchange through the junction. An exchange signal must survive U ≥ 20J; the paper's phase does not.
2. **Drift between ± runs:** a 0.28J tilt change gives 0.08.
3. **A 0.1J leak between two arms plus a magnetic phase that flips with α:** 0.07. A one-atom run exposes it.
4. **The drive itself:** up to 0.08 for one atom with equal tilts on both axes.

## 5. What the lab must build (not in the paper)
1. **The Y-junction:** the paper used straight chains. It needs hopping and tilt along two axes, plus light walls around the sites.
2. **A phase set by an atom on another arm,** essential for the exchange test. It needs forces between sites, e.g. Rydberg or dipolar atoms [A].
3. **Separate drives and unequal tilts per axis.** Virtual hopping shifts energies by about 14 Hz, more than J. Ideal A is −0.16. Equal tilts gave the
   wrong sign (+0.09); 800/650 Hz gave −0.15 and 800/900 Hz gave −0.09 [S].

**Limits:** the drive simulation is only a warning. On the paper's straight chain it gave the right direction but 25–50% of the ideal size.
It omits higher bands and heating. U and the hold time were chosen on the error-free model.

![Signal against U, and error margins](fig_lab_recipe.png)
