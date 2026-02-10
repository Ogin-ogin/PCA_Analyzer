"""
unified_pca_analysis.pyのスライダーイベントをplotly_sliderchangeに修正
"""

def fix_python_file(py_file):
    """Pythonファイル内のJavaScript生成コードを修正"""

    print(f"修正中: {py_file}")

    with open(py_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # 古いコード: plotly_restyleイベント
    old_event_line = "    // plotly_restyleイベントを監視"
    new_event_line = "    // plotly_sliderchangeイベントを監視（method=\"skip\"の場合はこちらを使用）"

    if old_event_line in content:
        content = content.replace(old_event_line, new_event_line)

        # plotly_restyle → plotly_sliderchange
        old_event_handler = "    plotDiv.on('plotly_restyle', function(updates) {{"
        new_event_handler = "    plotDiv.on('plotly_sliderchange', function(event) {{"

        content = content.replace(old_event_handler, new_event_handler)

        # イベントハンドラの中身も修正
        old_log = "        console.log('plotly_restyle event detected', updates);"
        new_log = "        console.log('plotly_sliderchange event detected', event);"

        content = content.replace(old_log, new_log)

        # スライダー値取得のロジックを簡略化
        old_logic = """        // 現在のスライダー値を取得
        if (plotDiv.layout && plotDiv.layout.sliders) {{
            let newPCValues = [0, 0, 0];
            for (let i = 0; i < Math.min(3, plotDiv.layout.sliders.length); i++) {{
                const slider = plotDiv.layout.sliders[i];
                const activeStep = slider.active || 0;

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
                }}
            }}

            // 現在のPC値が変更された場合のみ更新
            if (JSON.stringify(currentPCValues) !== JSON.stringify(newPCValues)) {{
                currentPCValues = newPCValues;
                console.log('Current PC values updated:', currentPCValues);

                // 再構成を実行し、グラフを更新
                const reconstructed = reconstructSpectrum(...currentPCValues);
                setTimeout(function() {{
                    Plotly.restyle(plotDiv, {{
                        'y': [reconstructed]
                    }}, [pcaData.reconstructedTraceIndex]);
                    console.log('Plot updated with correct reconstruction');
                }}, 100);
            }}
        }}"""

        new_logic = """        // イベントからスライダー情報を取得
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
        }}"""

        content = content.replace(old_logic, new_logic)

        with open(py_file, 'w', encoding='utf-8') as f:
            f.write(content)

        print("  [OK] スライダーイベントをplotly_sliderchangeに修正")
        return True
    else:
        print("  [!] 該当コードが見つかりません")
        return False


def regenerate_all_dashboards():
    """全PCAダッシュボードを再生成"""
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
    print("Pythonファイルのスライダーイベント生成コードを修正")
    print("="*80)
    print()

    # unified_pca_analysis.pyを修正
    if fix_python_file('unified_pca_analysis.py'):
        print("\n[OK] unified_pca_analysis.py修正完了")

        # 再生成
        user_input = input("\n全PCAダッシュボードを再生成しますか？ (y/n): ")
        if user_input.lower() == 'y':
            regenerate_all_dashboards()
            print("\n" + "="*80)
            print("完了！スライダーが正しく動作するようになりました。")
            print("="*80)
        else:
            print("\nPythonファイルのみ修正しました。")
    else:
        print("\n修正失敗。")
