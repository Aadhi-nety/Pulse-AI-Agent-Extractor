import plotly.graph_objects as go
import plotly.express as px
import matplotlib.pyplot as plt
import seaborn as sns
import networkx as nx
from wordcloud import WordCloud
from typing import List, Dict, Any
import pandas as pd
import numpy as np
import streamlit as st
from collections import Counter
import json

class ModuleVisualizer:
    def __init__(self):
        plt.style.use('seaborn-v0_8')
        self.color_palette = px.colors.qualitative.Set3
    
    def create_module_hierarchy_chart(self, modules: List[Dict]) -> go.Figure:
        """Create hierarchical sunburst chart of modules and submodules."""
        if not modules:
            return self._create_empty_plot("No modules to visualize")
        
        labels = []
        parents = []
        values = []
        
        # Add root
        labels.append("All Modules")
        parents.append("")
        values.append(0)
        
        for i, module in enumerate(modules):
            # Add module
            labels.append(f"{module['module']}")
            parents.append("All Modules")
            
            # Count submodules for module size
            sub_count = len(module.get('Submodules', {}))
            values.append(max(sub_count, 1))
            
            # Add submodules
            for sub_name, sub_desc in module.get('Submodules', {}).items():
                labels.append(sub_name)
                parents.append(f"{module['module']}")
                values.append(1)
        
        fig = go.Figure(go.Sunburst(
            labels=labels,
            parents=parents,
            values=values,
            branchvalues="total",
            hoverinfo="label+value+percent parent",
            textinfo="label+value",
            marker=dict(
                colors=px.colors.qualitative.Pastel * 5,
                line=dict(width=2, color='white')
            )
        ))
        
        fig.update_layout(
            title="Module Hierarchy (Sunburst Chart)",
            margin=dict(t=50, l=0, r=0, b=0),
            height=600
        )
        
        return fig
    
    def create_confidence_distribution(self, modules: List[Dict]) -> go.Figure:
        """Create confidence score distribution."""
        if not modules:
            return self._create_empty_plot("No confidence data")
        
        confidences = []
        module_names = []
        
        for module in modules:
            # Extract confidence from module object or dict
            if hasattr(module, 'confidence'):
                confidences.append(module.confidence)
                module_names.append(module.name)
            elif 'confidence' in module:
                confidences.append(module['confidence'])
                module_names.append(module['module'])
            else:
                confidences.append(0.5)
                module_names.append(module.get('module', 'Unknown'))
        
        # Create histogram
        fig = go.Figure()
        
        fig.add_trace(go.Histogram(
            x=confidences,
            nbinsx=10,
            name="Confidence Distribution",
            marker_color='lightblue',
            opacity=0.8,
            hovertemplate="Confidence: %{x:.2%}<br>Count: %{y}<extra></extra>"
        ))
        
        # Add mean line
        mean_conf = np.mean(confidences)
        fig.add_vline(
            x=mean_conf,
            line_dash="dash",
            line_color="red",
            annotation_text=f"Mean: {mean_conf:.1%}",
            annotation_position="top right"
        )
        
        fig.update_layout(
            title="Confidence Score Distribution",
            xaxis_title="Confidence Score",
            yaxis_title="Count",
            bargap=0.1,
            height=400,
            showlegend=False
        )
        
        return fig
    
    def create_module_network_graph(self, modules: List[Dict]) -> go.Figure:
        """Create network graph showing module relationships."""
        if not modules:
            return self._create_empty_plot("No modules for network graph")
        
        G = nx.Graph()
        
        # Add modules as nodes
        for i, module in enumerate(modules):
            module_name = module.get('module', f'Module_{i}')
            G.add_node(module_name, 
                      size=len(module.get('Submodules', {})),
                      type='module')
            
            # Add submodules as nodes and connect to parent module
            for sub_name in module.get('Submodules', {}).keys():
                G.add_node(sub_name, size=1, type='submodule')
                G.add_edge(module_name, sub_name, weight=2)
        
        # Generate layout
        pos = nx.spring_layout(G, seed=42)
        
        # Extract node positions
        node_x = []
        node_y = []
        node_text = []
        node_size = []
        node_color = []
        
        for node in G.nodes():
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            node_text.append(node)
            
            # Set size based on node type
            node_data = G.nodes[node]
            if node_data['type'] == 'module':
                node_size.append(30 + (node_data.get('size', 0) * 5))
                node_color.append('#1f77b4')  # Blue for modules
            else:
                node_size.append(15)
                node_color.append('#ff7f0e')  # Orange for submodules
        
        # Create edge traces
        edge_x = []
        edge_y = []
        
        for edge in G.edges():
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
        
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y,
            line=dict(width=1, color='#888'),
            hoverinfo='none',
            mode='lines')
        
        # Create node trace
        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode='markers+text',
            text=node_text,
            textposition="top center",
            hoverinfo='text',
            marker=dict(
                size=node_size,
                color=node_color,
                line_width=2,
                line_color='white'
            )
        )
        
        fig = go.Figure(data=[edge_trace, node_trace],
                       layout=go.Layout(
                           title='Module-Submodule Network Graph',
                           showlegend=False,
                           hovermode='closest',
                           margin=dict(b=20, l=5, r=5, t=40),
                           xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                           yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                           height=500
                       ))
        
        return fig
    
    def create_word_cloud(self, modules: List[Dict]) -> plt.Figure:
        """Create word cloud from module descriptions."""
        if not modules:
            fig, ax = plt.subplots(figsize=(10, 6))
            ax.text(0.5, 0.5, 'No data for word cloud', 
                   horizontalalignment='center', verticalalignment='center')
            ax.axis('off')
            return fig
        
        # Collect all text
        all_text = ""
        for module in modules:
            # Add module name
            if hasattr(module, 'name'):
                all_text += f" {module.name}"
                all_text += f" {module.description}"
                for sub_name, sub_desc in module.submodules.items():
                    all_text += f" {sub_name} {sub_desc}"
            else:
                all_text += f" {module.get('module', '')}"
                all_text += f" {module.get('Description', '')}"
                for sub_name, sub_desc in module.get('Submodules', {}).items():
                    all_text += f" {sub_name} {sub_desc}"
        
        if not all_text.strip():
            fig, ax = plt.subplots(figsize=(10, 6))
            ax.text(0.5, 0.5, 'No text data available', 
                   horizontalalignment='center', verticalalignment='center')
            ax.axis('off')
            return fig
        
        # Generate word cloud
        wordcloud = WordCloud(
            width=800,
            height=400,
            background_color='white',
            colormap='viridis',
            max_words=100,
            contour_width=3,
            contour_color='steelblue'
        ).generate(all_text)
        
        fig, ax = plt.subplots(figsize=(10, 6))
        ax.imshow(wordcloud, interpolation='bilinear')
        ax.axis('off')
        ax.set_title('Most Frequent Terms in Documentation', fontsize=16, pad=20)
        
        return fig
    
    def create_comparison_chart(self, modules: List[Dict]) -> go.Figure:
        """Create bar chart comparing modules by submodule count."""
        if not modules:
            return self._create_empty_plot("No modules for comparison")
        
        module_names = []
        submodule_counts = []
        confidence_scores = []
        
        for module in modules:
            if hasattr(module, 'name'):
                module_names.append(module.name)
                submodule_counts.append(len(module.submodules))
                confidence_scores.append(module.confidence)
            else:
                module_names.append(module.get('module', 'Unknown'))
                submodule_counts.append(len(module.get('Submodules', {})))
                confidence_scores.append(module.get('confidence', 0.5))
        
        df = pd.DataFrame({
            'Module': module_names,
            'Submodules': submodule_counts,
            'Confidence': confidence_scores
        })
        
        # Sort by submodule count
        df = df.sort_values('Submodules', ascending=False)
        
        fig = go.Figure()
        
        # Add bars for submodule count
        fig.add_trace(go.Bar(
            x=df['Module'],
            y=df['Submodules'],
            name='Submodules',
            marker_color='lightblue',
            text=df['Submodules'],
            textposition='auto',
        ))
        
        # Add line for confidence
        fig.add_trace(go.Scatter(
            x=df['Module'],
            y=df['Confidence'] * 100,  # Scale for better visualization
            name='Confidence (%)',
            yaxis='y2',
            mode='lines+markers',
            line=dict(color='red', width=2),
            marker=dict(size=8)
        ))
        
        fig.update_layout(
            title="Module Comparison: Submodules Count vs Confidence",
            xaxis_title="Modules",
            yaxis_title="Number of Submodules",
            yaxis2=dict(
                title="Confidence (%)",
                overlaying='y',
                side='right',
                range=[0, 100]
            ),
            barmode='group',
            height=500,
            hovermode='x unified'
        )
        
        return fig
    
    def create_treemap(self, modules: List[Dict]) -> go.Figure:
        """Create treemap visualization of modules."""
        if not modules:
            return self._create_empty_plot("No modules for treemap")
        
        labels = []
        parents = []
        values = []
        colors = []
        
        # Add root
        labels.append("All Modules")
        parents.append("")
        values.append(0)
        
        for i, module in enumerate(modules):
            module_name = module.get('module', f'Module_{i}')
            sub_count = len(module.get('Submodules', {}))
            
            # Add module
            labels.append(module_name)
            parents.append("All Modules")
            values.append(max(sub_count, 1))
            colors.append(self.color_palette[i % len(self.color_palette)])
            
            # Add submodules
            for sub_name in module.get('Submodules', {}).keys():
                labels.append(sub_name)
                parents.append(module_name)
                values.append(1)
                colors.append(self.color_palette[(i + 1) % len(self.color_palette)])
        
        fig = go.Figure(go.Treemap(
            labels=labels,
            parents=parents,
            values=values,
            marker=dict(colors=colors),
            textinfo="label+value",
            hovertemplate="<b>%{label}</b><br>Submodules: %{value}<extra></extra>",
            pathbar=dict(visible=True)
        ))
        
        fig.update_layout(
            title="Module Treemap Visualization",
            margin=dict(t=50, l=25, r=25, b=25),
            height=500
        )
        
        return fig
    
    def create_radar_chart(self, modules: List[Dict]) -> go.Figure:
        """Create radar chart comparing modules."""
        if not modules or len(modules) < 2:
            return self._create_empty_plot("Need at least 2 modules for radar chart")
        
        # Extract features for comparison
        categories = ['Complexity', 'Completeness', 'Confidence', 'Coverage', 'Structure']
        
        fig = go.Figure()
        
        for i, module in enumerate(modules[:5]):  # Limit to 5 modules for clarity
            if hasattr(module, 'name'):
                module_name = module.name
                sub_count = len(module.submodules)
                confidence = module.confidence
                desc_length = len(module.description)
            else:
                module_name = module.get('module', f'Module_{i}')
                sub_count = len(module.get('Submodules', {}))
                confidence = module.get('confidence', 0.5)
                desc_length = len(module.get('Description', ''))
            
            # Calculate normalized values (0-1)
            values = [
                min(sub_count / 10, 1),  # Complexity (based on submodules)
                min(desc_length / 500, 1),  # Completeness (based on description length)
                confidence,  # Confidence score
                min(sub_count * confidence, 1),  # Coverage
                min((sub_count * confidence) / 2, 1)  # Structure
            ]
            
            # Close the radar chart
            values = values + [values[0]]
            
            fig.add_trace(go.Scatterpolar(
                r=values,
                theta=categories + [categories[0]],
                name=module_name,
                fill='toself',
                line=dict(width=2)
            ))
        
        fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 1]
                )
            ),
            title="Module Comparison Radar Chart",
            height=500,
            showlegend=True
        )
        
        return fig
    
    def create_timeline(self, processing_data: Dict) -> go.Figure:
        """Create timeline of processing steps."""
        if not processing_data:
            return self._create_empty_plot("No timeline data")
        
        stages = processing_data.get('stages', [])
        if not stages:
            return self._create_empty_plot("No stages data")
        
        df = pd.DataFrame(stages)
        
        fig = px.timeline(
            df,
            x_start="start",
            x_end="end",
            y="stage",
            color="duration",
            title="Processing Timeline",
            hover_data=["details"]
        )
        
        fig.update_yaxes(autorange="reversed")
        fig.update_layout(
            height=300,
            xaxis_title="Time (seconds)",
            yaxis_title="Processing Stage"
        )
        
        return fig
    
    def _create_empty_plot(self, message: str) -> go.Figure:
        """Create an empty plot with message."""
        fig = go.Figure()
        fig.add_annotation(
            text=message,
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=16)
        )
        fig.update_layout(
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=300
        )
        return fig

def generate_processing_timeline(urls: List[str], modules: List) -> Dict:
    """Generate timeline data for visualization."""
    import time
    from datetime import datetime, timedelta
    
    start_time = time.time()
    stages = []
    
    # Mock stages for demonstration
    stage_names = ["URL Validation", "Crawling", "Content Processing", 
                  "Module Extraction", "Result Compilation"]
    
    current_time = start_time
    for i, stage in enumerate(stage_names):
        stage_start = current_time
        duration = (i + 1) * 2  # Mock duration
        stage_end = stage_start + duration
        
        stages.append({
            "stage": stage,
            "start": datetime.fromtimestamp(stage_start),
            "end": datetime.fromtimestamp(stage_end),
            "duration": duration,
            "details": f"Processed {len(urls)} URLs" if i == 0 else f"Extracted {len(modules)} modules"
        })
        
        current_time = stage_end
    
    return {
        "stages": stages,
        "total_time": current_time - start_time,
        "urls_processed": len(urls),
        "modules_extracted": len(modules)
    }
