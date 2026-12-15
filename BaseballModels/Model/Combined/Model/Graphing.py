import io
import matplotlib.pyplot as plt
import ipywidgets as widgets
from IPython.display import display
from matplotlib.figure import Figure
import numpy as np
from matplotlib.patches import Patch, Rectangle
from matplotlib.lines import Line2D
from Model.Combined.Utilities.Types import *

def GraphLoss(epoch_counter : list[int], train_loss_hist : list[float], test_loss_hist : list[float], loss_name="Loss", start = 1, graph_y_range=None, title="") -> Figure:
    fig = plt.figure()
    plt.plot(epoch_counter[start:], train_loss_hist[start:], color='blue')
    plt.plot(epoch_counter[start:], test_loss_hist[start:], color='red')
    plt.title(title)
    if graph_y_range is not None:
        plt.ylim(graph_y_range)
    plt.legend(['Train Loss', 'Test Loss'], loc='upper right')
    plt.xlabel('#Epochs')
    plt.ylabel(loss_name)
    return fig
    
def GraphClassCounts(
    epoch_counter : list[int],
    train_pred : list[float],
    train_actual : list[float],
    test_pred : list[float],
    test_actual : list[float],
    start : int = 1,
    title : str = ""
) -> Figure:
    fig = plt.figure()
    plt.plot(epoch_counter[start:], train_pred[start:],   color='blue', linestyle='-')
    plt.plot(epoch_counter[start:], train_actual[start:], color='blue', linestyle='--')
    plt.plot(epoch_counter[start:], test_pred[start:],    color='red',  linestyle='-')
    plt.plot(epoch_counter[start+5:-5], test_actual[start+5:-5],  color='red',  linestyle='--') # Slightly shorter so train_actual is visual if this is too close
    plt.title(title)
    plt.legend(['Train Predicted', 'Train Actual', 'Test Predicted', 'Test Actual'],
               loc='upper right')
    plt.xlabel('#Epochs')
    plt.ylabel('% of Dataset')

    return fig
    
def GraphClassDistByDemo(
    train_counts : WarClassCounts,
    test_counts : WarClassCounts,
    title : str = "",
) -> Figure:
    RATIO_LIM = 8.0 # Ratios beyond [1/8, 8] are pinned to the edge
    width = 0.35

    def to_pct(counts : WarClassCounts):
        total = max(counts.actual.sum().item(), 1)
        return (counts.predicted / total * 100).tolist(), (counts.actual / total * 100).tolist(), counts.actual.tolist()

    tr_pred, tr_act, tr_n = to_pct(train_counts)
    te_pred, te_act, te_n = to_pct(test_counts)
    classes = list(range(len(tr_act)))
    series = [
        (tr_pred, tr_act, -width / 2, 'blue', False),  # Train, unlabelled unless off-scale
        (te_pred, te_act,  width / 2, 'red',  True),   # Test, labelled with pp difference
    ]

    fig, (ax_top, ax_bot) = plt.subplots(2, 1, sharex=True, figsize=(9, 8),
                                         gridspec_kw={'height_ratios': [3, 2]})

    # Top: actual % as hatched bars, predicted % as a solid line across each bar
    for pred, act, off, color, _ in series:
        xs = [c + off for c in classes]
        ax_top.bar(xs, act, width, color=color, alpha=0.35, hatch='//')
        ax_top.hlines(pred, [x - width / 2 for x in xs], [x + width / 2 for x in xs], color=color, linewidth=2.5)
    ax_top.set_yscale('log') # Class 0 dominates
    positive = [v for v in tr_pred + tr_act + te_pred + te_act if v > 0]
    ax_top.set_ylim(bottom=min(positive) / 2)
    ax_top.set_ylabel('% of Prospect Type')
    ax_top.legend(handles=[
        Patch(facecolor='blue', alpha=0.35, hatch='//', label='Train Actual'),
        Line2D([], [], color='blue', linewidth=2.5, label='Train Predicted'),
        Patch(facecolor='red', alpha=0.35, hatch='//', label='Test Actual'),
        Line2D([], [], color='red', linewidth=2.5, label='Test Predicted'),
    ], loc='upper right')
    ax_top.set_title(title)

    # Bottom: predicted / actual ratio, log2 so 2x over and 2x under are symmetric
    ax_bot.axhspan(0.8, 1.25, color='gray', alpha=0.15)
    ax_bot.axhline(1.0, color='gray', linestyle='--', linewidth=1)
    for pred, act, off, color, label_diff in series:
        for c in classes:
            x = c + off
            p, a = pred[c], act[c]
            diff = f"{p - a:+.2g}pp"
            # Pinned (0 obs / off-scale) points are always labelled; in-range only for test
            if a == 0:
                y, marker, text = RATIO_LIM, '^', f"0 obs\n{diff}"
            else:
                r = p / a
                if r > RATIO_LIM:
                    y, marker, text = RATIO_LIM, '^', f"{r:.0f}x\n{diff}"
                elif r < 1 / RATIO_LIM:
                    y, marker, text = 1 / RATIO_LIM, 'v', f"{r:.2g}x\n{diff}"
                else:
                    y, marker, text = r, 'o', (diff if label_diff else None)

            if marker == 'o':
                ax_bot.vlines(x, 1.0, y, color=color, linewidth=1.5)
                ax_bot.plot(x, y, marker='o', color=color)
            else:
                ax_bot.plot(x, y, marker=marker, markerfacecolor='none', markeredgecolor=color, markersize=9)
            if text is not None:
                above = y >= 1.0
                if marker != 'o' and not label_diff:
                    above = not above # Pinned train labels go inward so they don't overlap pinned test labels
                ax_bot.annotate(text, (x, y), xytext=(0, 7 if above else -9), textcoords='offset points',
                                ha='center', va='bottom' if above else 'top', fontsize=7, color=color)

    ax_bot.set_yscale('log', base=2)
    ax_bot.set_ylim(1 / RATIO_LIM / 1.8, RATIO_LIM * 2.2)
    ratio_ticks = [0.125, 0.25, 0.5, 1, 2, 4, 8]
    ax_bot.set_yticks(ratio_ticks)
    ax_bot.set_yticklabels([f"{t:g}x" for t in ratio_ticks])
    ax_bot.set_ylabel('Predicted / Actual')
    ax_bot.set_xticks(classes)
    ax_bot.set_xticklabels([f"{c}\n{int(tr_n[c])} / {int(te_n[c])}" for c in classes])
    ax_bot.set_xlabel('WAR Class  (actual obs: train / test)')

    fig.tight_layout()
    return fig

