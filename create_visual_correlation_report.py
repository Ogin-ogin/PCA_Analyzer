"""
XPS特徴量とT50の相関分析結果を視覚的に表示するHTMLレポートを作成
"""

import pandas as pd
import numpy as np
import json
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path

class VisualCorrelationReportGenerator:
    """Visual correlation analysis report generator"""

    def __init__(self):
        self.wide_corr_df = None
        self.wide_features_df = None
        self.o1s_corr_df = None
        self.o1s_features_df = None

    @staticmethod
    def format_feature_name(name):
        """Convert feature names to publication-ready format without underscores"""
        # Special cases
        special_cases = {
            'low_high_BE_ratio': 'Low/High BE Ratio',
            'lattice_oxygen_max_intensity': 'Lattice O Max Intensity',
            'defect_oxygen_ratio': 'Defect O Ratio',
            'lattice_oxygen_area': 'Lattice O Area',
            'lattice_oxygen_ratio': 'Lattice O Ratio',
            'lattice_oxygen_mean_intensity': 'Lattice O Mean Intensity',
            'defect_oxygen_max_intensity': 'Defect O Max Intensity',
            'defect_oxygen_mean_intensity': 'Defect O Mean Intensity',
            'defect_oxygen_area': 'Defect O Area',
            'adsorbed_oxygen_ratio': 'Adsorbed O Ratio',
            'adsorbed_oxygen_max_intensity': 'Adsorbed O Max Intensity',
            'adsorbed_oxygen_mean_intensity': 'Adsorbed O Mean Intensity',
            'adsorbed_oxygen_area': 'Adsorbed O Area',
            'valence_peak_BE': 'Valence Peak BE',
            'fermi_edge_intensity': 'Fermi Edge Intensity',
            'total_intensity_cv': 'Total Intensity CV',
            'total_intensity_std': 'Total Intensity Std',
            'total_intensity_mean': 'Total Intensity Mean',
            'valence_ratio': 'Valence Ratio',
            'total_n_peaks': 'Total Number of Peaks',
            'valence_n_peaks': 'Valence Number of Peaks',
            'mid_BE_std': 'Mid BE Std',
            'mid_BE_max': 'Mid BE Max',
            'mid_BE_n_peaks': 'Mid BE Number of Peaks',
            'low_BE_peak_BE': 'Low BE Peak Position',
            'valence_max': 'Valence Max',
            'max_gradient': 'Max Gradient',
            'valence_std': 'Valence Std',
            'low_BE_n_peaks': 'Low BE Number of Peaks',
            'mean_abs_gradient': 'Mean Abs Gradient',
            'low_BE_std': 'Low BE Std',
            'valence_centroid': 'Valence Centroid',
            'valence_mean': 'Valence Mean',
            'mid_BE_mean': 'Mid BE Mean',
            'mid_BE_area': 'Mid BE Area',
            'valence_area': 'Valence Area',
            'total_area': 'Total Area',
            'mid_BE_peak_BE': 'Mid BE Peak Position',
            'low_BE_area': 'Low BE Area',
            'low_BE_max': 'Low BE Max',
            'low_BE_mean': 'Low BE Mean',
            'intensity_max': 'Intensity Max',
            'intensity_min': 'Intensity Min',
            'intensity_std': 'Intensity Std',
            'intensity_range': 'Intensity Range',
            'intensity_cv': 'Intensity CV',
            'intensity_mean': 'Intensity Mean',
            'peak_position': 'Peak Position',
            'BE_center': 'BE Center',
            'low_BE_max_intensity': 'Low BE Max Intensity',
            'low_BE_mean_intensity': 'Low BE Mean Intensity',
            'high_BE_max_intensity': 'High BE Max Intensity',
            'high_BE_mean_intensity': 'High BE Mean Intensity',
            'high_BE_area': 'High BE Area',
            'FWHM': 'FWHM',
            'centroid': 'Centroid',
            'skewness': 'Skewness',
            'kurtosis': 'Kurtosis',
            'max_curvature': 'Max Curvature'
        }

        if name in special_cases:
            return special_cases[name]

        # Generic conversion for any remaining names
        words = name.replace('_', ' ').split()
        formatted = ' '.join(word.capitalize() if word.lower() not in ['be', 'cv', 'o', 'o1s', 'o2']
                           else word.upper() if word.lower() in ['be', 'cv']
                           else word for word in words)
        return formatted

    def load_data(self):
        """データ読み込み"""
        print("データ読み込み中...")

        # Wide相関データ（統一版）
        self.wide_corr_df = pd.read_csv('xps_wide_unified_t50_correlation.csv', encoding='utf-8-sig')
        self.wide_features_df = pd.read_csv('xps_wide_unified_t50_correlation_features.csv', encoding='utf-8-sig')

        # O1s相関データ（統一版）
        self.o1s_corr_df = pd.read_csv('xps_o1s_unified_t50_correlation.csv', encoding='utf-8-sig')
        self.o1s_features_df = pd.read_csv('xps_o1s_unified_t50_correlation_features.csv', encoding='utf-8-sig')

        print(f"Wide: {len(self.wide_corr_df)} 特徴量, {len(self.wide_features_df)} サンプル")
        print(f"O1s: {len(self.o1s_corr_df)} 特徴量, {len(self.o1s_features_df)} サンプル")

    def create_report(self, output_file='xps_visual_correlation_report.html', output_dir='results_corrected'):
        """視覚的なHTMLレポートを作成"""

        # Main dashboard (5x2 layout)
        fig = make_subplots(
            rows=5, cols=2,
            subplot_titles=(
                'Wide: TOP5 Correlations',
                'O1s: TOP5 Correlations',
                'Correlation vs Significance',
                'Wide: Valence Peak BE vs T50',
                'O1s: Lattice O Max Intensity vs T50',
                'Wide: Fermi Edge Intensity vs T50',
                'O1s: Lattice O Area vs T50',
                '',
                'Wide+O1s Correlation Heatmap',
                ''
            ),
            specs=[
                [{"type": "bar"}, {"type": "bar"}],
                [{"type": "scatter"}, {"type": "scatter"}],
                [{"type": "scatter"}, {"type": "scatter"}],
                [{"type": "scatter"}, None],
                [{"type": "heatmap", "colspan": 2}, None]
            ],
            vertical_spacing=0.08,
            horizontal_spacing=0.15,
            row_heights=[0.18, 0.18, 0.18, 0.18, 0.28]
        )

        # === 1行目: TOP5棒グラフと相関vs有意性 ===

        # Wide TOP5
        wide_top5 = self.wide_corr_df.head(5)
        colors_wide = ['#e74c3c' if x < 0 else '#3498db' for x in wide_top5['pearson_r']]
        wide_top5_formatted = [self.format_feature_name(f) for f in wide_top5['feature']]

        fig.add_trace(go.Bar(
            y=wide_top5_formatted,
            x=wide_top5['pearson_r'],
            orientation='h',
            marker=dict(color=colors_wide),
            text=[f"{r:.3f}" for r in wide_top5['pearson_r']],
            textposition='outside',
            showlegend=False,
            hovertemplate='<b>%{y}</b><br>r=%{x:.4f}<extra></extra>'
        ), row=1, col=1)

        # O1s TOP5
        o1s_top5 = self.o1s_corr_df.head(5)
        colors_o1s = ['#e74c3c' if x < 0 else '#3498db' for x in o1s_top5['pearson_r']]
        o1s_top5_formatted = [self.format_feature_name(f) for f in o1s_top5['feature']]

        fig.add_trace(go.Bar(
            y=o1s_top5_formatted,
            x=o1s_top5['pearson_r'],
            orientation='h',
            marker=dict(color=colors_o1s),
            text=[f"{r:.3f}" for r in o1s_top5['pearson_r']],
            textposition='outside',
            showlegend=False,
            hovertemplate='<b>%{y}</b><br>r=%{x:.4f}<extra></extra>'
        ), row=1, col=2)

        # 相関 vs 有意性（バブルチャート）
        wide_top10 = self.wide_corr_df.head(10)
        o1s_top10 = self.o1s_corr_df.head(10)

        fig.add_trace(go.Scatter(
            x=wide_top10['pearson_r'],
            y=-np.log10(wide_top10['pearson_p']),
            mode='markers',
            marker=dict(
                size=abs(wide_top10['pearson_r']) * 30,
                color='#3498db',
                line=dict(width=1, color='white')
            ),
            text=wide_top10['feature'],
            hovertemplate='<b>%{text}</b><br>r=%{x:.3f}<br>-log10(p)=%{y:.2f}<extra></extra>',
            name='Wide',
            showlegend=True
        ), row=2, col=1)

        fig.add_trace(go.Scatter(
            x=o1s_top10['pearson_r'],
            y=-np.log10(o1s_top10['pearson_p']),
            mode='markers',
            marker=dict(
                size=abs(o1s_top10['pearson_r']) * 30,
                color='#e74c3c',
                line=dict(width=1, color='white')
            ),
            text=o1s_top10['feature'],
            hovertemplate='<b>%{text}</b><br>r=%{x:.3f}<br>-log10(p)=%{y:.2f}<extra></extra>',
            name='O1s',
            showlegend=True
        ), row=2, col=1)

        # === 2-4行目: 散布図 ===

        # Wide: valence_peak_BE vs T50
        if 'valence_peak_BE' in self.wide_features_df.columns:
            x = self.wide_features_df['valence_peak_BE'].tolist()
            y = self.wide_features_df['T50'].tolist()
            x_arr = np.array(x)
            y_arr = np.array(y)
            z = np.polyfit(x_arr, y_arr, 1)
            p = np.poly1d(z)
            x_line = np.linspace(x_arr.min(), x_arr.max(), 100).tolist()

            fig.add_trace(go.Scatter(
                x=x, y=y,
                mode='markers',
                marker=dict(size=12, color=y, colorscale='RdYlBu_r', showscale=False, line=dict(width=2, color='#2c3e50'), opacity=1.0),
                text=self.wide_features_df['sample'].tolist(),
                hovertemplate='<b>%{text}</b><br>X: %{x:.2f}<br>T50: %{y:.1f}°C<extra></extra>',
                showlegend=False,
                visible=True
            ), row=2, col=2)

            fig.add_trace(go.Scatter(
                x=x_line, y=p(np.array(x_line)).tolist(),
                mode='lines',
                line=dict(color='red', dash='dash', width=2),
                showlegend=False,
                hoverinfo='skip'
            ), row=2, col=2)

        # O1s: lattice_oxygen_max_intensity vs T50
        if 'lattice_oxygen_max_intensity' in self.o1s_features_df.columns:
            x = self.o1s_features_df['lattice_oxygen_max_intensity'].tolist()
            y = self.o1s_features_df['T50'].tolist()
            x_arr = np.array(x)
            y_arr = np.array(y)
            z = np.polyfit(x_arr, y_arr, 1)
            p = np.poly1d(z)
            x_line = np.linspace(x_arr.min(), x_arr.max(), 100).tolist()

            fig.add_trace(go.Scatter(
                x=x, y=y,
                mode='markers',
                marker=dict(size=12, color=y, colorscale='RdYlBu_r', showscale=False, line=dict(width=2, color='#2c3e50'), opacity=1.0),
                text=self.o1s_features_df['sample'].tolist(),
                hovertemplate='<b>%{text}</b><br>X: %{x:.2f}<br>T50: %{y:.1f}°C<extra></extra>',
                showlegend=False,
                visible=True
            ), row=3, col=1)

            fig.add_trace(go.Scatter(
                x=x_line, y=p(np.array(x_line)).tolist(),
                mode='lines',
                line=dict(color='red', dash='dash', width=2),
                showlegend=False,
                hoverinfo='skip'
            ), row=3, col=1)

        # Wide: fermi_edge_intensity vs T50
        if 'fermi_edge_intensity' in self.wide_features_df.columns:
            x = self.wide_features_df['fermi_edge_intensity'].tolist()
            y = self.wide_features_df['T50'].tolist()
            x_arr = np.array(x)
            y_arr = np.array(y)
            z = np.polyfit(x_arr, y_arr, 1)
            p = np.poly1d(z)
            x_line = np.linspace(x_arr.min(), x_arr.max(), 100).tolist()

            fig.add_trace(go.Scatter(
                x=x, y=y,
                mode='markers',
                marker=dict(size=12, color=y, colorscale='RdYlBu_r', showscale=False, line=dict(width=2, color='#2c3e50'), opacity=1.0),
                text=self.wide_features_df['sample'].tolist(),
                hovertemplate='<b>%{text}</b><br>X: %{x:.2f}<br>T50: %{y:.1f}°C<extra></extra>',
                showlegend=False,
                visible=True
            ), row=3, col=2)

            fig.add_trace(go.Scatter(
                x=x_line, y=p(np.array(x_line)).tolist(),
                mode='lines',
                line=dict(color='red', dash='dash', width=2),
                showlegend=False,
                hoverinfo='skip'
            ), row=3, col=2)

        # O1s: lattice_oxygen_area vs T50
        if 'lattice_oxygen_area' in self.o1s_features_df.columns:
            x = self.o1s_features_df['lattice_oxygen_area'].tolist()
            y = self.o1s_features_df['T50'].tolist()
            x_arr = np.array(x)
            y_arr = np.array(y)
            z = np.polyfit(x_arr, y_arr, 1)
            p = np.poly1d(z)
            x_line = np.linspace(x_arr.min(), x_arr.max(), 100).tolist()

            fig.add_trace(go.Scatter(
                x=x, y=y,
                mode='markers',
                marker=dict(size=12, color=y, colorscale='RdYlBu_r', showscale=False, line=dict(width=2, color='#2c3e50'), opacity=1.0),
                text=self.o1s_features_df['sample'].tolist(),
                hovertemplate='<b>%{text}</b><br>X: %{x:.2f}<br>T50: %{y:.1f}°C<extra></extra>',
                showlegend=False,
                visible=True
            ), row=4, col=1)

            fig.add_trace(go.Scatter(
                x=x_line, y=p(np.array(x_line)).tolist(),
                mode='lines',
                line=dict(color='red', dash='dash', width=2),
                showlegend=False,
                hoverinfo='skip'
            ), row=4, col=1)

        # === Heatmap (correlation matrix) ===

        # TOP10特徴量の相関係数を行列化
        wide_top10_names = self.wide_corr_df.head(10)['feature'].tolist()
        o1s_top10_names = self.o1s_corr_df.head(10)['feature'].tolist()

        all_feature_names_raw = wide_top10_names[:5] + o1s_top10_names[:5]
        all_feature_names_formatted = [self.format_feature_name(f) for f in all_feature_names_raw]
        corr_values = (
            self.wide_corr_df.head(10)['pearson_r'].tolist()[:5] +
            self.o1s_corr_df.head(10)['pearson_r'].tolist()[:5]
        )

        # 単一列のヒートマップとして表示
        heatmap_data = np.array(corr_values).reshape(-1, 1)

        fig.add_trace(go.Heatmap(
            z=heatmap_data,
            y=all_feature_names_formatted,
            x=['Correlation'],
            colorscale='RdBu_r',
            zmid=0,
            text=[[f'{v:.3f}'] for v in corr_values],
            texttemplate='%{text}',
            textfont={"size": 12},
            colorbar=dict(title="r", len=0.25, y=0.13),
            showscale=True
        ), row=5, col=1)

        # Layout adjustments
        fig.update_xaxes(title_text="Correlation Coefficient (r)", row=1, col=1)
        fig.update_xaxes(title_text="Correlation Coefficient (r)", row=1, col=2)

        fig.update_xaxes(title_text="Correlation Coefficient (r)", row=2, col=1)
        fig.update_yaxes(title_text="-log10(p-value)", row=2, col=1)

        fig.update_xaxes(title_text="Valence Peak BE (eV)", row=2, col=2)
        fig.update_yaxes(title_text="T50 (°C)", row=2, col=2)

        fig.update_xaxes(title_text="Lattice O Max Intensity", row=3, col=1)
        fig.update_yaxes(title_text="T50 (°C)", row=3, col=1)
        fig.update_xaxes(title_text="Fermi Edge Intensity", row=3, col=2)
        fig.update_yaxes(title_text="T50 (°C)", row=3, col=2)

        fig.update_xaxes(title_text="Lattice O Area", row=4, col=1)
        fig.update_yaxes(title_text="T50 (°C)", row=4, col=1)

        fig.update_layout(
            title=dict(
                text='XPS Feature-T50 Correlation Analysis Dashboard<br><sub>Blue=Positive Correlation / Red=Negative Correlation</sub>',
                x=0.5,
                xanchor='center',
                font=dict(size=20)
            ),
            height=1800,
            showlegend=True,
            font=dict(size=10)
        )

        # Plotlyグラフ部分をHTMLとして生成（PCAダッシュボードと同じアプローチ）
        plotly_div = fig.to_html(
            include_plotlyjs='cdn',
            div_id='main-plot',
            full_html=False
        )

        # Custom layout wrapper
        html_content = f"""
<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>XPS相関分析ダッシュボード</title>
    <style>
        body {{
            font-family: 'Segoe UI', Meiryo, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }}
        .container {{
            max-width: 1600px;
            margin: 0 auto;
            background-color: white;
            border-radius: 15px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #3498db 0%, #2c3e50 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 32px;
            font-weight: 600;
        }}
        .stats-container {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 20px;
            padding: 30px;
            background-color: #f8f9fa;
        }}
        .stat-card {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            text-align: center;
        }}
        .stat-value {{
            font-size: 36px;
            font-weight: bold;
            color: #3498db;
            margin: 10px 0;
        }}
        .stat-label {{
            font-size: 14px;
            color: #7f8c8d;
        }}
        .summary {{
            padding: 30px;
            background-color: white;
        }}
        .summary h2 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
            margin-bottom: 20px;
        }}
        .key-finding {{
            background: linear-gradient(135deg, #667eea20 0%, #764ba220 100%);
            border-left: 5px solid #667eea;
            padding: 20px;
            margin: 20px 0;
            border-radius: 5px;
        }}
        .key-finding h3 {{
            margin-top: 0;
            color: #2c3e50;
        }}
        #main-plot {{
            padding: 20px;
        }}
        .feature-table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            font-size: 14px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .feature-table thead {{
            background: linear-gradient(135deg, #3498db 0%, #2c3e50 100%);
            color: white;
        }}
        .feature-table th {{
            padding: 15px;
            text-align: left;
            font-weight: 600;
        }}
        .feature-table td {{
            padding: 12px 15px;
            border-bottom: 1px solid #ecf0f1;
        }}
        .feature-table tbody tr:hover {{
            background-color: #f8f9fa;
        }}
        .feature-table code {{
            background-color: #ecf0f1;
            padding: 2px 6px;
            border-radius: 3px;
            font-family: 'Courier New', monospace;
            font-size: 12px;
        }}
        .feature-table tbody td:first-child {{
            font-weight: 600;
            background-color: #f8f9fa;
            color: #2c3e50;
        }}
        .feature-table tbody td:nth-child(2) {{
            font-family: 'Courier New', monospace;
            color: #3498db;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔬 XPS相関分析ダッシュボード</h1>
            <p>XPS特徴量とT50の相関を視覚的に表示（グラフは論文用に英語表記）</p>
        </div>

        <div class="stats-container">
            <div class="stat-card">
                <div class="stat-label">Wide 特徴量数</div>
                <div class="stat-value">{len(self.wide_corr_df)}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">O1s 特徴量数</div>
                <div class="stat-value">{len(self.o1s_corr_df)}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Wide 最大相関</div>
                <div class="stat-value">{abs(self.wide_corr_df.iloc[0]['pearson_r']):.3f}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">O1s 最大相関</div>
                <div class="stat-value">{abs(self.o1s_corr_df.iloc[0]['pearson_r']):.3f}</div>
            </div>
        </div>

        {plotly_div}

        <div class="summary">
            <h2>💡 主要な発見</h2>

            <div class="key-finding">
                <h3>🔴 O1s: 格子酸素が最重要因子</h3>
                <p><strong>相関係数: {self.o1s_corr_df.iloc[0]['pearson_r']:.3f}</strong> - 格子酸素強度が高いほど、T50が低下（性能向上）</p>
            </div>

            <div class="key-finding">
                <h3>🔵 Wide: 価電子帯構造が性能に影響</h3>
                <p><strong>相関係数: {self.wide_corr_df.iloc[0]['pearson_r']:.3f}</strong> - 電子状態の変化が触媒性能に関連</p>
            </div>
        </div>

        <div class="summary">
            <h2>📊 特徴量一覧（Wide スペクトル）</h2>
            <p>Wideスペクトルから抽出された{len(self.wide_corr_df)}個の特徴量とT50の相関</p>

            <table class="feature-table">
                <thead>
                    <tr>
                        <th>特徴量名</th>
                        <th>英語表記（論文用）</th>
                        <th>説明</th>
                        <th>相関係数 (r)</th>
                    </tr>
                </thead>
                <tbody>"""

        # Wide特徴量の説明を辞書化
        wide_descriptions = {
            'valence_peak_BE': '価電子帯ピーク位置 (eV)',
            'fermi_edge_intensity': 'フェルミ端強度',
            'total_intensity_cv': '全強度の変動係数',
            'total_intensity_std': '全強度の標準偏差',
            'total_intensity_mean': '全強度の平均値',
            'valence_ratio': '価電子帯の面積比',
            'total_n_peaks': 'スペクトル全体のピーク数',
            'valence_n_peaks': '価電子帯領域のピーク数',
            'mid_BE_std': '中間BE領域の標準偏差',
            'mid_BE_max': '中間BE領域の最大強度',
            'mid_BE_n_peaks': '中間BE領域のピーク数',
            'low_BE_peak_BE': '低BE領域のピーク位置',
            'valence_max': '価電子帯の最大強度',
            'max_gradient': 'スペクトルの最大勾配',
            'valence_std': '価電子帯の標準偏差',
            'low_BE_n_peaks': '低BE領域のピーク数',
            'mean_abs_gradient': '平均絶対勾配',
            'low_BE_std': '低BE領域の標準偏差',
            'valence_centroid': '価電子帯の重心位置',
            'valence_mean': '価電子帯の平均強度',
            'mid_BE_mean': '中間BE領域の平均強度',
            'mid_BE_area': '中間BE領域の面積',
            'valence_area': '価電子帯の面積',
            'total_area': 'スペクトル全体の面積',
            'mid_BE_peak_BE': '中間BE領域のピーク位置',
            'low_BE_area': '低BE領域の面積',
            'low_BE_max': '低BE領域の最大強度',
            'low_BE_mean': '低BE領域の平均強度',
        }

        # Wide特徴量テーブル生成
        for _, row in self.wide_corr_df.iterrows():
            feature_name = row['feature']
            formatted_name = self.format_feature_name(feature_name)
            description = wide_descriptions.get(feature_name, '（説明なし）')
            corr_value = row['pearson_r']
            html_content += f"""
                    <tr>
                        <td><code>{feature_name}</code></td>
                        <td>{formatted_name}</td>
                        <td>{description}</td>
                        <td style="text-align: right; font-weight: bold; color: {'#e74c3c' if corr_value < 0 else '#3498db'};">{corr_value:.4f}</td>
                    </tr>"""

        html_content += """
                </tbody>
            </table>
        </div>

        <div class="summary">
            <h2>📊 特徴量一覧（O1s スペクトル）</h2>
            <p>O1sスペクトルから抽出された{len(self.o1s_corr_df)}個の特徴量とT50の相関</p>

            <table class="feature-table">
                <thead>
                    <tr>
                        <th>特徴量名</th>
                        <th>英語表記（論文用）</th>
                        <th>説明</th>
                        <th>相関係数 (r)</th>
                    </tr>
                </thead>
                <tbody>"""

        # O1s特徴量の説明を辞書化
        o1s_descriptions = {
            'low_high_BE_ratio': '低BE/高BE強度比',
            'lattice_oxygen_max_intensity': '格子酸素ピークの最大強度',
            'defect_oxygen_ratio': '欠陥酸素の面積比',
            'lattice_oxygen_area': '格子酸素ピークの面積',
            'lattice_oxygen_ratio': '格子酸素の面積比',
            'lattice_oxygen_mean_intensity': '格子酸素ピークの平均強度',
            'kurtosis': 'スペクトルの尖度',
            'low_BE_area': '低BE領域の面積',
            'peak_position': 'メインピーク位置',
            'low_BE_max_intensity': '低BE領域の最大強度',
            'low_BE_mean_intensity': '低BE領域の平均強度',
            'FWHM': 'ピークの半値全幅',
            'adsorbed_oxygen_ratio': '吸着酸素の面積比',
            'max_gradient': 'スペクトルの最大勾配',
            'intensity_max': 'スペクトルの最大強度',
            'intensity_min': 'スペクトルの最小強度',
            'intensity_range': 'スペクトルの強度範囲',
            'max_curvature': 'スペクトルの最大曲率',
            'intensity_mean': 'スペクトルの平均強度',
            'total_area': 'スペクトル全体の面積',
            'adsorbed_oxygen_max_intensity': '吸着酸素ピークの最大強度',
            'high_BE_max_intensity': '高BE領域の最大強度',
            'defect_oxygen_max_intensity': '欠陥酸素ピークの最大強度',
            'centroid': 'スペクトルの重心位置',
            'high_BE_area': '高BE領域の面積',
            'high_BE_mean_intensity': '高BE領域の平均強度',
            'intensity_std': 'スペクトルの強度標準偏差',
            'mean_abs_gradient': '平均絶対勾配',
            'BE_center': 'スペクトルの中心BE',
            'defect_oxygen_area': '欠陥酸素ピークの面積',
            'defect_oxygen_mean_intensity': '欠陥酸素ピークの平均強度',
            'skewness': 'スペクトルの歪度',
            'intensity_cv': 'スペクトルの変動係数',
            'adsorbed_oxygen_mean_intensity': '吸着酸素ピークの平均強度',
            'adsorbed_oxygen_area': '吸着酸素ピークの面積',
        }

        # O1s特徴量テーブル生成
        for _, row in self.o1s_corr_df.iterrows():
            feature_name = row['feature']
            formatted_name = self.format_feature_name(feature_name)
            description = o1s_descriptions.get(feature_name, '（説明なし）')
            corr_value = row['pearson_r']
            html_content += f"""
                    <tr>
                        <td><code>{feature_name}</code></td>
                        <td>{formatted_name}</td>
                        <td>{description}</td>
                        <td style="text-align: right; font-weight: bold; color: {'#e74c3c' if corr_value < 0 else '#3498db'};">{corr_value:.4f}</td>
                    </tr>"""

        html_content += """
                </tbody>
            </table>
        </div>
    </div>
</body>
</html>
"""

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

        print(f"\nビジュアルHTMLレポート作成完了: {output_file}")

        # 個別グラフをPNGで保存
        print("\n=== 個別グラフのPNG保存 ===")

        import os
        png_dir = f'{output_dir}/figures/xps_correlation'
        os.makedirs(png_dir, exist_ok=True)

        # Wide TOP5 Correlations
        wide_top5 = self.wide_corr_df.head(5)
        colors_wide = ['#e74c3c' if x < 0 else '#3498db' for x in wide_top5['pearson_r']]
        wide_top5_formatted = [self.format_feature_name(f) for f in wide_top5['feature']]

        fig_wide_top5 = go.Figure(go.Bar(
            y=wide_top5_formatted,
            x=wide_top5['pearson_r'],
            orientation='h',
            marker=dict(color=colors_wide),
            text=[f"{r:.3f}" for r in wide_top5['pearson_r']],
            textposition='outside'
        ))
        fig_wide_top5.update_layout(
            title='Wide: TOP5 Correlations',
            xaxis_title="Correlation Coefficient (r)",
            width=800, height=500, font=dict(size=14)
        )
        fig_wide_top5.write_image(f"{png_dir}/wide_top5_correlations.png", scale=2)
        print(f"  保存: {png_dir}/wide_top5_correlations.png")

        # O1s TOP5 Correlations
        o1s_top5 = self.o1s_corr_df.head(5)
        colors_o1s = ['#e74c3c' if x < 0 else '#3498db' for x in o1s_top5['pearson_r']]
        o1s_top5_formatted = [self.format_feature_name(f) for f in o1s_top5['feature']]

        fig_o1s_top5 = go.Figure(go.Bar(
            y=o1s_top5_formatted,
            x=o1s_top5['pearson_r'],
            orientation='h',
            marker=dict(color=colors_o1s),
            text=[f"{r:.3f}" for r in o1s_top5['pearson_r']],
            textposition='outside'
        ))
        fig_o1s_top5.update_layout(
            title='O1s: TOP5 Correlations',
            xaxis_title="Correlation Coefficient (r)",
            width=800, height=500, font=dict(size=14)
        )
        fig_o1s_top5.write_image(f"{png_dir}/o1s_top5_correlations.png", scale=2)
        print(f"  保存: {png_dir}/o1s_top5_correlations.png")

        # Correlation vs Significance
        wide_top10 = self.wide_corr_df.head(10)
        o1s_top10 = self.o1s_corr_df.head(10)

        fig_corr_sig = go.Figure()
        fig_corr_sig.add_trace(go.Scatter(
            x=wide_top10['pearson_r'],
            y=-np.log10(wide_top10['pearson_p']),
            mode='markers',
            marker=dict(size=abs(wide_top10['pearson_r']) * 30, color='#3498db', line=dict(width=1, color='white')),
            text=wide_top10['feature'],
            name='Wide'
        ))
        fig_corr_sig.add_trace(go.Scatter(
            x=o1s_top10['pearson_r'],
            y=-np.log10(o1s_top10['pearson_p']),
            mode='markers',
            marker=dict(size=abs(o1s_top10['pearson_r']) * 30, color='#e74c3c', line=dict(width=1, color='white')),
            text=o1s_top10['feature'],
            name='O1s'
        ))
        fig_corr_sig.update_layout(
            title='Correlation vs Significance',
            xaxis_title="Correlation Coefficient (r)",
            yaxis_title="-log10(p-value)",
            width=800, height=600, font=dict(size=14)
        )
        fig_corr_sig.write_image(f"{png_dir}/correlation_vs_significance.png", scale=2)
        print(f"  保存: {png_dir}/correlation_vs_significance.png")

        # 散布図（各特徴量）
        scatter_plots = [
            ('valence_peak_BE', 'Valence Peak BE', 'Valence Peak BE (eV)', self.wide_features_df),
            ('lattice_oxygen_max_intensity', 'Lattice O Max Intensity', 'Lattice O Max Intensity', self.o1s_features_df),
            ('fermi_edge_intensity', 'Fermi Edge Intensity', 'Fermi Edge Intensity', self.wide_features_df),
            ('lattice_oxygen_area', 'Lattice O Area', 'Lattice O Area', self.o1s_features_df)
        ]

        for feature_col, title, xlabel, df in scatter_plots:
            if feature_col in df.columns:
                x = df[feature_col].tolist()
                y = df['T50'].tolist()
                x_arr = np.array(x)
                y_arr = np.array(y)
                z = np.polyfit(x_arr, y_arr, 1)
                p = np.poly1d(z)
                x_line = np.linspace(x_arr.min(), x_arr.max(), 100).tolist()

                fig_scatter = go.Figure()
                fig_scatter.add_trace(go.Scatter(
                    x=x, y=y,
                    mode='markers',
                    marker=dict(size=12, color=y, colorscale='RdYlBu_r', showscale=True,
                               colorbar=dict(title="T50 (°C)", len=0.8),  # カラーバーの長さを調整
                               line=dict(width=2, color='#2c3e50'), opacity=1.0),
                    text=df['sample'].tolist()
                ))
                fig_scatter.add_trace(go.Scatter(
                    x=x_line, y=p(np.array(x_line)).tolist(),
                    mode='lines',
                    line=dict(color='red', dash='dash', width=2)
                ))
                fig_scatter.update_layout(
                    title=f'{title} vs T50',
                    xaxis_title=xlabel,
                    yaxis_title="T50 (°C)",
                    width=800, height=600, font=dict(size=14),
                    showlegend=False
                )
                filename = feature_col.replace('_', '_')
                fig_scatter.write_image(f"{png_dir}/{filename}_vs_t50.png", scale=2)
                print(f"  保存: {png_dir}/{filename}_vs_t50.png")

        # Heatmap
        wide_top10_names = self.wide_corr_df.head(10)['feature'].tolist()
        o1s_top10_names = self.o1s_corr_df.head(10)['feature'].tolist()
        all_feature_names_raw = wide_top10_names[:5] + o1s_top10_names[:5]
        all_feature_names_formatted = [self.format_feature_name(f) for f in all_feature_names_raw]
        corr_values = (
            self.wide_corr_df.head(10)['pearson_r'].tolist()[:5] +
            self.o1s_corr_df.head(10)['pearson_r'].tolist()[:5]
        )
        heatmap_data = np.array(corr_values).reshape(-1, 1)

        fig_heatmap = go.Figure(go.Heatmap(
            z=heatmap_data,
            y=all_feature_names_formatted,
            x=['Correlation'],
            colorscale='RdBu_r',
            zmid=0,
            text=[[f'{v:.3f}'] for v in corr_values],
            texttemplate='%{text}',
            textfont={"size": 12},
            colorbar=dict(title="r", len=0.8)  # カラーバーの長さを調整
        ))
        fig_heatmap.update_layout(
            title='Wide+O1s Correlation Heatmap',
            width=600, height=800, font=dict(size=12)
        )
        fig_heatmap.write_image(f"{png_dir}/correlation_heatmap.png", scale=2)
        print(f"  保存: {png_dir}/correlation_heatmap.png")

        print(f"\n[OK] PNG保存先: {png_dir}/")


def main(output_dir='results_corrected'):
    """メイン実行"""
    import os
    os.makedirs(output_dir, exist_ok=True)

    generator = VisualCorrelationReportGenerator()
    generator.load_data()
    generator.create_report(f'{output_dir}/xps_visual_correlation_report.html', output_dir=output_dir)


if __name__ == "__main__":
    main()
