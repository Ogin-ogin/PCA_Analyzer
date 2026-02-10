"""
xps_visual_correlation_report.htmlに計算式列を追加
"""
from bs4 import BeautifulSoup
import re

# 計算式の辞書を定義
WIDE_FORMULAS = {
    'total_intensity_mean': 'mean(I)',
    'total_intensity_std': 'std(I)',
    'total_intensity_cv': 'std(I) / mean(I)',
    'total_area': '∫I dBE (全範囲)',
    'Mn_2p3_area': '∫I dBE (640-645 eV)',
    'Mn_2p3_max': 'max(I) in 640-645 eV',
    'Mn_2p3_mean': 'mean(I) in 640-645 eV',
    'Mn_2p3_std': 'std(I) in 640-645 eV',
    'Mn_2p3_peak_BE': 'BE[argmax(I)] in 640-645 eV',
    'Mn_2p3_n_peaks': 'count(peaks) in 640-645 eV',
    'Co_2p3_area': '∫I dBE (778-783 eV)',
    'Co_2p3_max': 'max(I) in 778-783 eV',
    'Co_2p3_mean': 'mean(I) in 778-783 eV',
    'Co_2p3_std': 'std(I) in 778-783 eV',
    'Co_2p3_peak_BE': 'BE[argmax(I)] in 778-783 eV',
    'Co_2p3_n_peaks': 'count(peaks) in 778-783 eV',
    'Ni_2p3_area': '∫I dBE (852-857 eV)',
    'Ni_2p3_max': 'max(I) in 852-857 eV',
    'Ni_2p3_mean': 'mean(I) in 852-857 eV',
    'Ni_2p3_std': 'std(I) in 852-857 eV',
    'Ni_2p3_peak_BE': 'BE[argmax(I)] in 852-857 eV',
    'Ni_2p3_n_peaks': 'count(peaks) in 852-857 eV',
    'La_3d5_area': '∫I dBE (833-838 eV)',
    'La_3d5_max': 'max(I) in 833-838 eV',
    'La_3d5_mean': 'mean(I) in 833-838 eV',
    'La_3d5_std': 'std(I) in 833-838 eV',
    'La_3d5_peak_BE': 'BE[argmax(I)] in 833-838 eV',
    'La_3d5_n_peaks': 'count(peaks) in 833-838 eV',
    'La_3d5_ratio': 'La_3d5_area / total_area',
    'Sr_3d_area': '∫I dBE (132-136 eV)',
    'Sr_3d_max': 'max(I) in 132-136 eV',
    'Sr_3d_mean': 'mean(I) in 132-136 eV',
    'Sr_3d_std': 'std(I) in 132-136 eV',
    'Sr_3d_peak_BE': 'BE[argmax(I)] in 132-136 eV',
    'Sr_3d_n_peaks': 'count(peaks) in 132-136 eV',
    'O_1s_area': '∫I dBE (528-534 eV)',
    'O_1s_max': 'max(I) in 528-534 eV',
    'O_1s_mean': 'mean(I) in 528-534 eV',
    'O_1s_std': 'std(I) in 528-534 eV',
    'O_1s_peak_BE': 'BE[argmax(I)] in 528-534 eV',
    'O_1s_n_peaks': 'count(peaks) in 528-534 eV',
    'O_1s_ratio': 'O_1s_area / total_area',
    'C_1s_area': '∫I dBE (284-290 eV)',
    'C_1s_max': 'max(I) in 284-290 eV',
    'C_1s_mean': 'mean(I) in 284-290 eV',
    'C_1s_std': 'std(I) in 284-290 eV',
    'C_1s_peak_BE': 'BE[argmax(I)] in 284-290 eV',
    'C_1s_n_peaks': 'count(peaks) in 284-290 eV',
    'C_1s_ratio': 'C_1s_area / total_area',
    'valence_area': '∫I dBE (-2 to 15 eV)',
    'valence_max': 'max(I) in -2 to 15 eV',
    'valence_mean': 'mean(I) in -2 to 15 eV',
    'valence_std': 'std(I) in -2 to 15 eV',
    'valence_peak_BE': 'BE[argmax(I)] in -2 to 15 eV',
    'valence_n_peaks': 'count(peaks) in -2 to 15 eV',
    'valence_ratio': 'valence_area / total_area',
    'low_BE_area': '∫I dBE (-5 to 10 eV)',
    'low_BE_max': 'max(I) in -5 to 10 eV',
    'low_BE_mean': 'mean(I) in -5 to 10 eV',
    'low_BE_std': 'std(I) in -5 to 10 eV',
    'low_BE_peak_BE': 'BE[argmax(I)] in -5 to 10 eV',
    'low_BE_n_peaks': 'count(peaks) in -5 to 10 eV',
    'mid_BE_area': '∫I dBE (10-20 eV)',
    'mid_BE_max': 'max(I) in 10-20 eV',
    'mid_BE_mean': 'mean(I) in 10-20 eV',
    'mid_BE_std': 'std(I) in 10-20 eV',
    'mid_BE_peak_BE': 'BE[argmax(I)] in 10-20 eV',
    'mid_BE_n_peaks': 'count(peaks) in 10-20 eV',
    'metal_oxygen_ratio': '(Mn + Co + Ni + La) / O_1s',
    'Mn_fraction': 'Mn_2p3_area / (Mn + Co + Ni)',
    'Co_fraction': 'Co_2p3_area / (Mn + Co + Ni)',
    'Ni_fraction': 'Ni_2p3_area / (Mn + Co + Ni)',
    'carbon_contamination': 'C_1s_area / total_area',
    'fermi_edge_intensity': 'mean(I) in -1 to 1 eV',
    'valence_centroid': 'Σ(BE × I) / Σ(I) in valence',
    'total_n_peaks': 'count(all peaks)',
    'max_gradient': 'max(|dI/dBE|)',
    'mean_abs_gradient': 'mean(|dI/dBE|)',
}

