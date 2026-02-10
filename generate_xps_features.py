"""
XPS特徴量を自動生成してSampleDataBase.xlsmに記録
Wide/O1sスペクトルから大量の特徴量を抽出し、L列以降に追加
"""

import pandas as pd
import numpy as np
from pathlib import Path
from scipy import signal
import warnings
warnings.filterwarnings('ignore')


class XPSFeatureGenerator:
    """XPS特徴量自動生成クラス"""

    def __init__(self, database_file='SampleDataBase.xlsm'):
        self.database_file = Path(database_file)
        self.df = None

    def load_database(self):
        """SampleDataBase読み込み"""
        print("=== SampleDataBase読み込み ===")
        self.df = pd.read_excel(self.database_file)
        print(f"読み込み: {len(self.df)} サンプル")
        print(f"既存列数: {len(self.df.columns)}")

    def extract_all_features(self):
        """全サンプルのXPS特徴量を抽出"""
        print("\n=== XPS特徴量抽出開始 ===")

        # 特徴量を格納する辞書（各試料名をキーとする）
        wide_features_dict = {}
        o1s_features_dict = {}

        for idx, row in self.df.iterrows():
            sample_name = row['試料名']
            print(f"\n[{idx+1}/{len(self.df)}] {sample_name}")

            # Wide特徴量抽出
            wide_features = self._extract_wide_for_sample(row)
            if wide_features:
                wide_features_dict[sample_name] = wide_features
                print(f"  Wide: {len(wide_features)} 特徴量抽出")
            else:
                print(f"  Wide: スキップ")

            # O1s特徴量抽出
            o1s_features = self._extract_o1s_for_sample(row)
            if o1s_features:
                o1s_features_dict[sample_name] = o1s_features
                print(f"  O1s: {len(o1s_features)} 特徴量抽出")
            else:
                print(f"  O1s: スキップ")

        # DataFrameに変換して元のデータベースに結合
        self._merge_features_to_database(wide_features_dict, o1s_features_dict)

    def _extract_wide_for_sample(self, row):
        """1サンプルのWide特徴量抽出"""
        if pd.isna(row['xpsデータファイルパス（Wide）']): #xpsデータ列がNaNの場合
            return None

        file_path = Path(row['xpsデータファイルパス（Wide）']) #ファイルパスをPathオブジェクトに変換
        if not file_path.exists():
            return None

        try: #例外処理開始
            df_xps = pd.read_csv(file_path)
            BE = df_xps.iloc[:, 0].values
            I = df_xps.iloc[:, 1].values

            valid_mask = ~(np.isnan(BE) | np.isnan(I))
            BE = BE[valid_mask]
            I = I[valid_mask]

            if len(BE) < 10 or not (-10 < np.mean(BE) < 40):
                return None

            features = self._extract_wide_spectrum_features(BE, I)
            # プレフィックスを追加
            return {f'wide_{k}': v for k, v in features.items()}

        except Exception as e:
            print(f"    エラー: {e}")
            return None

    def _extract_o1s_for_sample(self, row):
        """1サンプルのO1s特徴量抽出"""
        if pd.isna(row['xpsデータファイルパス（O1s）']):
            return None

        file_path = Path(row['xpsデータファイルパス（O1s）'])
        if not file_path.exists():
            return None

        try:
            df_xps = pd.read_csv(file_path)
            BE = df_xps.iloc[:, 0].values
            I = df_xps.iloc[:, 1].values

            valid_mask = ~(np.isnan(BE) | np.isnan(I))
            BE = BE[valid_mask]
            I = I[valid_mask]

            if len(BE) < 10 or not (520 < np.mean(BE) < 550):
                return None

            features = self._extract_o1s_spectrum_features(BE, I)
            # プレフィックスを追加
            return {f'o1s_{k}': v for k, v in features.items()}

        except Exception as e:
            print(f"    エラー: {e}")
            return None

    def _extract_wide_spectrum_features(self, BE, I):
        """Wideスペクトルから特徴量抽出"""
        features = {
            'total_intensity_mean': np.mean(I),
            'total_intensity_std': np.std(I), #標準偏差
            'total_intensity_cv': np.std(I) / np.mean(I) if np.mean(I) > 0 else 0, #変動係数（Coefficient of Variation, CV）
            'total_area': np.trapezoid(I, BE),
        }

        # 主要元素領域
        element_regions = {
            'Mn_2p3': (640, 645),
            'Co_2p3': (778, 783),
            'Ni_2p3': (852, 857),
            'La_3d5': (833, 838),
            'Sr_3d': (132, 136),
            'O_1s': (528, 534),
            'C_1s': (284, 290),
            'valence': (-2, 15),
            'low_BE': (-5, 10),
            'mid_BE': (10, 20),
        }

        for region_name, (BE_min, BE_max) in element_regions.items(): #各元素領域ごとにループ
            mask = (BE >= BE_min) & (BE <= BE_max) #指定されたBE範囲内のマスクを作成

            if np.sum(mask) > 5: #マスク内に十分なデータ点がある場合
                region_I = I[mask] 
                region_BE = BE[mask]

                features[f'{region_name}_area'] = np.trapezoid(region_I, region_BE)
                features[f'{region_name}_max'] = np.max(region_I)
                features[f'{region_name}_mean'] = np.mean(region_I)
                features[f'{region_name}_std'] = np.std(region_I)
                features[f'{region_name}_peak_BE'] = region_BE[np.argmax(region_I)]

                peaks, _ = signal.find_peaks(region_I, prominence=np.max(region_I)*0.1) #ピーク検出
                features[f'{region_name}_n_peaks'] = len(peaks)
            else:
                features[f'{region_name}_area'] = 0
                features[f'{region_name}_max'] = 0
                features[f'{region_name}_mean'] = 0
                features[f'{region_name}_std'] = 0
                features[f'{region_name}_peak_BE'] = 0
                features[f'{region_name}_n_peaks'] = 0

        # 相対比
        total_area = features['total_area']
        if abs(total_area) > 1e-10:
            metal_area = features['Mn_2p3_area'] + features['Co_2p3_area'] + features['Ni_2p3_area'] + features['La_3d5_area']
            o1s_area = features['O_1s_area']
            features['metal_oxygen_ratio'] = metal_area / o1s_area if abs(o1s_area) > 1e-10 else 0

            tm_total = features['Mn_2p3_area'] + features['Co_2p3_area'] + features['Ni_2p3_area']
            if abs(tm_total) > 1e-10:
                features['Mn_fraction'] = features['Mn_2p3_area'] / tm_total
                features['Co_fraction'] = features['Co_2p3_area'] / tm_total
                features['Ni_fraction'] = features['Ni_2p3_area'] / tm_total
            else:
                features['Mn_fraction'] = 0
                features['Co_fraction'] = 0
                features['Ni_fraction'] = 0

            features['carbon_contamination'] = features['C_1s_area'] / total_area

            for region in ['O_1s', 'C_1s', 'Mn_2p3', 'La_3d5', 'valence']:
                features[f'{region}_ratio'] = features[f'{region}_area'] / total_area
        else:
            features['metal_oxygen_ratio'] = 0
            features['Mn_fraction'] = 0
            features['Co_fraction'] = 0
            features['Ni_fraction'] = 0
            features['carbon_contamination'] = 0

        # 価電子帯特徴
        valence_mask = (BE >= -2) & (BE <= 15)
        if np.sum(valence_mask) > 5:
            valence_I = I[valence_mask]
            valence_BE = BE[valence_mask]

            fermi_mask = (BE >= -1) & (BE <= 1)
            if np.sum(fermi_mask) > 0:
                features['fermi_edge_intensity'] = np.mean(I[fermi_mask])
            else:
                features['fermi_edge_intensity'] = 0

            if np.sum(valence_I) > 0:
                features['valence_centroid'] = np.sum(valence_BE * valence_I) / np.sum(valence_I)
            else:
                features['valence_centroid'] = 0
        else:
            features['fermi_edge_intensity'] = 0
            features['valence_centroid'] = 0

        # スペクトル形状
        all_peaks, _ = signal.find_peaks(I, prominence=np.max(I)*0.05)
        features['total_n_peaks'] = len(all_peaks)

        dI = np.gradient(I)
        features['max_gradient'] = np.max(np.abs(dI))
        features['mean_abs_gradient'] = np.mean(np.abs(dI))

        return features

    def _extract_o1s_spectrum_features(self, BE, I):
        """O1sスペクトルから特徴量抽出"""
        features = {
            'intensity_mean': np.mean(I),
            'intensity_max': np.max(I),
            'intensity_min': np.min(I),
            'intensity_std': np.std(I),
            'intensity_range': np.max(I) - np.min(I),
            'intensity_cv': np.std(I) / np.mean(I) if np.mean(I) > 0 else 0,
            'total_area': np.trapezoid(I, BE),
            'peak_position': BE[np.argmax(I)],
            'BE_range': np.max(BE) - np.min(BE),
            'BE_center': np.mean(BE),
        }

        # O1s領域別特徴
        regions = {
            'lattice_oxygen': (528, 530),
            'defect_oxygen': (530, 532),
            'adsorbed_oxygen': (532, 534),
            'low_BE': (528, 531),
            'high_BE': (531, 534),
        }

        for region_name, (BE_min, BE_max) in regions.items():
            mask = (BE >= BE_min) & (BE <= BE_max)
            if np.sum(mask) > 0:
                region_I = I[mask]
                region_BE = BE[mask]

                features[f'{region_name}_area'] = np.trapezoid(region_I, region_BE)
                features[f'{region_name}_max_intensity'] = np.max(region_I)
                features[f'{region_name}_mean_intensity'] = np.mean(region_I)
            else:
                features[f'{region_name}_area'] = 0
                features[f'{region_name}_max_intensity'] = 0
                features[f'{region_name}_mean_intensity'] = 0

        # 面積比
        total = features['total_area']
        if abs(total) > 1e-10:
            features['lattice_oxygen_ratio'] = features['lattice_oxygen_area'] / total
            features['defect_oxygen_ratio'] = features['defect_oxygen_area'] / total
            features['adsorbed_oxygen_ratio'] = features['adsorbed_oxygen_area'] / total
            high_be = features['high_BE_area']
            features['low_high_BE_ratio'] = features['low_BE_area'] / high_be if abs(high_be) > 1e-10 else 0
        else:
            features['lattice_oxygen_ratio'] = 0
            features['defect_oxygen_ratio'] = 0
            features['adsorbed_oxygen_ratio'] = 0
            features['low_high_BE_ratio'] = 0

        # スペクトル形状
        peak_idx = np.argmax(I)
        if peak_idx > 0 and peak_idx < len(I) - 1:
            left_area = np.trapezoid(I[:peak_idx], BE[:peak_idx])
            right_area = np.trapezoid(I[peak_idx:], BE[peak_idx:])
            features['asymmetry'] = (right_area - left_area) / (right_area + left_area) if (right_area + left_area) > 0 else 0
        else:
            features['asymmetry'] = 0

        # FWHM
        half_max = np.max(I) / 2
        above_half = I > half_max
        if np.sum(above_half) > 1:
            fwhm_indices = np.where(above_half)[0]
            features['FWHM'] = BE[fwhm_indices[-1]] - BE[fwhm_indices[0]]
        else:
            features['FWHM'] = 0

        # 重心
        features['centroid'] = np.sum(BE * I) / np.sum(I) if np.sum(I) > 0 else 0

        # 歪度・尖度
        features['skewness'] = self._calculate_skewness(BE, I)
        features['kurtosis'] = self._calculate_kurtosis(BE, I)

        # 微分
        dI = np.gradient(I)
        features['max_gradient'] = np.max(np.abs(dI))
        features['mean_abs_gradient'] = np.mean(np.abs(dI))

        d2I = np.gradient(dI)
        features['max_curvature'] = np.max(np.abs(d2I))

        return features

    def _calculate_skewness(self, x, y):
        """歪度計算"""
        centroid = np.sum(x * y) / np.sum(y) if np.sum(y) > 0 else 0
        variance = np.sum(((x - centroid) ** 2) * y) / np.sum(y) if np.sum(y) > 0 else 0
        std = np.sqrt(variance)
        if std > 0:
            skew = np.sum(((x - centroid) ** 3) * y) / (np.sum(y) * (std ** 3))
            return skew
        return 0

    def _calculate_kurtosis(self, x, y):
        """尖度計算"""
        centroid = np.sum(x * y) / np.sum(y) if np.sum(y) > 0 else 0
        variance = np.sum(((x - centroid) ** 2) * y) / np.sum(y) if np.sum(y) > 0 else 0
        std = np.sqrt(variance)
        if std > 0:
            kurt = np.sum(((x - centroid) ** 4) * y) / (np.sum(y) * (std ** 4))
            return kurt - 3
        return 0

    def _merge_features_to_database(self, wide_features_dict, o1s_features_dict):
        """特徴量をデータベースに結合してL列以降に追加"""
        print("\n=== 特徴量をSampleDataBaseに結合 ===")

        # Wide特徴量DataFrame作成
        wide_df = pd.DataFrame.from_dict(wide_features_dict, orient='index')
        wide_df.index.name = '試料名'
        wide_df = wide_df.reset_index()

        # O1s特徴量DataFrame作成
        o1s_df = pd.DataFrame.from_dict(o1s_features_dict, orient='index')
        o1s_df.index.name = '試料名'
        o1s_df = o1s_df.reset_index()

        # 元のデータベースに結合
        self.df = self.df.merge(wide_df, on='試料名', how='left')
        self.df = self.df.merge(o1s_df, on='試料名', how='left')

        print(f"結合後の列数: {len(self.df.columns)}")
        print(f"Wide特徴量: {len(wide_df.columns)-1} 列")
        print(f"O1s特徴量: {len(o1s_df.columns)-1} 列")

    def save_database(self, output_file='SampleDataBase_with_features.xlsx'):
        """特徴量を追加したデータベースを保存"""
        print(f"\n=== 保存: {output_file} ===")
        self.df.to_excel(output_file, index=False)
        print("保存完了！")


def main():
    """メイン実行"""
    print("="*70)
    print("XPS特徴量自動生成システム")
    print("="*70)

    generator = XPSFeatureGenerator()
    generator.load_database()
    generator.extract_all_features()
    generator.save_database('SampleDataBase_with_features.xlsx')

    print("\n" + "="*70)
    print("特徴量生成完了！")
    print("次のステップ: これらの特徴量でPCA解析を実行")
    print("="*70)


if __name__ == "__main__":
    main()
