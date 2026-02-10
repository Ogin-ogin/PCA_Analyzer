"""
統合PCA解析スクリプト v2.0（SampleDataBase対応）

SampleDataBase.xlsmから全ての情報を読み込んでPCA解析を実行します。
ファイル検索やT50マッチングのロジックが不要になり、コードが大幅に簡略化されました。

実行すると以下が生成されます：
1. xrd_pca_dashboard.html - XRD PCA解析結果
2. xps_wide_pca_dashboard.html - XPSワイドスペクトラム解析結果
3. xps_o1s_pca_dashboard.html - XPS O1sスペクトラム解析結果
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
warnings.filterwarnings('ignore')


class BasePCAAnalyzer:
    """PCA解析の共通機能を提供する基底クラス"""

    def __init__(self):
        self.sample_names = []
        self.t50_values = []
        self.calcination_temps = []  # 焼成温度
        self.normalized_data = None
        self.scaler = None  # StandardScalerオブジェクト
        self.data_mean = None  # 元データの平均（正規化前）
        self.pca_model = None
        self.pca_components = None
        self.explained_variance_ratio = None

    def perform_pca(self, n_components=10):
        """PCA解析を実行"""
        print("\nPCA解析実行中...")

        # データ平均を保存（スペクトル再構成用）
        self.data_mean = np.mean(self.normalized_data, axis=0)

        # 標準化
        self.scaler = StandardScaler()
        scaled_data = self.scaler.fit_transform(self.normalized_data) #全データを標準化

        # PCA
        self.pca_model = PCA(n_components=n_components) #PCAモデルを作成
        self.pca_components = self.pca_model.fit_transform(scaled_data) #PCAを実行
        self.explained_variance_ratio = self.pca_model.explained_variance_ratio_ #寄与率を取得

        print(f"PCA完了: 第1主成分寄与率 {self.explained_variance_ratio[0]:.1%}")

    def _create_2d_plot(self):
        """2D PCAスコアプロットを作成"""
        return go.Scatter( #Plotlyの、2次元の散布図や折れ線グラフを作成するためのオブジェクト
            x=self.pca_components[:, 0], #第1主成分
            y=self.pca_components[:, 1], #第2主成分
            mode='markers', #マーカーのみ表示
            text=self.sample_names, #マーカーに表示するテキスト（試料名）
            customdata=[[t50, temp] for t50, temp in zip(self.t50_values, self.calcination_temps)], #マーカーに関連付ける追加データ（T50値、焼成温度）
            hovertemplate='<b>%{text}</b><br>Calcination Temp: %{customdata[1]:.0f}°C<br>PC1: %{x:.3f}<br>PC2: %{y:.3f}<br>T50: %{customdata[0]:.1f}°C<br><extra></extra>',
            marker=dict(
                size=12,
                color=self.t50_values, #T50値で色分け
                colorscale='RdYlBu_r', #赤-黄-青のカラースケール（逆順）
                showscale=True, #カラースケールを表示
                colorbar=dict(
                    title="T50 (°C)",
                    y=0.83,  # 1行目に対応する位置
                    yanchor="middle",
                    len=0.3  # 長さを1行分に調整
                ),
                opacity=0.8, #マーカーの透明度
                line=dict(width=2, color='white') #マーカーの枠線
            ),
            showlegend=False #凡例を表示しない
        )

    def _create_2d_plot_bw(self):
        """白黒版2D PCAスコアプロットを作成（マーカーサイズでT50を表現）"""
        # T50値をマーカーサイズにマッピング（低いT50ほど大きいマーカー）
        t50_array = np.array(self.t50_values)
        t50_min, t50_max = t50_array.min(), t50_array.max()

        # サイズ範囲: 8（高T50）〜 25（低T50）
        size_min, size_max = 8, 25
        # 線形マッピング（T50が低いほど大きい）
        sizes = size_max - (t50_array - t50_min) / (t50_max - t50_min) * (size_max - size_min)

        return go.Scatter(
            x=self.pca_components[:, 0],
            y=self.pca_components[:, 1],
            mode='markers',
            text=self.sample_names,
            customdata=[[t50, temp, sz] for t50, temp, sz in zip(self.t50_values, self.calcination_temps, sizes)],
            hovertemplate='<b>%{text}</b><br>Calcination Temp: %{customdata[1]:.0f}°C<br>PC1: %{x:.3f}<br>PC2: %{y:.3f}<br>T50: %{customdata[0]:.1f}°C<br><extra></extra>',
            marker=dict(
                size=sizes,
                color='white',
                line=dict(width=2, color='black')
            ),
            showlegend=False
        )

    def _create_size_legend_traces(self):
        """サイズ凡例用のダミートレースを作成（大小2つのみ）"""
        t50_array = np.array(self.t50_values)
        t50_min, t50_max = t50_array.min(), t50_array.max()
        size_min, size_max = 8, 25

        # 凡例用：低T50（大きい丸）と高T50（小さい丸）の2つ
        legend_t50s = [t50_min, t50_max]
        legend_sizes = [size_max, size_min]

        traces = []
        for t50, sz in zip(legend_t50s, legend_sizes):
            traces.append(go.Scatter(
                x=[None], y=[None],
                mode='markers',
                marker=dict(size=sz, color='white', line=dict(width=2, color='black')),
                name=f'T50={t50:.0f}°C',
                showlegend=True
            ))
        return traces

    def _create_3d_plot(self):
        """3D PCAスコアプロットを作成"""
        return go.Scatter3d( #Plotlyの、3次元の散布図を作成するためのオブジェクト
            x=self.pca_components[:, 0], #第1主成分
            y=self.pca_components[:, 1], #第2主成分
            z=self.pca_components[:, 2] if self.pca_components.shape[1] > 2 else np.zeros(len(self.sample_names)), #第3主成分（存在しない場合は0）
            mode='markers', #マーカーのみ表示
            text=self.sample_names, #マーカーに表示するテキスト（試料名）
            customdata=[[t50, temp] for t50, temp in zip(self.t50_values, self.calcination_temps)], #マーカーに関連付ける追加データ（T50値、焼成温度）
            hovertemplate='<b>%{text}</b><br>Calcination Temp: %{customdata[1]:.0f}°C<br>PC1: %{x:.3f}<br>PC2: %{y:.3f}<br>PC3: %{z:.3f}<br>T50: %{customdata[0]:.1f}°C<br><extra></extra>',
            marker=dict(
                size=8,
                color=self.t50_values,
                colorscale='RdYlBu_r',
                showscale=False,
                opacity=0.8,
                line=dict(width=1, color='white')
            ),
            showlegend=False  # 凡例に表示しない
        )

    def _create_variance_plot(self):
        """寄与率プロットを作成"""
        n_components_show = min(10, len(self.explained_variance_ratio)) #最大10成分まで表示
        variance_values = self.explained_variance_ratio[:n_components_show] * 100
        return go.Bar( #Plotlyの、棒グラフを作成するためのオブジェクト
            x=[f'PC{i+1}' for i in range(n_components_show)], #PC1, PC2, ..., PCnのラベル
            y=variance_values, #寄与率を%に変換
            marker=dict(
                color=variance_values,
                colorscale='Viridis',
                showscale=False
            ),
            text=[f'{v:.1f}%' for v in variance_values],
            textposition='outside',
            showlegend=False  # 凡例に表示しない
        )


class PCAAnalysisManager:
    """SampleDataBase.xlsmベースの統合PCA解析マネージャークラス"""

    def __init__(self, database_file='SampleDataBase.xlsm'):
        """
        初期化

        Parameters:
        database_file (str): サンプルデータベースファイルパス（相対パスの場合、スクリプトのディレクトリ基準）
        """
        # スクリプトのディレクトリを取得
        self.script_dir = Path(__file__).parent

        # 相対パスの場合はスクリプトのディレクトリ基準に変換
        db_path = Path(database_file)
        if not db_path.is_absolute():
            self.database_file = self.script_dir / db_path
        else:
            self.database_file = db_path

        self.df = None

        print(f"データベースファイル: {self.database_file}")

    def load_database(self):
        """SampleDataBase.xlsmを読み込み"""
        print("\n=== SampleDataBase読み込み ===")

        self.df = pd.read_excel(self.database_file)

        # NaNを除去（存在しないファイルの行を除外）
        self.df = self.df.dropna(subset=['XRDデータファイルパス', 'T50'])

        print(f"読み込み完了: {len(self.df)} サンプル")
        print(f"列: {self.df.columns.tolist()}")

    def run_xrd_analysis(self, normalize_by_max=True, output_dir='results_corrected'):
        """XRD PCA解析を実行"""
        print("\n" + "="*50)
        print("XRD PCA解析開始...")
        print("="*50)

        # 絶対パスを渡す
        abs_output_dir = str(self.script_dir / output_dir)
        analyzer = XRDAnalyzer(self.df, normalize_by_max=normalize_by_max, output_dir=abs_output_dir)
        analyzer.load_and_process_data()
        analyzer.perform_pca()
        analyzer.save_dashboard(str(self.script_dir / output_dir / 'xrd_pca_dashboard.html'))

        print(f"XRD PCA解析完了: {output_dir}/xrd_pca_dashboard.html")

    def run_xps_analysis(self, normalize_by_max=True, output_dir='results_corrected'):
        """XPS PCA解析を実行（ワイド・O1s）"""
        print("\n" + "="*50)
        print("XPS PCA解析開始...")
        print("="*50)

        # ワイドスペクトラム解析
        print("=== ワイドスペクトラム解析 ===")
        wide_analyzer = XPSAnalyzer(self.df, 'Wide', normalize_by_max=normalize_by_max, output_dir=output_dir)
        wide_analyzer.load_and_process_data()
        wide_analyzer.perform_pca()
        wide_analyzer.save_dashboard(str(self.script_dir / output_dir / 'xps_wide_pca_dashboard.html'))

        # O1sスペクトラム解析
        print("\n=== O1s スペクトラム解析 ===")
        o1s_analyzer = XPSAnalyzer(self.df, 'O1s', normalize_by_max=normalize_by_max, output_dir=output_dir)
        o1s_analyzer.load_and_process_data()
        o1s_analyzer.perform_pca()
        o1s_analyzer.save_dashboard(str(self.script_dir / output_dir / 'xps_o1s_pca_dashboard.html'))

        print("XPS PCA解析完了:")
        print(f"- {output_dir}/xps_wide_pca_dashboard.html")
        print(f"- {output_dir}/xps_o1s_pca_dashboard.html")

    def run_xps_feature_analysis(self, output_dir='results_corrected'):
        """XPS Feature PCA解析を実行"""
        print("\n" + "="*50)
        print("XPS Feature PCA解析開始...")
        print("="*50)

        # 絶対パスを渡す
        abs_output_dir = str(self.script_dir / output_dir)
        analyzer = XPSFeatureAnalyzer(output_dir=abs_output_dir)
        analyzer.load_and_process_data()
        analyzer.perform_pca()
        analyzer.save_dashboard(str(self.script_dir / output_dir / 'xps_feature_pca_dashboard.html'))

        print(f"XPS Feature PCA解析完了: {output_dir}/xps_feature_pca_dashboard.html")

    def run_all_analyses(self, normalize_by_max=True, output_dir='results_corrected'):
        """全てのPCA解析を実行"""
        print("統合PCA解析 v2.0（SampleDataBase対応）開始...")
        print("="*60)

        # 出力ディレクトリを作成
        output_path = self.script_dir / output_dir
        output_path.mkdir(exist_ok=True)

        # データベース読み込み
        self.load_database()

        # XRD解析
        self.run_xrd_analysis(normalize_by_max=normalize_by_max, output_dir=output_dir)

        # XPS解析
        self.run_xps_analysis(normalize_by_max=normalize_by_max, output_dir=output_dir)

        # XPS Feature解析
        self.run_xps_feature_analysis(output_dir=output_dir)

        print("\n" + "="*60)
        print("全ての解析が完了しました！")
        print(f"\n生成されたファイル ({output_dir}/):")
        print("- xrd_pca_dashboard.html: XRD PCA解析結果")
        print("- xps_wide_pca_dashboard.html: XPSワイドスペクトラム解析結果")
        print("- xps_o1s_pca_dashboard.html: XPS O1sスペクトラム解析結果")
        print("- xps_feature_pca_dashboard.html: XPS Feature PCA解析結果")
        print("\n色の意味:")
        print("- 青色: 低T50値（優秀な触媒性能）")
        print("- 赤色: 高T50値（劣る触媒性能）")


class XRDAnalyzer(BasePCAAnalyzer):
    """XRD PCA解析クラス（SampleDataBase対応）"""

    def __init__(self, database_df, normalize_by_max=True, output_dir='results_corrected'):
        """
        初期化

        Parameters:
        database_df (pd.DataFrame): SampleDataBaseのDataFrame
        normalize_by_max (bool): 最大値正規化を行うか（デフォルト: True）
        output_dir (str): 出力ディレクトリ
        """
        super().__init__()
        self.df = database_df
        self.normalize_by_max = normalize_by_max
        self.output_dir = output_dir
        self.common_angles = None

    def load_and_process_data(self, angle_min=20.0, angle_max=80.0, angle_step=0.02, angle_tolerance=0.001): #
        """
        XRDデータを読み込み、前処理を実行

        全サンプルが20-80°、0.02°刻みの統一された角度配列を持つことを確認。
        補間は行わず、測定データをそのまま使用します。

        Parameters:
        angle_min (float): 2θの最小値（デフォルト: 20.0）
        angle_max (float): 2θの最大値（デフォルト: 80.0）
        angle_step (float): 角度ステップ（デフォルト: 0.02）
        angle_tolerance (float): 角度配列の許容誤差（デフォルト: 0.001）
        """
        print("\nXRDデータ読み込み・前処理開始...")
        print(f"※補間なし：{angle_min}-{angle_max}°、{angle_step}°刻みの統一配列を持つデータのみ使用")
        print(f"※最大値正規化: {'あり' if self.normalize_by_max else 'なし（StandardScalerのみ）'}")

        # 基準となる角度配列を明示的に作成（20-80°、0.02°刻み）
        self.common_angles = np.arange(angle_min, angle_max + angle_step/2, angle_step)
        print(f"基準角度配列: {len(self.common_angles)} points, {self.common_angles[0]:.2f}-{self.common_angles[-1]:.2f}°, ステップ={angle_step}°")

        intensity_data = []

        for idx, row in self.df.iterrows():
            file_path = Path(row['XRDデータファイルパス'])
            sample_name = row['試料名']
            t50 = row['T50']
            calcination_temp = row['焼成温度']

            if not file_path.exists():
                print(f"  スキップ（ファイルなし）: {sample_name}")
                continue

            try:
                # CSVファイル読み込み
                df = pd.read_csv(file_path)
                angles = df.iloc[:, 0].values
                intensities = df.iloc[:, 1].values

                # 角度範囲内のデータのみ使用
                mask = (angles >= angle_min - angle_tolerance) & (angles <= angle_max + angle_tolerance)
                angles = angles[mask]
                intensities = intensities[mask]

                if len(angles) < 10:
                    print(f"  スキップ（データ不足）: {sample_name}")
                    continue

                # 角度配列が基準と一致するかチェック
                if len(angles) != len(self.common_angles):
                    print(f"  スキップ（ポイント数不一致）: {sample_name} ({len(angles)} vs {len(self.common_angles)})")
                    continue

                if not np.allclose(angles, self.common_angles, atol=angle_tolerance):
                    max_diff = np.max(np.abs(angles - self.common_angles))
                    print(f"  スキップ（角度配列不一致）: {sample_name} (最大差={max_diff:.4f}°)")
                    continue

                # 正規化（最大値=1）- オプション
                if self.normalize_by_max:
                    max_intensity = np.max(intensities)
                    if max_intensity > 0:
                        intensities = intensities / max_intensity

                intensity_data.append(intensities) #正規化された強度データをリストに追加
                self.sample_names.append(sample_name) #試料名をリストに追加
                self.t50_values.append(t50) #T50値をリストに追加
                self.calcination_temps.append(calcination_temp) #焼成温度をリストに追加
                print(f"  OK: {sample_name} (T50={t50:.1f}°C)")

            except Exception as e:
                print(f"  エラー ({sample_name}): {e}")

        if len(intensity_data) == 0:
            raise ValueError("有効なXRDデータがありません")

        self.normalized_data = np.array(intensity_data)
        self.t50_values = np.array(self.t50_values)

        print(f"\n読み込み完了: {len(self.sample_names)} サンプル")
        print(f"データ形状: {self.normalized_data.shape}")
        print(f"角度範囲: {self.common_angles[0]:.2f} - {self.common_angles[-1]:.2f}°")
        print(f"角度ステップ: {np.mean(np.diff(self.common_angles)):.4f}°")

    def save_dashboard(self, filename):
        """統合ダッシュボードを保存（インタラクティブ機能付き）"""
        print("\nダッシュボード作成中...")

        # 3x2の統合ダッシュボードを作成
        combined_fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=(
                '2D PCA Score Plot (T50 Gradient)',
                '3D PCA Score Plot',
                'Explained Variance',
                'Loading Vectors (Interactive)',
                'Reconstructed Pattern (Interactive)',
                ''
            ),
            specs=[[{"type": "scatter"}, {"type": "scatter3d"}],
                   [{"type": "scatter"}, {"type": "scatter"}],
                   [{"type": "scatter", "colspan": 2}, None]],
            vertical_spacing=0.08,
            horizontal_spacing=0.1,
            row_heights=[0.33, 0.33, 0.34]
        )

        # 基底クラスのヘルパーメソッドを使用してプロット作成
        combined_fig.add_trace(self._create_2d_plot(), row=1, col=1)
        combined_fig.add_trace(self._create_3d_plot(), row=1, col=2)
        combined_fig.add_trace(self._create_variance_plot(), row=2, col=1)

        # 負荷量プロット（最大5成分、個別に表示/非表示制御可能）
        n_components_show = min(5, self.pca_model.components_.shape[0])
        for i in range(n_components_show):
            combined_fig.add_trace(go.Scatter(
                x=self.common_angles,
                y=self.pca_model.components_[i],
                mode='lines',
                name=f'PC{i+1}',
                visible=True if i < 3 else False,
                line=dict(width=2),
                legendgroup=f'loading_pc{i+1}',
                showlegend=False
            ), row=2, col=2)

        # パターン再構成グラフ用の初期データ（平均パターン）
        reconstructed_trace_index = 3 + n_components_show
        combined_fig.add_trace(go.Scatter(
            x=self.common_angles,
            y=self.data_mean,
            mode='lines',
            name='Reconstructed',
            line=dict(width=2, color='red'),
            showlegend=False
        ), row=3, col=1)

        # Loading Vectorsの表示/非表示ボタンを作成
        buttons = []
        presets = [
            ('All', list(range(n_components_show))),
            ('PC1 only', [0]),
            ('PC2 only', [1]),
            ('PC3 only', [2]),
            ('PC1+PC2', [0, 1]),
            ('PC1+PC2+PC3', [0, 1, 2]),
        ]

        for label, pc_indices in presets:
            visible_states = [True] * 3
            for j in range(n_components_show):
                visible_states.append(j in pc_indices)
            visible_states.append(True)

            buttons.append(dict(
                label=label,
                method='update',
                args=[{'visible': visible_states}, {}]  # 2番目の{}はレイアウト更新（なし）
            ))

        # スライダーでPC係数を調整
        sliders = []
        pc_ranges = []  # PC範囲を保存（JavaScriptで使用）

        for i in range(min(3, n_components_show)):
            # 実データの範囲を1.5倍に拡大（外挿も可能に）
            pc_data_min = float(self.pca_components[:, i].min())
            pc_data_max = float(self.pca_components[:, i].max())
            pc_center = 0.0  # 主成分スコアは平均0に標準化されているため
            pc_range = pc_data_max - pc_data_min
            pc_min = pc_center - pc_range * 0.75  # 1.5倍の範囲
            pc_max = pc_center + pc_range * 0.75
            pc_ranges.append([float(pc_min), float(pc_max)])

            steps = []
            n_steps = 21
            for step_idx in range(n_steps):
                coef = pc_min + (pc_max - pc_min) * step_idx / (n_steps - 1)

                step = dict(
                    method="skip",  # デフォルト動作をスキップ（カスタムJSで制御）
                    label=f"{coef:.2f}"
                )
                steps.append(step)

            slider = dict(
                active=n_steps // 2,
                yanchor="top",
                y=-0.05 - i * 0.10,  # スペースを広げる（0.06 → 0.10）
                xanchor="left",
                x=0.1,
                currentvalue=dict(
                    prefix=f"PC{i+1}: ",
                    visible=True,
                    xanchor="left"
                ),
                pad=dict(t=20),
                len=0.8,
                steps=steps
            )
            sliders.append(slider)

        # レイアウト更新
        combined_fig.update_xaxes(title_text=f'PC1 ({self.explained_variance_ratio[0]:.1%})', row=1, col=1)
        combined_fig.update_yaxes(title_text=f'PC2 ({self.explained_variance_ratio[1]:.1%})', row=1, col=1)
        combined_fig.update_yaxes(title_text="Variance (%)", row=2, col=1)
        combined_fig.update_xaxes(title_text="2θ (degrees)", row=2, col=2)
        combined_fig.update_yaxes(title_text="Loading", row=2, col=2)
        combined_fig.update_xaxes(title_text="2θ (degrees)", row=3, col=1)
        combined_fig.update_yaxes(title_text="Intensity", row=3, col=1)

        # 3Dグラフの軸ラベルを設定
        combined_fig.update_scenes(
            xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
            yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
            zaxis_title=f'PC3 ({self.explained_variance_ratio[2]:.1%})' if len(self.explained_variance_ratio) > 2 else 'PC3'
        )

        combined_fig.update_layout(
            title=f'XRD PCA Analysis Dashboard (Interactive)<br><sub>Samples: {len(self.sample_names)}, PC1: {self.explained_variance_ratio[0]:.1%}, PC2: {self.explained_variance_ratio[1]:.1%}</sub>',
            height=1500,
            showlegend=True,
            margin=dict(b=200),
            updatemenus=[dict(
                type="buttons",
                direction="right",
                buttons=buttons,
                x=0.5,
                xanchor="center",
                y=0.68,
                yanchor="bottom",
                bgcolor="lightgray",
                active=0,
                pad=dict(r=10, t=10)
            )],
            sliders=sliders
        )

        # HTMLとして保存
        combined_fig.write_html(filename, include_plotlyjs='cdn')

        # カスタムJavaScriptを追加してスライダー相互作用を修正
        self._add_custom_slider_js(filename, reconstructed_trace_index, pc_ranges)

        print(f"保存完了: {filename}")

        # 個別グラフをPNGで保存
        self._save_individual_plots_as_png(f'{self.output_dir}/figures/xrd_pca')

    def _add_custom_slider_js(self, html_file, reconstructed_trace_index, pc_ranges):
        """カスタムJavaScriptを追加してスライダーの順序依存性を解消"""
        import json

        # HTMLファイルを読み込み
        with open(html_file, 'r', encoding='utf-8') as f:
            html_content = f.read()

        # PCAデータをJSON形式でJavaScriptに埋め込む
        pca_data_js = f"""
