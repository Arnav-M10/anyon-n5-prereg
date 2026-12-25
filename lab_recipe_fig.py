import json, math, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, lab_recipe_sim as R
X = json.load(open("lab_recipe_extra.json")); B, O, INK, MUT = "#257de0", "#f47230", "#0b0b0b", "#52514e"
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 9.5, "axes.edgecolor": "#c3c2b7", "axes.labelcolor": MUT, "xtick.color": MUT, "ytick.color": MUT, "text.color": INK})
f, (a, b) = plt.subplots(1, 2, figsize=(10, 4.3), gridspec_kw=dict(width_ratios=[1.15, 1], wspace=.42), facecolor="#fcfcfb")
S, Hc = R.Y(1), R.Y(1, hard=True); U = np.linspace(0, 40, 321)
fu = [R.signal(S, np.array([3.9]), U=u, ec=-2., model="full")[0][0] for u in U]; pa = [R.signal(S, np.array([1.3]), U=u, model="paper")[0][0] for u in U]
a.axvspan(0, 6, color="#f0efec", zorder=0); a.axhline(0, color="#c3c2b7", lw=1); a.plot(U, fu, color=B, lw=2); a.plot(U, pa, color=O, lw=2)
a.text(3, .93, "range shown\nin the paper", ha="center", va="top", fontsize=8, color=MUT); a.set_ylim(-.3, .95); a.set_xlim(0, 40)
a.text(39.5, .60, "Phase that also depends on another arm\n(not shown in the paper): survives", ha="right", va="top"); a.text(39.5, -.09, "The paper's phase: fades to zero", ha="right", va="top")
a.set_xlabel("Interaction U / J"); a.set_ylabel("Signal A at α = 0.5"); a.set_title("4-site Y: does the signal survive large U?", loc="left", fontsize=10.5, weight="bold")
E = [("disorder", "Tilt + site disorder"), ("U", "Interaction U"), ("timing", "Timing"), ("phase", "Statistical phase"), ("loss", "Atom loss"), ("dephasing", "Dephasing"), ("detection", "Detection")]
k4, k7 = X["paper 4 errors"]["kill_scale_fine"], X["paper 7 errors"]["kill_scale_fine"]; y = np.arange(len(E))[::-1]
for i, (e, n) in zip(y, E): b.plot([k7[e], k4[e]], [i, i], color="#e1e0d9", lw=2, zorder=1)
b.scatter([k4[e] for e, _ in E], y, s=70, color=B, edgecolor="#fcfcfb", lw=1.5, zorder=3, label="4 sites"); b.scatter([k7[e] for e, _ in E], y, s=70, marker="s", color=O, edgecolor="#fcfcfb", lw=1.5, zorder=3, label="7 sites")
b.axvline(1, color=INK, lw=1, ls=(0, (4, 3))); b.text(.93, 6.75, "already\ntoo big", ha="right", va="center", fontsize=8, color=MUT); b.text(1.08, 6.75, "margin left", ha="left", va="center", fontsize=8, color=MUT)
b.set_xscale("log"); b.set_xlim(.3, 40); b.set_ylim(-.6, 7.2); b.set_xticks([.5, 1, 2, 5, 10, 20], ["0.5×", "1×", "2×", "5×", "10×", "20×"]); b.minorticks_off(); b.set_yticks(y, [n for _, n in E]); b.tick_params(length=0)
b.set_xlabel("Error size that kills A, relative to the recipe's value"); b.set_title("Paper's phase: which error kills A first?", loc="left", fontsize=10.5, weight="bold"); b.legend(frameon=False, loc="lower left", fontsize=8.5, handletextpad=.2)
for x in (a, b): x.set_facecolor("#fcfcfb"); [x.spines[s].set_visible(False) for s in ("top", "right")]
f.text(.5, -.035, "Simulation study, two atoms. No lab data.", ha="center", fontsize=8.5, color=MUT); f.savefig("fig_lab_recipe.png", dpi=170, bbox_inches="tight")
