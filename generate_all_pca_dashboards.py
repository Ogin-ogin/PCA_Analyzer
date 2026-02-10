"""
全PCAダッシュボード生成スクリプト（スライダー対応版）
XRD、XPS Wide、XPS O1sの3つのダッシュボードを一括生成します
"""

import pandas as pd
import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from scipy.interpolate import interp1d
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path
import json


def create_slider_js(pca_data_dict, reconstructed_trace_index):
    """スライダー用JavaScriptコードを生成"""
    return f"""
<script>
// PCA再構成データ
const pcaData = {json.dumps(pca_data_dict)};

// 現在のPC値を保持
let currentPCValues = [0, 0, 0];

// スペクトル/パターン再構成関数
function reconstructSpectrum(pc1, pc2, pc3) {{
    const pcScores = [pc1, pc2, pc3];
    const nFeatures = pcaData.mean.length;

    // 標準化空間で再構成
    let reconstructedScaled = new Array(nFeatures);
    for (let i = 0; i < nFeatures; i++) {{
        let sum = pcaData.mean[i];
        for (let j = 0; j < Math.min(3, pcScores.length); j++) {{
            sum += pcScores[j] * pcaData.components[j][i];
        }}
        reconstructedScaled[i] = sum;
    }}

    // 元の空間に逆変換
    let reconstructed = new Array(nFeatures);
    for (let i = 0; i < nFeatures; i++) {{
        reconstructed[i] = reconstructedScaled[i] * pcaData.scalerScale[i] + pcaData.scalerMean[i];
    }}

    return reconstructed;
}}

// グラフ更新関数
function updatePlot() {{
    const plotDiv = document.querySelector('.plotly-graph-div');
    if (!plotDiv) return;

    const reconstructed = reconstructSpectrum(...currentPCValues);

    try {{
        Plotly.restyle(plotDiv, {{'y': [reconstructed]}}, [pcaData.reconstructedTraceIndex]);
        console.log('Updated with PC values:', currentPCValues);
    }} catch (error) {{
        console.error('Update error:', error);
    }}
}}

// Plotly準備待機
function initializeSliders() {{
    const plotDiv = document.querySelector('.plotly-graph-div');
    if (!plotDiv || typeof Plotly === 'undefined' || !plotDiv._fullLayout) {{
        setTimeout(initializeSliders, 500);
        return;
    }}

    console.log('Plotly ready - adding sliders');

    // スライダーをプログラムで作成
    const sliders = [];
    const pcLabels = ['PC1', 'PC2', 'PC3'];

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
            len: 0.8,
            y: -0.05 - pcIdx * 0.10,
            yanchor: 'top',
            currentvalue: {{
                prefix: pcLabels[pcIdx] + ': ',
                visible: true,
                xanchor: 'left'
            }},
            pad: {{t: 20}}
        }});
    }}

    // レイアウトにスライダーを追加
    Plotly.relayout(plotDiv, {{'sliders': sliders}}).then(() => {{
        console.log('Sliders added to layout');

        // スライダー変更イベントをリッスン
        plotDiv.on('plotly_sliderchange', function(event) {{
            console.log('Slider changed:', event);
            const sliderIndex = event.slider._index || 0;
            const stepIndex = event.step._index !== undefined ? event.step._index : event.slider.active;

            // PC値を更新
            const range = pcaData.pcRanges[sliderIndex];
            currentPCValues[sliderIndex] = range[0] + (range[1] - range[0]) * stepIndex / (pcaData.nSteps - 1);

            console.log('Current PC values:', currentPCValues);
            updatePlot();
        }});

        // 初期グラフ更新
        updatePlot();
    }});
}}

// DOMContentLoaded後に初期化
document.addEventListener('DOMContentLoaded', function() {{
    setTimeout(initializeSliders, 1000);
}});
</script>
"""


