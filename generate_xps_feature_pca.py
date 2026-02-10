"""
XPS特徴量ベースのPCA解析HTMLダッシュボード生成
SampleDataBase_with_features.xlsxのXPS特徴量（J列以降）を使用してPCA解析
"""

import pandas as pd
import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json


def generate_xps_feature_pca_dashboard(output_dir='results_corrected'):
    """XPS特徴量ベースのPCA解析ダッシュボード生成"""

    print("="*70)
    print("XPS特徴量ベースPCA解析ダッシュボード生成")
    print("="*70)

    # 出力ディレクトリを作成
    import os
    os.makedirs(output_dir, exist_ok=True)

    # 1. データ読み込み
    print("\n=== データ読み込み ===")
    df = pd.read_excel('SampleDataBase_with_features.xlsx')
    print(f"読み込み: {len(df)} サンプル, {len(df.columns)} 列")

    # XPS特徴量列を抽出（wide_xxx と o1s_xxx で始まる列）
    feature_cols = [col for col in df.columns if col.startswith('wide_') or col.startswith('o1s_')]
    print(f"XPS特徴量: {len(feature_cols)} 個")

    # 2. データ準備
    print("\n=== データ準備 ===")
    # NaNを含む列を除外
    valid_features = []
    for col in feature_cols:
        if df[col].notna().sum() > 0 and df[col].std() > 1e-10:
            valid_features.append(col)

    print(f"有効な特徴量: {len(valid_features)} 個")

    # 特徴量行列作成
    X = df[valid_features].values
    sample_names = df['試料名'].values

    # T50データ（色分けに使用）
    t50_values = df['T50'].values
    has_t50 = ~np.isnan(t50_values)

    # NaN処理（各特徴量の平均値で埋める）
    for i in range(X.shape[1]):
        col_data = X[:, i]
        nan_mask = np.isnan(col_data)
        if nan_mask.any():
            col_mean = np.nanmean(col_data)
            X[nan_mask, i] = col_mean

    print(f"特徴量行列: {X.shape}")

    # 3. PCA実行
    print("\n=== PCA実行 ===")
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    pca = PCA(n_components=min(10, X.shape[0], X.shape[1]))
    X_pca = pca.fit_transform(X_scaled)

    explained_variance = pca.explained_variance_ratio_ * 100

    print(f"成分数: {len(explained_variance)}")
    print(f"PC1: {explained_variance[0]:.1f}%")
    print(f"PC2: {explained_variance[1]:.1f}%")
    print(f"PC3: {explained_variance[2]:.1f}%")
    print(f"累積寄与率（PC1-3）: {sum(explained_variance[:3]):.1f}%")

    # 4. Plotly図作成
    print("\n=== Plotly図作成 ===")
    top_n = 10  # 各PCからTop 10個を選択
    fig = make_subplots(
        rows=3, cols=2,
        specs=[
            [{"type": "scatter"}, {"type": "bar"}],
            [{"type": "heatmap", "colspan": 2}, None],
            [{"type": "scatter", "colspan": 2}, None]
        ],
        subplot_titles=(
            'PC1 vs PC2',
            'Explained Variance',
            f'Top {top_n} Features per PC (PC1, PC2)',
            '',
            'PC1 vs PC3',
            ''
        ),
        vertical_spacing=0.08,
        horizontal_spacing=0.15,
        row_heights=[0.25, 0.50, 0.25]
    )

    # 色設定（T50でグラデーション）
    color_values = t50_values.copy()
    color_values[~has_t50] = np.nanmean(t50_values)

    # Trace 0: 2D PCA (PC1 vs PC2)
    fig.add_trace(go.Scatter(
        x=X_pca[:, 0],
        y=X_pca[:, 1],
        mode='markers',
        marker=dict(
            size=12,
            color=color_values,
            colorscale='RdYlBu_r',
            showscale=True,
            colorbar=dict(title="T50 (°C)", x=1.02, len=0.25, y=0.875),
            line=dict(width=2, color='#2c3e50'),
            opacity=0.9
        ),
        text=sample_names,
        hovertemplate='<b>%{text}</b><br>PC1: %{x:.2f}<br>PC2: %{y:.2f}<extra></extra>',
        showlegend=False
    ), row=1, col=1)

    # Trace 1: Variance bar chart
    n_components_to_show = min(10, len(explained_variance))
    fig.add_trace(go.Bar(
        x=[f'PC{i+1}' for i in range(n_components_to_show)],
        y=explained_variance[:n_components_to_show],
        marker=dict(
            color=explained_variance[:n_components_to_show],
            colorscale='Viridis',
            showscale=False
        ),
        text=[f'{v:.1f}%' for v in explained_variance[:n_components_to_show]],
        textposition='outside',
        hovertemplate='%{x}: %{y:.2f}%<extra></extra>',
        showlegend=False
    ), row=1, col=2)

    # Trace 2: 統合Top N Feature Loadings Heatmap
    # PC1とPC2のTop N特徴量を選択し、1つのヒートマップにまとめる
    all_features = []
    all_loadings = []

    for pc_idx in range(2):  # PC1とPC2のみ
        loadings_abs = np.abs(pca.components_[pc_idx])
        top_n_indices = np.argsort(loadings_abs)[-top_n:][::-1]  # 降順（1位が最初）

        for i in top_n_indices:
            feature_label = f"PC{pc_idx+1}: {valid_features[i]}"
            all_features.append(feature_label)
            all_loadings.append([
                pca.components_[0][i],  # PC1
                pca.components_[1][i]   # PC2
            ])

    heatmap_data = np.array(all_loadings)

    fig.add_trace(go.Heatmap(
        z=heatmap_data,
        x=['PC1', 'PC2'],
        y=all_features,
        colorscale='RdBu_r',
        zmid=0,
        text=[[f'{val:.3f}' for val in row] for row in heatmap_data],
        texttemplate='%{text}',
        textfont=dict(size=10),
        colorbar=dict(title="Loading", x=1.02, len=0.45, y=0.48),
        hovertemplate='<b>%{y}</b><br>%{x}: %{z:.4f}<extra></extra>',
        showscale=True
    ), row=2, col=1)

    # Trace 3: PC1 vs PC3
    fig.add_trace(go.Scatter(
        x=X_pca[:, 0],
        y=X_pca[:, 2],
        mode='markers',
        marker=dict(
            size=12,
            color=color_values,
            colorscale='RdYlBu_r',
            showscale=False,
            line=dict(width=2, color='#2c3e50'),
            opacity=0.9
        ),
        text=sample_names,
        hovertemplate='<b>%{text}</b><br>PC1: %{x:.2f}<br>PC3: %{y:.2f}<extra></extra>',
        showlegend=False
    ), row=3, col=1)

    # Layout更新
    fig.update_xaxes(title_text=f"PC1 ({explained_variance[0]:.1f}%)", row=1, col=1)
    fig.update_yaxes(title_text=f"PC2 ({explained_variance[1]:.1f}%)", row=1, col=1)

    fig.update_xaxes(title_text="Principal Component", row=1, col=2)
    fig.update_yaxes(title_text="Explained Variance (%)", row=1, col=2)

    # ヒートマップの軸設定
    fig.update_xaxes(title_text="PC", row=2, col=1, tickfont=dict(size=12))
    fig.update_yaxes(title_text="", row=2, col=1, tickfont=dict(size=9))

    fig.update_xaxes(title_text=f"PC1 ({explained_variance[0]:.1f}%)", row=3, col=1)
    fig.update_yaxes(title_text=f"PC3 ({explained_variance[2]:.1f}%)", row=3, col=1)

    fig.update_layout(
        title=dict(
            text=f'XPS Feature-based PCA Analysis<br><sub>{len(valid_features)} features from {len(sample_names)} samples</sub>',
            x=0.5,
            xanchor='center',
            font=dict(size=20)
        ),
        height=1600,
        showlegend=True,
        font=dict(size=11)
    )

    # 5. PCAデータ準備（スライダー用）

    # 各特徴量の元データ範囲を計算（スケーリング用）
    feature_ranges = []
    for i, feature_name in enumerate(valid_features):
        feature_values = df[feature_name].dropna().values
        feature_ranges.append({
            'min': float(np.min(feature_values)),
            'max': float(np.max(feature_values)),
            'mean': float(np.mean(feature_values))
        })

    # Loading重要度を計算（各特徴量の3つのPCでの最大絶対Loading値）
    loading_importance = []
    for i in range(len(valid_features)):
        max_loading = max(abs(pca.components_[0][i]),
                         abs(pca.components_[1][i]),
                         abs(pca.components_[2][i]))
        loading_importance.append(max_loading)

    pca_data_dict = {
        'components': pca.components_[:3].tolist(),
        'mean': pca.mean_.tolist(),
        'scalerMean': scaler.mean_.tolist(),
        'scalerScale': scaler.scale_.tolist(),
        'featureNames': valid_features,
        'featureRanges': feature_ranges,
        'loadingImportance': loading_importance,
        'nSteps': 21
    }

    # PC範囲計算（実データの1.5倍）
    pc_ranges = []
    for i in range(3):
        pc_values = X_pca[:, i]
        pc_min = np.min(pc_values) * 1.5
        pc_max = np.max(pc_values) * 1.5
        pc_ranges.append([float(pc_min), float(pc_max)])

    # 6. HTMLファイル生成
    print("\n=== HTMLファイル生成 ===")

    plotly_div = fig.to_html(
        include_plotlyjs='cdn',
        div_id='main-plot',
        full_html=False
    )

    # JavaScript for slider
    custom_js = f"""
<script>
const pcaData = {json.dumps({**pca_data_dict, 'pcRanges': pc_ranges})};

let currentPCValues = [0, 0, 0];

function reconstructFeatures(pc1, pc2, pc3) {{
    const pcScores = [pc1, pc2, pc3];
    const nFeatures = pcaData.mean.length;

    let reconstructedScaled = new Array(nFeatures);
    for (let i = 0; i < nFeatures; i++) {{
        let sum = pcaData.mean[i];
        for (let j = 0; j < Math.min(3, pcScores.length); j++) {{
            sum += pcScores[j] * pcaData.components[j][i];
        }}
        reconstructedScaled[i] = sum;
    }}

    let reconstructed = new Array(nFeatures);
    for (let i = 0; i < nFeatures; i++) {{
        reconstructed[i] = reconstructedScaled[i] * pcaData.scalerScale[i] + pcaData.scalerMean[i];
    }}

    return reconstructed;
}}

function updateFeatureDisplay() {{
    const features = reconstructFeatures(currentPCValues[0], currentPCValues[1], currentPCValues[2]);
    const container = document.getElementById('feature-values');

    // Loading重要度順にソート（インデックスを保持）
    const sortedIndices = pcaData.loadingImportance
        .map((importance, index) => ({{importance, index}}))
        .sort((a, b) => b.importance - a.importance)
        .map(item => item.index);

    // 全特徴量を横向き棒グラフで表示
    let html = '<h3>Reconstructed Feature Values (All Features, Sorted by Loading Importance)</h3><div class="feature-bars">';

    for (let sortedIdx = 0; sortedIdx < sortedIndices.length; sortedIdx++) {{
        const i = sortedIndices[sortedIdx];
        const value = features[i];
        const range = pcaData.featureRanges[i];

        // 各特徴量を独立にスケーリング（元データの範囲を使用）
        const rangeSpan = range.max - range.min;
        let percentage;
        let barDirection = 'right';

        if (rangeSpan > 0) {{
            // 元データの範囲に対する現在値の位置（0-100%）
            percentage = Math.min(100, Math.max(0, ((value - range.min) / rangeSpan) * 100));
        }} else {{
            percentage = 50; // 範囲がない場合は中央
        }}

        // 色は平均との比較で決定
        const color = value >= range.mean ? '#3498db' : '#e74c3c';
        const shortName = pcaData.featureNames[i].length > 35 ? pcaData.featureNames[i].substring(0, 35) + '...' : pcaData.featureNames[i];

        // Loading重要度を表示
        const importance = pcaData.loadingImportance[i];

        html += `
            <div class="feature-row">
                <div class="feature-name" title="${{pcaData.featureNames[i]}} (Loading: ${{importance.toFixed(3)}})">${{shortName}}</div>
                <div class="feature-bar-container">
                    <div class="feature-bar" style="width: ${{percentage}}%; background-color: ${{color}};"></div>
                    <div class="feature-mean-line" style="left: ${{((range.mean - range.min) / rangeSpan * 100)}}%;"></div>
                </div>
                <div class="feature-value">${{value.toFixed(4)}}</div>
            </div>
        `;
    }}

    html += '</div>';
    container.innerHTML = html;
}}

function initializeSliders() {{
    const plotDiv = document.querySelector('.plotly-graph-div');
    if (!plotDiv || typeof Plotly === 'undefined' || !plotDiv._fullLayout) {{
        setTimeout(initializeSliders, 500);
        return;
    }}

    const sliders = [];
    for (let pcIdx = 0; pcIdx < 3; pcIdx++) {{
        const range = pcaData.pcRanges[pcIdx];
        const steps = [];
        for (let stepIdx = 0; stepIdx < pcaData.nSteps; stepIdx++) {{
            const value = range[0] + (range[1] - range[0]) * stepIdx / (pcaData.nSteps - 1);
            steps.push({{
                label: value.toFixed(2),
                method: 'skip',
                args: [value]
            }});
        }}

        sliders.push({{
            active: Math.floor(pcaData.nSteps / 2),
            steps: steps,
            x: 0.1,
            y: -0.15 - pcIdx * 0.1,
            len: 0.8,
            xanchor: 'left',
            yanchor: 'top',
            pad: {{t: 50, b: 10}},
            currentvalue: {{
                visible: true,
                prefix: `PC${{pcIdx + 1}}: `,
                xanchor: 'right',
                font: {{size: 14}}
            }},
            font: {{size: 10}}
        }});
    }}

    Plotly.relayout(plotDiv, {{'sliders': sliders}}).then(() => {{
        plotDiv.on('plotly_sliderchange', function(event) {{
            const sliderIndex = event.slider._index || 0;
            const stepIndex = event.step._index !== undefined ? event.step._index : event.slider.active;

            // ステップラベルから直接PC値を取得
            if (event.step && event.step.label !== undefined) {{
                currentPCValues[sliderIndex] = parseFloat(event.step.label);
            }} else {{
                // フォールバック: 範囲から計算
                const range = pcaData.pcRanges[sliderIndex];
                currentPCValues[sliderIndex] = range[0] + (range[1] - range[0]) * stepIndex / (pcaData.nSteps - 1);
            }}

            console.log(`PC${{sliderIndex+1}} updated to: ${{currentPCValues[sliderIndex]}}`);
            updateFeatureDisplay();
        }});
        updateFeatureDisplay();
    }});
}}

document.addEventListener('DOMContentLoaded', initializeSliders);
</script>
"""

    html_content = f"""<!DOCTYPE html>
<html lang="ja">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>XPS Feature-based PCA Analysis Dashboard</title>
    <style>
        body {{
            font-family: 'Segoe UI', Meiryo, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }}
        .container {{
            max-width: 1800px;
            margin: 0 auto;
            background-color: white;
            border-radius: 15px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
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
            color: #667eea;
            margin: 10px 0;
        }}
        .stat-label {{
            font-size: 14px;
            color: #7f8c8d;
        }}
        #main-plot {{
            padding: 20px;
            padding-bottom: 250px;
        }}
        #feature-values {{
            padding: 30px;
            background-color: #f8f9fa;
        }}
        #feature-values h3 {{
            color: #2c3e50;
            margin-bottom: 20px;
        }}
        .feature-bars {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            max-height: 800px;
            overflow-y: auto;
        }}
        .feature-row {{
            display: grid;
            grid-template-columns: 250px 1fr 100px;
            align-items: center;
            gap: 15px;
            margin-bottom: 8px;
            padding: 8px 0;
            border-bottom: 1px solid #ecf0f1;
        }}
        .feature-row:last-child {{
            border-bottom: none;
        }}
        .feature-name {{
            font-size: 12px;
            color: #2c3e50;
            font-weight: 500;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }}
        .feature-bar-container {{
            height: 20px;
            background-color: #ecf0f1;
            border-radius: 4px;
            overflow: visible;
            position: relative;
        }}
        .feature-bar {{
            height: 100%;
            transition: width 0.3s ease;
            border-radius: 4px;
        }}
        .feature-mean-line {{
            position: absolute;
            top: -2px;
            bottom: -2px;
            width: 2px;
            background-color: #34495e;
            opacity: 0.6;
            z-index: 10;
        }}
        .feature-value {{
            font-size: 13px;
            font-weight: 600;
            color: #2c3e50;
            text-align: right;
            font-family: 'Courier New', monospace;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔬 XPS Feature-based PCA Analysis Dashboard</h1>
            <p>Principal Component Analysis using {len(valid_features)} XPS features from {len(sample_names)} samples</p>
        </div>

        <div class="stats-container">
            <div class="stat-card">
                <div class="stat-label">Total Samples</div>
                <div class="stat-value">{len(sample_names)}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Total Features</div>
                <div class="stat-value">{len(valid_features)}</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">PC1 Variance</div>
                <div class="stat-value">{explained_variance[0]:.1f}%</div>
            </div>
            <div class="stat-card">
                <div class="stat-label">Cumulative (PC1-3)</div>
                <div class="stat-value">{sum(explained_variance[:3]):.1f}%</div>
            </div>
        </div>

        {plotly_div}

        <div id="feature-values"></div>
    </div>

    {custom_js}
</body>
</html>
"""

    output_file = f'{output_dir}/xps_feature_pca_dashboard.html'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)

    print(f"HTMLダッシュボード生成完了: {output_file}")

    # 7. 個別グラフをPNGで保存
    print("\n=== 個別グラフのPNG保存 ===")

    # PNG保存用のディレクトリを作成
    import os
    png_dir = f'{output_dir}/figures/xps_feature_pca'
    os.makedirs(png_dir, exist_ok=True)

    # PC1 vs PC2
    fig_pc12 = go.Figure(go.Scatter(
        x=X_pca[:, 0],
        y=X_pca[:, 1],
        mode='markers',
        marker=dict(
            size=12,
            color=color_values,
            colorscale='RdYlBu_r',
            showscale=True,
            colorbar=dict(title="T50 (°C)", len=0.8),  # カラーバーの長さを調整
            line=dict(width=2, color='#2c3e50'),
            opacity=0.9
        ),
        text=sample_names,
        hovertemplate='<b>%{text}</b><br>PC1: %{x:.2f}<br>PC2: %{y:.2f}<extra></extra>'
    ))
    fig_pc12.update_layout(
        title=f'PC1 vs PC2',
        xaxis_title=f"PC1 ({explained_variance[0]:.1f}%)",
        yaxis_title=f"PC2 ({explained_variance[1]:.1f}%)",
        width=800, height=600, font=dict(size=14)
    )
    fig_pc12.write_image(f"{png_dir}/pc1_vs_pc2.png", scale=2)
    print(f"  保存: {png_dir}/pc1_vs_pc2.png")

    # Explained Variance
    fig_var = go.Figure(go.Bar(
        x=[f'PC{i+1}' for i in range(n_components_to_show)],
        y=explained_variance[:n_components_to_show],
        marker=dict(
            color=explained_variance[:n_components_to_show],
            colorscale='Viridis'
        ),
        text=[f'{v:.1f}%' for v in explained_variance[:n_components_to_show]],
        textposition='outside'
    ))
    fig_var.update_layout(
        title='Explained Variance',
        xaxis_title="Principal Component",
        yaxis_title="Explained Variance (%)",
        width=800, height=600, font=dict(size=14)
    )
    fig_var.write_image(f"{png_dir}/explained_variance.png", scale=2)
    print(f"  保存: {png_dir}/explained_variance.png")

    # 統合Top N Feature Loadings Heatmap
    top_n = 10  # 各PCからTop 10個を選択
    all_features = []
    all_loadings = []

    for pc_idx in range(2):  # PC1とPC2のみ
        loadings_abs = np.abs(pca.components_[pc_idx])
        top_n_indices = np.argsort(loadings_abs)[-top_n:][::-1]

        for i in top_n_indices:
            feature_label = f"PC{pc_idx+1}: {valid_features[i]}"
            all_features.append(feature_label)
            all_loadings.append([
                pca.components_[0][i],
                pca.components_[1][i]
            ])

    heatmap_data = np.array(all_loadings)

    fig_heat = go.Figure(go.Heatmap(
        z=heatmap_data,
        x=['PC1', 'PC2'],
        y=all_features,
        colorscale='RdBu_r',
        zmid=0,
        text=[[f'{val:.3f}' for val in row] for row in heatmap_data],
        texttemplate='%{text}',
        textfont=dict(size=10),
        colorbar=dict(title="Loading")
    ))
    fig_heat.update_layout(
        title=f'Top {top_n} Features per PC (PC1, PC2)',
        xaxis_title="PC",
        width=700, height=1200, font=dict(size=12)
    )
    fig_heat.write_image(f"{png_dir}/top{top_n}_features_per_pc.png", scale=2)
    print(f"  保存: {png_dir}/top{top_n}_features_per_pc.png")

    # PC1 vs PC3
    fig_pc13 = go.Figure(go.Scatter(
        x=X_pca[:, 0],
        y=X_pca[:, 2],
        mode='markers',
        marker=dict(
            size=12,
            color=color_values,
            colorscale='RdYlBu_r',
            showscale=True,
            colorbar=dict(title="T50 (°C)", len=0.8),  # カラーバーの長さを調整
            line=dict(width=2, color='#2c3e50'),
            opacity=0.9
        ),
        text=sample_names,
        hovertemplate='<b>%{text}</b><br>PC1: %{x:.2f}<br>PC3: %{y:.2f}<extra></extra>'
    ))
    fig_pc13.update_layout(
        title='PC1 vs PC3',
        xaxis_title=f"PC1 ({explained_variance[0]:.1f}%)",
        yaxis_title=f"PC3 ({explained_variance[2]:.1f}%)",
        width=800, height=600, font=dict(size=14)
    )
    fig_pc13.write_image(f"{png_dir}/pc1_vs_pc3.png", scale=2)
    print(f"  保存: {png_dir}/pc1_vs_pc3.png")

    print("\n" + "="*70)
    print("[OK] XPS特徴量ベースPCA解析完了！")
    print(f"[OK] {len(valid_features)} 特徴量 × {len(sample_names)} サンプル")
    print(f"[OK] PC1-3累積寄与率: {sum(explained_variance[:3]):.1f}%")
    print(f"[OK] PNG保存先: {png_dir}/")
    print("="*70)


if __name__ == "__main__":
    generate_xps_feature_pca_dashboard()
