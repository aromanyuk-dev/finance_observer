import io
import logging
from typing import Any, Iterable, Optional

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.ticker import FuncFormatter, MaxNLocator

from reports.ports.chart_builder import ChartBuilderPort

logger = logging.getLogger(__name__)

METRIC_KEYS = ("revenue", "cost", "net_income")
METRIC_TITLES = {
    "revenue": "Revenue",
    "cost": "Cost",
    "net_income": "Net income",
}


class ComparisonChartBuilder(ChartBuilderPort):
    def build_pdf(
        self,
        companies_metrics: list[dict[str, Any]],
        summary_text: Optional[str] = None,
    ) -> bytes:
        buf = io.BytesIO()
        with PdfPages(buf) as pdf:
            self._draw_overview(pdf, companies_metrics, summary_text)
            for metric_key in METRIC_KEYS:
                self._draw_metric_chart(pdf, companies_metrics, metric_key)
        return buf.getvalue()

    def _draw_overview(
        self,
        pdf: PdfPages,
        companies_metrics: list[dict[str, Any]],
        summary_text: Optional[str],
    ) -> None:
        fig = plt.figure(figsize=(8.27, 11.69))

        fig.text(0.5, 0.94, "Financial comparison report", ha="center", fontsize=22)

        tickers = ", ".join(m.get("ticker", "?") for m in companies_metrics)
        fig.text(0.5, 0.89, f"Companies: {tickers}", ha="center", fontsize=13)

        fig.text(0.08, 0.83, "Overview", fontsize=15)
        names = [
            m.get("company_name") or m.get("ticker", "?")
            for m in companies_metrics
        ]
        fig.text(
            0.08,
            0.80,
            "\n".join(f"• {name}" for name in names),
            fontsize=11,
            va="top",
        )

        fig.text(0.08, 0.66, "AI summary", fontsize=15)
        body = summary_text.strip() if summary_text else "AI summary is not available."
        fig.text(
            0.08,
            0.63,
            _wrap(body, width=90),
            fontsize=10.5,
            va="top",
        )
        pdf.savefig(fig)
        plt.close(fig)

    def _draw_metric_chart(
        self,
        pdf: PdfPages,
        companies_metrics: list[dict[str, Any]],
        metric_key: str,
    ) -> None:
        fig, ax = plt.subplots(figsize=(11.69, 8.27))
        has_data = False
        for company in companies_metrics:
            series = company.get(metric_key) or []
            xs, ys = _extract_xy(series)
            if not xs:
                continue
            has_data = True
            ax.plot(
                xs,
                ys,
                marker="o",
                label=company.get("ticker", "?"),
            )

        ax.set_title(METRIC_TITLES[metric_key])
        ax.set_xlabel("Fiscal year")
        ax.set_ylabel("USD")
        ax.grid(True, linestyle="--", alpha=0.4)
        if has_data:
            ax.legend()
        else:
            ax.text(
                0.5,
                0.5,
                "No data available",
                transform=ax.transAxes,
                ha="center",
                va="center",
                fontsize=14,
            )
        ax.yaxis.set_major_formatter(_money_formatter())
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _pos: f"{int(v)}"))
        pdf.savefig(fig)
        plt.close(fig)

def _extract_xy(series: Iterable[dict[str, Any]]) -> tuple[list[int], list[float]]:
    points: list[tuple[int, float]] = []
    for entry in series:
        fy = entry.get("fy")
        value = entry.get("value")
        if fy is None or value is None:
            continue
        points.append((int(fy), float(value)))
    points.sort(key=lambda p: p[0])
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return xs, ys


def _money_formatter():
    def _fmt(value: float, _pos: int) -> str:
        abs_v = abs(value)
        if abs_v >= 1e9:
            return f"${value / 1e9:.1f}B"
        if abs_v >= 1e6:
            return f"${value / 1e6:.1f}M"
        if abs_v >= 1e3:
            return f"${value / 1e3:.1f}K"
        return f"${value:.0f}"

    return FuncFormatter(_fmt)


def _wrap(text: str, width: int) -> str:
    import textwrap

    paragraphs = text.splitlines()
    out: list[str] = []
    for para in paragraphs:
        if not para.strip():
            out.append("")
            continue
        out.extend(textwrap.wrap(para, width=width))
    return "\n".join(out)
