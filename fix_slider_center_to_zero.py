"""
PCAダッシュボードのスライダー中心を0に修正
主成分スコアは平均0、分散1に標準化されているため、スライダーの中心は0であるべき
"""
from pathlib import Path
import re


def fix_slider_center(py_file):
    """unified_pca_analysis.pyのスライダー範囲計算を修正"""

    print(f"修正中: {py_file}")

    with open(py_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # 問題のコード: pc_center = (pc_data_min + pc_data_max) / 2
    old_pattern = r'(\s+)pc_center = \(pc_data_min \+ pc_data_max\) / 2'
    new_code = r'\1pc_center = 0.0  # 主成分スコアは平均0に標準化されているため'

    if re.search(old_pattern, content):
        content_new = re.sub(old_pattern, new_code, content)

        # 変更を保存
        with open(py_file, 'w', encoding='utf-8') as f:
            f.write(content_new)

        print(f"  [OK] pc_center を 0.0 に修正")
        return True
    else:
        print(f"  [!] 該当コードが見つかりません")
        return False


def regenerate_all_dashboards():
    """修正後、全PCAダッシュボードを再生成"""
    import subprocess

    print("\n" + "="*80)
    print("全PCAダッシュボードを再生成中...")
    print("="*80)

    # 既存のダッシュボード生成スクリプトを実行
    scripts = [
        'unified_pca_analysis.py',  # XRD
    ]

    for script in scripts:
        if Path(script).exists():
            print(f"\n実行中: {script}")
            result = subprocess.run(['python', script],
                                   capture_output=True,
                                   text=True,
                                   encoding='utf-8',
                                   errors='replace')
            if result.returncode == 0:
                print(f"  [OK] 成功")
            else:
                print(f"  [ERROR] エラー: {result.stderr}")

    # XPS PCAダッシュボードも再生成
    xps_scripts = [
        'generate_xps_feature_pca.py',
    ]

    for script in xps_scripts:
        if Path(script).exists():
            print(f"\n実行中: {script}")
            result = subprocess.run(['python', script],
                                   capture_output=True,
                                   text=True,
                                   encoding='utf-8',
                                   errors='replace')
            if result.returncode == 0:
                print(f"  [OK] 成功")
            else:
                print(f"  [ERROR] エラー: {result.stderr}")


if __name__ == '__main__':
    print("="*80)
    print("PCAスライダー中心を0に修正")
    print("="*80)
    print()

    # unified_pca_analysis.pyを修正
    if fix_slider_center('unified_pca_analysis.py'):
        print("\n修正完了！")

        # generate_xps_feature_pca.pyも同様に修正
        if Path('generate_xps_feature_pca.py').exists():
            if fix_slider_center('generate_xps_feature_pca.py'):
                print("  [OK] generate_xps_feature_pca.pyも修正")

        # ダッシュボードを再生成
        user_input = input("\n全PCAダッシュボードを再生成しますか？ (y/n): ")
        if user_input.lower() == 'y':
            regenerate_all_dashboards()
            print("\n" + "="*80)
            print("完了！すべてのHTMLダッシュボードのスライダー中心が0になりました。")
            print("="*80)
        else:
            print("\nスクリプトのみ修正しました。再生成は手動で行ってください。")
    else:
        print("\n修正失敗。コードパターンを確認してください。")