<script>
// PCA再構成に必要なデータ
const pcaData = {{
    components: {json.dumps(self.pca_model.components_[:3].tolist())},
    mean: {json.dumps(self.pca_model.mean_.tolist())},
    scalerMean: {json.dumps(self.scaler.mean_.tolist())},
    scalerScale: {json.dumps(self.scaler.scale_.tolist())},
    xData: {json.dumps(self.common_angles.tolist())},
    pcRanges: {json.dumps(pc_ranges)},
    nSteps: 21,
    reconstructedTraceIndex: {reconstructed_trace_index}
}};

// 3つのPCスライダーの現在値を保持
let currentPCValues = [0, 0, 0];  // 初期値は全て0（平均）

// PCAスペクトル再構成関数
function reconstructSpectrum(pc1, pc2, pc3) {{
    const pcScores = [pc1, pc2, pc3];
    const nFeatures = pcaData.mean.length;

    // 標準化空間で再構成: X_scaled = PC_scores @ components + mean
    let reconstructedScaled = new Array(nFeatures);
    for (let i = 0; i < nFeatures; i++) {{
        let sum = pcaData.mean[i];
        for (let j = 0; j < Math.min(pcScores.length, pcaData.components.length); j++) {{
            sum += pcScores[j] * pcaData.components[j][i];
        }}
        reconstructedScaled[i] = sum;
    }}

    // 元の空間に逆変換: X = X_scaled * scale + mean
    let reconstructed = new Array(nFeatures);
    for (let i = 0; i < nFeatures; i++) {{
        reconstructed[i] = reconstructedScaled[i] * pcaData.scalerScale[i] + pcaData.scalerMean[i];
    }}

    return reconstructed;
}}