O1S_FORMULAS = {
    'intensity_mean': 'mean(I)',
    'intensity_max': 'max(I)',
    'intensity_min': 'min(I)',
    'intensity_std': 'std(I)',
    'intensity_range': 'max(I) - min(I)',
    'intensity_cv': 'std(I) / mean(I)',
    'total_area': '∫I dBE (全範囲)',
    'peak_position': 'BE[argmax(I)]',
    'BE_range': 'max(BE) - min(BE)',
    'BE_center': 'mean(BE)',
    'lattice_oxygen_area': '∫I dBE (528-530 eV)',
    'lattice_oxygen_max_intensity': 'max(I) in 528-530 eV',
    'lattice_oxygen_mean_intensity': 'mean(I) in 528-530 eV',
    'lattice_oxygen_ratio': 'lattice_area / total_area',
    'defect_oxygen_area': '∫I dBE (530-532 eV)',
    'defect_oxygen_max_intensity': 'max(I) in 530-532 eV',
    'defect_oxygen_mean_intensity': 'mean(I) in 530-532 eV',
    'defect_oxygen_ratio': 'defect_area / total_area',
    'adsorbed_oxygen_area': '∫I dBE (532-534 eV)',
    'adsorbed_oxygen_max_intensity': 'max(I) in 532-534 eV',
    'adsorbed_oxygen_mean_intensity': 'mean(I) in 532-534 eV',
    'adsorbed_oxygen_ratio': 'adsorbed_area / total_area',
    'low_BE_area': '∫I dBE (528-531 eV)',
    'low_BE_max_intensity': 'max(I) in 528-531 eV',
    'low_BE_mean_intensity': 'mean(I) in 528-531 eV',
    'high_BE_area': '∫I dBE (531-534 eV)',
    'high_BE_max_intensity': 'max(I) in 531-534 eV',
    'high_BE_mean_intensity': 'mean(I) in 531-534 eV',
    'low_high_BE_ratio': 'low_BE_area / high_BE_area',
    'asymmetry': '(right - left) / (right + left)',
    'FWHM': 'BE_width at I = I_max/2',
    'centroid': 'Σ(BE × I) / Σ(I)',
    'skewness': '歪度 (scipy.stats)',
    'kurtosis': '尖度 (scipy.stats)',
    'max_gradient': 'max(|dI/dBE|)',
    'mean_abs_gradient': 'mean(|dI/dBE|)',
}

def add_formula_column_to_html(input_file, output_file):
    """HTMLファイルに計算式列を追加"""

    with open(input_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    soup = BeautifulSoup(html_content, 'html.parser')

    # Wide特徴量テーブルを処理
    tables = soup.find_all('table', class_='feature-table')

    if len(tables) >= 1:
        # Wide特徴量テーブル（1つ目）
        wide_table = tables[0]
        process_table(wide_table, WIDE_FORMULAS, 'wide_')

    if len(tables) >= 2:
        # O1s特徴量テーブル（2つ目）
        o1s_table = tables[1]
        process_table(o1s_table, O1S_FORMULAS, 'o1s_')

    # 更新されたHTMLを保存
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(str(soup))

    print(f'[OK] 計算式列を追加したHTMLを保存: {output_file}')

def process_table(table, formula_dict, prefix):
    """テーブルに計算式列を追加"""

    # ヘッダー行を見つけて「計算式」列を追加
    thead = table.find('thead')
    if thead:
        header_row = thead.find('tr')
        if header_row:
            # 「相関係数」の前に「計算式」を挿入
            ths = header_row.find_all('th')
            if len(ths) >= 3:
                # 新しいth要素を作成
                new_th = soup.new_tag('th')
                new_th.string = '計算式'
                # 「相関係数」列の前に挿入（最後のthの前）
                ths[-1].insert_before(new_th)

    # ボディ行を処理
    tbody = table.find('tbody')
    if tbody:
        for row in tbody.find_all('tr'):
            tds = row.find_all('td')
            if len(tds) >= 1:
                # 特徴量名を取得（<code>タグ内）
                code_tag = tds[0].find('code')
                if code_tag:
                    feature_name = code_tag.get_text().strip()

                    # 計算式を取得
                    formula = formula_dict.get(feature_name, '―')

                    # 新しいtd要素を作成
                    new_td = soup.new_tag('td')
                    new_td['style'] = 'font-family: monospace; font-size: 0.9em; color: #555;'
                    new_td.string = formula

                    # 最後のtd（相関係数）の前に挿入
                    tds[-1].insert_before(new_td)

# 実行
if __name__ == '__main__':
    input_file = 'xps_visual_correlation_report.html'
    output_file = 'xps_visual_correlation_report.html'

    # BeautifulSoupのインスタンスを作成（グローバル変数として使用）
    with open(input_file, 'r', encoding='utf-8') as f:
        html_content = f.read()

    soup = BeautifulSoup(html_content, 'html.parser')

    # Wide特徴量テーブルを処理
    tables = soup.find_all('table', class_='feature-table')

    if len(tables) >= 1:
        wide_table = tables[0]
        process_table(wide_table, WIDE_FORMULAS, 'wide_')
        print(f'[OK] Wide特徴量テーブルに計算式列を追加')

    if len(tables) >= 2:
        o1s_table = tables[1]
        process_table(o1s_table, O1S_FORMULAS, 'o1s_')
        print(f'[OK] O1s特徴量テーブルに計算式列を追加')

    # 更新されたHTMLを保存
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(str(soup))

    print(f'\n[完了] 計算式列を追加: {output_file}')