def generate_xrd_dashboard():
    """XRD PCAダッシュボードを生成"""
    print("\n=== XRD PCA Dashboard 生成 ===")

    df = pd.read_excel('SampleDataBase.xlsm')
    df = df.dropna(subset=['XRDデータファイルパス', 'T50'])

    sample_names = []
    t50_values = []
    calcination_temps = []
    intensity_data = []
    common_angles = np.arange(20.0, 80.0 + 0.01, 0.02)

    for idx, row in df.iterrows():
        file_path = Path(row['XRDデータファイルパス'])
        if not file_path.exists():
            continue

        try:
            data_df = pd.read_csv(file_path)
            angles = data_df.iloc[:, 0].values
            intensities = data_df.iloc[:, 1].values

            mask = (angles >= 19.999) & (angles <= 80.001)
            angles = angles[mask]
            intensities = intensities[mask]

            if len(angles) != len(common_angles) or not np.allclose(angles, common_angles, atol=0.001):
                continue

            max_intensity = np.max(intensities)
            if max_intensity > 0:
                intensities = intensities / max_intensity

            intensity_data.append(intensities)
            sample_names.append(row['試料名'])
            t50_values.append(row['T50'])
            calcination_temps.append(row['焼成温度'])
        except:
            pass

    normalized_data = np.array(intensity_data)
    t50_values = np.array(t50_values)
    data_mean = np.mean(normalized_data, axis=0)

    scaler = StandardScaler()
    scaled_data = scaler.fit_transform(normalized_data)
    pca = PCA(n_components=10)
    pca_components = pca.fit_transform(scaled_data)
    explained_variance = pca.explained_variance_ratio_

    print(f"  サンプル数: {len(sample_names)}, PC1: {explained_variance[0]:.1%}")

    # ダッシュボード作成（詳細は省略）
    fig = _create_pca_figure(
        pca_components, sample_names, t50_values, calcination_temps,
        explained_variance, pca, common_angles, data_mean,
        "XRD PCA Analysis Dashboard (Interactive)",
        "2θ (degrees)", "Intensity", "Reconstructed Pattern (Interactive)"
    )

    html_content = fig.to_html(include_plotlyjs='cdn')
    if not html_content.strip().startswith('<!DOCTYPE'):
        html_content = '<!DOCTYPE html>\n' + html_content

    pc_ranges = _calculate_pc_ranges(pca_components)
    pca_data = {
        'components': pca.components_[:3].tolist(),
        'mean': pca.mean_.tolist(),
        'scalerMean': scaler.mean_.tolist(),
        'scalerScale': scaler.scale_.tolist(),
        'xData': common_angles.tolist(),
        'pcRanges': pc_ranges,
        'nSteps': 21,
        'reconstructedTraceIndex': 6
    }

    custom_js = create_slider_js(pca_data, 6)
    html_content = html_content.replace('</body>', custom_js + '\n</body>')

    with open('xrd_pca_dashboard.html', 'w', encoding='utf-8') as f:
        f.write(html_content)

    print("  [OK] xrd_pca_dashboard.html 生成完了")