def GraphClassCalibrationHeatmap(
    train_buckets : list[WarClassCounts],
    test_buckets : list[WarClassCounts],
    bucket_labels : list[str],
    title : str = "",
) -> Figure:
    LOG2_LIM = 2 # Colour clipped at 1/4x .. 4x; text still shows the real ratio

    def build_grid(buckets : list[WarClassCounts]):
        num_classes = len(buckets[0].actual)
        values = np.full((len(buckets), num_classes), np.nan)
        texts = [[""] * num_classes for _ in buckets]
        zero_cells = []
        row_totals = []
        for b, counts in enumerate(buckets):
            total = counts.actual.sum().item()
            row_totals.append(total)
            if total == 0:
                texts[b] = ["no data"] * num_classes
                continue
            pred = (counts.predicted / total * 100).tolist()
            act = (counts.actual / total * 100).tolist()
            n = counts.actual.tolist()
            for c in range(num_classes):
                diff = f"{pred[c] - act[c]:+.2g}pp"
                if n[c] == 0:
                    texts[b][c] = f"0 obs\n{diff}"
                    zero_cells.append((b, c))
                else:
                    r = pred[c] / act[c]
                    values[b, c] = np.clip(np.log2(r), -LOG2_LIM, LOG2_LIM)
                    texts[b][c] = f"{r:.2f}x\n{diff}\nn={int(n[c])}\n{act[c]:.1f}%"
        row_labels = [f"{label}\nn={int(t)}" for label, t in zip(bucket_labels, row_totals)]
        return np.ma.masked_invalid(values), texts, zero_cells, row_labels

    num_classes = len(train_buckets[0].actual)
    return DrawCalibrationHeatmaps(
        [("Train", *build_grid(train_buckets)), ("Test", *build_grid(test_buckets))],
        col_labels=[str(c) for c in range(num_classes)], xlabel='WAR Class',
        title=title, log2_lim=LOG2_LIM)

