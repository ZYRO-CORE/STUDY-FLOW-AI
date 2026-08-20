

CHART_COLORS = {
    "Revenue": "#2563eb",
    "Expenses": "#c24132",
    "Profit": "#0f8a5f",
}

PLOT_CONFIG = {"displayModeBar": True, "scrollZoom": True}


def inject_styles() -> None:

def numeric_values(data: pd.DataFrame, column: str | None) -> pd.Series:
    if not column:
        return pd.Series(0.0, index=data.index)

    return pd.to_numeric(data[column], errors="coerce").fillna(0.0)


def coerce_date_column(data: pd.DataFrame, date_column: str | None) -> pd.DataFrame:

def build_chart_data(data: pd.DataFrame, columns: FinancialColumns) -> pd.DataFrame:
    chart_source = coerce_date_column(data, columns.date) if columns.date else data.copy()
    chart_data = pd.DataFrame(index=chart_source.index)

    if columns.date:
        chart_data["Date"] = chart_source[columns.date]
        chart_data["Month"] = chart_data["Date"].dt.to_period("M").dt.to_timestamp()

    if columns.category:
        chart_data["Category"] = (
            chart_source[columns.category].fillna("Uncategorized").astype(str)
        )

    chart_data["Revenue"] = numeric_values(chart_source, columns.revenue)
    chart_data["Expenses"] = numeric_values(chart_source, columns.expenses)
    chart_data["Profit"] = (
        numeric_values(chart_source, columns.profit)
        if columns.profit
        else chart_data["Revenue"] - chart_data["Expenses"]
    )

    return chart_data


def style_chart(fig, height: int = 430):
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=55, b=10),
        hovermode="x unified",
        legend_title_text="",
    )
    return fig


def render_trend_chart(
    chart_data: pd.DataFrame,
    metric: str,
    metric_available: bool,
    color: str,
) -> None:
    if not metric_available:
        st.warning(f"Add a {metric.lower()} column to view this trend.")
        return

    if "Date" in chart_data:
        trend_data = chart_data.groupby("Date", as_index=False)[metric].sum()
        x_axis = "Date"
    else:
        trend_data = chart_data[[metric]].reset_index(drop=True).reset_index()
        trend_data["Record"] = trend_data["index"] + 1
        x_axis = "Record"

    fig = px.line(
        trend_data,
        x=x_axis,
        y=metric,
        markers=True,
        title=f"{metric} Trend",
        template="plotly_white",
        color_discrete_sequence=[color],
    )

    if x_axis == "Date":
        fig.update_xaxes(rangeslider_visible=True)

    fig.update_traces(line=dict(width=3), marker=dict(size=7))
    st.plotly_chart(style_chart(fig), use_container_width=True, config=PLOT_CONFIG)


def render_monthly_comparison(chart_data: pd.DataFrame, metrics: list[str]) -> None:
    if "Month" not in chart_data:
        st.warning("Add a Date or Month column to view the monthly comparison.")
        return

    if not metrics:
        st.warning("Add revenue or expense columns to compare monthly performance.")
        return

    monthly_data = chart_data.groupby("Month", as_index=False)[metrics].sum()
    monthly_data = monthly_data.melt(
        id_vars="Month",
        value_vars=metrics,
        var_name="Metric",
        value_name="Amount",
    )

    fig = px.bar(
        monthly_data,
        x="Month",
        y="Amount",
        color="Metric",
        barmode="group",
        title="Monthly Comparison",
        template="plotly_white",
        color_discrete_map=CHART_COLORS,
    )
    fig.update_xaxes(tickformat="%b %Y")
    st.plotly_chart(style_chart(fig), use_container_width=True, config=PLOT_CONFIG)


def render_expense_pie(chart_data: pd.DataFrame, has_expenses: bool) -> None:
    if not has_expenses:
        st.warning("Add an expenses or cost column to view the expense pie chart.")
        return

    if "Category" in chart_data:
        expense_data = (
            chart_data.groupby("Category", dropna=False)["Expenses"]
            .sum()
            .sort_values(ascending=False)
            .head(10)
            .reset_index()
        )
        names_column = "Category"
        chart_title = "Expenses by Category"
    else:
        expense_data = chart_data[["Expenses"]].reset_index(drop=True)
        expense_data["Record"] = expense_data.index + 1
        expense_data = expense_data.nlargest(10, "Expenses")
        names_column = "Record"
        chart_title = "Top Expense Records"

    expense_data = expense_data[expense_data["Expenses"] > 0]

    if expense_data.empty:
        st.warning("No positive expense values were found for the pie chart.")
        return

    fig = px.pie(
        expense_data,
        names=names_column,
        values="Expenses",
        title=chart_title,
        template="plotly_white",
        hole=0.38,
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(style_chart(fig), use_container_width=True, config=PLOT_CONFIG)


def render_interactive_charts(
    chart_data: pd.DataFrame,
    available_metrics: list[str],
    columns: FinancialColumns,
) -> None:
    st.markdown('<div class="section-label">Interactive Charts</div>', unsafe_allow_html=True)

    revenue_tab, expense_tab, profit_tab, monthly_tab, pie_tab = st.tabs(
        [
            "Revenue Trend",
            "Expense Trend",
            "Profit Trend",
            "Monthly Comparison",
            "Expense Pie",
        ]
    )

    with revenue_tab:
        render_trend_chart(
            chart_data,
            "Revenue",
            "Revenue" in available_metrics,
            CHART_COLORS["Revenue"],
        )

    with expense_tab:
        render_trend_chart(
            chart_data,
            "Expenses",
            "Expenses" in available_metrics,