// グラフを更新する関数
function updateReconstructedPlot() {{
    const reconstructed = reconstructSpectrum(...currentPCValues);

    const plotDiv = document.querySelector('.plotly-graph-div');
    if (!plotDiv) {{
        console.error('No plotly graph div found');
        return;
    }}

    try {{
        Plotly.restyle(plotDiv, {{
            'y': [reconstructed]
        }}, [pcaData.reconstructedTraceIndex]);
        console.log('Plot updated successfully with PC values:', currentPCValues);
    }} catch (error) {{
        console.error('Error updating plot:', error);
    }}
}}

// Plotlyの描画完了を待つ
function waitForPlotlyReady() {{
    const plotDiv = document.querySelector('.plotly-graph-div');
    if (!plotDiv || typeof Plotly === 'undefined' || !plotDiv._fullLayout) {{
        console.log('Waiting for Plotly to be fully rendered...');
        setTimeout(waitForPlotlyReady, 500);
        return;
    }}
    console.log('Plotly is ready, setting up slider listeners...');
    setupPlotlySliderListeners(plotDiv);
    // 初期描画後、一度グラフを更新
    updateReconstructedPlot();
}}

function setupPlotlySliderListeners(plotDiv) {{
    console.log('Setting up custom slider listeners...');

    if (!plotDiv.layout || !plotDiv.layout.sliders) {{
        console.warn('No sliders found in Plotly layout. Custom listener setup skipped.');
        return;
    }}

    // plotly_sliderchangeイベントを監視（method="skip"の場合はこちらを使用）
    plotDiv.on('plotly_sliderchange', function(event) {{
        console.log('plotly_sliderchange event detected', event);

        // イベントからスライダー情報を取得
        if (event && event.step) {{
            // すべてのスライダーの現在値を更新
            if (plotDiv.layout && plotDiv.layout.sliders) {{
                for (let i = 0; i < Math.min(3, plotDiv.layout.sliders.length); i++) {{
                    const slider = plotDiv.layout.sliders[i];
                    const activeStep = slider.active;

                    if (slider.steps && slider.steps[activeStep]) {{
                        const pcValue = parseFloat(slider.steps[activeStep].label);
                        currentPCValues[i] = pcValue;
                        console.log(`PC${{i+1}} slider updated to step ${{activeStep}}: ${{pcValue}}`);
                    }}
                }}
            }}

            console.log('Current PC values updated:', currentPCValues);

            // 再構成を実行し、グラフを更新
            const reconstructed = reconstructSpectrum(...currentPCValues);
            Plotly.restyle(plotDiv, {{
                'y': [reconstructed]
            }}, [pcaData.reconstructedTraceIndex]);
            console.log('Plot updated with correct reconstruction');
        }}
    }});

    console.log('Slider listeners enabled - order-independent reconstruction');
}}

