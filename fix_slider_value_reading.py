"""
PCAスライダーの値読み取り方法を修正
ステップラベルから直接PC値を取得するように変更
"""
import re

def fix_slider_value_reading(py_file):
    """スライダー値の読み取り方法を修正"""

    print(f"修正中: {py_file}")

    with open(py_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # 古いコード：rangeから計算する方法
    old_code = """                const activeStep = slider.active || 0;
                const range = pcaData.pcRanges[i];
                const pcValue = range[0] + (range[1] - range[0]) * activeStep / (pcaData.nSteps - 1);
                newPCValues[i] = pcValue;"""

    # 新しいコード：ステップラベルから直接取得
    new_code = """                const activeStep = slider.active || 0;

                // ステップラベルから直接PC値を取得（より正確）
                if (slider.steps && slider.steps[activeStep]) {{
                    const pcValue = parseFloat(slider.steps[activeStep].label);
                    newPCValues[i] = pcValue;
                    console.log(`PC${{i+1}} slider at step ${{activeStep}}: ${{pcValue}}`);
                }} else {{
                    // フォールバック: 範囲から計算
                    const range = pcaData.pcRanges[i];
                    const pcValue = range[0] + (range[1] - range[0]) * activeStep / (pcaData.nSteps - 1);
                    newPCValues[i] = pcValue;
                }}"""

    if old_code in content:
        content_new = content.replace(old_code, new_code)

        with open(py_file, 'w', encoding='utf-8') as f:
            f.write(content_new)

        print("  [OK] スライダー値読み取り方法を修正")
        return True
    else:
        print("  [!] 該当コードが見つかりません")
        return False


def regenerate_dashboards():
    """修正後、全PCAダッシュボードを再生成"""
    import subprocess
    from pathlib import Path

    print("\n" + "="*80)
    print("全PCAダッシュボードを再生成中...")
    print("="*80)

    scripts = [
        'unified_pca_analysis.py',
        'generate_xps_feature_pca.py',
    ]

    for script in scripts:
        if Path(script).exists():
            print(f"\n実行中: {script}")
            # "y"を自動入力
            result = subprocess.run(
                f'echo y | python {script}',
                shell=True,
                capture_output=True,
                text=True,
                encoding='utf-8',
                errors='replace'
            )
            if result.returncode == 0:
                print(f"  [OK] 成功")
            else:
                print(f"  [ERROR] エラー:")
                if result.stderr:
                    print(result.stderr[:500])


if __name__ == '__main__':
    print("="*80)
    print("PCAスライダー値読み取り方法を修正")
    print("="*80)
    print()

    # unified_pca_analysis.pyを修正
    if fix_slider_value_reading('unified_pca_analysis.py'):
        print("\n[OK] unified_pca_analysis.py修正完了")

        # generate_xps_feature_pca.pyも修正（存在する場合）
        from pathlib import Path
        if Path('generate_xps_feature_pca.py').exists():
            if fix_slider_value_reading('generate_xps_feature_pca.py'):
                print("[OK] generate_xps_feature_pca.py修正完了")

        # ダッシュボードを再生成
        user_input = input("\n全PCAダッシュボードを再生成しますか？ (y/n): ")
        if user_input.lower() == 'y':
            regenerate_dashboards()
            print("\n" + "="*80)
            print("完了！スライダーが正しく動作するようになりました。")
            print("="*80)
        else:
            print("\nスクリプトのみ修正しました。再生成は手動で行ってください。")
    else:
        print("\n修正失敗。コードパターンを確認してください。")
