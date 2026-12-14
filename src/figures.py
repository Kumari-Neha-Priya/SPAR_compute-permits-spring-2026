"""Figures shared by the reproduction scripts and notebooks"""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

FIGURE_DIR = Path(__file__).resolve().parents[1] / "outputs" / "figures"
COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
SCENARIOS = (
    "no_banking", "unlimited_banking", "banking_with_decay", "banking_cap"
)


def set_figure_style():
    """Apply the common figure style."""
    plt.rcParams.update({
        "figure.dpi": 150, "savefig.dpi": 200, "font.size": 10,
        "axes.edgecolor": INK2, "axes.labelcolor": INK,
        "xtick.color": INK2, "ytick.color": INK2,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "lines.linewidth": 2, "lines.markersize": 6, "legend.frameon": False,
    })


def _new_axes():
    return plt.subplots(figsize=(7.4, 4.5))


def _title(ax, title):
    ax.set_title(title, loc="left", color=INK)


def _legend_below(fig, ax, columns=2):
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=columns)
    fig.subplots_adjust(bottom=0.31)


def enforcement_figures(cap, params):
    """Figures 5-7: price, uncovered compute, and actual vs covered compute"""
    charts = {}
    penalty = float(params["mu"] * params["F"])

    fig, ax = _new_axes()
    ax.plot(cap.A_bar, cap.tau, "-o", color=COLORS[0])
    ax.axhline(penalty, color=INK2, linestyle=":", linewidth=1.5)
    ax.text(float(cap.A_bar.min()), penalty - 3.0,
            f"Expected penalty μF = {penalty:g}", color=INK2,
            ha="right", fontsize=9)
    threshold = float(cap.compliance_threshold_cap.iloc[0])
    ax.axvline(threshold, color=GRID, linewidth=1.5, zorder=0)
    ax.text(threshold - 1.0, 26,
            f"Compliance threshold = {threshold:.0f}",
            color=INK2, fontsize=8, ha="left")
    ax.invert_xaxis()
    ax.set_xlabel("Aggregate Permit Cap")
    ax.set_ylabel("Equilibrium Permit Price")
    _title(ax, "Permit Price Under Imperfect Enforcement")
    charts["F5_equilibrium_price"] = fig

    fig, ax = _new_axes()
    ax.plot(cap.A_bar, cap.total_evasion, "-o", color=COLORS[0])
    ax.invert_xaxis()
    ax.set_xlabel("Aggregate Permit Cap")
    ax.set_ylabel("Total Uncovered Compute")
    _title(ax, "Uncovered Compute Under Tighter Permit Caps")
    charts["F6_evasion"] = fig

    fig, ax = _new_axes()
    ax.plot(cap.A_bar, cap.total_actual_compute, "-o",
            color=COLORS[0], label="Actual compute")
    ax.plot(cap.A_bar, cap.total_permit_holdings, "-o",
            color=COLORS[1], label="Covered by permits")
    ax.invert_xaxis()
    ax.set_xlabel("Aggregate Permit Cap")
    ax.set_ylabel("Compute")
    _title(ax, "Actual Compute and Permitted Compute")
    _legend_below(fig, ax)
    charts["F7_compute_vs_holdings"] = fig
    return charts


def banking_figures(paths, dec, caps, params):
    """Banking figures: compute and bank paths, decay and withdrawal-limit grids"""
    labels = {
        "no_banking": "No banking",
        "unlimited_banking": "Unlimited banking",
        "banking_with_decay": f"Decay (d = {params['bank_decay']:.2f})",
        "banking_cap": f"Withdrawal cap (s = {params['banking_cap_share']:.2f})",
    }
    charts = {}
    for variable, filename, ylabel, title in [
        ("effective_compute", "B_F1_effective_compute_optimal",
         "Effective Compute", "Effective Compute by Period (Common Optimizing Rule)"),
        ("banked_end", "B_F2_banked_permits_optimal",
         "Banked Permits at Period End", "Banked Permits Over Time (Common Optimizing Rule)"),
    ]:
        fig, ax = _new_axes()
        for i, scenario in enumerate(SCENARIOS):
            df = paths[scenario]
            ax.plot(df.period, df[variable],
                    "--o" if scenario == "banking_with_decay" else "-o",
                    color=COLORS[i], label=labels[scenario])
        ax.set_xticks([1, 2, 3, 4])
        ax.set_xlabel("Period")
        ax.set_ylabel(ylabel)
        _title(ax, title)
        _legend_below(fig, ax)
        charts[filename] = fig

    fig, ax = _new_axes()
    d = pd.DataFrame(dec)
    ax.plot(d.decay_rate, d.peak_period_compute, "-o", color=COLORS[0])
    ax.invert_xaxis()
    ax.set_xlabel("Carry-Forward Rate (Lower = Stronger Decay)")
    ax.set_ylabel("Peak Effective Compute")
    _title(ax, "Peak Compute Across Decay Rates")
    charts["B_F3_decay_grid_optimal"] = fig

    fig, ax = _new_axes()
    c = pd.DataFrame(caps)
    ax.plot(c.banking_cap_share, c.peak_period_compute, "-o", color=COLORS[0])
    ax.set_xlabel("Withdrawal-Cap Share")
    ax.set_ylabel("Peak Effective Compute")
    _title(ax, "Peak Compute Across Withdrawal Limits")
    charts["B_F4_cap_grid_optimal"] = fig
    return charts


def save_figures(charts, output_dir=None, close=False):
    """Save figures as PNG files"""
    dest = Path(output_dir) if output_dir is not None else FIGURE_DIR
    dest.mkdir(parents=True, exist_ok=True)
    for name, fig in charts.items():
        if not fig.axes[0].get_legend():
            fig.tight_layout()
        fig.savefig(dest / f"{name}.png", bbox_inches="tight")
        if close:
            plt.close(fig)
    return dest