// ページ読み込み完了後に実行
document.addEventListener('DOMContentLoaded', function() {{
    setTimeout(waitForPlotlyReady, 1000);
}});
</script>
"""

        # </body>タグの直前にJavaScriptを挿入
        html_content = html_content.replace('</body>', pca_data_js + '\n</body>')

        # 修正されたHTMLを保存
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

    def _save_individual_plots_as_png(self, output_dir):
        """個別グラフをPNGで保存（XRD用）"""
        print("\n=== 個別グラフのPNG保存 ===")
        import os
        os.makedirs(output_dir, exist_ok=True)

        # 2D PCA (PC1 vs PC2)
        fig_2d = go.Figure(self._create_2d_plot())
        # カラーバーの長さを調整
        fig_2d.update_traces(marker=dict(colorbar=dict(len=0.8, y=0.5, yanchor='middle')))
        fig_2d.update_layout(
            xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
            yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
            width=800, height=600, font=dict(family='Times New Roman', size=14)
        )
        fig_2d.write_image(f"{output_dir}/pc1_vs_pc2.png", scale=2)
        print(f"  保存: {output_dir}/pc1_vs_pc2.png")

        # 2D PCA 白黒版（マーカーサイズでT50を表現）
        fig_2d_bw = go.Figure(self._create_2d_plot_bw())
        for trace in self._create_size_legend_traces():
            fig_2d_bw.add_trace(trace)
        fig_2d_bw.update_layout(
            xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
            yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
            width=800, height=600,
            font=dict(family='Times New Roman', size=14, color='black'),
            plot_bgcolor='white', paper_bgcolor='white',
            xaxis=dict(showline=True, linewidth=1, linecolor='black', mirror=True),
            yaxis=dict(showline=True, linewidth=1, linecolor='black', mirror=True),
            legend=dict(
                title='T50 (°C)',
                yanchor='top', y=0.99,
                xanchor='right', x=0.99,
                bgcolor='rgba(255,255,255,0.8)'
            )
        )
        fig_2d_bw.write_image(f"{output_dir}/pc1_vs_pc2_bw.png", scale=2)
        print(f"  保存: {output_dir}/pc1_vs_pc2_bw.png")

        # 3D PCA (PC1 vs PC2 vs PC3) - いい感じの角度で保存
        fig_3d = go.Figure(self._create_3d_plot())
        fig_3d.update_layout(
            width=1000, height=800, font=dict(family='Times New Roman', size=12),
            scene=dict(
                xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
                yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
                zaxis_title=f'PC3 ({self.explained_variance_ratio[2]:.1%})' if len(self.explained_variance_ratio) > 2 else 'PC3',
                camera=dict(
                    eye=dict(x=1.6, y=-1.6, z=1.2),  # 右前方からの視点で軸ラベルが見やすい角度
                    up=dict(x=0, y=0, z=1)
                ),
                aspectmode='cube'  # 軸のアスペクト比を均等に
            ),
            margin=dict(l=20, r=20, t=40, b=20)
        )
        fig_3d.write_image(f"{output_dir}/pc1_pc2_pc3_3d.png", scale=2)
        print(f"  保存: {output_dir}/pc1_pc2_pc3_3d.png")

        # Explained Variance
        fig_var = go.Figure(self._create_variance_plot())
        fig_var.update_layout(
            xaxis_title='Principal Component',
            yaxis_title='Variance (%)',
            width=800, height=600, font=dict(family='Times New Roman', size=14)
        )
        fig_var.write_image(f"{output_dir}/explained_variance.png", scale=2)
        print(f"  保存: {output_dir}/explained_variance.png")

        # Loading Vectors（ピーク位置にアノテーション付き）
        n_components_show = min(3, self.pca_model.components_.shape[0])

        # ピーク検出のための閾値設定（PC毎に異なる）
        # PC1: 下方向に伸びるピーク（0を下回ったもの）
        # PC2: 上下で絶対値が0.03を超えたもの
        # PC3: 上下で絶対値が0.037を超えたもの
        from scipy.signal import find_peaks

        for i in range(n_components_show):
            loading = self.pca_model.components_[i]

            fig_loading = go.Figure(go.Scatter(
                x=self.common_angles,
                y=loading,
                mode='lines',
                name=f'PC{i+1}',
                line=dict(width=2)
            ))

            # PC毎のピーク検出
            annotations = []
            if i == 0:  # PC1: 下方向ピーク（負の値）、目標8個
                # 負のピークを検出（データを反転してfind_peaks）
                # prominence と distance を調整してピーク数を制御
                neg_peaks, _ = find_peaks(-loading, prominence=0.008, distance=50)
                # 0を下回っているもののみ
                neg_peaks = [p for p in neg_peaks if loading[p] < 0]
                for peak_idx in neg_peaks:
                    angle = self.common_angles[peak_idx]
                    annotations.append(dict(
                        x=angle, y=loading[peak_idx],
                        text=f'{angle:.1f}°',
                        showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1,
                        ax=0, ay=30, font=dict(family='Times New Roman', size=20)
                    ))
            elif i == 1:  # PC2: 絶対値0.03超、目標18個
                threshold = 0.03
                # 正のピーク（prominenceとdistanceを調整）
                pos_peaks, _ = find_peaks(loading, prominence=0.018, distance=40)
                pos_peaks = [p for p in pos_peaks if loading[p] > threshold]
                # 負のピーク
                neg_peaks, _ = find_peaks(-loading, prominence=0.018, distance=40)
                neg_peaks = [p for p in neg_peaks if loading[p] < -threshold]

                for peak_idx in pos_peaks:
                    angle = self.common_angles[peak_idx]
                    annotations.append(dict(
                        x=angle, y=loading[peak_idx],
                        text=f'{angle:.1f}°',
                        showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1,
                        ax=0, ay=-25, font=dict(family='Times New Roman', size=20)
                    ))
                for peak_idx in neg_peaks:
                    angle = self.common_angles[peak_idx]
                    annotations.append(dict(
                        x=angle, y=loading[peak_idx],
                        text=f'{angle:.1f}°',
                        showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1,
                        ax=0, ay=25, font=dict(family='Times New Roman', size=20)
                    ))
            elif i == 2:  # PC3: 目標22個
                threshold = 0.028  # 閾値を下げてピーク数を増やす
                # 正のピーク（prominenceとdistanceを調整）
                pos_peaks, _ = find_peaks(loading, prominence=0.012, distance=35)
                pos_peaks = [p for p in pos_peaks if loading[p] > threshold]
                # 20.6°, 21.4°を除外
                pos_peaks = [p for p in pos_peaks if not (20.0 < self.common_angles[p] < 22.0)]

                # 負のピーク（基本検出）
                neg_peaks, _ = find_peaks(-loading, prominence=0.012, distance=35)
                neg_peaks = [p for p in neg_peaks if loading[p] < -threshold]

                # 37.9-39.7間と72.0-76.5間に追加のピークを検出（各1個追加）
                import numpy as np
                neg_peaks = list(neg_peaks)

                # 37.9-39.7間の追加ピーク（既存ピークと被らない場所で最小値を探す）
                mask_37_40 = (self.common_angles >= 37.9) & (self.common_angles <= 39.7)
                indices_37_40 = np.where(mask_37_40)[0]
                if len(indices_37_40) > 0:
                    # この範囲で既存ピークがないか確認し、最小値の位置を追加
                    existing_in_range = [p for p in neg_peaks if p in indices_37_40]
                    if len(existing_in_range) < 2:  # 2個未満なら追加
                        local_loading = loading[indices_37_40]
                        local_min_idx = np.argmin(local_loading)
                        global_idx = indices_37_40[local_min_idx]
                        if global_idx not in neg_peaks and loading[global_idx] < -0.02:
                            neg_peaks.append(global_idx)

                # 72.0-76.5間の追加ピーク
                mask_72_76 = (self.common_angles >= 72.0) & (self.common_angles <= 76.5)
                indices_72_76 = np.where(mask_72_76)[0]
                if len(indices_72_76) > 0:
                    existing_in_range = [p for p in neg_peaks if p in indices_72_76]
                    if len(existing_in_range) < 2:  # 2個未満なら追加
                        local_loading = loading[indices_72_76]
                        local_min_idx = np.argmin(local_loading)
                        global_idx = indices_72_76[local_min_idx]
                        if global_idx not in neg_peaks and loading[global_idx] < -0.02:
                            neg_peaks.append(global_idx)

                neg_peaks = sorted(neg_peaks)

                for peak_idx in pos_peaks:
                    angle = self.common_angles[peak_idx]
                    annotations.append(dict(
                        x=angle, y=loading[peak_idx],
                        text=f'{angle:.1f}°',
                        showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1,
                        ax=0, ay=-25, font=dict(family='Times New Roman', size=20)
                    ))
                for peak_idx in neg_peaks:
                    angle = self.common_angles[peak_idx]
                    annotations.append(dict(
                        x=angle, y=loading[peak_idx],
                        text=f'{angle:.1f}°',
                        showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1,
                        ax=0, ay=25, font=dict(family='Times New Roman', size=20)
                    ))

            fig_loading.update_layout(
                xaxis_title='2θ (degrees)',
                yaxis_title='Loading',
                width=800, height=600, font=dict(family='Times New Roman', size=14),
                annotations=annotations
            )
            fig_loading.write_image(f"{output_dir}/pc{i+1}_loading.png", scale=2)
            print(f"  保存: {output_dir}/pc{i+1}_loading.png (ピーク: {len(annotations)}個)")

        # PC1+PC2 Loading Vectors（一緒にプロット）
        if n_components_show >= 2:
            fig_loading_pc12 = go.Figure()
            fig_loading_pc12.add_trace(go.Scatter(
                x=self.common_angles,
                y=self.pca_model.components_[0],
                mode='lines',
                name='PC1',
                line=dict(width=2, color='#e74c3c')
            ))
            fig_loading_pc12.add_trace(go.Scatter(
                x=self.common_angles,
                y=self.pca_model.components_[1],
                mode='lines',
                name='PC2',
                line=dict(width=2, color='#3498db')
            ))
            fig_loading_pc12.update_layout(
                xaxis_title='2θ (degrees)',
                yaxis_title='Loading',
                width=1000, height=600, font=dict(family='Times New Roman', size=14),
                showlegend=True
            )
            fig_loading_pc12.write_image(f"{output_dir}/loading_vectors_pc1_pc2.png", scale=2)
            print(f"  保存: {output_dir}/loading_vectors_pc1_pc2.png")

        # PC1+PC2+PC3 Loading Vectors（3成分を一緒にプロット）
        if n_components_show >= 3:
            fig_loading_pc123 = go.Figure()
            fig_loading_pc123.add_trace(go.Scatter(
                x=self.common_angles,
                y=self.pca_model.components_[0],
                mode='lines',
                name=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
                line=dict(width=2, color='#e74c3c')
            ))
            fig_loading_pc123.add_trace(go.Scatter(
                x=self.common_angles,
                y=self.pca_model.components_[1],
                mode='lines',
                name=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
                line=dict(width=2, color='#3498db')
            ))
            fig_loading_pc123.add_trace(go.Scatter(
                x=self.common_angles,
                y=self.pca_model.components_[2],
                mode='lines',
                name=f'PC3 ({self.explained_variance_ratio[2]:.1%})',
                line=dict(width=2, color='#2ecc71')
            ))
            fig_loading_pc123.update_layout(
                xaxis_title='2θ (degrees)',
                yaxis_title='Loading',
                width=1000, height=600, font=dict(family='Times New Roman', size=14),
                showlegend=True,
                legend=dict(x=0.02, y=0.98, bgcolor='rgba(255,255,255,0.8)')
            )
            fig_loading_pc123.write_image(f"{output_dir}/loading_vectors_pc1_pc2_pc3.png", scale=2)
            print(f"  保存: {output_dir}/loading_vectors_pc1_pc2_pc3.png")

        # Mean Pattern（ピーク位置にアノテーション付き、目標9個）
        fig_mean = go.Figure(go.Scatter(
            x=self.common_angles,
            y=self.data_mean,
            mode='lines',
            line=dict(width=2, color='red')
        ))

        # ピーク検出（目標9個）
        mean_peaks, _ = find_peaks(self.data_mean, prominence=0.018, distance=60)
        mean_annotations = []
        for peak_idx in mean_peaks:
            angle = self.common_angles[peak_idx]
            mean_annotations.append(dict(
                x=angle, y=self.data_mean[peak_idx],
                text=f'{angle:.1f}°',
                showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1,
                ax=0, ay=-25, font=dict(family='Times New Roman', size=20)
            ))

        fig_mean.update_layout(
            xaxis_title='2θ (degrees)',
            yaxis_title='Intensity',
            width=800, height=600, font=dict(family='Times New Roman', size=14),
            annotations=mean_annotations
        )
        fig_mean.write_image(f"{output_dir}/mean_pattern.png", scale=2)
        print(f"  保存: {output_dir}/mean_pattern.png (ピーク: {len(mean_annotations)}個)")

        print(f"[OK] PNG保存先: {output_dir}/")


class XPSAnalyzer(BasePCAAnalyzer):
    """XPS PCA解析クラス（SampleDataBase対応）"""

    def __init__(self, database_df, spectrum_type='Wide', normalize_by_max=True, output_dir='results_corrected'):
        """
        初期化

        Parameters:
        database_df (pd.DataFrame): SampleDataBaseのDataFrame
        spectrum_type (str): 'Wide' または 'O1s'
        normalize_by_max (bool): 最大値正規化を行うか（デフォルト: True）
        output_dir (str): 出力ディレクトリ
        """
        super().__init__()
        self.df = database_df
        self.spectrum_type = spectrum_type
        self.normalize_by_max = normalize_by_max
        self.output_dir = output_dir
        self.common_energy = None

    def load_and_process_data(self):
        """
        XPSデータを読み込み、前処理を実行

        XPSは測定条件が異なるため、線形補間で統一されたエネルギー配列に変換します。
        """
        print(f"\nXPS {self.spectrum_type}データ読み込み・前処理開始...")
        print("※線形補間あり：測定条件が異なるため共通エネルギー配列に補間")
        print(f"※最大値正規化: {'あり' if self.normalize_by_max else 'なし（StandardScalerのみ）'}")

        # ファイルパス列名を取得
        if self.spectrum_type == 'Wide':
            path_column = 'xpsデータファイルパス（Wide）'
        else:  # O1s
            path_column = 'xpsデータファイルパス（O1s）'

        # データ読み込み
        raw_spectra = []

        for idx, row in self.df.iterrows():
            if pd.isna(row.get(path_column)): #ファイルパスがNaNの場合はスキップ
                continue

            file_path = Path(row[path_column]) #ファイルパスをPathオブジェクトに変換
            sample_name = row['試料名']
            t50 = row['T50']
            calcination_temp = row['焼成温度']

            if not file_path.exists():
                print(f"  スキップ（ファイルなし）: {sample_name}")
                continue

            try:
                df = pd.read_csv(file_path)
                binding_energy = df.iloc[:, 0].values #結合エネルギー
                intensity = df.iloc[:, 1].values #強度

                # NaN除去
                valid_mask = ~(np.isnan(binding_energy) | np.isnan(intensity)) #binding_energyとintensityの両方がNaNでない位置だけTrue
                binding_energy = binding_energy[valid_mask] #有効なデータのみ抽出
                intensity = intensity[valid_mask] #有効なデータのみ抽出

                if len(binding_energy) > 10:
                    raw_spectra.append({
                        'name': sample_name,
                        'energy': binding_energy,
                        'intensity': intensity,
                        't50': t50,
                        'calcination_temp': calcination_temp
                    })
                    print(f"  OK: {sample_name} (T50={t50:.1f}°C)")

            except Exception as e:
                print(f"  エラー ({sample_name}): {e}")

        print(f"読み込み完了: {len(raw_spectra)} サンプル")

        # 共通エネルギー範囲を決定（全サンプルで測定されている範囲のみ、外挿なし）
        min_energies = [s['energy'].min() for s in raw_spectra]
        max_energies = [s['energy'].max() for s in raw_spectra]
        energy_min = max(min_energies)  # 最小値の中で最大 = 全サンプルで測定開始されている点
        energy_max = min(max_energies)  # 最大値の中で最小 = 全サンプルで測定終了されている点

        num_points = 500 if self.spectrum_type == 'Wide' else 300
        self.common_energy = np.linspace(energy_min, energy_max, num_points)

        print(f"共通測定範囲: {energy_min:.1f} - {energy_max:.1f} eV（外挿なし）")

        # 補間・正規化
        interpolated_data = []

        for spectrum in raw_spectra:
            try:
                # 線形補間（外挿なし）
                f = interp1d(spectrum['energy'], spectrum['intensity'], kind='linear', bounds_error=False, fill_value=np.nan)
                interpolated_intensity = f(self.common_energy)

                # 正規化（最大値=1）- オプション
                if self.normalize_by_max:
                    max_intensity = np.max(interpolated_intensity)
                    if max_intensity > 0:
                        interpolated_intensity = interpolated_intensity / max_intensity

                interpolated_data.append(interpolated_intensity)
                self.sample_names.append(spectrum['name'])
                self.t50_values.append(spectrum['t50'])
                self.calcination_temps.append(spectrum['calcination_temp'])

            except Exception as e:
                print(f"  補間エラー ({spectrum['name']}): {e}")

        self.normalized_data = np.array(interpolated_data)
        self.t50_values = np.array(self.t50_values)

        print(f"前処理後形状: {self.normalized_data.shape}")

    def save_dashboard(self, filename):
        """統合ダッシュボードを保存（インタラクティブ機能付き）"""
        print("\nダッシュボード作成中...")

        # 3x2の統合ダッシュボードを作成
        combined_fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=(
                '2D PCA Score Plot (T50 Gradient)',
                '3D PCA Score Plot',
                'Explained Variance',
                'Loading Vectors (Interactive)',
                'Reconstructed Spectrum (Interactive)',
                ''
            ),
            specs=[[{"type": "scatter"}, {"type": "scatter3d"}],
                   [{"type": "scatter"}, {"type": "scatter"}],
                   [{"type": "scatter", "colspan": 2}, None]],
            vertical_spacing=0.08,
            horizontal_spacing=0.1,
            row_heights=[0.33, 0.33, 0.34]
        )

        # 基底クラスのヘルパーメソッドを使用してプロット作成
        combined_fig.add_trace(self._create_2d_plot(), row=1, col=1)
        combined_fig.add_trace(self._create_3d_plot(), row=1, col=2)
        combined_fig.add_trace(self._create_variance_plot(), row=2, col=1)

        # 負荷量プロット（最大5成分、個別に表示/非表示制御可能）
        n_components_show = min(5, self.pca_model.components_.shape[0])
        for i in range(n_components_show):
            combined_fig.add_trace(go.Scatter(
                x=self.common_energy,
                y=self.pca_model.components_[i],
                mode='lines',
                name=f'PC{i+1}',
                visible=True if i < 3 else False,  # 最初はPC1-3のみ表示
                line=dict(width=2),
                legendgroup=f'loading_pc{i+1}',
                showlegend=False
            ), row=2, col=2)

        # スペクトル再構成グラフ用の初期データ（平均スペクトル）
        reconstructed_trace_index = 3 + n_components_show
        combined_fig.add_trace(go.Scatter(
            x=self.common_energy,
            y=self.data_mean,
            mode='lines',
            name='Reconstructed',
            line=dict(width=2, color='red'),
            showlegend=False
        ), row=3, col=1)

        # Loading Vectorsの表示/非表示ボタンを作成（プリセット組み合わせ）
        buttons = []

        # プリセット組み合わせを定義
        presets = [
            ('All', list(range(n_components_show))),
            ('PC1 only', [0]),
            ('PC2 only', [1]),
            ('PC3 only', [2]),
            ('PC1+PC2', [0, 1]),
            ('PC1+PC2+PC3', [0, 1, 2]),
        ]

        for label, pc_indices in presets:
            visible_states = [True] * 3  # 最初の3つ（2D, 3D, variance）
            for j in range(n_components_show):
                visible_states.append(j in pc_indices)  # 選択されたPCのみTrue
            visible_states.append(True)  # 再構成スペクトル

            buttons.append(dict(
                label=label,
                method='update',
                args=[{'visible': visible_states}, {}]  # 2番目の{}はレイアウト更新（なし）
            ))

        # スライダーでPC係数を調整（スペクトル再構成用）
        # 各PCのスコアの範囲を取得
        sliders = []
        pc_ranges = []  # PC範囲を保存（JavaScriptで使用）

        for i in range(min(3, n_components_show)):  # 最初の3成分のみスライダー追加
            # 実データの範囲を1.5倍に拡大（外挿も可能に）
            pc_data_min = float(self.pca_components[:, i].min())
            pc_data_max = float(self.pca_components[:, i].max())
            pc_center = 0.0  # 主成分スコアは平均0に標準化されているため
            pc_range = pc_data_max - pc_data_min
            pc_min = pc_center - pc_range * 0.75  # 1.5倍の範囲
            pc_max = pc_center + pc_range * 0.75
            pc_ranges.append([float(pc_min), float(pc_max)])

            # スライダーのステップを作成
            steps = []
            n_steps = 21  # -10から+10まで21ステップ
            for step_idx in range(n_steps):
                # -1.5σから+1.5σの範囲でスライダーを作成
                coef = pc_min + (pc_max - pc_min) * step_idx / (n_steps - 1)

                step = dict(
                    method="skip",  # デフォルト動作をスキップ（カスタムJSで制御）
                    label=f"{coef:.2f}"
                )
                steps.append(step)

            slider = dict(
                active=n_steps // 2,  # 中央（平均）を初期値
                yanchor="top",
                y=-0.05 - i * 0.10,  # スペースを広げる（0.06 → 0.10）
                xanchor="left",
                x=0.1,
                currentvalue=dict(
                    prefix=f"PC{i+1}: ",
                    visible=True,
                    xanchor="left"
                ),
                pad=dict(t=20),
                len=0.8,  # スライダーの長さ
                steps=steps
            )
            sliders.append(slider)

        # レイアウト更新
        combined_fig.update_xaxes(title_text=f'PC1 ({self.explained_variance_ratio[0]:.1%})', row=1, col=1)
        combined_fig.update_yaxes(title_text=f'PC2 ({self.explained_variance_ratio[1]:.1%})', row=1, col=1)
        combined_fig.update_yaxes(title_text="Variance (%)", row=2, col=1)
        combined_fig.update_xaxes(title_text="Binding Energy (eV)", row=2, col=2, autorange='reversed')  # XPS慣例：高BEを左に
        combined_fig.update_yaxes(title_text="Loading", row=2, col=2)
        combined_fig.update_xaxes(title_text="Binding Energy (eV)", row=3, col=1, autorange='reversed')  # XPS慣例：高BEを左に
        combined_fig.update_yaxes(title_text="Intensity", row=3, col=1)

        # 3Dグラフの軸ラベルを設定
        combined_fig.update_scenes(
            xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
            yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
            zaxis_title=f'PC3 ({self.explained_variance_ratio[2]:.1%})' if len(self.explained_variance_ratio) > 2 else 'PC3'
        )

        combined_fig.update_layout(
            title=f'XPS {self.spectrum_type} PCA Analysis Dashboard (Interactive)',
            height=1500,  # スライダー分の高さを追加
            showlegend=True,
            margin=dict(b=200),  # 下部マージンを追加（スライダー用）
            updatemenus=[dict(
                type="buttons",
                direction="right",  # 横並び
                buttons=buttons,
                x=0.5,
                xanchor="center",
                y=0.68,  # Loading Vectorsグラフの上
                yanchor="bottom",
                bgcolor="lightgray",
                active=0,
                pad=dict(r=10, t=10)
            )],
            sliders=sliders
        )

        # HTMLとして保存
        combined_fig.write_html(filename, include_plotlyjs='cdn')

        # カスタムJavaScriptを追加してスライダー相互作用を修正
        self._add_custom_slider_js(filename, reconstructed_trace_index, pc_ranges)

        print(f"保存完了: {filename}")

        # 個別グラフをPNGで保存
        png_dir = f'{self.output_dir}/figures/xps_{self.spectrum_type.lower()}_pca'
        self._save_individual_plots_as_png(png_dir)

    def _add_custom_slider_js(self, html_file, reconstructed_trace_index, pc_ranges):
        """カスタムJavaScriptを追加してスライダーの順序依存性を解消"""
        import json

        # HTMLファイルを読み込み
        with open(html_file, 'r', encoding='utf-8') as f:
            html_content = f.read()

        # PCAデータをJSON形式でJavaScriptに埋め込む
        pca_data_js = f"""