def GraphWarValueCalibrationHeatmap(
    train_sums : dict[int, list["WarValueSums"]],   # prospect type -> one per bucket (row)
    test_sums : dict[int, list["WarValueSums"]],
    prospect_types : dict[int, str],
    bucket_labels : list[str],
    title : str = "",
    ylabel : str = 'Timestep',
    log2_lim : int = 2, # Colour clipped at 1/4x .. 4x (1 = 1/2x .. 2x); text still shows the real ratio
) -> Figure:
    def build_grid(sums : dict[int, list["WarValueSums"]]):
        demos = list(prospect_types)
        num_cols = len(demos) + 1 # + All
        values = np.full((len(bucket_labels), num_cols), np.nan)
        texts = [[""] * num_cols for _ in bucket_labels]
        zero_cells = []
        row_counts = []
        for b in range(len(bucket_labels)):
            cells = [sums[d][b] for d in demos]
            exp_all = sum(c.expected for c in cells)
            act_all = sum(c.actual for c in cells)
            n_all = sum(c.count for c in cells)
            players_all = sum(c.players for c in cells)
            row_counts.append(n_all)
            cells.append(type(cells[0])(expected=exp_all, actual=act_all, count=n_all, players=players_all))
            for c, cell in enumerate(cells):
                if cell.count == 0:
                    texts[b][c] = "no data"
                    continue
                exp_mean = cell.expected / cell.count
                act_mean = cell.actual / cell.count
                diff = f"{exp_mean - act_mean:+.2f} WAR"
                means = f"{exp_mean:.2f} vs {act_mean:.2f}"
                n_text = f"n={cell.count}"
                if cell.players > 0:
                    n_text += f"\nplayers={cell.players}"
                if act_mean == 0:
                    texts[b][c] = f"0 actual\n{diff}\n{means}\n{n_text}"
                    zero_cells.append((b, c))
                else:
                    r = exp_mean / act_mean
                    values[b, c] = np.clip(np.log2(r), -log2_lim, log2_lim) if r > 0 else -log2_lim
                    texts[b][c] = f"{r:.2f}x\n{diff}\n{means}\n{n_text}"
        row_labels = [f"{label}\nn={int(n)}" for label, n in zip(bucket_labels, row_counts)]
        return np.ma.masked_invalid(values), texts, zero_cells, row_labels

    return DrawCalibrationHeatmaps(
        [("Train", *build_grid(train_sums)), ("Test", *build_grid(test_sums))],
        col_labels=list(prospect_types.values()) + ["All"], xlabel='Prospect Type',
        title=title, log2_lim=log2_lim, cbar_label='Expected / Actual WAR (mean)', ylabel=ylabel)

def DrawCalibrationHeatmaps(
    grids : list[tuple[str, np.ma.MaskedArray, list[list[str]], list[tuple[int, int]], list[str]]], # (name, log2 values, cell texts, hatched cells, row labels)
    col_labels : list[str],
    xlabel : str,
    title : str,
    log2_lim : int,
    cbar_label : str = 'Predicted / Actual',
    ylabel : str = 'Timestep',
) -> Figure:
    # Grids stacked vertically, sharing one diverging colour scale centred on 1x
    cmap = plt.get_cmap('RdBu_r').copy() # Red = over-predicted, blue = under-predicted
    cmap.set_bad('lightgray')

    fig, axes = plt.subplots(len(grids), 1, figsize=(14, 8 * len(grids)), constrained_layout=True, squeeze=False)
    axes = axes[:, 0]
    for ax, (name, values, texts, zero_cells, row_labels) in zip(axes, grids):
        im = ax.imshow(values, cmap=cmap, vmin=-log2_lim, vmax=log2_lim, aspect='auto')
        for b, c in zero_cells:
            ax.add_patch(Rectangle((c - 0.5, b - 0.5), 1, 1, fill=False, hatch='//', edgecolor='gray', linewidth=0))
        for b, row in enumerate(texts):
            for c, text in enumerate(row):
                strong = not np.ma.is_masked(values[b, c]) and abs(values[b, c]) > 0.7 * log2_lim
                ax.text(c, b, text, ha='center', va='center', fontsize=10, color='white' if strong else 'black')
        ax.set_xticks(range(len(col_labels)))
        ax.set_xticklabels(col_labels)
        ax.set_xlabel(xlabel, fontsize=12)
        ax.set_yticks(range(len(row_labels)))
        ax.set_yticklabels(row_labels)
        ax.tick_params(labelsize=11)
        ax.set_ylabel(ylabel, fontsize=12)
        ax.set_title(name, fontsize=14)

    ticks = list(range(-log2_lim, log2_lim + 1))
    cbar = fig.colorbar(im, ax=list(axes), ticks=ticks)
    cbar.ax.set_yticklabels([f"{2.0 ** t:g}x" for t in ticks])
    cbar.ax.tick_params(labelsize=11)
    cbar.set_label(cbar_label, fontsize=12)
    fig.suptitle(title, fontsize=15)

    return fig

