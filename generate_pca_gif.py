"""
PCAスコアスライダー変化のGIFアニメーション生成スクリプト

XPS O1sのPCA解析結果から、各PCスコアを変化させた時の
スペクトル再構成の変化をGIFアニメーションとして出力します。

再構成の数式:
  X_scaled = pca_mean + score × loading
  X_original = X_scaled × scaler_scale + scaler_mean
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from PIL import Image
import io
import os
import sys

# 同じディレクトリのunified_pca_analysis.pyからインポート
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from unified_pca_analysis import PCAAnalysisManager, XPSAnalyzer


def reconstruct_spectrum(analyzer, pc_scores):
    """
    PCスコアからスペクトルを再構成する

    Parameters:
        analyzer: PCA解析済みのXPSAnalyzerオブジェクト
        pc_scores: list/array of PC scores [pc1, pc2, pc3, ...]

    Returns:
        reconstructed: 再構成されたスペクトル (original scale)
    """
    n_components = len(pc_scores)

    # 標準化空間での再構成: mean + Σ(score_i × loading_i)
    x_scaled = analyzer.pca_model.mean_.copy()
    for i in range(n_components):
        x_scaled = x_scaled + pc_scores[i] * analyzer.pca_model.components_[i]

    # 元のスケールに逆変換: x_original = x_scaled × scale + mean
    x_original = x_scaled * analyzer.scaler.scale_ + analyzer.scaler.mean_

    return x_original


def generate_gif_for_pc(analyzer, pc_index, output_path, n_frames=41, fps=10):
    """
    特定のPCスコアを変化させた時のスペクトル変化をGIFで保存

    Parameters:
        analyzer: PCA解析済みのXPSAnalyzerオブジェクト
        pc_index: 変化させるPCのインデックス (0=PC1, 1=PC2, 2=PC3)
        output_path: 出力GIFファイルパス
        n_frames: フレーム数
        fps: フレームレート
    """
    # PCスコアの範囲を決定（実データの範囲を1.2倍に拡張）
    scores = analyzer.pca_components[:, pc_index]
    score_min = scores.min() * 1.2
    score_max = scores.max() * 1.2

    # スコア値の配列（min→max→minで往復アニメーション）
    half = np.linspace(score_min, score_max, n_frames)
    score_values = np.concatenate([half, half[::-1][1:]])  # 往復（重複フレーム除去）

    # 平均スペクトル（PC=0の場合）
    zero_scores = [0.0] * 3
    mean_spectrum = reconstruct_spectrum(analyzer, zero_scores)

    # Y軸範囲を事前計算
    all_spectra = []
    for sv in [score_min, score_max]:
        test_scores = [0.0] * 3
        test_scores[pc_index] = sv
        all_spectra.append(reconstruct_spectrum(analyzer, test_scores))
    y_min = min(np.min(s) for s in all_spectra) * 0.95
    y_max = max(np.max(s) for s in all_spectra) * 1.05

    # Times New Romanフォント設定
    plt.rcParams['font.family'] = 'Times New Roman'
    plt.rcParams['font.size'] = 14

    # 寄与率
    var_ratio = analyzer.explained_variance_ratio[pc_index]

    # フレーム生成
    frames = []
    energy = analyzer.common_energy

    for frame_idx, score_val in enumerate(score_values):
        fig, ax = plt.subplots(figsize=(8, 5), dpi=100)

        # 平均スペクトル（灰色、破線）
        ax.plot(energy, mean_spectrum, color='gray', linestyle='--',
                linewidth=1.5, alpha=0.6, label='Mean spectrum')

        # 再構成スペクトル
        current_scores = [0.0] * 3
        current_scores[pc_index] = score_val
        reconstructed = reconstruct_spectrum(analyzer, current_scores)

        ax.plot(energy, reconstructed, color='#e74c3c', linewidth=2.0,
                label=f'PC{pc_index+1} = {score_val:.1f}')

        # 変化量を塗りつぶし
        ax.fill_between(energy, mean_spectrum, reconstructed,
                        alpha=0.2, color='#e74c3c')

        # 軸設定（XPS慣例：高BE側を左）
        ax.set_xlim(energy.max(), energy.min())
        ax.set_ylim(y_min, y_max)
        ax.set_xlabel('Binding Energy (eV)', fontsize=14)
        ax.set_ylabel('Intensity (a.u.)', fontsize=14)
        ax.set_title(f'XPS O1s — PC{pc_index+1} Score Variation ({var_ratio:.1%})',
                     fontsize=16, fontweight='bold')

        # PCスコアバー（右上にインジケーター）
        bar_x = 0.95
        bar_y_bottom = 0.25
        bar_height = 0.55
        bar_width = 0.03

        # バーの背景
        ax_bar = fig.add_axes([bar_x - bar_width/2, bar_y_bottom, bar_width, bar_height])
        ax_bar.set_xlim(0, 1)
        ax_bar.set_ylim(score_min, score_max)
        ax_bar.fill_betweenx([score_min, score_max], 0, 1, color='#f0f0f0', edgecolor='black', linewidth=1)

        # 現在のスコア位置
        ax_bar.axhline(y=score_val, color='#e74c3c', linewidth=3)
        ax_bar.axhline(y=0, color='gray', linewidth=0.8, linestyle='--')

        # バーのラベル
        ax_bar.set_xticks([])
        ax_bar.set_ylabel(f'PC{pc_index+1} Score', fontsize=10, fontfamily='Times New Roman')
        ax_bar.tick_params(labelsize=8)
        ax_bar.yaxis.set_label_position('right')
        ax_bar.yaxis.tick_right()

        # 凡例
        ax.legend(loc='upper left', fontsize=11, framealpha=0.9)

        # 枠線
        for spine in ax.spines.values():
            spine.set_linewidth(1)
            spine.set_color('black')

        fig.tight_layout(rect=[0, 0, 0.92, 1])  # バー用の余白

        # フレームをPIL Imageに変換
        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight', facecolor='white')
        buf.seek(0)
        frame = Image.open(buf).copy()
        frames.append(frame)
        buf.close()
        plt.close(fig)

        if (frame_idx + 1) % 20 == 0:
            print(f"  フレーム {frame_idx + 1}/{len(score_values)} 完了")

    # GIF保存
    duration = int(1000 / fps)  # ミリ秒/フレーム
    frames[0].save(
        output_path,
        save_all=True,
        append_images=frames[1:],
        duration=duration,
        loop=0  # 無限ループ
    )

    print(f"  保存完了: {output_path} ({len(frames)} frames, {fps} fps)")


def main():
    """XPS O1s PCA GIFアニメーション生成"""
    print("=" * 60)
    print("XPS O1s PCA スコアスライダー GIFアニメーション生成")
    print("=" * 60)

    # データ読み込み・PCA実行
    manager = PCAAnalysisManager()
    manager.load_database()

    analyzer = XPSAnalyzer(manager.df, 'O1s', normalize_by_max=True,
                           output_dir='results_times_new_roman')
    analyzer.load_and_process_data()
    analyzer.perform_pca()

    # 出力ディレクトリ
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              'results_times_new_roman', 'figures', 'xps_o1s_pca')
    os.makedirs(output_dir, exist_ok=True)

    # PC1, PC2, PC3 それぞれのGIF生成
    for pc_idx in range(3):
        print(f"\n--- PC{pc_idx+1} GIF生成中 ---")
        output_path = os.path.join(output_dir, f'pc{pc_idx+1}_score_variation.gif')
        generate_gif_for_pc(analyzer, pc_idx, output_path, n_frames=41, fps=10)

    print("\n" + "=" * 60)
    print("全GIFアニメーション生成完了！")
    print(f"出力先: {output_dir}/")
    print("  - pc1_score_variation.gif")
    print("  - pc2_score_variation.gif")
    print("  - pc3_score_variation.gif")


if __name__ == '__main__':
    main()
