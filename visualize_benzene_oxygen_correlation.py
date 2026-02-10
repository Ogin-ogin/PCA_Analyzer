import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')  # バックエンド設定

# 日本語フォント設定
matplotlib.rcParams['font.sans-serif'] = ['MS Gothic', 'Yu Gothic', 'Meiryo']
matplotlib.rcParams['axes.unicode_minus'] = False

# データ読み込み
df = pd.read_excel('SampleDataBase_with_features.xlsx')

# 有効なデータのみ抽出
valid_data = df[df['T50'].notna()].copy()

print(f'有効サンプル数: {len(valid_data)}')
print()

# 重要な酸素関連特徴量
key_features = {
    'o1s_low_high_BE_ratio': '格子酸素/全酸素比 (r=-0.706)',
    'o1s_lattice_oxygen_mean_intensity': '格子酸素平均強度 (r=-0.653)',
    'o1s_defect_oxygen_ratio': '欠陥酸素比 (r=+0.672)',
    'o1s_intensity_range': 'O1s強度レンジ (r=-0.515)',
}

# 4つの散布図を作成
fig, axes = plt.subplots(2, 2, figsize=(14, 12))
fig.suptitle('Benzene酸化活性(T50) vs XPS酸素特徴量の相関', fontsize=16, fontweight='bold')

for idx, (feature, label) in enumerate(key_features.items()):
    row = idx // 2
    col = idx % 2
    ax = axes[row, col]

    # データ抽出
    mask = valid_data[feature].notna()
    x = valid_data.loc[mask, feature].values
    y = valid_data.loc[mask, 'T50'].values
    samples = valid_data.loc[mask, '試料名'].values

    # 相関係数計算
    corr = np.corrcoef(x, y)[0, 1]

    # 散布図
    ax.scatter(x, y, s=100, alpha=0.6, edgecolors='black', linewidths=1.5)

    # LaFeO3-650とLaMnO3-650をハイライト
    for sample_name in samples:
        if 'LaFeO3-650' in sample_name:
            sample_data = valid_data[valid_data['試料名'] == sample_name]
            ax.scatter(sample_data[feature], sample_data['T50'],
                      s=300, c='red', marker='*', edgecolors='black',
                      linewidths=2, label='LaFeO3-650 (最高活性)', zorder=5)
        elif 'LaMnO3-650' in sample_name:
            sample_data = valid_data[valid_data['試料名'] == sample_name]
            ax.scatter(sample_data[feature], sample_data['T50'],
                      s=300, c='blue', marker='s', edgecolors='black',
                      linewidths=2, label='LaMnO3-650', zorder=5)

    # 回帰直線
    z = np.polyfit(x, y, 1)
    p = np.poly1d(z)
    x_line = np.linspace(x.min(), x.max(), 100)
    ax.plot(x_line, p(x_line), "r--", alpha=0.8, linewidth=2, label=f'回帰直線 (r={corr:.3f})')

    # ラベルと凡例
    ax.set_xlabel(label, fontsize=11, fontweight='bold')
    ax.set_ylabel('T50 (benzene 50%転化温度) [C]', fontsize=11, fontweight='bold')
    ax.set_title(f'{label}\n相関係数 r = {corr:+.3f}', fontsize=12)
    ax.grid(True, alpha=0.3)
    ax.legend(loc='best', fontsize=9)

    # 相関の解釈を追加
    if corr < -0.5:
        interp = '強い負の相関: 値が高いほど活性向上（T50低下）'
        color = 'green'
    elif corr > 0.5:
        interp = '強い正の相関: 値が高いほど活性低下（T50上昇）'
        color = 'red'
    else:
        interp = '弱い相関'
        color = 'gray'

    ax.text(0.05, 0.95, interp, transform=ax.transAxes,
            fontsize=9, verticalalignment='top',
            bbox=dict(boxstyle='round', facecolor=color, alpha=0.3))

plt.tight_layout()
plt.savefig('benzene_oxygen_correlation.png', dpi=150, bbox_inches='tight')
print('[OK] グラフ保存: benzene_oxygen_correlation.png')
print()

# 焼成温度別の分析
print('='*80)
print('焼成温度別の分析: 酸素移動度への影響')
print('='*80)
print()

# 650C, 850C, 1000Cでの平均値
for temp in [650, 850, 1000]:
    temp_samples = valid_data[valid_data['試料名'].str.contains(f'-{temp}|_{temp}', na=False, regex=True)]
    if len(temp_samples) > 0:
        print(f'{temp} C焼成 (n={len(temp_samples)}):')
        print(f'  T50平均: {temp_samples["T50"].mean():.1f} C')

        # 格子酸素/全酸素比の平均
        if 'o1s_low_high_BE_ratio' in temp_samples.columns:
            ratio_mean = temp_samples['o1s_low_high_BE_ratio'].mean()
            print(f'  格子酸素/全酸素比 平均: {ratio_mean:.3f}')

        # 欠陥酸素比の平均
        if 'o1s_defect_oxygen_ratio' in temp_samples.columns:
            defect_mean = temp_samples['o1s_defect_oxygen_ratio'].mean()
            print(f'  欠陥酸素比 平均: {defect_mean:.3f}')
        print()

print('='*80)
print('解釈:')
print('='*80)
print()
print('1. 低温焼成（650C）の優位性:')
print('   - 格子酸素の移動度が高く維持される')
print('   - 酸素欠陥の形成・移動が容易')
print('   -> 律速段階（バルク→表面酸素移動）が速い')
print()
print('2. 高温焼成（850C, 1000C）の劣化:')
print('   - 格子が強固に固定される')
print('   - 酸素移動度が低下')
print('   -> benzene酸化活性が低下')
print()

# LaFeO3系の優位性を材料ファミリー別に分析
print('='*80)
print('材料ファミリー別のbenzene酸化活性（650C焼成のみ）')
print('='*80)
print()

families = {
    'LaFeO3系': valid_data[valid_data['試料名'].str.contains('LaFeO3.*650', na=False, regex=True)],
    'LaMnO3系': valid_data[valid_data['試料名'].str.contains('LaMnO3.*650', na=False, regex=True)],
    'LaCoO3系': valid_data[valid_data['試料名'].str.contains('LaCoO3.*650', na=False, regex=True)],
    'Sr添加LaMnO3': valid_data[valid_data['試料名'].str.contains('La.*Sr.*MnO3.*650', na=False, regex=True)],
}

for family_name, family_data in families.items():
    if len(family_data) > 0:
        print(f'{family_name} (n={len(family_data)}):')
        print(f'  T50平均: {family_data["T50"].mean():.1f} C')
        print(f'  T50範囲: {family_data["T50"].min():.1f} - {family_data["T50"].max():.1f} C')
        print()

print('='*80)
print('【重大発見の再確認】')
print('='*80)
print()
print('従来の常識: LaMnO3 > LaCoO3 > LaFeO3')
print('本研究結果: LaFeO3 > LaMnO3 (低温焼成条件下)')
print()
print('原因（仮説）:')
print('  Fe-O結合 < Mn-O結合 （結合エネルギー）')
print('  -> Fe系の方が酸素移動度が高い')
print('  -> 律速段階（バルク→表面）が速い')
print('  -> benzene酸化活性が高い')
print()
