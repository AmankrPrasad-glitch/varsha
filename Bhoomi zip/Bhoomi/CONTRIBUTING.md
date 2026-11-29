# Contributing to BHOOMI
## Guidelines for Geospatial & Full-Stack Developers

Thank you for contributing to **BHOOMI**. This guide outlines standard development workflows, architectural rules, code formatting, and verification procedures.

---

## 1. Core Principles

1. **Scientific Honesty**: Always demarcate purely topographical inundation sensitivity from hydrodynamic flood forecasting (which incorporates precipitation and discharge models).
2. **Raw Tile Immutability**: Never modify or overwrite files in `data/raw/srtm/downloaded_tiles/`. Raw tiles must remain pristine for reproducibility tests.
3. **Zero Secret Leakage**: Never commit API keys, personal credentials, passwords, or absolute local system paths.
4. **Backward Compatibility**: Ensure that all standard endpoints (`/health`, `/terrain/point`, `/terrain/batch`, `/simulation/grid`, `/terrain/local-isolation`, `/terrain/transect`) remain stable.

---

## 2. Local Development Workflow

### 2.1 Setting Up the Virtual Environment
```bash
# Clone the repository
git clone https://github.com/your-org/bhoomi.git
cd bhoomi

# Set up Python 3.12 virtual environment
python -m venv venv

# Activate (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate (Linux / macOS)
source venv/bin/activate

# Install required dependencies
pip install -r requirements.txt
```

### 2.2 Launching the Development Server
```bash
# Via npm
npm run dev

# Or directly via Python
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000 --reload --reload-dir src
```

---

## 3. Running Automated Tests

All changes must pass the full 32-test automated verification suite before submitting a pull request:

```bash
# Run all tests with verbose output
npm test

# Or via pytest directly
pytest tests/ -v
```

### Test Suite Structure:
- `tests/test_outputs.py`: Verifies raster dimensions, NoData preservation, CRS alignment, and deliverables.
- `tests/test_api.py`: Tests all 10 REST endpoints, query parameters, bounds clamping, and error responses.
- `tests/test_dem_validator.py`: Unit tests for DEM sanity, CRS validation, and outlier detection.
- `tests/test_dem_preprocessor.py`: Unit tests for multi-tile mosaic and NoData handling.
- `tests/test_metadata_generator.py`: Verifies JSON metadata generation and schema compliance.

---

## 4. Coding Standards

- **Python**: Follow PEP 8 guidelines. Use type annotations (`typing.Dict`, `typing.List`, `Optional`, `Union`) across all analytical functions.
- **Frontend**: Clean vanilla JavaScript (ES6+), Leaflet 1.9+, and responsive CSS. Always ensure `map.invalidateSize()` is invoked when toggling viewport layouts.
- **Documentation**: All public functions and endpoints must include clear docstrings specifying inputs, outputs, units of measure (e.g. meters AMSL, degrees slope), and potential exceptions.

---

## 5. Pull Request Process

1. Create a feature branch: `git checkout -b feature/your-feature-name`.
2. Implement your changes and add corresponding unit/integration tests in `tests/`.
3. Verify that `pytest tests/ -v` passes with **0 failures**.
4. Check that no temporary files (`__pycache__`, `.pytest_cache`, `.DS_Store`) are staged.
5. Submit a pull request with a clear description of the enhancement or bug fix.
