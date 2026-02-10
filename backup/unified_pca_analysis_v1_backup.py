"""
統合PCA解析スクリプト（XRD・XPS・T50グラデーション対応）

このスクリプトは、XRDとXPS（ワイドスペクトラム・O1s）の3種類のPCA解析を実行し、
T50値に基づいた触媒性能グラデーション可視化を提供します。

実行すると以下が生成されます：
1. pca_dashboard.html - XRD PCA解析結果
2. xps_wide_pca_dashboard.html - XPSワイドスペクトラム解析結果
3. xps_o1s_pca_dashboard.html - XPS O1sスペクトラム解析結果

主な機能：
- T50値に基づく色グラデーション（青：優秀な触媒 → 赤：劣る触媒）
- インタラクティブな2D・3D PCAプロット
- マウスオーバーでの詳細情報表示
- 寄与率と負荷量の可視化
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from scipy.interpolate import interp1d
from pathlib import Path
import warnings
import re
warnings.filterwarnings('ignore')

# ========================================
# 共通ユーティリティ関数
# ========================================

def match_t50_value(sample_name, t50_data):
    """
    サンプル名からT50値をマッチングする共通関数

    マッチング優先順位:
    1. 完全一致
    2. 番号マッチング (XPSファイル名 "10_25AICE_EL_10" -> No.10)
    3. 文字列マッチング（化学式名）

    Parameters:
    sample_name (str): サンプル名
    t50_data (dict): T50データ辞書

    Returns:
    float or None: T50値、マッチしない場合はNone
    """
    # 1. 完全一致
    if sample_name in t50_data:
        return t50_data[sample_name]

    # 2. 番号マッチング (XPS用: "10_25AICE_EL_10" -> "10")
    match = re.match(r'^(\d+)_', sample_name)
    if match:
        sample_no = str(int(match.group(1)))  # 先頭の0を除去
        if sample_no in t50_data:
            return t50_data[sample_no]

    # 3. 基本的な文字列マッチング（フォールバック）
    clean_sample = sample_name.lower().replace('_', '').replace('-', '').replace(' ', '')

    for t50_key, t50_value in t50_data.items():
        clean_key = t50_key.lower().replace('_', '').replace('-', '').replace(' ', '')

        # 包含関係チェック
        if clean_sample in clean_key or clean_key in clean_sample:
            return t50_value

    return None


class UnifiedPCAAnalyzer:
    """統合PCA解析クラス - XRDとXPSのPCA解析を統括"""

    def __init__(self, xrd_directory='xrd_data_processed', xps_directory='xps_data_raw',
                 excel_file='整理した試料リスト.xlsx'):
        """
        初期化

        Parameters:
        xrd_directory (str): XRDデータディレクトリパス
        xps_directory (str): XPSデータディレクトリパス
        excel_file (str): T50データを含むExcelファイルパス
        """
        script_dir = Path.cwd()
        self.xrd_directory = script_dir / xrd_directory
        self.xps_directory = script_dir / xps_directory
        self.excel_file = script_dir / excel_file
        self.t50_data = {}

        print(f"スクリプトディレクトリ: {script_dir}")
        print(f"XRDディレクトリ: {self.xrd_directory}")
        print(f"XPSディレクトリ: {self.xps_directory}")
        print(f"Excelファイル: {self.excel_file}")

    def load_t50_data(self):
        """
        ExcelファイルからT50データを読み込み

        T50値は触媒性能指標（50%転化温度）で、低いほど優れた触媒性能を示します。
        試料名とNo.の両方をキーとして辞書に保存します。
        """
        print("=== T50データ読み込み開始 ===")

        if not self.excel_file.exists():
            print(f"警告: {self.excel_file} が見つかりません")
            return

        try:
            xl_file = pd.ExcelFile(self.excel_file)

            for sheet_name in xl_file.sheet_names:
                df = pd.read_excel(self.excel_file, sheet_name=sheet_name, header=0)

                # T50カラムを特定（8, 9, 10列目に存在）
                t50_columns = []
                for col_idx in [8, 9, 10]:
                    if col_idx < len(df.columns):
                        t50_columns.append(df.columns[col_idx])

                # 各行をチェックしてT50値を抽出
                for idx, row in df.iterrows():
                    if idx == 0:  # ヘッダー行をスキップ
                        continue

                    # 試料番号を取得（1列目：No）
                    sample_no = None
                    if len(row) > 0 and pd.notna(row.iloc[0]):
                        try:
                            sample_no = int(row.iloc[0])
                        except:
                            pass

                    # 試料名を取得（2列目：材料名）
                    if len(row) > 1 and pd.notna(row.iloc[1]):
                        sample_name = str(row.iloc[1]).strip()

                        # T50値を検索
                        t50_value = None
                        for col_name in t50_columns:
                            if col_name in df.columns and pd.notna(row[col_name]) and row[col_name] != '':
                                try:
                                    t50_value = float(row[col_name])
                                    break
                                except:
                                    continue

                        if t50_value is not None and sample_name != 'nan':
                            # 試料名でも保存（XRD用）
                            self.t50_data[sample_name] = t50_value
                            # 試料番号でも保存（XPS用：ファイル名が "10_25AICE_EL_10" のような形式）
                            if sample_no is not None:
                                self.t50_data[str(sample_no)] = t50_value

            print(f"T50データ取得完了: {len(self.t50_data)} 試料")

        except Exception as e:
            print(f"T50データ読み込みエラー: {e}")

    def run_xrd_analysis(self):
        """XRD PCA解析を実行"""
        print("\n" + "="*50)
        print("XRD PCA解析開始...")
        print("="*50)

        analyzer = XRDPCAAnalyzer(self.xrd_directory, self.t50_data)
        analyzer.load_and_process_data()
        analyzer.perform_pca()
        analyzer.save_interactive_plots()

        print("XRD PCA解析完了: pca_dashboard.html")

    def run_xps_analysis(self):
        """XPS PCA解析を実行（ワイド・O1s）"""
        print("\n" + "="*50)
        print("XPS PCA解析開始...")
        print("="*50)

        # ワイドスペクトラム解析
        print("=== ワイドスペクトラム解析 ===")
        wide_analyzer = XPSPCAAnalyzer(self.xps_directory, self.t50_data, 'Custom2')
        wide_analyzer.load_and_process_data()
        wide_analyzer.perform_pca()
        wide_analyzer.save_dashboard('xps_wide_pca_dashboard.html')

        # O1sスペクトラム解析
        print("\n=== O1s スペクトラム解析 ===")
        o1s_analyzer = XPSPCAAnalyzer(self.xps_directory, self.t50_data, 'O1s')
        o1s_analyzer.load_and_process_data()
        o1s_analyzer.perform_pca()
        o1s_analyzer.save_dashboard('xps_o1s_pca_dashboard.html')

        print("XPS PCA解析完了:")
        print("- xps_wide_pca_dashboard.html")
        print("- xps_o1s_pca_dashboard.html")

    def run_all_analyses(self):
        """全てのPCA解析を実行"""
        print("統合PCA解析（XRD・XPS・T50グラデーション対応）開始...")
        print("="*60)

        # T50データ読み込み
        self.load_t50_data()

        # XRD解析
        self.run_xrd_analysis()

        # XPS解析
        self.run_xps_analysis()

        print("\n" + "="*60)
        print("全ての解析が完了しました！")
        print("\n生成されたファイル:")
        print("- pca_dashboard.html: XRD PCA解析結果")
        print("- xps_wide_pca_dashboard.html: XPSワイドスペクトラム解析結果")
        print("- xps_o1s_pca_dashboard.html: XPS O1sスペクトラム解析結果")
        print("\n色の意味:")
        print("- 青色: 低T50値（優秀な触媒性能）")
        print("- 赤色: 高T50値（劣る触媒性能）")


class XRDPCAAnalyzer:
    """XRD PCA解析クラス"""

    def __init__(self, data_directory, t50_data):
        """
        初期化

        Parameters:
        data_directory (Path): XRDデータディレクトリ
        t50_data (dict): T50データ辞書
        """
        self.data_directory = Path(data_directory)
        self.t50_data = t50_data
        self.sample_names = []
        self.common_angles = None
        self.normalized_data = None
        self.pca_model = None
        self.pca_components = None
        self.explained_variance_ratio = None

    def load_and_process_data(self, angle_min=20.0, angle_max=80.0, num_points=3000):
        """
        XRDデータを読み込み、前処理を実行

        前処理内容:
        1. 全サンプルのデータを共通の2θ範囲に補間
        2. 強度を正規化（最大値で除算）

        Parameters:
        angle_min (float): 2θの最小値
        angle_max (float): 2θの最大値
        num_points (int): 補間後のデータポイント数
        """
        print("データ読み込み・前処理開始...")

        # データ読み込み
        csv_files = list(self.data_directory.glob("*.csv"))
        print(f"CSVファイル数: {len(csv_files)}")

        # 共通角度範囲を生成
        self.common_angles = np.linspace(angle_min, angle_max, num_points)

        interpolated_data = []

        for csv_file in csv_files:
            try:
                # CSVファイル読み込み
                df = pd.read_csv(csv_file)

                if len(df.columns) >= 2:
                    angles = df.iloc[:, 0].values
                    intensities = df.iloc[:, 1].values

                    # 角度範囲内のデータのみ使用
                    mask = (angles >= angle_min) & (angles <= angle_max)
                    angles = angles[mask]
                    intensities = intensities[mask]

                    if len(angles) > 10:
                        # 線形補間で共通角度範囲に揃える
                        f = interp1d(angles, intensities, kind='linear', fill_value='extrapolate')
                        interpolated_intensity = f(self.common_angles)

                        # 正規化（最大値=1）
                        max_intensity = np.max(interpolated_intensity)
                        if max_intensity > 0:
                            interpolated_intensity = interpolated_intensity / max_intensity

                        interpolated_data.append(interpolated_intensity)
                        self.sample_names.append(csv_file.stem)

            except Exception as e:
                print(f"  エラー ({csv_file.name}): {e}")

        self.normalized_data = np.array(interpolated_data)
        print(f"読み込み完了サンプル数: {len(self.sample_names)}")
        print(f"前処理後データ形状: {self.normalized_data.shape}")

    def perform_pca(self, n_components=10):
        """
        PCA（主成分分析）を実行

        主成分分析により、高次元XRDデータを低次元の主成分空間に射影します。
        第1主成分が最も分散が大きい方向、第2主成分が第1主成分と直交する方向で
        2番目に分散が大きい方向を表します。

        Parameters:
        n_components (int): 抽出する主成分数
        """
        print("PCA解析実行中...")

        # 標準化（平均0、分散1）
        scaler = StandardScaler()
        scaled_data = scaler.fit_transform(self.normalized_data)

        # PCA実行
        self.pca_model = PCA(n_components=n_components)
        self.pca_components = self.pca_model.fit_transform(scaled_data)
        self.explained_variance_ratio = self.pca_model.explained_variance_ratio_

        print(f"PCA完了: 第1主成分寄与率 {self.explained_variance_ratio[0]:.1%}")

    def create_interactive_plots(self):
        """
        インタラクティブなPCAプロットを作成

        Returns:
        tuple: (fig_2d, fig_3d, fig_variance, fig_loading) - 4つのPlotly図
        """
        print("インタラクティブプロット作成中...")

        # T50値を取得（グラデーション用）
        t50_values = []
        for sample_name in self.sample_names:
            t50 = match_t50_value(sample_name, self.t50_data)
            if t50 is not None:
                t50_values.append(t50)
            else:
                # マッチしない場合は平均値
                t50_values.append(np.mean(list(self.t50_data.values())) if self.t50_data else 300)

        t50_values = np.array(t50_values)

        # 1. 2D PCAスコアプロット（T50グラデーション）
        fig_2d = go.Figure()
        fig_2d.add_trace(go.Scatter(
            x=self.pca_components[:, 0],
            y=self.pca_components[:, 1],
            mode='markers',
            text=self.sample_names,
            customdata=[[t50] for t50 in t50_values],
            hovertemplate='<b>%{text}</b><br>PC1: %{x:.3f}<br>PC2: %{y:.3f}<br>T50: %{customdata[0]:.1f}°C<br><extra></extra>',
            marker=dict(
                size=12,
                color=t50_values,
                colorscale='RdYlBu_r',  # 青（低T50）→黄→赤（高T50）
                showscale=True,
                colorbar=dict(title=dict(text="T50 (°C)", font=dict(size=14)), tickfont=dict(size=12)),
                opacity=0.8,
                line=dict(width=2, color='white')
            ),
            showlegend=False
        ))

        fig_2d.update_layout(
            title=f'XRD PCA Score Plot (T50 Gradient)<br><sub>PC1: {self.explained_variance_ratio[0]:.1%}, PC2: {self.explained_variance_ratio[1]:.1%}</sub>',
            xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
            yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
            width=800,
            height=600,
            template='plotly_white'
        )

        # 2. 3D PCAスコアプロット
        fig_3d = go.Figure()
        fig_3d.add_trace(go.Scatter3d(
            x=self.pca_components[:, 0],
            y=self.pca_components[:, 1],
            z=self.pca_components[:, 2] if self.pca_components.shape[1] > 2 else np.zeros(len(self.sample_names)),
            mode='markers',
            text=self.sample_names,
            customdata=[[t50] for t50 in t50_values],
            hovertemplate='<b>%{text}</b><br>PC1: %{x:.3f}<br>PC2: %{y:.3f}<br>PC3: %{z:.3f}<br>T50: %{customdata[0]:.1f}°C<br><extra></extra>',
            marker=dict(
                size=8,
                color=t50_values,
                colorscale='RdYlBu_r',
                showscale=False,  # 3Dではカラーバー非表示
                opacity=0.8,
                line=dict(width=1, color='white')
            )
        ))

        fig_3d.update_layout(
            title=f'3D XRD PCA Score Plot (T50 Gradient)<br><sub>PC1: {self.explained_variance_ratio[0]:.1%}, PC2: {self.explained_variance_ratio[1]:.1%}, PC3: {self.explained_variance_ratio[2]:.1%}</sub>',
            scene=dict(
                xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
                yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
                zaxis_title=f'PC3 ({self.explained_variance_ratio[2]:.1%})',
            ),
            width=800,
            height=600,
            template='plotly_white'
        )

        # 3. 寄与率プロット
        n_components_show = min(10, len(self.explained_variance_ratio))
        cumulative_variance = np.cumsum(self.explained_variance_ratio[:n_components_show])

        fig_variance = make_subplots(
            rows=1, cols=2,
            subplot_titles=('Individual Explained Variance', 'Cumulative Explained Variance')
        )

        # 個別寄与率
        fig_variance.add_trace(
            go.Bar(
                x=[f'PC{i+1}' for i in range(n_components_show)],
                y=self.explained_variance_ratio[:n_components_show] * 100,
                name='Individual',
                marker_color='lightcoral'
            ),
            row=1, col=1
        )

        # 累積寄与率
        fig_variance.add_trace(
            go.Scatter(
                x=[f'PC{i+1}' for i in range(n_components_show)],
                y=cumulative_variance * 100,
                mode='lines+markers',
                name='Cumulative',
                line=dict(color='red', width=3),
                marker=dict(size=8)
            ),
            row=1, col=2
        )

        fig_variance.update_layout(
            title='PCA Explained Variance Analysis',
            showlegend=False,
            width=800,
            height=400,
            template='plotly_white'
        )

        fig_variance.update_yaxes(title_text="Explained Variance (%)", row=1, col=1)
        fig_variance.update_yaxes(title_text="Cumulative Variance (%)", row=1, col=2)

        # 4. 負荷量プロット（Loading Vectors）
        # 負荷量は各主成分が元の変数（2θ角度）をどの程度重視しているかを示します
        fig_loading = go.Figure()

        for i in range(min(3, self.pca_model.components_.shape[0])):
            fig_loading.add_trace(go.Scatter(
                x=self.common_angles,
                y=self.pca_model.components_[i],
                mode='lines',
                name=f'PC{i+1} ({self.explained_variance_ratio[i]:.1%})',
                line=dict(width=2)
            ))

        fig_loading.update_layout(
            title='PCA Loading Vectors',
            xaxis_title='2θ (degrees)',
            yaxis_title='Loading',
            width=800,
            height=400,
            template='plotly_white'
        )

        return fig_2d, fig_3d, fig_variance, fig_loading

    def save_interactive_plots(self):
        """インタラクティブプロットを統合ダッシュボードとして保存"""
        print("インタラクティブダッシュボード作成中...")

        fig_2d, fig_3d, fig_variance, fig_loading = self.create_interactive_plots()

        # 2x2の統合ダッシュボードを作成
        combined_fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                '2D PCA Score Plot (T50 Gradient)',
                '3D PCA Score Plot',
                'Explained Variance',
                'Loading Vectors'
            ),
            specs=[[{"type": "scatter"}, {"type": "scatter3d"}],
                   [{"type": "scatter"}, {"type": "scatter"}]],
            vertical_spacing=0.12,
            horizontal_spacing=0.1
        )

        # 2Dプロットを追加
        for trace in fig_2d.data:
            trace.marker.showscale = True  # 2Dでカラーバー表示
            combined_fig.add_trace(trace, row=1, col=1)

        # 3Dプロットを追加
        for trace in fig_3d.data:
            trace.marker.showscale = False  # 3Dではカラーバー非表示
            combined_fig.add_trace(trace, row=1, col=2)

        # 寄与率プロットを追加
        for trace in fig_variance.data:
            combined_fig.add_trace(trace, row=2, col=1)

        # 負荷量プロットを追加
        for trace in fig_loading.data:
            combined_fig.add_trace(trace, row=2, col=2)

        # 軸ラベルを更新
        combined_fig.update_xaxes(title_text=f'PC1 ({self.explained_variance_ratio[0]:.1%})', row=1, col=1)
        combined_fig.update_yaxes(title_text=f'PC2 ({self.explained_variance_ratio[1]:.1%})', row=1, col=1)
        combined_fig.update_yaxes(title_text="Variance (%)", row=2, col=1)
        combined_fig.update_xaxes(title_text="2θ (degrees)", row=2, col=2)
        combined_fig.update_yaxes(title_text="Loading", row=2, col=2)

        combined_fig.update_layout(
            title=f'XRD PCA Analysis Dashboard (T50 Gradient)<br><sub>Total Samples: {len(self.sample_names)}, PC1: {self.explained_variance_ratio[0]:.1%}, PC2: {self.explained_variance_ratio[1]:.1%}</sub>',
            height=1000,
            showlegend=True
        )

        # HTMLファイルとして保存
        combined_fig.write_html('pca_dashboard.html', include_plotlyjs='cdn')

        print("OK 統合ダッシュボード保存: pca_dashboard.html")


class XPSPCAAnalyzer:
    """XPS PCA解析クラス（ワイド・O1s両対応）"""

    def __init__(self, data_directory, t50_data, analysis_type='Custom2'):
        """
        初期化

        Parameters:
        data_directory (Path): XPSデータディレクトリ
        t50_data (dict): T50データ辞書
        analysis_type (str): 'Custom2' (ワイド) または 'O1s'
        """
        self.data_directory = Path(data_directory)
        self.t50_data = t50_data
        self.analysis_type = analysis_type
        self.sample_names = []
        self.common_energy = None
        self.normalized_data = None
        self.pca_model = None
        self.pca_components = None
        self.explained_variance_ratio = None

    def load_and_process_data(self):
        """
        XPSデータを読み込み、前処理を実行

        処理内容:
        1. 指定されたスペクトルタイプ（Custom2 or O1s）のファイルを読み込み
        2. 全サンプルを共通のエネルギー範囲に補間
        3. 強度を正規化
        """
        print(f"=== XPS {self.analysis_type} データ読み込み開始 ===")

        # XPSファイルを検索
        if self.analysis_type == 'Custom2':
            pattern = "*Custom2.csv"
        else:  # O1s
            pattern = "*O1s.csv"

        xps_files = list(self.data_directory.glob(pattern))
        print(f"検出されたXPSファイル数: {len(xps_files)}")

        # データ読み込み
        raw_spectra = []

        for xps_file in sorted(xps_files):
            try:
                df = pd.read_csv(xps_file)

                if len(df.columns) >= 2:
                    binding_energy = df.iloc[:, 0].values
                    intensity = df.iloc[:, 1].values

                    # NaN除去
                    valid_mask = ~(np.isnan(binding_energy) | np.isnan(intensity))
                    binding_energy = binding_energy[valid_mask]
                    intensity = intensity[valid_mask]

                    if len(binding_energy) > 10:
                        raw_spectra.append({
                            'name': xps_file.stem.replace(self.analysis_type, '').strip('_'),
                            'energy': binding_energy,
                            'intensity': intensity
                        })
                        print(f"  {raw_spectra[-1]['name']}: {len(binding_energy)} データポイント")

            except Exception as e:
                print(f"  エラー ({xps_file.name}): {e}")

        print(f"読み込み完了サンプル数: {len(raw_spectra)}")

        # 共通エネルギー範囲を決定
        print("\n=== XPSデータ前処理開始 ===")
        all_energies = np.concatenate([s['energy'] for s in raw_spectra])
        energy_min, energy_max = np.min(all_energies), np.max(all_energies)

        # Custom2（ワイド）の場合は500点、O1sの場合は300点
        num_points = 500 if self.analysis_type == 'Custom2' else 300
        self.common_energy = np.linspace(energy_min, energy_max, num_points)

        print(f"共通エネルギー範囲: {energy_min:.1f} - {energy_max:.1f} eV")
        print(f"補間ポイント数: {num_points}")

        # 補間・正規化
        interpolated_data = []

        for spectrum in raw_spectra:
            try:
                # 線形補間
                f = interp1d(spectrum['energy'], spectrum['intensity'], kind='linear', fill_value='extrapolate')
                interpolated_intensity = f(self.common_energy)

                # 正規化（最大値=1）
                max_intensity = np.max(interpolated_intensity)
                if max_intensity > 0:
                    interpolated_intensity = interpolated_intensity / max_intensity

                interpolated_data.append(interpolated_intensity)
                self.sample_names.append(spectrum['name'])
                print(f"  OK: {spectrum['name']}")

            except Exception as e:
                print(f"  補間エラー ({spectrum['name']}): {e}")

        self.normalized_data = np.array(interpolated_data)
        print(f"前処理後形状: {self.normalized_data.shape}")

    def perform_pca(self, n_components=10):
        """PCA解析を実行"""
        print("\n=== PCA解析実行中 ===")

        # 標準化
        scaler = StandardScaler()
        scaled_data = scaler.fit_transform(self.normalized_data)

        # PCA
        self.pca_model = PCA(n_components=n_components)
        self.pca_components = self.pca_model.fit_transform(scaled_data)
        self.explained_variance_ratio = self.pca_model.explained_variance_ratio_

        print(f"PCA完了:")
        print(f"  第1主成分寄与率: {self.explained_variance_ratio[0]:.1%}")
        print(f"  第2主成分寄与率: {self.explained_variance_ratio[1]:.1%}")
        print(f"  累積寄与率: {np.sum(self.explained_variance_ratio[:2]):.1%}")

    def create_t50_colorscale(self):
        """T50値に基づく色スケールを作成"""
        t50_values = []

        print(f"\n=== T50マッチング ({self.analysis_type}) ===")
        print(f"XPSサンプル数: {len(self.sample_names)}")
        print(f"T50データ数: {len(self.t50_data)}")

        for sample_name in self.sample_names:
            t50 = match_t50_value(sample_name, self.t50_data)

            if t50 is not None:
                t50_values.append(t50)
                # 番号マッチングの場合の表示
                match = re.match(r'^(\d+)_', sample_name)
                if match:
                    print(f"  {sample_name}: {t50:.1f}°C (番号マッチ: No.{int(match.group(1))})")
                else:
                    print(f"  {sample_name}: {t50:.1f}°C")
            else:
                # マッチしない場合は平均値
                avg_t50 = np.mean(list(self.t50_data.values())) if self.t50_data else 300
                t50_values.append(avg_t50)
                print(f"  {sample_name}: {avg_t50:.1f}°C (平均値)")

        print(f"T50範囲: {min(t50_values):.1f} - {max(t50_values):.1f}°C\n")

        return np.array(t50_values)

    def create_interactive_plots(self):
        """インタラクティブなPCAプロットを作成（T50グラデーション付き）"""
        print("=== インタラクティブプロット作成中 ===")

        if self.pca_components is None:
            raise ValueError("PCA解析を先に実行してください")

        # T50値に基づく色スケール
        t50_values = self.create_t50_colorscale()

        # 1. 2D PCAスコアプロット（T50グラデーション）
        fig_2d = go.Figure()
        fig_2d.add_trace(go.Scatter(
            x=self.pca_components[:, 0],
            y=self.pca_components[:, 1],
            mode='markers',
            text=self.sample_names,
            customdata=[[t50] for t50 in t50_values],
            hovertemplate='<b>%{text}</b><br>PC1: %{x:.3f}<br>PC2: %{y:.3f}<br>T50: %{customdata[0]:.1f}°C<br><extra></extra>',
            marker=dict(
                size=12,
                color=t50_values,
                colorscale='RdYlBu_r',
                showscale=True,
                colorbar=dict(title=dict(text="T50 (°C)", font=dict(size=14)), tickfont=dict(size=12)),
                opacity=0.8,
                line=dict(width=2, color='white')
            ),
            showlegend=False,
            name='XPS Samples'
        ))

        fig_2d.update_layout(
            title=f'XPS PCA Score Plot (T50 Gradient)<br><sub>PC1: {self.explained_variance_ratio[0]:.1%}, PC2: {self.explained_variance_ratio[1]:.1%}</sub>',
            xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
            yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
            width=800,
            height=600,
            template='plotly_white'
        )

        # 2. 3D PCAスコアプロット
        fig_3d = go.Figure()
        fig_3d.add_trace(go.Scatter3d(
            x=self.pca_components[:, 0],
            y=self.pca_components[:, 1],
            z=self.pca_components[:, 2] if self.pca_components.shape[1] > 2 else np.zeros(len(self.sample_names)),
            mode='markers',
            text=self.sample_names,
            customdata=[[t50] for t50 in t50_values],
            hovertemplate='<b>%{text}</b><br>PC1: %{x:.3f}<br>PC2: %{y:.3f}<br>PC3: %{z:.3f}<br>T50: %{customdata[0]:.1f}°C<br><extra></extra>',
            marker=dict(
                size=8,
                color=t50_values,
                colorscale='RdYlBu_r',
                showscale=False,
                opacity=0.8,
                line=dict(width=1, color='white')
            )
        ))

        fig_3d.update_layout(
            title=f'3D XPS PCA Score Plot (T50 Gradient)<br><sub>PC1: {self.explained_variance_ratio[0]:.1%}, PC2: {self.explained_variance_ratio[1]:.1%}, PC3: {self.explained_variance_ratio[2]:.1%}</sub>',
            scene=dict(
                xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
                yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
                zaxis_title=f'PC3 ({self.explained_variance_ratio[2]:.1%})',
            ),
            width=800,
            height=600,
            template='plotly_white'
        )

        # 3. 寄与率プロット
        n_components_show = min(10, len(self.explained_variance_ratio))
        cumulative_variance = np.cumsum(self.explained_variance_ratio[:n_components_show])

        fig_variance = make_subplots(
            rows=1, cols=2,
            subplot_titles=('Individual Explained Variance', 'Cumulative Explained Variance')
        )

        fig_variance.add_trace(
            go.Bar(
                x=[f'PC{i+1}' for i in range(n_components_show)],
                y=self.explained_variance_ratio[:n_components_show] * 100,
                name='Individual',
                marker_color='lightcoral'
            ),
            row=1, col=1
        )

        fig_variance.add_trace(
            go.Scatter(
                x=[f'PC{i+1}' for i in range(n_components_show)],
                y=cumulative_variance * 100,
                mode='lines+markers',
                name='Cumulative',
                line=dict(color='red', width=3),
                marker=dict(size=8)
            ),
            row=1, col=2
        )

        fig_variance.update_layout(
            title='XPS PCA Explained Variance Analysis',
            showlegend=False,
            width=800,
            height=400,
            template='plotly_white'
        )

        fig_variance.update_yaxes(title_text="Explained Variance (%)", row=1, col=1)
        fig_variance.update_yaxes(title_text="Cumulative Variance (%)", row=1, col=2)

        # 4. 負荷量プロット
        fig_loading = go.Figure()

        for i in range(min(3, self.pca_model.components_.shape[0])):
            fig_loading.add_trace(go.Scatter(
                x=self.common_energy,
                y=self.pca_model.components_[i],
                mode='lines',
                name=f'PC{i+1} ({self.explained_variance_ratio[i]:.1%})',
                line=dict(width=2)
            ))

        fig_loading.update_layout(
            title='XPS PCA Loading Vectors',
            xaxis_title='Binding Energy (eV)',
            yaxis_title='Loading',
            width=800,
            height=400,
            template='plotly_white'
        )

        return fig_2d, fig_3d, fig_variance, fig_loading

    def save_dashboard(self, filename):
        """ダッシュボードを保存"""
        print("=== XPSダッシュボード保存中 ===")

        fig_2d, fig_3d, fig_variance, fig_loading = self.create_interactive_plots()

        # 2x2の統合ダッシュボードを作成
        combined_fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                '2D PCA Score Plot (T50 Gradient)',
                '3D PCA Score Plot',
                'Explained Variance',
                'Loading Vectors'
            ),
            specs=[[{"type": "scatter"}, {"type": "scatter3d"}],
                   [{"type": "scatter"}, {"type": "scatter"}]]
        )

        # 2Dプロットを追加
        for trace in fig_2d.data:
            trace_copy = trace
            trace_copy.marker.showscale = True  # 2Dでカラーバー表示
            combined_fig.add_trace(trace_copy, row=1, col=1)

        # 3Dプロットを追加
        for trace in fig_3d.data:
            trace_copy = trace
            trace_copy.marker.showscale = False  # 3Dではカラーバー非表示
            combined_fig.add_trace(trace_copy, row=1, col=2)

        # 寄与率プロットを追加
        for trace in fig_variance.data:
            combined_fig.add_trace(trace, row=2, col=1)

        # 負荷量プロットを追加
        for trace in fig_loading.data:
            combined_fig.add_trace(trace, row=2, col=2)

        # 軸ラベルとタイトルを更新
        combined_fig.update_xaxes(title_text=f'PC1 ({self.explained_variance_ratio[0]:.1%})', row=1, col=1)
        combined_fig.update_yaxes(title_text=f'PC2 ({self.explained_variance_ratio[1]:.1%})', row=1, col=1)

        combined_fig.update_layout(
            title=f'XPS {self.analysis_type} PCA Analysis Dashboard (T50 Gradient)',
            height=800,
            showlegend=False
        )

        # HTMLファイルとして保存
        combined_fig.write_html(filename, include_plotlyjs='cdn')

        print(f"XPSダッシュボード保存完了: {filename}")


def main():
    """メイン実行関数"""
    analyzer = UnifiedPCAAnalyzer()
    analyzer.run_all_analyses()


if __name__ == "__main__":
    main()
