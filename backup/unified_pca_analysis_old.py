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
import plotly.express as px
from plotly.subplots import make_subplots
import plotly.offline as pyo
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from scipy.interpolate import interp1d
from pathlib import Path
import warnings
import re
warnings.filterwarnings('ignore')

# ========================================
# データ除外設定
# ========================================
# 除外フォルダの名前（データディレクトリ内に作成）
EXCLUDE_FOLDER_NAME = '除外'  # または 'exclude', 'excluded' など好きな名前

class UnifiedPCAAnalyzer:
    """統合PCA解析クラス"""

    def __init__(self, xrd_directory='xrd_data_processed', xps_directory='xps_data_raw',
                 excel_file='整理した試料リスト.xlsx'):
        """
        初期化

        Parameters:
        xrd_directory (str): XRDデータディレクトリ
        xps_directory (str): XPSデータディレクトリ
        excel_file (str): T50データを含むExcelファイル
        """
        # スクリプトのディレクトリを基準にする
        script_dir = Path(__file__).parent

        self.xrd_directory = script_dir / xrd_directory
        self.xps_directory = script_dir / xps_directory
        self.excel_file = script_dir / excel_file
        self.t50_data = {}

        print(f"スクリプトディレクトリ: {script_dir}")
        print(f"XRDディレクトリ: {self.xrd_directory}")
        print(f"XPSディレクトリ: {self.xps_directory}")
        print(f"Excelファイル: {self.excel_file}")
        print(f"除外フォルダ名: '{EXCLUDE_FOLDER_NAME}'")

    def load_t50_data(self):
        """ExcelファイルからT50データを読み込み"""
        print("=== T50データ読み込み開始 ===")

        if not self.excel_file.exists():
            print(f"警告: {self.excel_file} が見つかりません")
            return

        try:
            # 全シートからT50データを収集
            xl_file = pd.ExcelFile(self.excel_file)

            for sheet_name in xl_file.sheet_names:
                df = pd.read_excel(self.excel_file, sheet_name=sheet_name, header=0)

                # T50カラムを特定（8, 9, 10列目）
                t50_columns = []
                for col_idx in [8, 9, 10]:
                    if col_idx < len(df.columns):
                        t50_columns.append(df.columns[col_idx])

                # 各行をチェックしてT50値を抽出
                for idx, row in df.iterrows():
                    # ヘッダー行をスキップ
                    if idx == 0:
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

                        # T50値を検索（3つのT50カラムから）
                        t50_value = None
                        for col_name in t50_columns:
                            if col_name in df.columns and pd.notna(row[col_name]) and row[col_name] != '':
                                try:
                                    t50_value = float(row[col_name])
                                    break
                                except:
                                    continue

                        if t50_value is not None and sample_name != 'nan':
                            # 試料名でも保存
                            self.t50_data[sample_name] = t50_value
                            # 試料番号でも保存（XPS用）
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
        """XPS PCA解析を実行（ワイドスペクトラム・O1s両方）"""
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
        self.data_directory = Path(data_directory)
        self.t50_data = t50_data
        self.raw_data = {}
        self.processed_data = None
        self.sample_names = []
        self.common_angles = None
        self.pca_model = None
        self.pca_components = None
        self.explained_variance_ratio = None

    def load_and_process_data(self, angle_min=20.0, angle_max=80.0, num_points=3000):
        """データの読み込みと前処理"""
        print("データ読み込み・前処理開始...")

        # 除外フォルダのパス
        exclude_folder = self.data_directory / EXCLUDE_FOLDER_NAME

        # データ読み込み
        csv_files = list(self.data_directory.glob("*.csv"))
        print(f"CSVファイル数: {len(csv_files)}")

        if exclude_folder.exists():
            print(f"除外フォルダが検出されました: {exclude_folder}")

        for csv_file in csv_files:
            try:
                df = pd.read_csv(csv_file)
                if 'Angle' in df.columns and 'Intensity' in df.columns:
                    sample_name = csv_file.stem
                    self.raw_data[sample_name] = {
                        'angles': df['Angle'].values,
                        'intensities': df['Intensity'].values
                    }
                    self.sample_names.append(sample_name)
            except Exception as e:
                print(f"読み込みエラー: {csv_file.name} - {e}")

        print(f"読み込み完了サンプル数: {len(self.sample_names)}")

        # データ前処理
        self.common_angles = np.linspace(angle_min, angle_max, num_points)
        interpolated_data = []
        valid_samples = []

        for sample_name in self.sample_names:
            try:
                angles = self.raw_data[sample_name]['angles']
                intensities = self.raw_data[sample_name]['intensities']

                # 有効範囲のデータを抽出
                valid_range = (angles >= angle_min) & (angles <= angle_max)
                if np.sum(valid_range) < 10:
                    continue

                valid_angles = angles[valid_range]
                valid_intensities = intensities[valid_range]

                # 補間
                interpolator = interp1d(valid_angles, valid_intensities,
                                      kind='linear', bounds_error=False, fill_value=0)
                interpolated_intensity = interpolator(self.common_angles)
                interpolated_intensity = np.nan_to_num(interpolated_intensity, 0)

                interpolated_data.append(interpolated_intensity)
                valid_samples.append(sample_name)

            except Exception as e:
                print(f"補間エラー: {sample_name} - {e}")

        # データ配列に変換
        self.processed_data = np.array(interpolated_data)
        self.sample_names = valid_samples

        print(f"前処理後データ形状: {self.processed_data.shape}")

    def perform_pca(self, n_components=10):
        """PCA解析を実行"""
        print("PCA解析実行中...")

        # データが空でないかチェック
        if self.processed_data is None or len(self.processed_data) == 0:
            print("エラー: データが読み込まれていません。")
            print(f"XRDディレクトリを確認: {self.data_directory}")
            raise ValueError("データが読み込まれていません。データディレクトリとファイルを確認してください。")

        # 標準化
        scaler = StandardScaler()
        standardized_data = scaler.fit_transform(self.processed_data)

        # PCA実行
        n_components = min(n_components, len(self.sample_names), self.processed_data.shape[1])
        self.pca_model = PCA(n_components=n_components)
        self.pca_components = self.pca_model.fit_transform(standardized_data)
        self.explained_variance_ratio = self.pca_model.explained_variance_ratio_

        print(f"PCA完了: 第1主成分寄与率 {self.explained_variance_ratio[0]:.1%}")

    def _find_t50_value(self, sample_name):
        """サンプル名からT50値を検索（ファジーマッチング付き）"""
        # 完全一致を最初に試す
        if sample_name in self.t50_data:
            return self.t50_data[sample_name]

        # ファジーマッチング
        clean_sample_name = sample_name.lower().replace('_', '').replace('-', '').replace(' ', '')

        # 日付プレフィックスを除去
        if len(clean_sample_name.split('_')) >= 4 and clean_sample_name.startswith('20'):
            parts = sample_name.split('_')
            if len(parts) >= 4:
                clean_sample_name = '_'.join(parts[3:]).lower().replace('_', '').replace('-', '').replace(' ', '')

        for t50_key, t50_value in self.t50_data.items():
            clean_t50_key = t50_key.lower().replace('_', '').replace('-', '').replace(' ', '')

            # 基本的な文字列マッチング
            if clean_sample_name in clean_t50_key or clean_t50_key in clean_sample_name:
                return t50_value

            # より厳密なマッチング（化学式部分のみ）
            if 'lafeo3' in clean_sample_name and 'lafeo3' in clean_t50_key:
                if '1000' in clean_sample_name and '1000' in clean_t50_key:
                    return t50_value

            # CaFe2O4系のマッチング
            if 'cafe2o4' in clean_sample_name and 'cafe2o4' in clean_t50_key:
                if ('700' in clean_sample_name and '700' in clean_t50_key) or \
                   ('900' in clean_sample_name and '900' in clean_t50_key):
                    return t50_value

            # BaFeO3系のマッチング
            if 'bafeo' in clean_sample_name and 'bafeo' in clean_t50_key:
                return t50_value

        return None

    def create_interactive_plots(self):
        """インタラクティブなPCAプロットを作成"""
        print("インタラクティブプロット作成中...")

        # 1. 2D PCAスコアプロット
        fig_2d = go.Figure()

        # T50データがある場合はグラデーション、ない場合はカテゴリ別色分け
        if self.t50_data:
            print("T50グラデーション色分けを使用")

            # T50値とカラーマップを準備
            sample_t50_values = []
            sample_names_with_t50 = []
            sample_pc1 = []
            sample_pc2 = []

            # サンプル名とT50データをマッチング（ファジーマッチング含む）
            for sample_idx, sample_name in enumerate(self.sample_names):
                t50_value = self._find_t50_value(sample_name)
                if t50_value is not None:
                    sample_t50_values.append(t50_value)
                    sample_names_with_t50.append(sample_name)
                    sample_pc1.append(self.pca_components[sample_idx, 0])
                    sample_pc2.append(self.pca_components[sample_idx, 1])

            # T50グラデーションプロット
            fig_2d.add_trace(go.Scatter(
                x=sample_pc1,
                y=sample_pc2,
                mode='markers',
                text=sample_names_with_t50,
                customdata=[[t50] for t50 in sample_t50_values],
                hovertemplate=
                '<b>%{text}</b><br>' +
                'PC1: %{x:.3f}<br>' +
                'PC2: %{y:.3f}<br>' +
                'T50: %{customdata[0]:.1f}°C<br>' +
                '<extra></extra>',
                marker=dict(
                    size=12,
                    color=sample_t50_values,
                    colorscale='RdYlBu_r',
                    showscale=True,
                    colorbar=dict(
                        title=dict(text="T50 (°C)", font=dict(size=14)),
                        tickfont=dict(size=12)
                    ),
                    line=dict(width=2, color='white')
                ),
                showlegend=False,
                name='XRD Samples with T50'
            ))

            # T50データがないサンプルを灰色で表示
            for sample_idx, sample_name in enumerate(self.sample_names):
                if self._find_t50_value(sample_name) is None:
                    fig_2d.add_trace(go.Scatter(
                        x=[self.pca_components[sample_idx, 0]],
                        y=[self.pca_components[sample_idx, 1]],
                        mode='markers',
                        text=[sample_name],
                        hovertemplate=
                        '<b>%{text}</b><br>' +
                        'PC1: %{x:.3f}<br>' +
                        'PC2: %{y:.3f}<br>' +
                        'T50: データなし<br>' +
                        '<extra></extra>',
                        marker=dict(
                            size=12,
                            color='lightgray',
                            opacity=0.5,
                            line=dict(width=2, color='white')
                        ),
                        showlegend=False,
                        name=sample_name
                    ))

        fig_2d.update_layout(
            title=dict(
                text=f'Interactive PCA Score Plot<br>' +
                     f'<sub>PC1: {self.explained_variance_ratio[0]:.1%}, ' +
                     f'PC2: {self.explained_variance_ratio[1]:.1%}, ' +
                     f'Cumulative: {self.explained_variance_ratio[0] + self.explained_variance_ratio[1]:.1%}</sub>',
                x=0.5,
                font=dict(size=16)
            ),
            xaxis_title=f'PC1 ({self.explained_variance_ratio[0]:.1%} explained variance)',
            yaxis_title=f'PC2 ({self.explained_variance_ratio[1]:.1%} explained variance)',
            hovermode='closest',
            showlegend=True,
            width=800,
            height=600,
            template='plotly_white'
        )

        # 2. 3D PCAスコアプロット
        fig_3d = go.Figure()

        # T50データがある場合はグラデーション
        if self.t50_data:
            # T50グラデーション3Dプロット
            sample_t50_values_3d = []
            sample_names_with_t50_3d = []
            sample_pc1_3d = []
            sample_pc2_3d = []
            sample_pc3_3d = []

            for sample_idx, sample_name in enumerate(self.sample_names):
                t50_value = self._find_t50_value(sample_name)
                if t50_value is not None:
                    sample_t50_values_3d.append(t50_value)
                    sample_names_with_t50_3d.append(sample_name)
                    sample_pc1_3d.append(self.pca_components[sample_idx, 0])
                    sample_pc2_3d.append(self.pca_components[sample_idx, 1])
                    sample_pc3_3d.append(self.pca_components[sample_idx, 2] if self.pca_components.shape[1] > 2 else 0)

            fig_3d.add_trace(go.Scatter3d(
                x=sample_pc1_3d,
                y=sample_pc2_3d,
                z=sample_pc3_3d,
                mode='markers',
                text=sample_names_with_t50_3d,
                customdata=[[t50] for t50 in sample_t50_values_3d],
                hovertemplate=
                '<b>%{text}</b><br>' +
                'PC1: %{x:.3f}<br>' +
                'PC2: %{y:.3f}<br>' +
                'PC3: %{z:.3f}<br>' +
                'T50: %{customdata[0]:.1f}°C<br>' +
                '<extra></extra>',
                marker=dict(
                    size=8,
                    color=sample_t50_values_3d,
                    colorscale='RdYlBu_r',
                    showscale=True,
                    colorbar=dict(
                        title=dict(text="T50 (°C)", font=dict(size=14)),
                        tickfont=dict(size=12),
                        x=1.1
                    ),
                    line=dict(width=1, color='white')
                ),
                showlegend=False
            ))

            # T50データがないサンプルを灰色で表示
            for sample_idx, sample_name in enumerate(self.sample_names):
                if self._find_t50_value(sample_name) is None:
                    fig_3d.add_trace(go.Scatter3d(
                        x=[self.pca_components[sample_idx, 0]],
                        y=[self.pca_components[sample_idx, 1]],
                        z=[self.pca_components[sample_idx, 2] if self.pca_components.shape[1] > 2 else 0],
                        mode='markers',
                        text=[sample_name],
                        hovertemplate=
                        '<b>%{text}</b><br>' +
                        'PC1: %{x:.3f}<br>' +
                        'PC2: %{y:.3f}<br>' +
                        'PC3: %{z:.3f}<br>' +
                        'T50: データなし<br>' +
                        '<extra></extra>',
                        marker=dict(
                            size=8,
                            color='lightgray',
                            opacity=0.5,
                            line=dict(width=1, color='white')
                        ),
                        showlegend=False
                    ))

        fig_3d.update_layout(
            title=dict(
                text=f'3D PCA Score Plot<br>' +
                     f'<sub>PC1: {self.explained_variance_ratio[0]:.1%}, ' +
                     f'PC2: {self.explained_variance_ratio[1]:.1%}, ' +
                     f'PC3: {self.explained_variance_ratio[2]:.1%}</sub>',
                x=0.5,
                font=dict(size=16)
            ),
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
            subplot_titles=('Individual Explained Variance', 'Cumulative Explained Variance'),
            specs=[[{"secondary_y": False}, {"secondary_y": False}]]
        )

        # 個別寄与率
        fig_variance.add_trace(
            go.Bar(
                x=[f'PC{i+1}' for i in range(n_components_show)],
                y=self.explained_variance_ratio[:n_components_show] * 100,
                name='Individual',
                marker_color='lightblue'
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

        # 4. 負荷量プロット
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
        """インタラクティブプロットを保存"""
        print("インタラクティブダッシュボード作成中...")

        fig_2d, fig_3d, fig_variance, fig_loading = self.create_interactive_plots()

        # 統合ダッシュボードを作成
        from plotly.subplots import make_subplots

        # 2x2のサブプロットを作成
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

        # 寄与率プロットを追加（fig_varianceは既にsubplotsなので個別に追加）
        for i, trace in enumerate(fig_variance.data):
            if i == 0:  # Individual variance (Bar chart)
                combined_fig.add_trace(trace, row=2, col=1)
            else:  # Cumulative variance (Line chart) - 同じサブプロットに追加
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
    """XPS PCA解析クラス"""

    def __init__(self, data_directory, t50_data, analysis_type='Custom2'):
        """
        初期化

        Parameters:
        data_directory (str): XPSデータディレクトリ
        t50_data (dict): T50データ辞書
        analysis_type (str): 'Custom2' (ワイド) または 'O1s'
        """
        self.data_directory = Path(data_directory)
        self.t50_data = t50_data
        self.analysis_type = analysis_type
        self.raw_data = {}
        self.processed_data = None
        self.sample_names = []
        self.common_energies = None
        self.pca_model = None
        self.pca_components = None
        self.explained_variance_ratio = None

    def load_and_process_data(self):
        """XPSデータの読み込みと前処理"""
        print(f"=== XPS {self.analysis_type} データ読み込み開始 ===")

        # 除外フォルダのパス
        exclude_folder = self.data_directory / EXCLUDE_FOLDER_NAME

        # XPSファイルを検索
        if self.analysis_type == 'Custom2':
            pattern = "*Custom2.csv"
        else:  # O1s
            pattern = "*O1s.csv"

        xps_files = list(self.data_directory.glob(pattern))
        print(f"検出されたXPSファイル数: {len(xps_files)}")

        if exclude_folder.exists():
            print(f"除外フォルダが検出されました: {exclude_folder}")

        # データ読み込み
        for file_path in xps_files:
            try:
                # ファイル名から試料名を抽出
                filename = file_path.stem
                parts = filename.split('_')
                if len(parts) >= 4:
                    sample_name = '_'.join(parts[:4])  # 最初の4部分を試料名とする
                else:
                    sample_name = filename.replace(f'_{self.analysis_type}', '')

                # CSVファイルを読み込み
                df = pd.read_csv(file_path)

                if len(df.columns) >= 2:
                    energy = df.iloc[:, 0].values  # 1列目: エネルギー
                    intensity = df.iloc[:, 1].values  # 2列目: 強度

                    self.raw_data[sample_name] = {
                        'energy': energy,
                        'intensity': intensity
                    }
                    self.sample_names.append(sample_name)
                    print(f"  {sample_name}: {len(energy)} データポイント")

            except Exception as e:
                print(f"読み込みエラー: {file_path.name} - {e}")

        print(f"読み込み完了サンプル数: {len(self.sample_names)}")

        # データ前処理
        print("=== XPSデータ前処理開始 ===")

        # エネルギー範囲を決定
        all_energies = []
        for data in self.raw_data.values():
            all_energies.extend(data['energy'])

        energy_min = np.min(all_energies)
        energy_max = np.max(all_energies)
        print(f"統合エネルギー範囲: {energy_min:.1f} - {energy_max:.1f} eV")

        # 共通エネルギー軸を作成
        if self.analysis_type == 'Custom2':
            num_points = 500  # ワイドスペクトラム
        else:
            num_points = 300  # O1s

        print(f"補間ポイント数: {num_points}")
        self.common_energies = np.linspace(energy_min, energy_max, num_points)

        # 各サンプルを共通エネルギー軸に補間
        interpolated_data = []
        valid_samples = []

        for sample_name in self.sample_names:
            try:
                energy = self.raw_data[sample_name]['energy']
                intensity = self.raw_data[sample_name]['intensity']

                # 補間
                interpolator = interp1d(energy, intensity, kind='linear',
                                      bounds_error=False, fill_value=0)
                interpolated_intensity = interpolator(self.common_energies)
                interpolated_intensity = np.nan_to_num(interpolated_intensity, 0)

                interpolated_data.append(interpolated_intensity)
                valid_samples.append(sample_name)
                print(f"  OK: {sample_name}")

            except Exception as e:
                print(f"  エラー: {sample_name} - {e}")

        # データ配列に変換
        self.processed_data = np.array(interpolated_data)
        self.sample_names = valid_samples

        print(f"前処理後形状: {self.processed_data.shape}")

    def perform_pca(self, n_components=10):
        """PCA解析を実行"""
        print("=== PCA解析実行中 ===")

        if self.processed_data is None:
            raise ValueError("前処理を先に実行してください")

        # 標準化
        scaler = StandardScaler()
        standardized_data = scaler.fit_transform(self.processed_data)

        # PCA実行
        n_components = min(n_components, len(self.sample_names), self.processed_data.shape[1])
        self.pca_model = PCA(n_components=n_components)
        self.pca_components = self.pca_model.fit_transform(standardized_data)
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
            matched = False

            # 完全一致を試す
            if sample_name in self.t50_data:
                t50_value = self.t50_data[sample_name]
                t50_values.append(t50_value)
                print(f"  {sample_name}: {t50_value:.1f}°C (直接)")
                matched = True

            if not matched:
                # XPSファイル名から番号を抽出 (例: "10_25AICE_EL_10" -> "10")
                import re
                match = re.match(r'^(\d+)_', sample_name)
                if match:
                    sample_no = match.group(1)
                    # 先頭の0を除去 (例: "01" -> "1")
                    sample_no_int = str(int(sample_no))

                    if sample_no_int in self.t50_data:
                        t50_value = self.t50_data[sample_no_int]
                        t50_values.append(t50_value)
                        print(f"  {sample_name}: {t50_value:.1f}°C (番号マッチ: No.{sample_no_int})")
                        matched = True

            if not matched:
                # プレフィックスを除去して試す
                if '_' in sample_name and len(sample_name.split('_')) >= 2:
                    clean_name = '_'.join(sample_name.split('_')[1:])
                    if clean_name in self.t50_data:
                        t50_value = self.t50_data[clean_name]
                        t50_values.append(t50_value)
                        print(f"  {sample_name}: {t50_value:.1f}°C (プレフィックス除去: {clean_name})")
                        matched = True

            if not matched:
                # ファジーマッチングを試す
                t50_value = self._find_xps_t50_match(sample_name)
                if t50_value is not None:
                    t50_values.append(t50_value)
                    print(f"  {sample_name}: {t50_value:.1f}°C (ファジー)")
                    matched = True

            if not matched:
                # マッチしない場合は平均値を使用
                if self.t50_data:
                    avg_t50 = np.mean(list(self.t50_data.values()))
                    t50_values.append(avg_t50)
                    print(f"  {sample_name}: {avg_t50:.1f}°C (平均値 - マッチ失敗)")
                else:
                    t50_values.append(300)  # デフォルト値
                    print(f"  {sample_name}: 300.0°C (デフォルト)")

        print(f"T50範囲: {min(t50_values):.1f} - {max(t50_values):.1f}°C\n")

        return np.array(t50_values)

    def _find_xps_t50_match(self, xps_sample_name):
        """XPS試料名からT50データをファジーマッチング"""
        # XPS試料名を正規化
        clean_xps = xps_sample_name.lower().replace('_', '').replace('-', '').replace(' ', '')

        # 数字プレフィックスを除去
        if len(clean_xps.split('_')) >= 2:
            clean_xps = '_'.join(clean_xps.split('_')[1:]).replace('_', '').replace('-', '')

        for t50_key, t50_value in self.t50_data.items():
            clean_t50_key = t50_key.lower().replace('_', '').replace('-', '').replace(' ', '')

            # 基本的な包含関係チェック
            if clean_xps in clean_t50_key or clean_t50_key in clean_xps:
                return t50_value

            # 化学式パターンマッチング
            if 'lamno3' in clean_xps and 'lamno3' in clean_t50_key:
                if '650' in clean_xps and '650' in clean_t50_key:
                    return t50_value
                elif '850' in clean_xps and '850' in clean_t50_key:
                    return t50_value

        return None

    def create_interactive_plots(self):
        """インタラクティブなPCAプロットを作成（T50グラデーション付き）"""
        print("=== インタラクティブプロット作成中 ===")

        if self.pca_components is None:
            raise ValueError("PCA解析を先に実行してください")

        # T50値に基づく色スケール
        t50_values = self.create_t50_colorscale()

        # 1. 2D PCAスコアプロット（T50グラデーション）
        fig_2d = go.Figure()

        # T50グラデーション一括プロット
        fig_2d.add_trace(go.Scatter(
            x=self.pca_components[:, 0],
            y=self.pca_components[:, 1],
            mode='markers',
            text=self.sample_names,
            customdata=[[t50] for t50 in t50_values],
            hovertemplate=
            '<b>%{text}</b><br>' +
            'PC1: %{x:.3f}<br>' +
            'PC2: %{y:.3f}<br>' +
            'T50: %{customdata[0]:.1f}°C<br>' +
            '<extra></extra>',
            marker=dict(
                size=12,
                color=t50_values,
                colorscale='RdYlBu_r',
                showscale=True,
                colorbar=dict(
                    title=dict(text="T50 (°C)", font=dict(size=14)),
                    tickfont=dict(size=12)
                ),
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
            hovertemplate=
            '<b>%{text}</b><br>' +
            'PC1: %{x:.3f}<br>' +
            'PC2: %{y:.3f}<br>' +
            'PC3: %{z:.3f}<br>' +
            'T50: %{customdata[0]:.1f}°C<br>' +
            '<extra></extra>',
            marker=dict(
                size=8,
                color=t50_values,
                colorscale='RdYlBu_r',
                showscale=True,
                colorbar=dict(
                    title=dict(text="T50 (°C)", font=dict(size=14)),
                    tickfont=dict(size=12),
                    x=1.1
                ),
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
                line=dict(color='darkblue', width=3)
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
                x=self.common_energies,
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

        # 簡単な方法でHTMLを生成
        try:
            # 統合ダッシュボードを作成
            from plotly.subplots import make_subplots

            # 2x2のサブプロットを作成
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

        except Exception as e:
            print(f"統合ダッシュボード作成エラー: {e}")
            # フォールバック: 個別ファイル保存
            fig_2d.write_html(filename.replace('.html', '_2d.html'), include_plotlyjs='cdn')
            fig_3d.write_html(filename.replace('.html', '_3d.html'), include_plotlyjs='cdn')
            print(f"個別ファイルとして保存: {filename.replace('.html', '_2d.html')}, {filename.replace('.html', '_3d.html')}")

        print(f"XPSダッシュボード保存完了: {filename}")


def main():
    """メイン実行関数"""
    # 統合PCA解析を実行
    analyzer = UnifiedPCAAnalyzer()
    analyzer.run_all_analyses()


if __name__ == "__main__":
    main()