<script>
// PCA再構成に必要なデータ
const pcaData = {{
    components: {json.dumps(self.pca_model.components_[:3].tolist())},
    mean: {json.dumps(self.pca_model.mean_.tolist())},
    scalerMean: {json.dumps(self.scaler.mean_.tolist())},
    scalerScale: {json.dumps(self.scaler.scale_.tolist())},
    xData: {json.dumps(self.common_energy.tolist())},
    pcRanges: {json.dumps(pc_ranges)},
    nSteps: 21,
    reconstructedTraceIndex: {reconstructed_trace_index}
}};

// 3つのPCスライダーの現在値を保持
let currentPCValues = [0, 0, 0];  // 初期値は全て0（平均）

// PCAスペクトル再構成関数
function reconstructSpectrum(pc1, pc2, pc3) {{
    const pcScores = [pc1, pc2, pc3];
    const nFeatures = pcaData.mean.length;

    // 標準化空間で再構成: X_scaled = PC_scores @ components + mean
    let reconstructedScaled = new Array(nFeatures);
    for (let i = 0; i < nFeatures; i++) {{
        let sum = pcaData.mean[i];
        for (let j = 0; j < Math.min(pcScores.length, pcaData.components.length); j++) {{
            sum += pcScores[j] * pcaData.components[j][i];
        }}
        reconstructedScaled[i] = sum;
    }}

    // 元の空間に逆変換: X = X_scaled * scale + mean
    let reconstructed = new Array(nFeatures);
    for (let i = 0; i < nFeatures; i++) {{
        reconstructed[i] = reconstructedScaled[i] * pcaData.scalerScale[i] + pcaData.scalerMean[i];
    }}

    return reconstructed;
}}

