"""
3D PCAプロットのインタラクティブ角度調整・保存ツール

マウスでグラフを回転させて、好きな角度で画像を保存できます。
軸範囲もUI上で調整可能です。

対応データ:
- XRD
- XPS Wide
- XPS O1s
"""

import numpy as np
import pandas as pd
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import plotly.graph_objects as go
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from scipy.interpolate import interp1d
import webbrowser
import tempfile
import os


class Interactive3DViewer:
    """3D PCAプロットのインタラクティブビューア"""

    def __init__(self):
        self.script_dir = Path(__file__).parent
        self.database_file = self.script_dir / 'SampleDataBase.xlsm'

        # データ
        self.pca_components = None
        self.explained_variance_ratio = None
        self.sample_names = []
        self.t50_values = []
        self.calcination_temps = []

        # データタイプ
        self.data_type = 'XRD'  # 'XRD', 'XPS_Wide', 'XPS_O1s'

        # カメラ設定（デフォルト）
        self.camera_eye = {'x': 1.6, 'y': -1.6, 'z': 1.2}
        self.camera_up = {'x': 0, 'y': 0, 'z': 1}

        # 軸範囲
        self.axis_ranges = {
            'x': [None, None],
            'y': [None, None],
            'z': [None, None]
        }

        # 一時HTMLファイル
        self.temp_html = None

    def load_data(self, data_type='XRD', normalize_by_max=True):
        """データを読み込んでPCA実行"""
        self.data_type = data_type

        if data_type == 'XRD':
            self._load_xrd_data(normalize_by_max)
        elif data_type == 'XPS_Wide':
            self._load_xps_data('Wide', normalize_by_max)
        elif data_type == 'XPS_O1s':
            self._load_xps_data('O1s', normalize_by_max)
        elif data_type == 'XPS_Feature':
            self._load_xps_feature_data()
        else:
            raise ValueError(f"Unknown data type: {data_type}")

    def _load_xrd_data(self, normalize_by_max=True):
        """XRDデータを読み込んでPCA実行"""
        print("XRDデータを読み込み中...")

        df = pd.read_excel(self.database_file)
        df = df.dropna(subset=['XRDデータファイルパス', 'T50'])

        # 角度配列
        angle_min, angle_max, angle_step = 20.0, 80.0, 0.02
        common_angles = np.arange(angle_min, angle_max + angle_step/2, angle_step)

        intensity_data = []
        self.sample_names = []
        self.t50_values = []
        self.calcination_temps = []

        for idx, row in df.iterrows():
            file_path = Path(row['XRDデータファイルパス'])
            if not file_path.exists():
                continue

            try:
                data = pd.read_csv(file_path)
                angles = data.iloc[:, 0].values
                intensities = data.iloc[:, 1].values

                mask = (angles >= angle_min - 0.001) & (angles <= angle_max + 0.001)
                angles = angles[mask]
                intensities = intensities[mask]

                if len(angles) != len(common_angles):
                    continue
                if not np.allclose(angles, common_angles, atol=0.001):
                    continue

                if normalize_by_max:
                    max_val = np.max(intensities)
                    if max_val > 0:
                        intensities = intensities / max_val

                intensity_data.append(intensities)
                self.sample_names.append(row['試料名'])
                self.t50_values.append(row['T50'])
                self.calcination_temps.append(row['焼成温度'])

            except Exception as e:
                print(f"エラー: {row['試料名']} - {e}")

        self._perform_pca(intensity_data)

    def _load_xps_data(self, spectrum_type='Wide', normalize_by_max=True):
        """XPSデータを読み込んでPCA実行"""
        print(f"XPS {spectrum_type}データを読み込み中...")

        df = pd.read_excel(self.database_file)
        df = df.dropna(subset=['T50'])

        # ファイルパス列名
        if spectrum_type == 'Wide':
            path_column = 'xpsデータファイルパス（Wide）'
        else:  # O1s
            path_column = 'xpsデータファイルパス（O1s）'

        raw_spectra = []
        self.sample_names = []
        self.t50_values = []
        self.calcination_temps = []

        for idx, row in df.iterrows():
            if pd.isna(row.get(path_column)):
                continue

            file_path = Path(row[path_column])
            if not file_path.exists():
                continue

            try:
                data = pd.read_csv(file_path)
                binding_energy = data.iloc[:, 0].values
                intensity = data.iloc[:, 1].values

                # NaN除去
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

            except Exception as e:
                print(f"エラー: {row['試料名']} - {e}")

        if not raw_spectra:
            raise ValueError(f"XPS {spectrum_type}データが見つかりません")

        # 共通エネルギー範囲を決定
        min_energies = [s['energy'].min() for s in raw_spectra]
        max_energies = [s['energy'].max() for s in raw_spectra]
        energy_min = max(min_energies)
        energy_max = min(max_energies)

        num_points = 500 if spectrum_type == 'Wide' else 300
        common_energy = np.linspace(energy_min, energy_max, num_points)

        # 補間・正規化
        interpolated_data = []

        for spectrum in raw_spectra:
            try:
                f = interp1d(spectrum['energy'], spectrum['intensity'],
                            kind='linear', bounds_error=False, fill_value=np.nan)
                interpolated_intensity = f(common_energy)

                if normalize_by_max:
                    max_intensity = np.nanmax(interpolated_intensity)
                    if max_intensity > 0:
                        interpolated_intensity = interpolated_intensity / max_intensity

                interpolated_data.append(interpolated_intensity)
                self.sample_names.append(spectrum['name'])
                self.t50_values.append(spectrum['t50'])
                self.calcination_temps.append(spectrum['calcination_temp'])

            except Exception as e:
                print(f"補間エラー ({spectrum['name']}): {e}")

        self._perform_pca(interpolated_data)

    def _load_xps_feature_data(self):
        """XPS Feature（特徴量）データを読み込んでPCA実行"""
        print("XPS Featureデータを読み込み中...")

        # SampleDataBase_with_features.xlsxを読み込む
        feature_file = self.script_dir / 'SampleDataBase_with_features.xlsx'
        if not feature_file.exists():
            raise FileNotFoundError(f"XPS Featureファイルが見つかりません: {feature_file}")

        df = pd.read_excel(feature_file)
        df = df.dropna(subset=['T50'])

        # 特徴量列を抽出（wide_とo1s_で始まる列）
        feature_cols = [col for col in df.columns if col.startswith('wide_') or col.startswith('o1s_')]
        print(f"特徴量列数: {len(feature_cols)}")

        # NaNを含む行を除外
        df_features = df[['試料名', '焼成温度', 'T50'] + feature_cols].dropna()

        self.sample_names = df_features['試料名'].tolist()
        self.t50_values = df_features['T50'].values
        self.calcination_temps = df_features['焼成温度'].values

        # 特徴量データを取得
        feature_data = df_features[feature_cols].values

        self._perform_pca(feature_data.tolist())

    def _perform_pca(self, data_list):
        """PCA実行"""
        normalized_data = np.array(data_list)
        scaler = StandardScaler()
        scaled_data = scaler.fit_transform(normalized_data)

        pca = PCA(n_components=min(10, len(data_list)))
        self.pca_components = pca.fit_transform(scaled_data)
        self.explained_variance_ratio = pca.explained_variance_ratio_
        self.t50_values = np.array(self.t50_values)

        print(f"読み込み完了: {len(self.sample_names)} サンプル")
        print(f"PC1寄与率: {self.explained_variance_ratio[0]:.1%}")

        # デフォルト軸範囲を設定
        self._set_default_axis_ranges()

    def _set_default_axis_ranges(self):
        """デフォルトの軸範囲を設定"""
        margin = 0.1
        for i, axis in enumerate(['x', 'y', 'z']):
            if i < self.pca_components.shape[1]:
                data = self.pca_components[:, i]
                data_min, data_max = data.min(), data.max()
                data_range = data_max - data_min
                self.axis_ranges[axis] = [
                    data_min - data_range * margin,
                    data_max + data_range * margin
                ]

    def create_3d_figure(self):
        """3Dプロットを作成"""
        fig = go.Figure(go.Scatter3d(
            x=self.pca_components[:, 0],
            y=self.pca_components[:, 1],
            z=self.pca_components[:, 2] if self.pca_components.shape[1] > 2 else np.zeros(len(self.sample_names)),
            mode='markers',
            text=self.sample_names,
            customdata=[[t50, temp] for t50, temp in zip(self.t50_values, self.calcination_temps)],
            hovertemplate='<b>%{text}</b><br>Calcination Temp: %{customdata[1]:.0f}°C<br>PC1: %{x:.3f}<br>PC2: %{y:.3f}<br>PC3: %{z:.3f}<br>T50: %{customdata[0]:.1f}°C<br><extra></extra>',
            marker=dict(
                size=8,
                color=self.t50_values,
                colorscale='RdYlBu_r',
                showscale=True,
                colorbar=dict(title="T50 (°C)", len=0.6),
                opacity=0.8,
                line=dict(width=1, color='white')
            )
        ))

        # 軸範囲の設定
        pc3_ratio = f'{self.explained_variance_ratio[2]:.1%}' if len(self.explained_variance_ratio) > 2 else 'N/A'
        scene_config = dict(
            xaxis=dict(
                title=dict(text=f'PC1 ({self.explained_variance_ratio[0]:.1%})', font=dict(family='Times New Roman', size=14)),
                range=self.axis_ranges['x'],
                tickfont=dict(family='Times New Roman')
            ),
            yaxis=dict(
                title=dict(text=f'PC2 ({self.explained_variance_ratio[1]:.1%})', font=dict(family='Times New Roman', size=14)),
                range=self.axis_ranges['y'],
                tickfont=dict(family='Times New Roman')
            ),
            zaxis=dict(
                title=dict(text=f'PC3 ({pc3_ratio})', font=dict(family='Times New Roman', size=14)),
                range=self.axis_ranges['z'],
                tickfont=dict(family='Times New Roman')
            ),
            camera=dict(
                eye=self.camera_eye,
                up=self.camera_up
            ),
            aspectmode='cube'
        )

        fig.update_layout(
            width=1000,
            height=800,
            font=dict(family='Times New Roman', size=12),
            scene=scene_config,
            margin=dict(l=20, r=20, t=40, b=20)
        )

        return fig

    def show_interactive_html(self):
        """インタラクティブHTMLを表示してカメラ位置を取得"""
        fig = self.create_3d_figure()

        # カスタムJavaScriptを追加
        custom_js = """
<script>
// カメラ位置を表示するための要素を追加
document.addEventListener('DOMContentLoaded', function() {
    var infoDiv = document.createElement('div');
    infoDiv.id = 'camera-info';
    infoDiv.style.cssText = 'position: fixed; top: 10px; left: 10px; background: rgba(255,255,255,0.9); padding: 15px; border-radius: 8px; font-family: monospace; z-index: 1000; box-shadow: 0 2px 10px rgba(0,0,0,0.2);';
    infoDiv.innerHTML = '<b>Camera Position:</b><br><span id="camera-values">Drag to rotate...</span><br><br><button onclick="copyCameraValues()" style="padding: 5px 10px; cursor: pointer;">Copy Values</button>';
    document.body.appendChild(infoDiv);

    // グラフの準備を待つ
    setTimeout(function() {
        var plotDiv = document.querySelector('.plotly-graph-div');
        if (plotDiv) {
            plotDiv.on('plotly_relayout', function(eventdata) {
                if (eventdata['scene.camera']) {
                    var cam = eventdata['scene.camera'];
                    var eye = cam.eye || {x: 1.6, y: -1.6, z: 1.2};
                    var up = cam.up || {x: 0, y: 0, z: 1};

                    var html = 'eye: x=' + eye.x.toFixed(3) + ', y=' + eye.y.toFixed(3) + ', z=' + eye.z.toFixed(3) + '<br>';
                    html += 'up: x=' + up.x.toFixed(3) + ', y=' + up.y.toFixed(3) + ', z=' + up.z.toFixed(3);
                    document.getElementById('camera-values').innerHTML = html;

                    // 値を保存
                    window.cameraEye = eye;
                    window.cameraUp = up;
                }
            });
        }
    }, 1000);
});

function copyCameraValues() {
    if (window.cameraEye && window.cameraUp) {
        var text = JSON.stringify({
            eye: window.cameraEye,
            up: window.cameraUp
        }, null, 2);
        navigator.clipboard.writeText(text).then(function() {
            alert('Camera values copied!\\n\\n' + text);
        });
    } else {
        alert('Rotate the graph first to get camera values.');
    }
}
</script>
"""

        # 一時ファイルに保存
        if self.temp_html:
            try:
                os.unlink(self.temp_html)
            except:
                pass

        self.temp_html = tempfile.mktemp(suffix='.html')

        # HTMLを生成
        html_content = fig.to_html(include_plotlyjs='cdn')
        html_content = html_content.replace('</body>', custom_js + '</body>')

        with open(self.temp_html, 'w', encoding='utf-8') as f:
            f.write(html_content)

        # ブラウザで開く
        webbrowser.open('file://' + self.temp_html)
        print(f"ブラウザでグラフを開きました。")
        print("グラフをドラッグして角度を調整し、[Copy Values]ボタンでカメラ値をコピーしてください。")

    def save_png(self, output_path, camera_eye=None, camera_up=None, axis_ranges=None):
        """指定したカメラ角度でPNG保存"""
        if camera_eye:
            self.camera_eye = camera_eye
        if camera_up:
            self.camera_up = camera_up
        if axis_ranges:
            self.axis_ranges = axis_ranges

        fig = self.create_3d_figure()
        fig.write_image(output_path, scale=2)
        print(f"保存完了: {output_path}")

    def run_gui(self):
        """GUIを起動"""
        self.root = tk.Tk()
        self.root.title(f"3D PCA Plot Viewer - {self.data_type}")
        self.root.geometry("500x700")

        # メインフレーム
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # データタイプ表示
        type_frame = ttk.LabelFrame(main_frame, text="Data Type", padding="10")
        type_frame.pack(fill=tk.X, pady=5)

        self.data_type_var = tk.StringVar(value=self.data_type)
        ttk.Radiobutton(type_frame, text="XRD", variable=self.data_type_var,
                       value="XRD", command=self._on_data_type_change).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(type_frame, text="XPS Wide", variable=self.data_type_var,
                       value="XPS_Wide", command=self._on_data_type_change).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(type_frame, text="XPS O1s", variable=self.data_type_var,
                       value="XPS_O1s", command=self._on_data_type_change).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(type_frame, text="XPS Feature", variable=self.data_type_var,
                       value="XPS_Feature", command=self._on_data_type_change).pack(side=tk.LEFT, padx=5)

        # サンプル数表示
        self.sample_count_label = ttk.Label(type_frame, text=f"({len(self.sample_names)} samples)")
        self.sample_count_label.pack(side=tk.LEFT, padx=10)

        # カメラ設定フレーム
        camera_frame = ttk.LabelFrame(main_frame, text="Camera Settings", padding="10")
        camera_frame.pack(fill=tk.X, pady=5)

        # Eye設定
        ttk.Label(camera_frame, text="Eye (視点位置):").grid(row=0, column=0, sticky=tk.W)

        eye_frame = ttk.Frame(camera_frame)
        eye_frame.grid(row=1, column=0, columnspan=6, sticky=tk.W, pady=5)

        ttk.Label(eye_frame, text="X:").pack(side=tk.LEFT)
        self.eye_x = ttk.Entry(eye_frame, width=8)
        self.eye_x.insert(0, str(self.camera_eye['x']))
        self.eye_x.pack(side=tk.LEFT, padx=2)

        ttk.Label(eye_frame, text="Y:").pack(side=tk.LEFT, padx=(10, 0))
        self.eye_y = ttk.Entry(eye_frame, width=8)
        self.eye_y.insert(0, str(self.camera_eye['y']))
        self.eye_y.pack(side=tk.LEFT, padx=2)

        ttk.Label(eye_frame, text="Z:").pack(side=tk.LEFT, padx=(10, 0))
        self.eye_z = ttk.Entry(eye_frame, width=8)
        self.eye_z.insert(0, str(self.camera_eye['z']))
        self.eye_z.pack(side=tk.LEFT, padx=2)

        # Up設定
        ttk.Label(camera_frame, text="Up (上方向):").grid(row=2, column=0, sticky=tk.W, pady=(10, 0))

        up_frame = ttk.Frame(camera_frame)
        up_frame.grid(row=3, column=0, columnspan=6, sticky=tk.W, pady=5)

        ttk.Label(up_frame, text="X:").pack(side=tk.LEFT)
        self.up_x = ttk.Entry(up_frame, width=8)
        self.up_x.insert(0, str(self.camera_up['x']))
        self.up_x.pack(side=tk.LEFT, padx=2)

        ttk.Label(up_frame, text="Y:").pack(side=tk.LEFT, padx=(10, 0))
        self.up_y = ttk.Entry(up_frame, width=8)
        self.up_y.insert(0, str(self.camera_up['y']))
        self.up_y.pack(side=tk.LEFT, padx=2)

        ttk.Label(up_frame, text="Z:").pack(side=tk.LEFT, padx=(10, 0))
        self.up_z = ttk.Entry(up_frame, width=8)
        self.up_z.insert(0, str(self.camera_up['z']))
        self.up_z.pack(side=tk.LEFT, padx=2)

        # 軸範囲設定フレーム
        axis_frame = ttk.LabelFrame(main_frame, text="Axis Ranges", padding="10")
        axis_frame.pack(fill=tk.X, pady=5)

        # X軸
        ttk.Label(axis_frame, text="PC1 (X):").grid(row=0, column=0, sticky=tk.W)
        x_range_frame = ttk.Frame(axis_frame)
        x_range_frame.grid(row=0, column=1, sticky=tk.W, padx=5)

        ttk.Label(x_range_frame, text="Min:").pack(side=tk.LEFT)
        self.x_min = ttk.Entry(x_range_frame, width=8)
        self.x_min.insert(0, f"{self.axis_ranges['x'][0]:.2f}" if self.axis_ranges['x'][0] else "auto")
        self.x_min.pack(side=tk.LEFT, padx=2)

        ttk.Label(x_range_frame, text="Max:").pack(side=tk.LEFT, padx=(10, 0))
        self.x_max = ttk.Entry(x_range_frame, width=8)
        self.x_max.insert(0, f"{self.axis_ranges['x'][1]:.2f}" if self.axis_ranges['x'][1] else "auto")
        self.x_max.pack(side=tk.LEFT, padx=2)

        # Y軸
        ttk.Label(axis_frame, text="PC2 (Y):").grid(row=1, column=0, sticky=tk.W, pady=5)
        y_range_frame = ttk.Frame(axis_frame)
        y_range_frame.grid(row=1, column=1, sticky=tk.W, padx=5)

        ttk.Label(y_range_frame, text="Min:").pack(side=tk.LEFT)
        self.y_min = ttk.Entry(y_range_frame, width=8)
        self.y_min.insert(0, f"{self.axis_ranges['y'][0]:.2f}" if self.axis_ranges['y'][0] else "auto")
        self.y_min.pack(side=tk.LEFT, padx=2)

        ttk.Label(y_range_frame, text="Max:").pack(side=tk.LEFT, padx=(10, 0))
        self.y_max = ttk.Entry(y_range_frame, width=8)
        self.y_max.insert(0, f"{self.axis_ranges['y'][1]:.2f}" if self.axis_ranges['y'][1] else "auto")
        self.y_max.pack(side=tk.LEFT, padx=2)

        # Z軸
        ttk.Label(axis_frame, text="PC3 (Z):").grid(row=2, column=0, sticky=tk.W)
        z_range_frame = ttk.Frame(axis_frame)
        z_range_frame.grid(row=2, column=1, sticky=tk.W, padx=5)

        ttk.Label(z_range_frame, text="Min:").pack(side=tk.LEFT)
        self.z_min = ttk.Entry(z_range_frame, width=8)
        self.z_min.insert(0, f"{self.axis_ranges['z'][0]:.2f}" if self.axis_ranges['z'][0] else "auto")
        self.z_min.pack(side=tk.LEFT, padx=2)

        ttk.Label(z_range_frame, text="Max:").pack(side=tk.LEFT, padx=(10, 0))
        self.z_max = ttk.Entry(z_range_frame, width=8)
        self.z_max.insert(0, f"{self.axis_ranges['z'][1]:.2f}" if self.axis_ranges['z'][1] else "auto")
        self.z_max.pack(side=tk.LEFT, padx=2)

        # ボタンフレーム
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=10)

        ttk.Button(btn_frame, text="1. Open Interactive View (ブラウザで角度調整)",
                   command=self._on_open_browser).pack(fill=tk.X, pady=3)

        ttk.Button(btn_frame, text="2. Paste Camera Values (クリップボードから貼り付け)",
                   command=self._on_paste_camera).pack(fill=tk.X, pady=3)

        ttk.Button(btn_frame, text="3. Preview (プレビュー)",
                   command=self._on_preview).pack(fill=tk.X, pady=3)

        ttk.Button(btn_frame, text="4. Save PNG (保存)",
                   command=self._on_save).pack(fill=tk.X, pady=3)

        # 説明ラベル
        info_label = ttk.Label(main_frame, text="""
使い方:
1. [Open Interactive View] でブラウザを開く
2. マウスドラッグで好きな角度に回転
3. [Copy Values] ボタンでカメラ値をコピー
4. [Paste Camera Values] でGUIに自動反映
5. [Preview] で確認 → [Save PNG] で保存
        """, justify=tk.LEFT, foreground='gray')
        info_label.pack(fill=tk.X, pady=5)

        self.root.mainloop()

    def _on_data_type_change(self):
        """データタイプ変更時の処理"""
        new_type = self.data_type_var.get()
        if new_type != self.data_type:
            try:
                self.load_data(new_type)
                self._update_axis_entries()
                self.sample_count_label.config(text=f"({len(self.sample_names)} samples)")
                self.root.title(f"3D PCA Plot Viewer - {self.data_type}")
                messagebox.showinfo("Data Loaded", f"{new_type}データを読み込みました\n{len(self.sample_names)} サンプル")
            except Exception as e:
                messagebox.showerror("Error", f"データ読み込みエラー: {e}")
                self.data_type_var.set(self.data_type)

    def _update_axis_entries(self):
        """軸範囲入力欄を更新"""
        self.x_min.delete(0, tk.END)
        self.x_min.insert(0, f"{self.axis_ranges['x'][0]:.2f}" if self.axis_ranges['x'][0] else "auto")
        self.x_max.delete(0, tk.END)
        self.x_max.insert(0, f"{self.axis_ranges['x'][1]:.2f}" if self.axis_ranges['x'][1] else "auto")

        self.y_min.delete(0, tk.END)
        self.y_min.insert(0, f"{self.axis_ranges['y'][0]:.2f}" if self.axis_ranges['y'][0] else "auto")
        self.y_max.delete(0, tk.END)
        self.y_max.insert(0, f"{self.axis_ranges['y'][1]:.2f}" if self.axis_ranges['y'][1] else "auto")

        self.z_min.delete(0, tk.END)
        self.z_min.insert(0, f"{self.axis_ranges['z'][0]:.2f}" if self.axis_ranges['z'][0] else "auto")
        self.z_max.delete(0, tk.END)
        self.z_max.insert(0, f"{self.axis_ranges['z'][1]:.2f}" if self.axis_ranges['z'][1] else "auto")

    def _update_camera_from_gui(self):
        """GUIからカメラ設定を取得"""
        try:
            self.camera_eye = {
                'x': float(self.eye_x.get()),
                'y': float(self.eye_y.get()),
                'z': float(self.eye_z.get())
            }
            self.camera_up = {
                'x': float(self.up_x.get()),
                'y': float(self.up_y.get()),
                'z': float(self.up_z.get())
            }
        except ValueError as e:
            messagebox.showerror("Error", f"カメラ設定の値が不正です: {e}")
            return False
        return True

    def _update_axis_ranges_from_gui(self):
        """GUIから軸範囲を取得"""
        try:
            def parse_val(entry):
                val = entry.get().strip()
                if val.lower() == 'auto' or val == '':
                    return None
                return float(val)

            self.axis_ranges = {
                'x': [parse_val(self.x_min), parse_val(self.x_max)],
                'y': [parse_val(self.y_min), parse_val(self.y_max)],
                'z': [parse_val(self.z_min), parse_val(self.z_max)]
            }
        except ValueError as e:
            messagebox.showerror("Error", f"軸範囲の値が不正です: {e}")
            return False
        return True

    def _on_open_browser(self):
        """ブラウザでインタラクティブ表示"""
        if self._update_camera_from_gui() and self._update_axis_ranges_from_gui():
            self.show_interactive_html()

    def _on_paste_camera(self):
        """クリップボードからカメラ値を読み込んでGUIに反映"""
        import json
        try:
            # クリップボードからテキストを取得
            clipboard_text = self.root.clipboard_get()

            # JSONとしてパース
            data = json.loads(clipboard_text)

            if 'eye' in data and 'up' in data:
                eye = data['eye']
                up = data['up']

                # GUIのエントリを更新
                self.eye_x.delete(0, tk.END)
                self.eye_x.insert(0, f"{eye['x']:.3f}")
                self.eye_y.delete(0, tk.END)
                self.eye_y.insert(0, f"{eye['y']:.3f}")
                self.eye_z.delete(0, tk.END)
                self.eye_z.insert(0, f"{eye['z']:.3f}")

                self.up_x.delete(0, tk.END)
                self.up_x.insert(0, f"{up['x']:.3f}")
                self.up_y.delete(0, tk.END)
                self.up_y.insert(0, f"{up['y']:.3f}")
                self.up_z.delete(0, tk.END)
                self.up_z.insert(0, f"{up['z']:.3f}")

                messagebox.showinfo("Success", "カメラ値を貼り付けました")
            else:
                messagebox.showerror("Error", "クリップボードのデータ形式が不正です\n（eye, upが必要）")

        except tk.TclError:
            messagebox.showerror("Error", "クリップボードが空です")
        except json.JSONDecodeError:
            messagebox.showerror("Error", "クリップボードのデータがJSON形式ではありません\n\nブラウザで[Copy Values]ボタンを押してください")
        except Exception as e:
            messagebox.showerror("Error", f"エラー: {e}")

    def _on_preview(self):
        """プレビュー表示"""
        if self._update_camera_from_gui() and self._update_axis_ranges_from_gui():
            fig = self.create_3d_figure()
            fig.show()

    def _on_save(self):
        """PNG保存"""
        if not self._update_camera_from_gui() or not self._update_axis_ranges_from_gui():
            return

        # データタイプに応じたデフォルト保存先
        if self.data_type == 'XRD':
            subdir = 'xrd_pca'
        elif self.data_type == 'XPS_Wide':
            subdir = 'xps_wide_pca'
        elif self.data_type == 'XPS_O1s':
            subdir = 'xps_o1s_pca'
        else:  # XPS_Feature
            subdir = 'xps_feature_pca'

        default_dir = self.script_dir / 'results_times_new_roman' / 'figures' / subdir
        default_dir.mkdir(parents=True, exist_ok=True)

        file_path = filedialog.asksaveasfilename(
            initialdir=str(default_dir),
            initialfile='pc1_pc2_pc3_3d_custom.png',
            defaultextension='.png',
            filetypes=[('PNG files', '*.png'), ('All files', '*.*')]
        )

        if file_path:
            self.save_png(file_path)
            messagebox.showinfo("Success", f"保存完了:\n{file_path}")


def main():
    """メイン実行関数"""
    print("="*50)
    print("3D PCA Plot Interactive Viewer")
    print("XRD / XPS Wide / XPS O1s 対応")
    print("="*50)

    viewer = Interactive3DViewer()

    # デフォルトでXRDを読み込む
    viewer.load_data('XRD')
    viewer.run_gui()


if __name__ == "__main__":
    main()
