"""
XPS特徴量の説明表をExcelで作成
"""
import pandas as pd

def create_feature_explanation_table():
    """XPS特徴量の説明表を作成"""

    # Wide特徴量の説明
    wide_features = []

    # 1. 全体統計量
    wide_features.extend([
        {
            'カテゴリ': '全体統計量',
            '特徴量名': 'wide_total_intensity_mean',
            '計算方法': 'np.mean(I)',
            '物理化学的意味': 'スペクトル全体の平均強度。全体的な光電子放出強度を反映',
            '単位': 'counts',
            'スペクトル領域': 'Wide全体(-5~35 eV)',
        },
        {
            'カテゴリ': '全体統計量',
            '特徴量名': 'wide_total_intensity_std',
            '計算方法': 'np.std(I)',
            '物理化学的意味': 'スペクトル強度のばらつき。ピークの鋭さや多様性を反映',
            '単位': 'counts',
            'スペクトル領域': 'Wide全体',
        },
        {
            'カテゴリ': '全体統計量',
            '特徴量名': 'wide_total_intensity_cv',
            '計算方法': 'std / mean (変動係数)',
            '物理化学的意味': '相対的なスペクトル変動。正規化された不均一性指標',
            '単位': '無次元',
            'スペクトル領域': 'Wide全体',
        },
        {
            'カテゴリ': '全体統計量',
            '特徴量名': 'wide_total_area',
            '計算方法': 'np.trapezoid(I, BE)',
            '物理化学的意味': 'スペクトル全面積。全光電子放出量の総量',
            '単位': 'counts·eV',
            'スペクトル領域': 'Wide全体',
        },
    ])

    # 2. 元素領域別特徴量
    element_regions = [
        ('Mn_2p3', '640-645 eV', 'Mn 2p3/2', 'マンガンの価数・配位状態'),
        ('Co_2p3', '778-783 eV', 'Co 2p3/2', 'コバルトの価数・配位状態'),
        ('Ni_2p3', '852-857 eV', 'Ni 2p3/2', 'ニッケルの価数・配位状態'),
        ('La_3d5', '833-838 eV', 'La 3d5/2', 'ランタンの存在量・化学状態'),
        ('Sr_3d', '132-136 eV', 'Sr 3d', 'ストロンチウムのドープ量'),
        ('O_1s', '528-534 eV', 'O 1s', '酸素の全体量・化学状態'),
        ('C_1s', '284-290 eV', 'C 1s', '炭素汚染の程度'),
        ('valence', '-2~15 eV', '価電子帯', '電子構造・金属性・バンドギャップ'),
        ('low_BE', '-5~10 eV', '低BE領域', 'フェルミ準位付近の電子状態'),
        ('mid_BE', '10-20 eV', '中間BE領域', 'O 2p由来の電子状態'),
    ]

    for prefix, be_range, element, meaning in element_regions:
        wide_features.extend([
            {
                'カテゴリ': f'{element}領域',
                '特徴量名': f'wide_{prefix}_area',
                '計算方法': f'np.trapezoid(I[mask], BE[mask])',
                '物理化学的意味': f'{meaning} - 総量指標',
                '単位': 'counts·eV',
                'スペクトル領域': be_range,
            },
            {
                'カテゴリ': f'{element}領域',
                '特徴量名': f'wide_{prefix}_max',
                '計算方法': 'np.max(I[mask])',
                '物理化学的意味': f'{meaning} - ピーク強度',
                '単位': 'counts',
                'スペクトル領域': be_range,
            },
            {
                'カテゴリ': f'{element}領域',
                '特徴量名': f'wide_{prefix}_mean',
                '計算方法': 'np.mean(I[mask])',
                '物理化学的意味': f'{meaning} - 平均強度',
                '単位': 'counts',
                'スペクトル領域': be_range,
            },
            {
                'カテゴリ': f'{element}領域',
                '特徴量名': f'wide_{prefix}_std',
                '計算方法': 'np.std(I[mask])',
                '物理化学的意味': f'{meaning} - 強度分散（複雑さ）',
                '単位': 'counts',
                'スペクトル領域': be_range,
            },
            {
                'カテゴリ': f'{element}領域',
                '特徴量名': f'wide_{prefix}_peak_BE',
                '計算方法': 'BE[argmax(I[mask])]',
                '物理化学的意味': f'{meaning} - 化学シフト・価数推定',
                '単位': 'eV',
                'スペクトル領域': be_range,
            },
            {
                'カテゴリ': f'{element}領域',
                '特徴量名': f'wide_{prefix}_n_peaks',
                '計算方法': 'signal.find_peaks()',
                '物理化学的意味': f'{meaning} - 化学状態の多様性',
                '単位': '個',
                'スペクトル領域': be_range,
            },
        ])

    # 3. 比率特徴量
    wide_features.extend([
        {
            'カテゴリ': '比率特徴量',
            '特徴量名': 'wide_metal_oxygen_ratio',
            '計算方法': '(Mn+Co+Ni+La面積) / O1s面積',
            '物理化学的意味': '金属/酸素比。酸素空孔の指標、酸素欠損量',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
        {
            'カテゴリ': '比率特徴量',
            '特徴量名': 'wide_Mn_fraction',
            '計算方法': 'Mn面積 / (Mn+Co+Ni)面積',
            '物理化学的意味': '遷移金属中のMn比率。組成比の指標',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
        {
            'カテゴリ': '比率特徴量',
            '特徴量名': 'wide_Co_fraction',
            '計算方法': 'Co面積 / (Mn+Co+Ni)面積',
            '物理化学的意味': '遷移金属中のCo比率。組成比の指標',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
        {
            'カテゴリ': '比率特徴量',
            '特徴量名': 'wide_Ni_fraction',
            '計算方法': 'Ni面積 / (Mn+Co+Ni)面積',
            '物理化学的意味': '遷移金属中のNi比率。組成比の指標',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
        {
            'カテゴリ': '比率特徴量',
            '特徴量名': 'wide_carbon_contamination',
            '計算方法': 'C1s面積 / 全面積',
            '物理化学的意味': '表面炭素汚染度。大気暴露の影響',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
        {
            'カテゴリ': '比率特徴量',
            '特徴量名': 'wide_O_1s_ratio',
            '計算方法': 'O1s面積 / 全面積',
            '物理化学的意味': '酸素の相対量。酸素化度の指標',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
        {
            'カテゴリ': '比率特徴量',
            '特徴量名': 'wide_C_1s_ratio',
            '計算方法': 'C1s面積 / 全面積',
            '物理化学的意味': '炭素の相対量（汚染指標）',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
        {
            'カテゴリ': '比率特徴量',
            '特徴量名': 'wide_Mn_2p3_ratio',
            '計算方法': 'Mn2p3面積 / 全面積',
            '物理化学的意味': 'Mnの相対量',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
        {
            'カテゴリ': '比率特徴量',
            '特徴量名': 'wide_La_3d5_ratio',
            '計算方法': 'La3d5面積 / 全面積',
            '物理化学的意味': 'Laの相対量',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
        {
            'カテゴリ': '比率特徴量',
            '特徴量名': 'wide_valence_ratio',
            '計算方法': '価電子帯面積 / 全面積',
            '物理化学的意味': '価電子帯の相対強度。金属性の指標',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
    ])

    # 4. 価電子帯特徴量
    wide_features.extend([
        {
            'カテゴリ': '価電子帯',
            '特徴量名': 'wide_fermi_edge_intensity',
            '計算方法': 'np.mean(I[BE=-1~1eV])',
            '物理化学的意味': 'フェルミ準位での状態密度。金属性・導電性の指標',
            '単位': 'counts',
            'スペクトル領域': '-1~1 eV',
        },
        {
            'カテゴリ': '価電子帯',
            '特徴量名': 'wide_valence_centroid',
            '計算方法': 'Σ(BE×I) / ΣI',
            '物理化学的意味': '価電子帯重心位置。d軌道とO 2p軌道の混成度',
            '単位': 'eV',
            'スペクトル領域': '-2~15 eV',
        },
    ])

    # 5. スペクトル形状
    wide_features.extend([
        {
            'カテゴリ': 'スペクトル形状',
            '特徴量名': 'wide_total_n_peaks',
            '計算方法': 'signal.find_peaks(prominence)',
            '物理化学的意味': '全ピーク数。化学状態の複雑さ・多様性',
            '単位': '個',
            'スペクトル領域': 'Wide全体',
        },
        {
            'カテゴリ': 'スペクトル形状',
            '特徴量名': 'wide_max_gradient',
            '計算方法': 'max(abs(np.gradient(I)))',
            '物理化学的意味': '最大傾き。最も急峻なピークの鋭さ',
            '単位': 'counts/eV',
            'スペクトル領域': 'Wide全体',
        },
        {
            'カテゴリ': 'スペクトル形状',
            '特徴量名': 'wide_mean_abs_gradient',
            '計算方法': 'mean(abs(np.gradient(I)))',
            '物理化学的意味': '平均傾き。全体的なスペクトルの複雑さ',
            '単位': 'counts/eV',
            'スペクトル領域': 'Wide全体',
        },
    ])

    # O1s特徴量の説明
    o1s_features = []

    # 1. 基本統計量
    o1s_features.extend([
        {
            'カテゴリ': '基本統計量',
            '特徴量名': 'o1s_intensity_mean',
            '計算方法': 'np.mean(I)',
            '物理化学的意味': 'O1sスペクトルの平均強度。酸素の総量',
            '単位': 'counts',
            'スペクトル領域': 'O1s全体(524-544 eV)',
        },
        {
            'カテゴリ': '基本統計量',
            '特徴量名': 'o1s_intensity_max',
            '計算方法': 'np.max(I)',
            '物理化学的意味': 'O1sピーク最大強度。主要酸素種の量',
            '単位': 'counts',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': '基本統計量',
            '特徴量名': 'o1s_intensity_min',
            '計算方法': 'np.min(I)',
            '物理化学的意味': '最小強度。バックグラウンドレベル',
            '単位': 'counts',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': '基本統計量',
            '特徴量名': 'o1s_intensity_std',
            '計算方法': 'np.std(I)',
            '物理化学的意味': '強度ばらつき。酸素種の多様性',
            '単位': 'counts',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': '基本統計量',
            '特徴量名': 'o1s_intensity_range',
            '計算方法': 'max(I) - min(I)',
            '物理化学的意味': '強度レンジ。S/N比の指標',
            '単位': 'counts',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': '基本統計量',
            '特徴量名': 'o1s_intensity_cv',
            '計算方法': 'std / mean',
            '物理化学的意味': '相対的変動。正規化された不均一性',
            '単位': '無次元',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': '基本統計量',
            '特徴量名': 'o1s_total_area',
            '計算方法': 'np.trapezoid(I, BE)',
            '物理化学的意味': 'O1s全面積。酸素の全存在量',
            '単位': 'counts·eV',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': '基本統計量',
            '特徴量名': 'o1s_peak_position',
            '計算方法': 'BE[argmax(I)]',
            '物理化学的意味': 'O1sピーク位置。主要酸素種の化学状態',
            '単位': 'eV',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': '基本統計量',
            '特徴量名': 'o1s_BE_range',
            '計算方法': 'max(BE) - min(BE)',
            '物理化学的意味': '測定BE範囲',
            '単位': 'eV',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': '基本統計量',
            '特徴量名': 'o1s_BE_center',
            '計算方法': 'np.mean(BE)',
            '物理化学的意味': '測定BE中心',
            '単位': 'eV',
            'スペクトル領域': 'O1s全体',
        },
    ])

    # 2. 酸素種別領域
    oxygen_regions = [
        ('lattice_oxygen', '528-530 eV', '格子酸素（O2-）', '金属-酸素結合、触媒活性サイト'),
        ('defect_oxygen', '530-532 eV', '欠陥酸素（O-）', '酸素空孔周辺、酸化還元活性'),
        ('adsorbed_oxygen', '532-534 eV', '吸着酸素（OH-, H2O）', '表面吸着種、触媒反応中間体'),
        ('low_BE', '528-531 eV', '低BE酸素', '金属結合性の強い酸素'),
        ('high_BE', '531-534 eV', '高BE酸素', '金属結合性の弱い酸素'),
    ]

    for prefix, be_range, oxygen_type, meaning in oxygen_regions:
        o1s_features.extend([
            {
                'カテゴリ': f'{oxygen_type}',
                '特徴量名': f'o1s_{prefix}_area',
                '計算方法': f'np.trapezoid(I[{be_range}], BE)',
                '物理化学的意味': f'{meaning} - 存在量',
                '単位': 'counts·eV',
                'スペクトル領域': be_range,
            },
            {
                'カテゴリ': f'{oxygen_type}',
                '特徴量名': f'o1s_{prefix}_max_intensity',
                '計算方法': f'np.max(I[{be_range}])',
                '物理化学的意味': f'{meaning} - ピーク強度',
                '単位': 'counts',
                'スペクトル領域': be_range,
            },
            {
                'カテゴリ': f'{oxygen_type}',
                '特徴量名': f'o1s_{prefix}_mean_intensity',
                '計算方法': f'np.mean(I[{be_range}])',
                '物理化学的意味': f'{meaning} - 平均強度',
                '単位': 'counts',
                'スペクトル領域': be_range,
            },
        ])

    # 3. 面積比
    o1s_features.extend([
        {
            'カテゴリ': '面積比',
            '特徴量名': 'o1s_lattice_oxygen_ratio',
            '計算方法': '格子酸素面積 / 全面積',
            '物理化学的意味': '格子酸素の割合。結晶性・触媒活性の指標',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
        {
            'カテゴリ': '面積比',
            '特徴量名': 'o1s_defect_oxygen_ratio',
            '計算方法': '欠陥酸素面積 / 全面積',
            '物理化学的意味': '酸素欠陥の割合。酸素空孔量・酸化還元活性',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
        {
            'カテゴリ': '面積比',
            '特徴量名': 'o1s_adsorbed_oxygen_ratio',
            '計算方法': '吸着酸素面積 / 全面積',
            '物理化学的意味': '表面吸着種の割合。表面水酸基・水の量',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
        {
            'カテゴリ': '面積比',
            '特徴量名': 'o1s_low_high_BE_ratio',
            '計算方法': '低BE面積 / 高BE面積',
            '物理化学的意味': '格子酸素/吸着酸素比。表面状態の指標',
            '単位': '無次元',
            'スペクトル領域': '複合',
        },
    ])

    # 4. スペクトル形状
    o1s_features.extend([
        {
            'カテゴリ': 'スペクトル形状',
            '特徴量名': 'o1s_asymmetry',
            '計算方法': '(右面積-左面積)/(右面積+左面積)',
            '物理化学的意味': 'ピーク非対称性。電子構造の非対称性・配位環境',
            '単位': '無次元',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': 'スペクトル形状',
            '特徴量名': 'o1s_FWHM',
            '計算方法': '半値全幅',
            '物理化学的意味': 'ピーク幅。化学状態の均一性（狭い=均一）',
            '単位': 'eV',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': 'スペクトル形状',
            '特徴量名': 'o1s_centroid',
            '計算方法': 'Σ(BE×I) / ΣI',
            '物理化学的意味': 'スペクトル重心。平均化学シフト',
            '単位': 'eV',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': 'スペクトル形状',
            '特徴量名': 'o1s_skewness',
            '計算方法': 'Σ((BE-重心)³×I)/(ΣI×σ³)',
            '物理化学的意味': '歪度。ピーク分布の非対称性（正=右裾広がり）',
            '単位': '無次元',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': 'スペクトル形状',
            '特徴量名': 'o1s_kurtosis',
            '計算方法': 'Σ((BE-重心)⁴×I)/(ΣI×σ⁴) - 3',
            '物理化学的意味': '尖度。ピーク分布の尖り具合（正=尖る）',
            '単位': '無次元',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': 'スペクトル形状',
            '特徴量名': 'o1s_max_gradient',
            '計算方法': 'max(abs(dI/dBE))',
            '物理化学的意味': '最大勾配。ピークの鋭さ',
            '単位': 'counts/eV',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': 'スペクトル形状',
            '特徴量名': 'o1s_mean_abs_gradient',
            '計算方法': 'mean(abs(dI/dBE))',
            '物理化学的意味': '平均勾配。全体的な複雑さ',
            '単位': 'counts/eV',
            'スペクトル領域': 'O1s全体',
        },
        {
            'カテゴリ': 'スペクトル形状',
            '特徴量名': 'o1s_max_curvature',
            '計算方法': 'max(abs(d²I/dBE²))',
            '物理化学的意味': '最大曲率。ピークの急峻さ',
            '単位': 'counts/eV²',
            'スペクトル領域': 'O1s全体',
        },
    ])

    # DataFrameに変換
    df_wide = pd.DataFrame(wide_features)
    df_o1s = pd.DataFrame(o1s_features)

    # Excel書き込み
    with pd.ExcelWriter('XPS特徴量説明表.xlsx', engine='openpyxl') as writer:
        df_wide.to_excel(writer, sheet_name='Wide特徴量', index=False)
        df_o1s.to_excel(writer, sheet_name='O1s特徴量', index=False)

        # 列幅調整
        for sheet_name in ['Wide特徴量', 'O1s特徴量']:
            worksheet = writer.sheets[sheet_name]
            worksheet.column_dimensions['A'].width = 15
            worksheet.column_dimensions['B'].width = 35
            worksheet.column_dimensions['C'].width = 35
            worksheet.column_dimensions['D'].width = 60
            worksheet.column_dimensions['E'].width = 15
            worksheet.column_dimensions['F'].width = 25

    print(f"Excel作成完了: XPS特徴量説明表.xlsx")
    print(f"Wide特徴量: {len(wide_features)} 個")
    print(f"O1s特徴量: {len(o1s_features)} 個")


if __name__ == "__main__":
    create_feature_explanation_table()
