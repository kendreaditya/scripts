import plotly.graph_objects as go
import plotly.express as px
import plotly.io as pio

def create_filter_sankey(breakdown_data, labels=None, title="Filter Flow Diagram"):
    """
    Create a Sankey diagram showing flow through filter levels with detailed breakdowns.

    Args:
        breakdown_data: List of lists showing breakdown at each level
                       e.g., [[100], [95, 3], [45, 10, 5], [30]]
                       Each inner list shows the categories at that level
                       Missing amounts are auto-calculated as "Other/Filtered"
        labels: Optional list of labels for each level
                e.g., ["Initial", "Filter 1", "Filter 2", "Final"]
        title: Title for the diagram

    Returns:
        Plotly figure object
    """

    if len(breakdown_data) < 2:
        raise ValueError("Need at least 2 levels to create a flow diagram")

    # Calculate total for each level and identify missing amounts
    level_totals = []
    processed_data = []

    for i, level_breakdown in enumerate(breakdown_data):
        if not isinstance(level_breakdown, list):
            level_breakdown = [level_breakdown]

        level_total = sum(level_breakdown)
        level_totals.append(level_total)

        # For levels after the first, check if we need to add "filtered out" amount
        if i > 0:
            previous_total = level_totals[i-1]
            if level_total < previous_total:
                # Add the filtered amount as an additional category
                filtered_amount = previous_total - level_total
                processed_data.append(level_breakdown + [filtered_amount])
            else:
                processed_data.append(level_breakdown)
        else:
            processed_data.append(level_breakdown)

    # Generate default labels if none provided
    if labels is None:
        labels = [f"Level {i}" for i in range(len(breakdown_data))]
    elif len(labels) != len(breakdown_data):
        raise ValueError("Number of labels must match number of levels")

    # Create node labels and track node indices
    all_node_labels = []
    node_index_map = {}  # Maps (level, category_index) to global node index
    current_node_index = 0

    for level_idx, (level_breakdown, label) in enumerate(zip(processed_data, labels)):
        for cat_idx, value in enumerate(level_breakdown):
            if level_idx == 0:
                # First level - just the main category
                pct = 100.0
                node_label = f"{label}\n({value:,} - {pct:.1f}%)"
            else:
                # Subsequent levels
                pct = (value / level_totals[0]) * 100
                if cat_idx < len(breakdown_data[level_idx]):
                    # This is a specified category
                    if len(breakdown_data[level_idx]) > 1:
                        node_label = f"{label} Cat {cat_idx+1}\n({value:,} - {pct:.1f}%)"
                    else:
                        node_label = f"{label}\n({value:,} - {pct:.1f}%)"
                else:
                    # This is the filtered out amount
                    node_label = f"Filtered from {label}\n({value:,} - {pct:.1f}%)"

            all_node_labels.append(node_label)
            node_index_map[(level_idx, cat_idx)] = current_node_index
            current_node_index += 1

    # Add a single "Filtered Out" collection node
    filtered_out_index = current_node_index
    total_filtered = sum(level_totals[i] - level_totals[i+1] for i in range(len(level_totals)-1) if level_totals[i] > level_totals[i+1])
    if total_filtered > 0:
        filtered_pct = (total_filtered / level_totals[0]) * 100
        all_node_labels.append(f"Total Filtered Out\n({total_filtered:,} - {filtered_pct:.1f}%)")

    # Create flows
    source = []
    target = []
    flow_values = []

    for level_idx in range(len(processed_data) - 1):
        current_level = processed_data[level_idx]
        next_level = processed_data[level_idx + 1]

        # Flow from current level to next level categories
        for curr_cat_idx, curr_value in enumerate(current_level):
            # Calculate proportional flow to each category in next level
            next_level_specified = breakdown_data[level_idx + 1] if level_idx + 1 < len(breakdown_data) else []
            next_level_total_specified = sum(next_level_specified)

            # Flow to specified categories in next level
            for next_cat_idx, next_value in enumerate(next_level_specified):
                if next_level_total_specified > 0:
                    flow_proportion = next_value / next_level_total_specified
                    flow_amount = curr_value * flow_proportion * (next_level_total_specified / level_totals[level_idx])

                    if flow_amount > 0:
                        source.append(node_index_map[(level_idx, curr_cat_idx)])
                        target.append(node_index_map[(level_idx + 1, next_cat_idx)])
                        flow_values.append(flow_amount)

            # Flow to filtered out (if any)
            if len(next_level) > len(next_level_specified):
                filtered_amount = next_level[-1]  # Last item is filtered amount
                flow_proportion = filtered_amount / level_totals[level_idx]
                flow_amount = curr_value * flow_proportion

                if flow_amount > 0:
                    source.append(node_index_map[(level_idx, curr_cat_idx)])
                    target.append(filtered_out_index)
                    flow_values.append(flow_amount)

    # Create color scheme
    colors = px.colors.qualitative.Set3[:len(all_node_labels)]

    # Create the Sankey diagram
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15,
            thickness=20,
            line=dict(color="black", width=0.5),
            label=all_node_labels,
            color=colors
        ),
        link=dict(
            source=source,
            target=target,
            value=flow_values,
            color=['rgba(70, 130, 180, 0.6)' if t != filtered_out_index else 'rgba(255, 99, 71, 0.6)'
                   for t in target]  # Different color for filtered out flows
        )
    )])

    fig.update_layout(
        title_text=title,
        font_size=10,
        height=600,
        width=1400
    )

    return fig

def save_sankey_png(fig, filename):
    """Save Sankey diagram as PNG file"""
    pio.write_image(fig, filename, format='png', width=1400, height=600, scale=2)

values = [[2665620], [801637], [159956], [159956], [42223], [42223]]
labels = ["Base Population", "Campaigns (campaign_destination_type)", "PRODUCT_TYPES (MULTI_PHOTO + PHOTO_ALBUM)",
          "Page ID Filtered", "Business ID Filtered", "Object ID Filtered"]
fig1 = create_filter_sankey(values, labels, "Complex Data Processing Pipeline")
save_sankey_png(fig1, "complex_pipeline.png")
