# XPS Analysis Project (Benzene Oxidation Catalysts)

This project performs Principal Component Analysis (PCA) and correlation analysis on X-ray Photoelectron Spectroscopy (XPS) and X-ray Diffraction (XRD) data for catalyst materials used in benzene oxidation.

## ⚠️ Critical Research Context

**Target Reaction:** Benzene Oxidation (C₆H₆ + 7.5O₂ → 6CO₂ + 3H₂O)
> [!IMPORTANT]
> This is **NOT** CO oxidation or Toluene oxidation. The target is specifically Benzene (VOC) removal.

**Key Finding:**
Contrary to conventional wisdom, **LaFeO3 (calcined at 650°C)** shows higher activity (lower T50) than LaMnO3 for this specific reaction.
- **LaFeO3-650°C**: T50 = 256.4°C
- **LaMnO3-650°C**: T50 = 266.7°C

## 📂 Project Structure

```
.
├── README.md                      # This file
├── requirements.txt               # Python dependencies
├── SampleDataBase.xlsm            # Master database (Sample metadata, file paths, T50 scores)
├── SampleDataBase_with_features.xlsx # Database with auto-extracted XPS features
├── unified_pca_analysis.py        # Main script for standard PCA (XRD, Wide, O1s)
├── generate_all_pca_dashboards.py # Generates all interactive dashboards with sliders
├── generate_xps_features.py       # Extracts 116 features from XPS spectra
├── generate_xps_feature_pca.py    # PCA based on extracted features
├── ml_benzene_prediction.py       # Machine Learning model for T50 prediction
├── xps_data_raw/                  # Raw XPS CSV files
└── xrd_data_processed/            # Processed XRD CSV files
```

## 🚀 Quick Start

### 1. Installation

Ensure you have Python 3.8+ installed.

```bash
pip install -r requirements.txt
```

### 2. Run the Analysis

To generate all interactive dashboards (XRD, XPS Wide, XPS O1s), run:

```bash
python generate_all_pca_dashboards.py
```

This will create:
- `xrd_pca_dashboard.html`
- `xps_wide_pca_dashboard.html`
- `xps_o1s_pca_dashboard.html`

Open these HTML files in your browser to interact with the data.

### 3. Feature extraction & ML Prediction

To extract new features from raw data and run the prediction model:

```bash
# Extract features from raw CSVs
python generate_xps_features.py

# Run Feature-based PCA
python generate_xps_feature_pca.py

# Run ML prediction model (Random Forest)
python ml_benzene_prediction.py
```

## 📊 Dashboard Features

- **2D/3D Score Plots**: Visualize sample distribution based on spectral features.
- **Interactive Sliders**: Adjust PC1/PC2/PC3 values to see how they reconstruct the spectral shape.
- **T50 Coloring**: Samples are colored by their T50 (Light-off temperature).
  - **Blue**: Low T50 (High Activity)
  - **Red**: High T50 (Low Activity)

## 📝 Data Requirements

The `SampleDataBase.xlsm` file must contain:
1.  **Sample Name**: Unique identifier.
2.  **T50**: Activity metric (Target variable).
3.  **File Paths**: Relative or absolute paths to `xps_data_raw` or `xrd_data_processed` files.

## 📧 Contact

For questions regarding this research code, please contact the maintainer.