def GraphTimestepLoss(
    timesteps : list[int],
    avg_loss : list[float],
    pct : list[float],
    title : str = ""
) -> Figure:
    fig, ax1 = plt.subplots()
    ax1.plot(timesteps, avg_loss, color='blue')
    ax1.set_xlabel('Timestep')
    ax1.set_ylabel('Avg WAR Loss', color='blue')
    ax1.tick_params(axis='y', labelcolor='blue')

    ax2 = ax1.twinx()
    ax2.plot(timesteps, pct, color='green')
    ax2.set_ylabel('% of Samples', color='green')
    ax2.tick_params(axis='y', labelcolor='green')

    plt.title(title)
    return fig
    
    
def GraphTimestepBSS(
    train_ts : list[int], train_bss : list[float],
    test_ts : list[int],  test_bss : list[float],
    title : str = "", show : bool = True
) -> Figure:
    fig = plt.figure()
    plt.plot(train_ts, train_bss, color='blue')
    plt.plot(test_ts, test_bss, color='red')
    plt.axhline(0, color='gray', linestyle=':')   # 0 = no better than base rate
    plt.title(title)
    plt.legend(['Train BSS', 'Test BSS'], loc='upper right')
    plt.xlabel('Timestep')
    plt.ylabel('Brier Skill Score')
    if show:
        plt.show()
        plt.close(fig)
    return fig

def GraphTimestepCompare(
    timesteps : list[int],
    series : dict[str, list[float]],
    pct : list[float],
    ylabel : str = "",
    title : str = "",
    styles : dict[str, dict] | None = None, # Optional plot kwargs per series label, e.g. color/linestyle
) -> Figure:
    # One line per series, plus % of samples on a second axis
    fig, ax1 = plt.subplots()
    for label, values in series.items():
        ax1.plot(timesteps, values, label=label, **(styles or {}).get(label, {}))
    ax1.set_xlabel('Timestep')
    ax1.set_ylabel(ylabel)
    ax1.legend(loc='upper right')

    ax2 = ax1.twinx()
    ax2.plot(timesteps, pct, color='green', linestyle=':')
    ax2.set_ylabel('% of Samples', color='green')
    ax2.tick_params(axis='y', labelcolor='green')

    plt.title(title)
    return fig

def GraphTimestepDecomposition(
    result : TimestepBrierResult, title : str = "", show : bool = True
) -> Figure:
    ts = result.timesteps
    fig, ax1 = plt.subplots()
    ax1.plot(ts, result.bs_model,    color='black')
    ax1.plot(ts, result.uncertainty, color='green')
    ax1.plot(ts, result.resolution,  color='blue')
    ax1.plot(ts, result.reliability, color='red')
    ax1.set_xlabel('Timestep')
    ax1.set_ylabel('Brier Components')
    ax1.legend(['Brier (model)', 'Uncertainty (difficulty)', 'Resolution', 'Reliability'],
               loc='upper left')

    ax2 = ax1.twinx()
    ax2.plot(ts, result.pct, color='gray', linestyle=':')
    ax2.set_ylabel('% of Players', color='gray')
    ax2.tick_params(axis='y', labelcolor='gray')

    plt.title(title)
    if show:
        plt.show()
        plt.close(fig)
    return fig
    
def ShowPlotDropdown(plots : list[tuple[str, str, "callable"]]) -> None:
    # plots: (category, title, fn); categories shown in first-seen order. Titles must be unique.
    groups : dict[str, list[str]] = {}
    plot_map : dict[str, "callable"] = {}
    for category, title, fn in plots:
        groups.setdefault(category, []).append(title)
        plot_map[title] = fn

    first_category = next(iter(groups))
    category_dropdown = widgets.Dropdown(options=list(groups), value=first_category, description='Category:',
                                         layout=widgets.Layout(width='320px'))
    plot_dropdown = widgets.Dropdown(options=groups[first_category], description='Plot:',
                                     layout=widgets.Layout(width='480px'))
    image = widgets.Image(format='png', layout=widgets.Layout(width='auto', height='auto'))

    def render(title):
        fig = plot_map[title]()            # closures now return the figure (show=False)
        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight')
        plt.close(fig)
        image.value = buf.getvalue()

    def on_category(change):
        # Replacing options resets the plot value to the first entry, which triggers on_plot to render it
        plot_dropdown.options = groups[change['new']]

    def on_plot(change):
        if change['new'] is not None:
            render(change['new'])

    category_dropdown.observe(on_category, names='value')
    plot_dropdown.observe(on_plot, names='value')
    display(widgets.HBox([category_dropdown, plot_dropdown]), image)
    render(plot_dropdown.value)   # initial plot