import plotly.graph_objects as go
import plotly.express as px
import plotly.io as pio

def create_filter_sankey(values, labels=None, title="Filter Flow Diagram"):
    """
    Create a Sankey diagram showing flow through filter levels.

    Args:
        values: List of numbers representing remaining items at each level
                e.g., [100, 95, 60, 45, 30]
        labels: Optional list of labels for each level
                e.g., ["Initial", "Filter 1", "Filter 2", "Filter 3", "Final"]
        title: Title for the diagram

    Returns:
        Plotly figure object
    """

    if len(values) < 2:
        raise ValueError("Need at least 2 values to create a flow diagram")

    # Generate default labels if none provided
    if labels is None:
        labels = [f"Level {i}" for i in range(len(values))]
    elif len(labels) != len(values):
        raise ValueError("Number of labels must match number of values")

    # Create source and target lists for the flow
    source = []
    target = []
    flow_values = []

    # Calculate flows between consecutive levels
    for i in range(len(values) - 1):
        source.append(i)
        target.append(i + 1)
        flow_values.append(values[i + 1])  # Flow is the amount that passes through

    # Calculate filtered out amounts (optional - for showing what was filtered)
    filtered_amounts = []
    for i in range(len(values) - 1):
        filtered = values[i] - values[i + 1]
        if filtered > 0:
            filtered_amounts.append(filtered)
            # Add filtered flow to a "Filtered Out" node
            source.append(i)
            target.append(len(values))  # Filtered out node
            flow_values.append(filtered)

    # Create labels with percentages
    labeled_with_pct = []
    for i, (label, value) in enumerate(zip(labels, values)):
        if i == 0:
            pct = 100.0
        else:
            pct = (value / values[0]) * 100
        labeled_with_pct.append(f"{label}\n({value:,} - {pct:.1f}%)")

    # Add "Filtered Out" to labels if there are filtered amounts
    if filtered_amounts:
        total_filtered = sum(filtered_amounts)
        filtered_pct = (total_filtered / values[0]) * 100
        all_labels = labeled_with_pct + [f"Filtered Out\n({total_filtered:,} - {filtered_pct:.1f}%)"]
    else:
        all_labels = labeled_with_pct

    # Create color scheme
    colors = px.colors.qualitative.Set3[:len(all_labels)]

    # Create the Sankey diagram
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15,
            thickness=20,
            line=dict(color="black", width=0.5),
            label=all_labels,
            color=colors
        ),
        link=dict(
            source=source,
            target=target,
            value=flow_values,
            color=['rgba(70, 130, 180, 0.6)' if t != len(values) else 'rgba(255, 99, 71, 0.6)'
                   for t in target]  # Different color for filtered out flows
        )
    )])

    fig.update_layout(
        title_text=title,
        font_size=10,
        height=600,
        width=1200
    )

    return fig

def save_sankey_png(fig, filename):
    """Save Sankey diagram as PNG file"""
    pio.write_image(fig, filename, format='png', width=1200, height=600, scale=2)

# Example usage
# Data from the output
values = [2665620, 801637, 159956, 159956, 42223, 42223]
labels = ["Base Population", "Campaigns (campaign_destination_type)", "PRODUCT_TYPES (MULTI_PHOTO + PHOTO_ALBUM)",
          "Page ID Filtered", "Business ID Filtered", "Object ID Filtered"]

fig1 = create_filter_sankey(values, labels, "Multi Photo Album Filter Flow")
save_sankey_png(fig1, "mp-sankey-filtering.png")
print("Saved: data_processing_pipeline.png")
