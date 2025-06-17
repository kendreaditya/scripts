import pandas as pd
import plotly.graph_objects as go

# Load data
df = pd.read_csv('invalidation_data.csv')

# Define the complete pipeline stages in order
pipeline_stages = [
    "Initial Eligible Ads",
    "Page Validation",
    "Catalog Creation",
    "Product Set Creation",
    "Product Item Creation",
    "Final Success"
]

# Create nodes list with all stages
nodes = pipeline_stages.copy()

# Add specific event types as nodes
event_nodes = df[df['event_type'].notnull()]['event_type'].unique().tolist()
nodes.extend(event_nodes)

# Create node indices mapping
node_indices = {node: i for i, node in enumerate(nodes)}

# Create source, target, and value arrays
sources = []
targets = []
values = []

# Get initial count
initial_count = df[df['stage'] == 'Initial Eligible Ads']['unique_ads_count'].iloc[0]

# Add flow from Initial Eligible Ads to Page Validation
sources.append(node_indices["Initial Eligible Ads"])
targets.append(node_indices["Page Validation"])
values.append(initial_count)

# Add flows for page validation failures
page_failures = df[df['stage'] == 'Page Validation Failures']
page_failure_count = page_failures['unique_ads_count'].sum()
if page_failure_count == 0:  # Use count if unique_ads_count is 0
    page_failure_count = page_failures['count'].sum() / 100  # Estimate unique ads

# Add flows from Page Validation to failures
for _, row in page_failures.iterrows():
    sources.append(node_indices["Page Validation"])
    targets.append(node_indices[row['event_type']])
    values.append(row['count'] / 100)  # Estimate unique ads

# Add flow from Page Validation to Catalog Creation
catalog_flow = initial_count - page_failure_count
sources.append(node_indices["Page Validation"])
targets.append(node_indices["Catalog Creation"])
values.append(max(0, catalog_flow))

# Add flows for catalog successes
catalog_successes = df[(df['stage'] == 'Successes') & (df['event_type'].notna()) & (df['event_type'].str.contains('CATALOG'))]
for _, row in catalog_successes.iterrows():
    sources.append(node_indices["Catalog Creation"])
    targets.append(node_indices[row['event_type']])
    values.append(row['count'])

# Add flow from Catalog Creation to Product Set Creation
sources.append(node_indices["Catalog Creation"])
targets.append(node_indices["Product Set Creation"])
values.append(catalog_flow)

# Add flows for product set failures
product_set_failures = df[df['stage'] == 'Product Set Failures']
for _, row in product_set_failures.iterrows():
    sources.append(node_indices["Product Set Creation"])
    targets.append(node_indices[row['event_type']])
    values.append(row['unique_ads_count'])

# Add flows for product set successes
product_set_successes = df[(df['stage'] == 'Successes') & (df['event_type'].notna()) & (df['event_type'].str.contains('PRODUCT_SET'))]
for _, row in product_set_successes.iterrows():
    sources.append(node_indices["Product Set Creation"])
    targets.append(node_indices[row['event_type']])
    values.append(row['unique_ads_count'])

# Add flow from Product Set Creation to Product Item Creation
product_set_success_count = product_set_successes['unique_ads_count'].sum()
sources.append(node_indices["Product Set Creation"])
targets.append(node_indices["Product Item Creation"])
values.append(product_set_success_count)

# Add flows for product item failures
product_item_failures = df[df['stage'] == 'Product Item Failures']
for _, row in product_item_failures.iterrows():
    sources.append(node_indices["Product Item Creation"])
    targets.append(node_indices[row['event_type']])
    values.append(row['unique_ads_count'])

# Add flows for product item successes
product_item_successes = df[(df['stage'] == 'Successes') & (df['event_type'].notna()) & (df['event_type'].str.contains('PRODUCT_ITEM'))]
for _, row in product_item_successes.iterrows():
    sources.append(node_indices["Product Item Creation"])
    targets.append(node_indices[row['event_type']])
    values.append(row['unique_ads_count'])

# Add flow to Final Success
product_item_success_count = product_item_successes['unique_ads_count'].sum()
sources.append(node_indices["Product Item Creation"])
targets.append(node_indices["Final Success"])
values.append(product_item_success_count)

# Create the Sankey diagram
fig = go.Figure(data=[go.Sankey(
    node = dict(
        pad = 15,
        thickness = 20,
        line = dict(color = "black", width = 0.5),
        label = nodes,
        color = "blue"
    ),
    link = dict(
        source = sources,
        target = targets,
        value = values
    )
)])

fig.update_layout(
    title_text="Multi-Photo Ad Catalog Ingestion Pipeline Flow",
    font_size=10,
    height=800,
    width=1200
)

fig.show()
fig.write_html("multiphoto_ad_pipeline_sankey.html")