def generate_xps_dashboard(spectrum_type):
    """XPS PCAダッシュボードを生成（WideまたはO1s）"""
    print(f"\n=== XPS {spectrum_type} PCA Dashboard 生成 ===")

    df = pd.read_excel('SampleDataBase.xlsm')
    path_column = f'xpsデータファイルパス（{spectrum_type}）'
    df = df.dropna(subset=[path_column, 'T50'])

    sample_names = []
    t50_values = []
    calcination_temps = []
    raw_spectra = []

    for idx, row in df.iterrows():
        if pd.isna(row.get(path_column)):
            continue

        file_path = Path(row[path_column])
        if not file_path.exists():
            continue

        try:
            data_df = pd.read_csv(file_path)
            binding_energy = data_df.iloc[:, 0].values
            intensity = data_df.iloc[:, 1].values

            valid_mask = ~(np.isnan(binding_energy) | np.isnan(intensity))
            binding_energy = binding_energy[valid_mask]
            intensity = intensity[valid_mask]

            if len(binding_energy) > 10:
                raw_spectra.append({
                    'name': row['試料名'],
                    'energy': binding_energy,
                    'intensity': intensity,
                    't50': row['T50'],
                    'calcination_temp': row['焼成温度']
                })
        except:
            pass

    min_energies = [s['energy'].min() for s in raw_spectra]
    max_energies = [s['energy'].max() for s in raw_spectra]
    energy_min = max(min_energies)
    energy_max = min(max_energies)
    num_points = 500 if spectrum_type == 'Wide' else 300
    common_energy = np.linspace(energy_min, energy_max, num_points)

    interpolated_data = []
    for spectrum in raw_spectra:
        f = interp1d(spectrum['energy'], spectrum['intensity'], kind='linear', bounds_error=False, fill_value=np.nan)
        interpolated_intensity = f(common_energy)

        max_intensity = np.max(interpolated_intensity)
        if max_intensity > 0:
            interpolated_intensity = interpolated_intensity / max_intensity

        interpolated_data.append(interpolated_intensity)
        sample_names.append(spectrum['name'])
        t50_values.append(spectrum['t50'])
        calcination_temps.append(spectrum['calcination_temp'])

    normalized_data = np.array(interpolated_data)
    t50_values = np.array(t50_values)
    data_mean = np.mean(normalized_data, axis=0)

    scaler = StandardScaler()
    scaled_data = scaler.fit_transform(normalized_data)
    pca = PCA(n_components=10)
    pca_components = pca.fit_transform(scaled_data)
    explained_variance = pca.explained_variance_ratio_

    print(f"  サンプル数: {len(sample_names)}, PC1: {explained_variance[0]:.1%}")

    fig = _create_pca_figure(
        pca_components, sample_names, t50_values, calcination_temps,
        explained_variance, pca, common_energy, data_mean,
        f"XPS {spectrum_type} PCA Analysis Dashboard (Interactive)",
        "Binding Energy (eV)", "Intensity", "Reconstructed Spectrum (Interactive)"
    )

    html_content = fig.to_html(include_plotlyjs='cdn')
    if not html_content.strip().startswith('<!DOCTYPE'):
        html_content = '<!DOCTYPE html>\n' + html_content

    pc_ranges = _calculate_pc_ranges(pca_components)
    pca_data = {
        'components': pca.components_[:3].tolist(),
        'mean': pca.mean_.tolist(),
        'scalerMean': scaler.mean_.tolist(),
        'scalerScale': scaler.scale_.tolist(),
        'xData': common_energy.tolist(),
        'pcRanges': pc_ranges,
        'nSteps': 21,
        'reconstructedTraceIndex': 6
    }

    custom_js = create_slider_js(pca_data, 6)
    html_content = html_content.replace('</body>', custom_js + '\n</body>')

    output_file = f"xps_{spectrum_type.lower()}_pca_dashboard.html"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(html_content)

    print(f"  [OK] {output_file} 生成完了")