// グラフを更新する関数
function updateReconstructedPlot() {{
    const reconstructed = reconstructSpectrum(...currentPCValues);

    const plotDiv = document.querySelector('.plotly-graph-div');
    if (!plotDiv) {{
        console.error('No plotly graph div found');
        return;
    }}

    try {{
        Plotly.restyle(plotDiv, {{
            'y': [reconstructed]
        }}, [pcaData.reconstructedTraceIndex]);
        console.log('Plot updated successfully with PC values:', currentPCValues);
    }} catch (error) {{
        console.error('Error updating plot:', error);
    }}
}}

// Plotlyの描画完了を待つ
function waitForPlotlyReady() {{
    const plotDiv = document.querySelector('.plotly-graph-div');
    if (!plotDiv || typeof Plotly === 'undefined' || !plotDiv._fullLayout) {{
        console.log('Waiting for Plotly to be fully rendered...');
        setTimeout(waitForPlotlyReady, 500);
        return;
    }}
    console.log('Plotly is ready, setting up slider listeners...');
    setupPlotlySliderListeners(plotDiv);
    // 初期描画後、一度グラフを更新
    updateReconstructedPlot();
}}

function setupPlotlySliderListeners(plotDiv) {{
    console.log('Setting up custom slider listeners...');

    if (!plotDiv.layout || !plotDiv.layout.sliders) {{
        console.warn('No sliders found in Plotly layout. Custom listener setup skipped.');
        return;
    }}

    // plotly_sliderchangeイベントを監視（method="skip"の場合はこちらを使用）
    plotDiv.on('plotly_sliderchange', function(event) {{
        console.log('plotly_sliderchange event detected', event);

        // イベントからスライダー情報を取得
        if (event && event.step) {{
            // すべてのスライダーの現在値を更新
            if (plotDiv.layout && plotDiv.layout.sliders) {{
                for (let i = 0; i < Math.min(3, plotDiv.layout.sliders.length); i++) {{
                    const slider = plotDiv.layout.sliders[i];
                    const activeStep = slider.active;

                    if (slider.steps && slider.steps[activeStep]) {{
                        const pcValue = parseFloat(slider.steps[activeStep].label);
                        currentPCValues[i] = pcValue;
                        console.log(`PC${{i+1}} slider updated to step ${{activeStep}}: ${{pcValue}}`);
                    }}
                }}
            }}

            console.log('Current PC values updated:', currentPCValues);

            // 再構成を実行し、グラフを更新
            const reconstructed = reconstructSpectrum(...currentPCValues);
            Plotly.restyle(plotDiv, {{
                'y': [reconstructed]
            }}, [pcaData.reconstructedTraceIndex]);
            console.log('Plot updated with correct reconstruction');
        }}
    }});

    console.log('Slider listeners enabled - order-independent reconstruction');
}}

