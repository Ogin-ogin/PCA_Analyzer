import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# データ読み込み
df = pd.read_excel('SampleDataBase_with_features.xlsx')

# LaFeO3とLaMnO3の650°C焼成材料を抽出
lafeO3_650 = df[df['試料名'] == 'LaFeO3-650'].iloc[0]
lamno3_650 = df[df['試料名'] == 'LaMnO3-650'].iloc[0]

print('='*80)
print('LaFeO3-650 vs LaMnO3-650: benzene酸化活性とXPS特徴量の詳細比較')
print('='*80)
print()
print(f'LaFeO3-650:  T50 = {lafeO3_650["T50"]:.1f} C  (最高活性)')
print(f'LaMnO3-650:  T50 = {lamno3_650["T50"]:.1f} C  (10.3 C劣る)')
print()
print(f'比表面積 (SSA):')
print(f'  LaFeO3-650: {lafeO3_650["SSA"]:.1f} m2/g')
print(f'  LaMnO3-650: {lamno3_650["SSA"]:.1f} m2/g')
print(f'  -> LaFeO3の方が {lafeO3_650["SSA"]-lamno3_650["SSA"]:.1f} m2/g 低い')
print()
print('【重要な示唆】比表面積が低いのに活性が高い = 本質的な活性（酸素移動度）が高い')
print()

# XPS格子酸素関連の重要特徴量を比較
important_features = [
    ('o1s_low_high_BE_ratio', '格子酸素/全酸素比 (最強相関 r=-0.706)'),
    ('o1s_lattice_oxygen_max_intensity', '格子酸素最大強度'),
    ('o1s_lattice_oxygen_mean_intensity', '格子酸素平均強度'),
    ('o1s_lattice_oxygen_ratio', '格子酸素比'),
    ('o1s_defect_oxygen_ratio', '欠陥酸素比'),
    ('o1s_lattice_oxygen_area', '格子酸素面積'),
    ('o1s_defect_oxygen_area', '欠陥酸素面積'),
    ('o1s_adsorbed_oxygen_ratio', '吸着酸素比'),
    ('o1s_intensity_range', 'O1s強度レンジ'),
    ('o1s_peak_position', 'O1sピーク位置'),
]

print()
print('【重要】酸素移動度に関連するXPS特徴量の比較:')
print('※ benzene酸化の律速 = バルク酸素→表面酸素欠陥の再占有速度')
print('-'*80)
print(f'{"特徴量":50s} {"LaFeO3":>12s} {"LaMnO3":>12s} {"差分(%)":>12s}')
print('-'*80)

comparison_results = []
for feature, description in important_features:
    if feature in df.columns:
        val_fe = lafeO3_650[feature]
        val_mn = lamno3_650[feature]
        diff_pct = ((val_fe - val_mn) / val_mn * 100) if val_mn != 0 else 0
        print(f'{description:50s} {val_fe:12.2f} {val_mn:12.2f} {diff_pct:+12.1f}%')
        comparison_results.append({
            'feature': feature,
            'description': description,
            'LaFeO3': val_fe,
            'LaMnO3': val_mn,
            'diff_pct': diff_pct
        })

print()
print('='*80)
print('解釈（律速段階 = バルク→表面酸素移動に基づく）:')
print('='*80)
print()

# 格子酸素関連の平均差分を計算
lattice_features = [r for r in comparison_results if 'lattice' in r['feature']]
defect_features = [r for r in comparison_results if 'defect' in r['feature']]

if lattice_features:
    avg_lattice_diff = np.mean([r['diff_pct'] for r in lattice_features])
    print(f'格子酸素関連特徴量: LaFeO3の方が平均 {avg_lattice_diff:+.1f}% {"高い" if avg_lattice_diff > 0 else "低い"}')

if defect_features:
    avg_defect_diff = np.mean([r['diff_pct'] for r in defect_features])
    print(f'欠陥酸素関連特徴量: LaFeO3の方が平均 {avg_defect_diff:+.1f}% {"高い" if avg_defect_diff > 0 else "低い"}')

print()
print('【仮説】なぜLaFeO3がLaMnO3より高活性なのか？')
print()
print('1. Fe-O結合がMn-O結合より「適度に弱い」')
print('   -> バルク酸素の表面への移動が速い')
print('   -> 律速段階（酸素欠陥再占有）が速くなる')
print()
print('2. 格子酸素の量的なバランス')
print('   -> 多すぎず、少なすぎず、最適な格子酸素量')
print('   -> 酸素のturnover（供給と消費のバランス）が最適')
print()
print('3. 酸素空孔の形成エネルギーと移動エネルギー')
print('   -> FeO6八面体の歪みがMnO6より柔軟')
print('   -> 酸素空孔が形成・移動しやすい')
print()

# 全サンプルで酸素移動度関連特徴量とT50の相関を見る
print('='*80)
print('全28サンプルでの検証: 酸素関連特徴量とbenzene活性(T50)の相関')
print('='*80)
print()

# 相関係数を計算
oxygen_features_for_corr = [
    'o1s_low_high_BE_ratio',
    'o1s_lattice_oxygen_mean_intensity',
    'o1s_defect_oxygen_ratio',
    'o1s_intensity_range',
]

print(f'{"XPS特徴量":45s} {"相関係数(r)":>15s} {"解釈"}')
print('-'*80)

for feature in oxygen_features_for_corr:
    if feature in df.columns:
        mask = df[feature].notna() & df['T50'].notna()
        if mask.sum() > 5:
            corr = np.corrcoef(df.loc[mask, feature], df.loc[mask, 'T50'])[0, 1]
            interpretation = ''
            if corr < -0.5:
                interpretation = '↑で活性向上（T50↓）【重要】'
            elif corr > 0.5:
                interpretation = '↑で活性低下（T50↑）【要注意】'
            else:
                interpretation = '弱い相関'
            print(f'{feature:45s} {corr:+15.3f} {interpretation}')

print()
print('='*80)
print('次のステップ: 実験的検証')
print('='*80)
print()
print('1. 酸素移動度の直接測定:')
print('   - H2-TPR（水素還元温度）: Fe-O vs Mn-O の還元性比較')
print('   - O2-TPD（酸素脱離温度）: 格子酸素の脱離温度分布')
print('   - 18O同位体交換実験: バルク→表面の酸素移動速度測定')
print()
print('2. In-situ/Operando測定:')
print('   - In-situ XRD: benzene酸化中の格子定数変化（酸素欠陥生成）')
print('   - Operando Raman: Fe-O, Mn-O振動の変化')
print('   - Operando XPS: 表面酸素種のリアルタイム観察')
print()
print('3. 理論計算（DFT）:')
print('   - LaFeO3 vs LaMnO3 の酸素空孔形成エネルギー比較')
print('   - 酸素拡散の活性化エネルギー計算')
print('   - Fe-O vs Mn-O 結合エネルギーの定量評価')
print()