def _create_pca_figure(pca_components, sample_names, t50_values, calcination_temps,
                       explained_variance, pca, x_data, data_mean,
                       title, x_label, y_label, reconstructed_label):
    """PCAダッシュボードのPlotly図を作成"""
    fig = make_subplots(
        rows=3, cols=2,
        subplot_titles=(
            '2D PCA Score Plot',
            '3D PCA Score Plot',
            'Explained Variance',
            'Loading Vectors',
            reconstructed_label,
            ''
        ),
        specs=[[{"type": "scatter"}, {"type": "scatter3d"}],
               [{"type": "scatter"}, {"type": "scatter"}],
               [{"type": "scatter", "colspan": 2}, None]],
        vertical_spacing=0.08,
        horizontal_spacing=0.1,
        row_heights=[0.33, 0.33, 0.34]
    )

    # 2D plot
    fig.add_trace(go.Scatter(
        x=pca_components[:, 0], y=pca_components[:, 1],
        mode='markers', text=sample_names,
        customdata=[[t50, temp] for t50, temp in zip(t50_values, calcination_temps)],
        hovertemplate='<b>%{text}</b><br>T50: %{customdata[0]:.1f}°C<br>PC1: %{x:.3f}<br>PC2: %{y:.3f}<extra></extra>',
        marker=dict(size=12, color=t50_values, colorscale='RdYlBu_r', showscale=True,
                   colorbar=dict(title="T50 (°C)", y=0.83, yanchor="middle", len=0.3),
                   line=dict(width=2, color='white')),
        showlegend=False
    ), row=1, col=1)

    # 3D plot
    fig.add_trace(go.Scatter3d(
        x=pca_components[:, 0], y=pca_components[:, 1], z=pca_components[:, 2],
        mode='markers', text=sample_names,
        customdata=[[t50, temp] for t50, temp in zip(t50_values, calcination_temps)],
        hovertemplate='<b>%{text}</b><br>T50: %{customdata[0]:.1f}°C<br>PC1: %{x:.3f}<br>PC2: %{y:.3f}<br>PC3: %{z:.3f}<extra></extra>',
        marker=dict(size=8, color=t50_values, colorscale='RdYlBu_r', showscale=False),
        showlegend=False
    ), row=1, col=2)

    # Variance plot
    fig.add_trace(go.Bar(
        x=[f'PC{i+1}' for i in range(10)],
        y=explained_variance * 100,
        marker_color='lightcoral',
        showlegend=False
    ), row=2, col=1)

    # Loading vectors
    for i in range(3):
        fig.add_trace(go.Scatter(
            x=x_data, y=pca.components_[i],
            mode='lines', name=f'PC{i+1}',
            visible=True, line=dict(width=2),
            showlegend=False
        ), row=2, col=2)

    # Reconstructed (trace index = 6)
    fig.add_trace(go.Scatter(
        x=x_data, y=data_mean,
        mode='lines', name='Reconstructed',
        line=dict(width=2, color='red'),
        showlegend=False
    ), row=3, col=1)

    # 軸ラベル
    fig.update_xaxes(title_text=f'PC1 ({explained_variance[0]:.1%})', row=1, col=1)
    fig.update_yaxes(title_text=f'PC2 ({explained_variance[1]:.1%})', row=1, col=1)
    fig.update_yaxes(title_text="Variance (%)", row=2, col=1)
    fig.update_xaxes(title_text=x_label, row=2, col=2)
    fig.update_yaxes(title_text="Loading", row=2, col=2)
    fig.update_xaxes(title_text=x_label, row=3, col=1)
    fig.update_yaxes(title_text=y_label, row=3, col=1)

    fig.update_scenes(
        xaxis_title=f'PC1 ({explained_variance[0]:.1%})',
        yaxis_title=f'PC2 ({explained_variance[1]:.1%})',
        zaxis_title=f'PC3 ({explained_variance[2]:.1%})'
    )

    fig.update_layout(
        title=title,
        height=1500,
        showlegend=True,
        margin=dict(b=250)
    )

    return fig


def _calculate_pc_ranges(pca_components):
    """PC値の範囲を計算（1.5倍に拡張）"""
    pc_ranges = []
    for i in range(3):
        pc_min = float(pca_components[:, i].min())
        pc_max = float(pca_components[:, i].max())
        pc_center = (pc_min + pc_max) / 2
        pc_range = pc_max - pc_min
        pc_ranges.append([pc_center - pc_range * 0.75, pc_center + pc_range * 0.75])
    return pc_ranges


if __name__ == "__main__":
    print("="*60)
    print("全PCAダッシュボード生成（スライダー対応版）")
    print("="*60)

    generate_xrd_dashboard()
    generate_xps_dashboard('Wide')
    generate_xps_dashboard('O1s')

    print("\n" + "="*60)
    print("全ダッシュボード生成完了！")
    print("="*60)
    print("\n生成されたファイル:")
    print("  - xrd_pca_dashboard.html")
    print("  - xps_wide_pca_dashboard.html")
    print("  - xps_o1s_pca_dashboard.html")