// ページ読み込み完了後に実行
document.addEventListener('DOMContentLoaded', function() {{
    setTimeout(waitForPlotlyReady, 1000);
}});
</script>
"""

        # </body>タグの直前にJavaScriptを挿入
        html_content = html_content.replace('</body>', pca_data_js + '\n</body>')

        # 修正されたHTMLを保存
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)

    def _save_individual_plots_as_png(self, output_dir):
        """個別グラフをPNGで保存（XPS用）"""
        print("\n=== 個別グラフのPNG保存 ===")
        import os
        from scipy.signal import find_peaks
        os.makedirs(output_dir, exist_ok=True)

        # 2D PCA (PC1 vs PC2)
        fig_2d = go.Figure(self._create_2d_plot())
        # カラーバーの長さを調整
        fig_2d.update_traces(marker=dict(colorbar=dict(len=0.8, y=0.5, yanchor='middle')))
        fig_2d.update_layout(
            xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
            yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
            width=800, height=600, font=dict(family='Times New Roman', size=14)
        )
        fig_2d.write_image(f"{output_dir}/pc1_vs_pc2.png", scale=2)
        print(f"  保存: {output_dir}/pc1_vs_pc2.png")

        # 2D PCA 白黒版（マーカーサイズでT50を表現）
        fig_2d_bw = go.Figure(self._create_2d_plot_bw())
        for trace in self._create_size_legend_traces():
            fig_2d_bw.add_trace(trace)
        fig_2d_bw.update_layout(
            xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
            yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
            width=800, height=600,
            font=dict(family='Times New Roman', size=14, color='black'),
            plot_bgcolor='white', paper_bgcolor='white',
            xaxis=dict(showline=True, linewidth=1, linecolor='black', mirror=True),
            yaxis=dict(showline=True, linewidth=1, linecolor='black', mirror=True),
            legend=dict(
                title='T50 (°C)',
                yanchor='top', y=0.99,
                xanchor='right', x=0.99,
                bgcolor='rgba(255,255,255,0.8)'
            )
        )
        fig_2d_bw.write_image(f"{output_dir}/pc1_vs_pc2_bw.png", scale=2)
        print(f"  保存: {output_dir}/pc1_vs_pc2_bw.png")

        # 3D PCA (PC1 vs PC2 vs PC3) - いい感じの角度で保存
        fig_3d = go.Figure(self._create_3d_plot())
        fig_3d.update_layout(
            width=1000, height=800, font=dict(family='Times New Roman', size=12),
            scene=dict(
                xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
                yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
                zaxis_title=f'PC3 ({self.explained_variance_ratio[2]:.1%})' if len(self.explained_variance_ratio) > 2 else 'PC3',
                camera=dict(
                    eye=dict(x=1.6, y=-1.6, z=1.2),  # 右前方からの視点で軸ラベルが見やすい角度
                    up=dict(x=0, y=0, z=1)
                ),
                aspectmode='cube'  # 軸のアスペクト比を均等に
            ),
            margin=dict(l=20, r=20, t=40, b=20)
        )
        fig_3d.write_image(f"{output_dir}/pc1_pc2_pc3_3d.png", scale=2)
        print(f"  保存: {output_dir}/pc1_pc2_pc3_3d.png")

        # Explained Variance
        fig_var = go.Figure(self._create_variance_plot())
        fig_var.update_layout(
            xaxis_title='Principal Component',
            yaxis_title='Variance (%)',
            width=800, height=600, font=dict(family='Times New Roman', size=14)
        )
        fig_var.write_image(f"{output_dir}/explained_variance.png", scale=2)
        print(f"  保存: {output_dir}/explained_variance.png")

        # Loading Vectors（X軸反転：高エネルギー側を左に、ピークアノテーション付き）
        n_components_show = min(3, self.pca_model.components_.shape[0])

        # スペクトルタイプ別のピーク数設定
        # O1s: PC1=下3, PC2=下2上1, PC3=下2上2
        # Wide: PC1=下6, PC2=上3下3, PC3=上6下5
        if self.spectrum_type == 'O1s':
            peak_config = {
                0: {'pos': 0, 'neg': 3},   # PC1: 下3
                1: {'pos': 1, 'neg': 2},   # PC2: 下2上1
                2: {'pos': 2, 'neg': 2},   # PC3: 下2上2
            }
        else:  # Wide
            peak_config = {
                0: {'pos': 0, 'neg': 6},   # PC1: 下6
                1: {'pos': 3, 'neg': 3},   # PC2: 上3下3
                2: {'pos': 6, 'neg': 5},   # PC3: 上6下5
            }

        for i in range(n_components_show):
            loading = self.pca_model.components_[i]

            fig_loading = go.Figure(go.Scatter(
                x=self.common_energy,
                y=loading,
                mode='lines',
                name=f'PC{i+1}',
                line=dict(width=2)
            ))

            # ピーク検出とアノテーション
            annotations = []
            config = peak_config.get(i, {'pos': 0, 'neg': 0})

            # 正のピーク検出（prominenceで高さ順にソート）
            if config['pos'] > 0:
                pos_peaks, pos_properties = find_peaks(loading, prominence=0.001)
                if len(pos_peaks) > 0:
                    # prominenceでソートして上位を選択
                    prominences = pos_properties['prominences']
                    sorted_indices = np.argsort(prominences)[::-1]
                    selected_pos = [pos_peaks[j] for j in sorted_indices[:config['pos']]]

                    for peak_idx in selected_pos:
                        energy = self.common_energy[peak_idx]
                        annotations.append(dict(
                            x=energy, y=loading[peak_idx],
                            text=f'{energy:.1f}',
                            showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1,
                            ax=0, ay=-25, font=dict(family='Times New Roman', size=20)
                        ))

            # 負のピーク検出（prominenceで深さ順にソート）
            if config['neg'] > 0:
                neg_peaks, neg_properties = find_peaks(-loading, prominence=0.001)
                if len(neg_peaks) > 0:
                    # prominenceでソートして上位を選択
                    prominences = neg_properties['prominences']
                    sorted_indices = np.argsort(prominences)[::-1]
                    selected_neg = [neg_peaks[j] for j in sorted_indices[:config['neg']]]

                    for peak_idx in selected_neg:
                        energy = self.common_energy[peak_idx]
                        annotations.append(dict(
                            x=energy, y=loading[peak_idx],
                            text=f'{energy:.1f}',
                            showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1,
                            ax=0, ay=25, font=dict(family='Times New Roman', size=20)
                        ))

            fig_loading.update_layout(
                xaxis_title='Binding Energy (eV)',
                yaxis_title='Loading',
                xaxis=dict(autorange='reversed'),  # XPS慣例：高BEを左に
                width=800, height=600, font=dict(family='Times New Roman', size=14),
                annotations=annotations
            )
            fig_loading.write_image(f"{output_dir}/pc{i+1}_loading.png", scale=2)
            print(f"  保存: {output_dir}/pc{i+1}_loading.png (ピーク: {len(annotations)}個)")

        # PC1+PC2 Loading Vectors（一緒にプロット）
        if n_components_show >= 2:
            fig_loading_pc12 = go.Figure()
            fig_loading_pc12.add_trace(go.Scatter(
                x=self.common_energy,
                y=self.pca_model.components_[0],
                mode='lines',
                name='PC1',
                line=dict(width=2, color='#e74c3c')
            ))
            fig_loading_pc12.add_trace(go.Scatter(
                x=self.common_energy,
                y=self.pca_model.components_[1],
                mode='lines',
                name='PC2',
                line=dict(width=2, color='#3498db')
            ))
            fig_loading_pc12.update_layout(
                xaxis_title='Binding Energy (eV)',
                yaxis_title='Loading',
                xaxis=dict(autorange='reversed'),  # XPS慣例：高BEを左に
                width=1000, height=600, font=dict(family='Times New Roman', size=14),
                showlegend=True
            )
            fig_loading_pc12.write_image(f"{output_dir}/loading_vectors_pc1_pc2.png", scale=2)
            print(f"  保存: {output_dir}/loading_vectors_pc1_pc2.png")

        # Mean Spectrum（X軸反転、ピークアノテーション付き）
        # O1s: 上2, Wide: 上4
        mean_peak_count = 2 if self.spectrum_type == 'O1s' else 4

        fig_mean = go.Figure(go.Scatter(
            x=self.common_energy,
            y=self.data_mean,
            mode='lines',
            line=dict(width=2, color='red')
        ))

        # ピーク検出（prominenceで高さ順にソート）
        mean_peaks, mean_properties = find_peaks(self.data_mean, prominence=0.001)
        mean_annotations = []
        if len(mean_peaks) > 0:
            prominences = mean_properties['prominences']
            sorted_indices = np.argsort(prominences)[::-1]
            selected_peaks = [mean_peaks[j] for j in sorted_indices[:mean_peak_count]]

            for peak_idx in selected_peaks:
                energy = self.common_energy[peak_idx]
                mean_annotations.append(dict(
                    x=energy, y=self.data_mean[peak_idx],
                    text=f'{energy:.1f}',
                    showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1,
                    ax=0, ay=-25, font=dict(family='Times New Roman', size=20)
                ))

        fig_mean.update_layout(
            xaxis_title='Binding Energy (eV)',
            yaxis_title='Intensity',
            xaxis=dict(autorange='reversed'),  # XPS慣例：高BEを左に
            width=800, height=600, font=dict(family='Times New Roman', size=14),
            annotations=mean_annotations
        )
        fig_mean.write_image(f"{output_dir}/mean_spectrum.png", scale=2)
        print(f"  保存: {output_dir}/mean_spectrum.png (ピーク: {len(mean_annotations)}個)")

        print(f"[OK] PNG保存先: {output_dir}/")


class XPSFeatureAnalyzer(BasePCAAnalyzer):
    """XPS Feature PCA解析クラス（特徴量ベース）"""

    def __init__(self, feature_file='SampleDataBase_with_features.xlsx', output_dir='results_corrected'):
        """
        初期化

        Parameters:
        feature_file (str): 特徴量データベースファイルパス
        output_dir (str): 出力ディレクトリ
        """
        super().__init__()
        self.script_dir = Path(__file__).parent
        self.feature_file = self.script_dir / feature_file
        self.output_dir = output_dir
        self.feature_cols = None

    def load_and_process_data(self):
        """XPS特徴量データを読み込み、前処理を実行"""
        print(f"\nXPS Feature データ読み込み開始...")
        print(f"特徴量ファイル: {self.feature_file}")

        if not self.feature_file.exists():
            raise FileNotFoundError(f"特徴量ファイルが見つかりません: {self.feature_file}")

        df = pd.read_excel(self.feature_file)
        df = df.dropna(subset=['T50'])

        # 特徴量列を抽出（wide_とo1s_で始まる列）
        self.feature_cols = [col for col in df.columns if col.startswith('wide_') or col.startswith('o1s_')]
        print(f"特徴量列数: {len(self.feature_cols)}")

        # NaNを含む行を除外
        df_features = df[['試料名', '焼成温度', 'T50'] + self.feature_cols].dropna()

        self.sample_names = df_features['試料名'].tolist()
        self.t50_values = df_features['T50'].values.tolist()
        self.calcination_temps = df_features['焼成温度'].values.tolist()

        # 特徴量データを正規化データとして設定
        self.normalized_data = df_features[self.feature_cols].values

        print(f"読み込み完了: {len(self.sample_names)} サンプル")

    def save_dashboard(self, filename):
        """ダッシュボードHTMLを保存"""
        print(f"\nダッシュボード保存: {filename}")

        combined_fig = make_subplots(
            rows=2, cols=2,
            specs=[[{'type': 'scatter'}, {'type': 'scatter3d'}],
                   [{'type': 'scatter'}, {'type': 'scatter'}]],
            subplot_titles=['2D PCA (PC1 vs PC2)', '3D PCA (PC1 vs PC2 vs PC3)',
                            'Explained Variance', 'Feature Importance (PC1)'],
            vertical_spacing=0.12,
            horizontal_spacing=0.1
        )

        # 基底クラスのヘルパーメソッドを使用してプロット作成
        combined_fig.add_trace(self._create_2d_plot(), row=1, col=1)
        combined_fig.add_trace(self._create_3d_plot(), row=1, col=2)
        combined_fig.add_trace(self._create_variance_plot(), row=2, col=1)

        # Feature Importance（PC1のローディング）
        pc1_loadings = self.pca_model.components_[0]
        sorted_indices = np.argsort(np.abs(pc1_loadings))[::-1][:20]  # 上位20特徴量
        combined_fig.add_trace(go.Bar(
            x=[self.feature_cols[i] for i in sorted_indices],
            y=[pc1_loadings[i] for i in sorted_indices],
            marker=dict(color=['#e74c3c' if v > 0 else '#3498db' for v in pc1_loadings[sorted_indices]])
        ), row=2, col=2)

        # レイアウト更新
        combined_fig.update_xaxes(title_text=f'PC1 ({self.explained_variance_ratio[0]:.1%})', row=1, col=1)
        combined_fig.update_yaxes(title_text=f'PC2 ({self.explained_variance_ratio[1]:.1%})', row=1, col=1)
        combined_fig.update_yaxes(title_text="Variance (%)", row=2, col=1)
        combined_fig.update_xaxes(title_text="Feature", tickangle=45, row=2, col=2)
        combined_fig.update_yaxes(title_text="Loading", row=2, col=2)

        # 3Dグラフの軸ラベルを設定
        combined_fig.update_scenes(
            xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
            yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
            zaxis_title=f'PC3 ({self.explained_variance_ratio[2]:.1%})' if len(self.explained_variance_ratio) > 2 else 'PC3'
        )

        combined_fig.update_layout(
            title='XPS Feature PCA Analysis Dashboard',
            height=1000,
            showlegend=True,
            font=dict(family='Times New Roman', size=14)
        )

        # HTMLとして保存
        combined_fig.write_html(filename, include_plotlyjs='cdn')
        print(f"保存完了: {filename}")

        # 個別グラフをPNGで保存
        png_dir = f'{self.output_dir}/figures/xps_feature_pca'
        self._save_individual_plots_as_png(png_dir)

    def _save_individual_plots_as_png(self, output_dir):
        """個別グラフをPNGで保存（XPS Feature用）"""
        print("\n=== 個別グラフのPNG保存 ===")
        import os
        os.makedirs(output_dir, exist_ok=True)

        # 2D PCA (PC1 vs PC2)
        fig_2d = go.Figure(self._create_2d_plot())
        fig_2d.update_traces(marker=dict(colorbar=dict(len=0.8, y=0.5, yanchor='middle')))
        fig_2d.update_layout(
            xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
            yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
            width=800, height=600, font=dict(family='Times New Roman', size=14)
        )
        fig_2d.write_image(f"{output_dir}/pc1_vs_pc2.png", scale=2)
        print(f"  保存: {output_dir}/pc1_vs_pc2.png")

        # 2D PCA 白黒版（マーカーサイズでT50を表現）
        fig_2d_bw = go.Figure(self._create_2d_plot_bw())
        for trace in self._create_size_legend_traces():
            fig_2d_bw.add_trace(trace)
        fig_2d_bw.update_layout(
            xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
            yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
            width=800, height=600,
            font=dict(family='Times New Roman', size=14, color='black'),
            plot_bgcolor='white', paper_bgcolor='white',
            xaxis=dict(showline=True, linewidth=1, linecolor='black', mirror=True),
            yaxis=dict(showline=True, linewidth=1, linecolor='black', mirror=True),
            legend=dict(
                title='T50 (°C)',
                yanchor='top', y=0.99,
                xanchor='right', x=0.99,
                bgcolor='rgba(255,255,255,0.8)'
            )
        )
        fig_2d_bw.write_image(f"{output_dir}/pc1_vs_pc2_bw.png", scale=2)
        print(f"  保存: {output_dir}/pc1_vs_pc2_bw.png")

        # 3D PCA (PC1 vs PC2 vs PC3)
        fig_3d = go.Figure(self._create_3d_plot())
        fig_3d.update_layout(
            width=1000, height=800, font=dict(family='Times New Roman', size=12),
            scene=dict(
                xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%})',
                yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%})',
                zaxis_title=f'PC3 ({self.explained_variance_ratio[2]:.1%})' if len(self.explained_variance_ratio) > 2 else 'PC3',
                camera=dict(
                    eye=dict(x=1.6, y=-1.6, z=1.2),
                    up=dict(x=0, y=0, z=1)
                ),
                aspectmode='cube'
            ),
            margin=dict(l=20, r=20, t=40, b=20)
        )
        fig_3d.write_image(f"{output_dir}/pc1_pc2_pc3_3d.png", scale=2)
        print(f"  保存: {output_dir}/pc1_pc2_pc3_3d.png")

        # Explained Variance
        fig_var = go.Figure(self._create_variance_plot())
        fig_var.update_layout(
            xaxis_title='Principal Component',
            yaxis_title='Variance (%)',
            width=800, height=600, font=dict(family='Times New Roman', size=14)
        )
        fig_var.write_image(f"{output_dir}/explained_variance.png", scale=2)
        print(f"  保存: {output_dir}/explained_variance.png")

        # Feature Importance（上位20特徴量）
        pc1_loadings = self.pca_model.components_[0]
        sorted_indices = np.argsort(np.abs(pc1_loadings))[::-1][:20]
        fig_importance = go.Figure(go.Bar(
            x=[self.feature_cols[i] for i in sorted_indices],
            y=[pc1_loadings[i] for i in sorted_indices],
            marker=dict(color=['#e74c3c' if v > 0 else '#3498db' for v in pc1_loadings[sorted_indices]])
        ))
        fig_importance.update_layout(
            xaxis_title='Feature',
            yaxis_title='Loading (PC1)',
            xaxis=dict(tickangle=45),
            width=1000, height=600, font=dict(family='Times New Roman', size=14)
        )
        fig_importance.write_image(f"{output_dir}/feature_importance_pc1.png", scale=2)
        print(f"  保存: {output_dir}/feature_importance_pc1.png")

        # PC2, PC3の Feature Importance
        for pc_idx in [1, 2]:
            if pc_idx < len(self.pca_model.components_):
                pc_loadings = self.pca_model.components_[pc_idx]
                sorted_indices = np.argsort(np.abs(pc_loadings))[::-1][:20]
                fig_imp = go.Figure(go.Bar(
                    x=[self.feature_cols[i] for i in sorted_indices],
                    y=[pc_loadings[i] for i in sorted_indices],
                    marker=dict(color=['#e74c3c' if v > 0 else '#3498db' for v in pc_loadings[sorted_indices]])
                ))
                fig_imp.update_layout(
                    xaxis_title='Feature',
                    yaxis_title=f'Loading (PC{pc_idx+1})',
                    xaxis=dict(tickangle=45),
                    width=1000, height=600, font=dict(family='Times New Roman', size=14)
                )
                fig_imp.write_image(f"{output_dir}/feature_importance_pc{pc_idx+1}.png", scale=2)
                print(f"  保存: {output_dir}/feature_importance_pc{pc_idx+1}.png")

        print(f"[OK] PNG保存先: {output_dir}/")


def main():
    """メイン実行関数"""
    print("="*60)
    print("XRD/XPS PCA統合解析")
    print("="*60)
    print("\n前処理オプション設定:")
    print("StandardScalerによる標準化は常に実行されます。")
    print("事前に最大値正規化（各サンプルの最大強度=1）を行うか選択できます。\n")

    while True:
        choice = input("最大値正規化を行いますか？ (y/n, デフォルト: y): ").strip().lower()
        if choice in ['', 'y', 'yes']:
            normalize_by_max = True
            print("→ 最大値正規化: あり")
            break
        elif choice in ['n', 'no']:
            normalize_by_max = False
            print("→ 最大値正規化: なし（StandardScalerのみ）")
            break
        else:
            print("'y' または 'n' を入力してください。")

    print("\n")
    analyzer = PCAAnalysisManager()
    analyzer.run_all_analyses(normalize_by_max=normalize_by_max)


if __name__ == "__main__":
    main()
