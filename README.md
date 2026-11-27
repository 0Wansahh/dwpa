# DWPA — DWan Project Analyzer

DWPA (DWan Project Analyzer) is a CLI tool that helps developers analyze
project structure, whether legacy or new. DWPA reports the folder tree,
programming languages, dependencies, code metrics, and common issues.

> **Bahasa Indonesia:** Lihat panduan lengkap di bagian [Panduan (Bahasa Indonesia)](#panduan-bahasa-indonesia) di bawah.

---

## English Guide

### Overview

DWPA analyzes a project folder and reports:

| Feature | Description |
|---------|-------------|
| **Tree / Structure** | Recursive visualization of the project folder tree |
| **Languages** | Detect programming languages by file extension |
| **Dependencies** | Scan dependency manifest files (requirements.txt, package.json, etc.) |
| **Metrics** | Lines of code (LOC), language distribution, files per extension |
| **Issues** | Detect TODO comments, print statements, and complex files |
| **Report** | Aggregate all engines into one output |
| **Analyze** | Run all engines at once, ending with "Full analysis complete" |

### Installation

#### Requirements

- Python 3.10 or newer
- PyInstaller (optional, only for building the standalone binary)

#### Option 1: Run from source (recommended for developers)

```bash
git clone <repo-url> dwpa
cd dwpa

pip install -e .

python -m dwpa_cli --help
```

#### Option 2: Build a standalone binary (for distribution)

```bash
pip install pyinstaller
cd dwpa_cli
pip install pyinstaller
pyinstaller --name "dwpa" --onefile __main__.py

# Binary output:
# dwpa_cli/dist/dwpa
```

```bash
./dwpa_cli/dist/dwpa --help
```

### Setup

To install DWPA as a global command:

```bash
# After pip install -e .
cat <<'EOF'> /usr/local/bin/dwpa
#!/usr/bin/python
<<<<<<< HEAD
import runpy
runpy.run_module("dwpa_cli", run_name="__main__")
EOF
=======

import runpy

runpy.run_module("dwpa_cli", run_name="__main__")
EOF

>>>>>>> bc48819 (edit README.md)
chmod +x /usr/local/bin/dwpa
```
```bash
# Or copy the built binary
cp dwpa_cli/dist/dwpa /usr/local/bin/dwpa
chmod +x /usr/local/bin/dwpa

# Verify
dwpa --help
```

### Usage

#### Subcommands

```
dwpa scan <path>         # Show folder tree
dwpa languages <path>    # Detect languages used
dwpa structure <path>    # Project structure (alias for scan)
dwpa dependencies <path> # Analyze dependencies
dwpa metrics <path>      # Show code metrics
dwpa issues <path>       # Scan common issues
dwpa analyze <path>      # Run all engines (full analysis)
dwpa report              # Generate aggregate report
dwpa config              # Show/edit configuration
```

#### Report Formats

The `report` and `analyze` commands support three output formats:

```
dwpa report <path> --format text   # Plain text (default)
dwpa report <path> --format json   # Structured JSON
dwpa report <path> --format html   # HTML page
dwpa report <path> -f json -o report.json   # Save to file
```

| Format | Description |
|--------|-------------|
| `text` | Plain-text output for the terminal (default) |
| `json` | Structured data `{"report_type", "schema_version", "engines": {...}}` |
| `html` | HTML page with summary cards and per-engine sections |

#### Configuration

The `config` command manages persistent settings (stored in `~/.config/dwpa/config.json`):

```
dwpa config                      # Show current config
dwpa config --set KEY VALUE      # Set a value (e.g. --set output.format json)
dwpa config --get KEY            # Get a single value
dwpa config --path               # Show config file path
dwpa config --reset              # Reset to defaults
```

Available keys:

| Key | Default | Description |
|-----|---------|-------------|
| `output.format` | `text` | Default format for `report`/`analyze` (`text`, `json`, `html`) |
| `output.color` | `false` | Color output (reserved) |
| `scan.exclude` | list of VCS/cache | Directories skipped during scan |
| `issues.max_lines` | `500` | File size threshold for the "complex" flag |

Example:

```bash
dwpa config --set output.format json   # All reports default to JSON
dwpa config --set issues.max_lines 800 # Files >800 LOC are "complex"
```

#### Examples

```bash
# Analyze a Python project
dwpa analyze /path/to/your/project

# Only detect dependencies
dwpa dependencies /path/to/your/project

# View LOC metrics
dwpa metrics /path/to/your/project

# Scan issues (TODO, print statements)
dwpa issues /path/to/your/project

# Run with no path argument (defaults to current directory)
dwpa analyze
```

#### Output

All commands produce structured plain-text output. The `analyze` command
aggregates every engine and ends with **"Full analysis complete"**.

### Architecture

DWPA uses a **plugin-based** architecture:

```
dwpa/
├── dwpa_core/
│   ├── engine_base.py      # BaseEngine ABC + register()
│   ├── report_formats.py   # Report renderers: text, json, html
│   └── config.py           # Persistent config (JSON, dot-notation keys)
├── dwpa_plugins/
│   ├── structure.py        # StructureEngine
│   ├── languages.py        # LanguagesEngine
│   ├── dependencies.py     # DependenciesEngine
│   ├── metrics.py          # MetricsEngine
│   ├── issues.py           # IssuesEngine
│   └── __init__.py
├── dwpa_cli/
│   └── __main__.py         # CLI entry point + subcommands
├── tests/
│   └── unit/
│       └── test_engines.py
└── docs/
    └── developer/
```

Each engine is a separate file subclassing `BaseEngine`. To add a new
engine: create 1 file in `dwpa_plugins/`, register via `@register("name")`,
and add an import + entry to the `ENGINES` dict in `dwpa_cli/__main__.py`.

### Development

To add a new engine:

1. Create `dwpa_plugins/your_engine.py`
2. Subclass `BaseEngine` and implement `analyze(path) -> dict`
3. Register with the `@register("engine_name")` decorator
4. Add an import in `dwpa_cli/__main__.py` and an entry in the `ENGINES` dict
5. Add tests in `tests/unit/`
6. Run `pytest tests/ -q` to verify

### Testing

DWPA has 4 test layers:

| Layer | Location | Focus |
|-------|----------|-------|
| Unit | `tests/unit/` | Each engine & renderer in isolation |
| Integration | `tests/integration/` | End-to-end CLI via subprocess (binary) |
| Regression | `tests/regression/` | Key behaviors on a sample project |
| Contract | `tests/contract/` | Public API stability (9 subcommands, schema, footer) |

```bash
# Run all layers
pytest tests/ -q

# Run a specific layer
pytest tests/unit/
pytest tests/integration/
pytest tests/regression/
pytest tests/contract/

# Run one test
pytest tests/contract/test_cli_contract.py::TestCLIContract
```

**Contract tests** lock the public contract: 9 stable subcommands, engine
result shape `{engine, version, findings, metadata}` with version `1.0.0`,
and the `analyze` command always ending with "Full analysis complete".
Changes that violate this contract must be treated as breaking changes.

### License

MIT

---

## Panduan (Bahasa Indonesia)

### Pengertian

DWPA (DWan Project Analyzer) adalah CLI (Command Line Interface) yang membantu
developer menganalisis struktur project, baik project lama maupun baru. DWPA
akan menampilkan folder tree, deteksi bahasa pemrograman, analisis dependencies,
metrik kode, dan scanning issues umum.

DWPA menganalisis folder project dan memberikan informasi:

| Fitur | Deskripsi |
|-------|-----------|
| **Tree / Structure** | Visualisasi folder tree project secara rekursif |
| **Languages** | Deteksi bahasa pemrograman berdasarkan ekstensi file |
| **Dependencies** | Scan file manifest dependencies (requirements.txt, package.json, dll.) |
| **Metrics** | Jumlah baris kode (LOC), distribusi bahasa, jumlah file per ekstensi |
| **Issues** | Deteksi TODO comments, print statements, dan file kompleks |
| **Report** | Agregasi semua engine menjadi satu output |
| **Analyze** | Jalankan semua engine sekaligus, diakhiri "Full analysis complete" |

### Penginstalan

#### Persyaratan

- Python 3.10 atau lebih baru
- PyInstaller (opsional, hanya untuk build binary)

#### Opsi 1: Jalankan dari source (rekomendasi untuk developer)

```bash
git clone <repo-url> dwpa
cd dwpa

pip install -e .

python -m dwpa_cli --help
```

#### Opsi 2: Build binary standalone (untuk distribusi)

```bash
pip install pyinstaller
cd dwpa_cli
pip install pyinstaller
pyinstaller --name "dwpa" --onefile __main__.py

# Binary hasil di:
# dwpa_cli/dist/dwpa
```

```bash
./dwpa_cli/dist/dwpa --help
```

### Pemasangan

Untuk menginstal DWPA sebagai command global:

```bash
# Setelah pip install -e .
cat <<'EOF'> /usr/local/bin/dwpa
#!/usr/bin/python
import runpy
<<<<<<< HEAD
runpy.run_module("dwpa_cli", run_name="__main__")
EOF
chmod +x /usr/local/bin/dwpa
=======

runpy.run_module("dwpa_cli", run_name="__main__")
EOF
>>>>>>> bc48819 (edit README.md)
```
```bash
# Atau salin binary yang sudah dibuild
cp dwpa_cli/dist/dwpa /usr/local/bin/dwpa
chmod +x /usr/local/bin/dwpa

# Verifikasi
dwpa --help
```

### Pemakaian

#### Subcommand

```
dwpa scan <path>         # Tampilkan folder tree
dwpa languages <path>    # Deteksi bahasa yang digunakan
dwpa structure <path>    # Struktur project (alias untuk scan)
dwpa dependencies <path> # Analisis dependencies
dwpa metrics <path>      # Tampilkan metrik kode
dwpa issues <path>       # Scan common issues
dwpa analyze <path>      # Jalankan semua engine (full analysis)
dwpa report              # Generate report agregat
dwpa config              # Tampilkan/atur konfigurasi
```

#### Format Report

Command `report` dan `analyze` mendukung tiga format output:

```
dwpa report <path> --format text   # Plain text (default)
dwpa report <path> --format json   # JSON terstruktur
dwpa report <path> --format html   # Halaman HTML
dwpa report <path> -f json -o report.json   # Simpan ke file
```

| Format | Deskripsi |
|--------|-----------|
| `text` | Output plain-text untuk terminal (default) |
| `json` | Data terstruktur `{"report_type", "schema_version", "engines": {...}}` |
| `html` | Halaman HTML dengan summary card dan section per engine |

#### Konfigurasi

Command `config` mengelola pengaturan persistent (disimpan di `~/.config/dwpa/config.json`):

```
dwpa config                      # Tampilkan konfigurasi saat ini
dwpa config --set KEY VALUE      # Set nilai (mis. --set output.format json)
dwpa config --get KEY            # Ambil satu nilai
dwpa config --path               # Tampilkan path file konfigurasi
dwpa config --reset              # Kembalikan ke default
```

Key yang tersedia:

| Key | Default | Deskripsi |
|-----|---------|-----------|
| `output.format` | `text` | Format default untuk `report`/`analyze` (`text`, `json`, `html`) |
| `output.color` | `false` | Warna output (reserved) |
| `scan.exclude` | list VCS/cache | Direktori yang dilewati saat scan |
| `issues.max_lines` | `500` | Ambang ukuran file untuk flag "complex" |

Contoh:

```bash
dwpa config --set output.format json   # Semua report default JSON
dwpa config --set issues.max_lines 800 # File >800 LOC dianggap complex
```

#### Contoh

```bash
# Analisis project Python
dwpa analyze /path/to/your/project

# Hanya deteksi dependencies
dwpa dependencies /path/to/your/project

# Lihat metrik LOC
dwpa metrics /path/to/your/project

# Scan issues (TODO, print statements)
dwpa issues /path/to/your/project

# Jalankan tanpa argument path (default: folder saat ini)
dwpa analyze
```

#### Output

Semua command menghasilkan output plain-text terstruktur. Command `analyze`
mengumpulkan semua hasil engine dan mengakhiri dengan pesan **"Full analysis complete"**.

### Arsitektur

DWPA menggunakan arsitektur **plugin-based**:

```
dwpa/
├── dwpa_core/
│   ├── engine_base.py      # BaseEngine ABC + register()
│   ├── report_formats.py   # Report renderers: text, json, html
│   └── config.py           # Persistent config (JSON, dot-notation keys)
├── dwpa_plugins/
│   ├── structure.py        # StructureEngine
│   ├── languages.py        # LanguagesEngine
│   ├── dependencies.py     # DependenciesEngine
│   ├── metrics.py          # MetricsEngine
│   ├── issues.py           # IssuesEngine
│   └── __init__.py
├── dwpa_cli/
│   └── __main__.py         # CLI entry point + subcommands
├── tests/
│   └── unit/
│       └── test_engines.py
└── docs/
    └── developer/
```

Setiap engine adalah file terpisah yang mewarisi `BaseEngine`. Menambah engine
baru = buat 1 file di `dwpa_plugins/`, register via `@register("name")`,
dan tambahkan import + entry di `ENGINES` dict di `dwpa_cli/__main__.py`.

### Pengembangan

Untuk menambah engine baru:

1. Buat file `dwpa_plugins/your_engine.py`
2. Subclass `BaseEngine` dan implementasi `analyze(path) -> dict`
3. Register dengan decorator `@register("engine_name")`
4. Tambah import di `dwpa_cli/__main__.py` dan entry di `ENGINES` dict
5. Tambah test di `tests/unit/`
6. Jalankan `pytest tests/ -q` untuk verifikasi

### Testing

DWPA memiliki 4 layer test:

| Layer | Lokasi | Fokus |
|-------|--------|-------|
| Unit | `tests/unit/` | Setiap engine & renderer secara terisolasi |
| Integration | `tests/integration/` | End-to-end CLI via subprocess (binary) |
| Regression | `tests/regression/` | Perilaku kunci pada sample project |
| Contract | `tests/contract/` | Stabilitas public API (9 subcommand, schema, footer) |

```bash
# Jalankan semua layer
pytest tests/ -q

# Jalankan layer tertentu
pytest tests/unit/
pytest tests/integration/
pytest tests/regression/
pytest tests/contract/

# Jalankan satu test
pytest tests/contract/test_cli_contract.py::TestCLIContract
```

**Contract test** mengunci kontrak publik: 9 subcommand stabil, format hasil engine
`{engine, version, findings, metadata}` dengan version `1.0.0`, dan command `analyze`
selalu diakhiri "Full analysis complete". Perubahan yang melanggar kontrak ini harus
dianggap breaking change.

### Lisensi

MIT
