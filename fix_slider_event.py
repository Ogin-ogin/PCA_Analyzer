"""
PCAスライダーイベントを修正
plotly_restyle → plotly_sliderchange に変更
"""

def fix_slider_event(html_file):
    """スライダーイベントをplotly_sliderchangeに修正"""

    print(f"修正中: {html_file}")

    with open(html_file, 'r', encoding='utf-8') as f:
        content = f.read()

    # 古い実装: plotly_restyleイベントを監視
    old_implementation = """    // plotly_restyleイベントを監視
    plotDiv.on('plotly_restyle', function(updates) {
        console.log('plotly_restyle event detected', updates);

        // 現在のスライダー値を取得
        if (plotDiv.layout && plotDiv.layout.sliders) {
            let newPCValues = [0, 0, 0];
            for (let i = 0; i < Math.min(3, plotDiv.layout.sliders.length); i++) {
                const slider = plotDiv.layout.sliders[i];
                const activeStep = slider.active || 0;

                // ステップラベルから直接PC値を取得（より正確）
                if (slider.steps && slider.steps[activeStep]) {
                    const pcValue = parseFloat(slider.steps[activeStep].label);
                    newPCValues[i] = pcValue;
                    console.log(`PC${i+1} slider at step ${activeStep}: ${pcValue}`);
                } else {
                    // フォールバック: 範囲から計算
                    const range = pcaData.pcRanges[i];
                    const pcValue = range[0] + (range[1] - range[0]) * activeStep / (pcaData.nSteps - 1);
                    newPCValues[i] = pcValue;
                }
            }

            // 現在のPC値が変更された場合のみ更新
            if (JSON.stringify(currentPCValues) !== JSON.stringify(newPCValues)) {
                currentPCValues = newPCValues;
                console.log('Current PC values updated:', currentPCValues);

                // 再構成を実行し、グラフを更新
                const reconstructed = reconstructSpectrum(...currentPCValues);
                setTimeout(function() {
                    Plotly.restyle(plotDiv, {
                        'y': [reconstructed]
                    }, [pcaData.reconstructedTraceIndex]);
                    console.log('Plot updated with correct reconstruction');
                }, 100);
            }
        }
    });"""

    # 新しい実装: plotly_sliderchangeイベントを監視
    new_implementation = """    // plotly_sliderchangeイベントを監視（method="skip"の場合はこちらを使用）
    plotDiv.on('plotly_sliderchange', function(event) {
        console.log('plotly_sliderchange event detected', event);

        // イベントからスライダー情報を取得
        if (event && event.step) {
            // どのスライダーが変更されたかを特定
            let sliderIndex = -1;
            if (plotDiv.layout && plotDiv.layout.sliders) {
                for (let i = 0; i < plotDiv.layout.sliders.length; i++) {
                    if (plotDiv.layout.sliders[i].active !== undefined) {
                        // 現在のスライダーの値を取得
                        const activeStep = plotDiv.layout.sliders[i].active;
                        const slider = plotDiv.layout.sliders[i];

                        if (slider.steps && slider.steps[activeStep]) {
                            const pcValue = parseFloat(slider.steps[activeStep].label);
                            currentPCValues[i] = pcValue;
                            console.log(`PC${i+1} slider updated to step ${activeStep}: ${pcValue}`);
                        }
                    }
                }
            }

            console.log('Current PC values updated:', currentPCValues);

            // 再構成を実行し、グラフを更新
            const reconstructed = reconstructSpectrum(...currentPCValues);
            Plotly.restyle(plotDiv, {
                'y': [reconstructed]
            }, [pcaData.reconstructedTraceIndex]);
            console.log('Plot updated with correct reconstruction');
        }
    });"""

    if old_implementation in content:
        content_new = content.replace(old_implementation, new_implementation)

        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(content_new)

        print("  [OK] スライダーイベントをplotly_sliderchangeに修正")
        return True
    else:
        print("  [!] 該当コードが見つかりません")
        # デバッグ用：古いコードの一部を検索
        if "plotly_restyle" in content:
            print("  [INFO] plotly_restyleは見つかりましたが、完全一致しませんでした")
        return False


if __name__ == '__main__':
    from pathlib import Path

    print("="*80)
    print("PCAスライダーイベントを修正（plotly_sliderchangeに変更）")
    print("="*80)
    print()

    # 全PCAダッシュボードHTMLファイルを修正
    html_files = [
        'xrd_pca_dashboard.html',
        'xps_wide_pca_dashboard.html',
        'xps_o1s_pca_dashboard.html',
        'xps_feature_pca_dashboard.html',
    ]

    success_count = 0
    for html_file in html_files:
        if Path(html_file).exists():
            if fix_slider_event(html_file):
                success_count += 1
        else:
            print(f"[SKIP] {html_file} が見つかりません")

    print()
    print("="*80)
    print(f"完了！ {success_count}個のHTMLファイルを修正しました。")
    print("="*80)
