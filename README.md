# DWPA — DW Project Analyzer

DWPA (DW Project Analyzer) adalah CLI (Command Line Interface) yang membantu developer
menganalisis struktur project, baik project lama maupun baru. DWPA akan menampilkan
folder tree, deteksi bahasa pemrograman, analisis dependencies, metrik kode, dan
scanning issues umum.

## Pengertian

DWPA menganalisis folder project dan memberikan informasi:

| Fitur | Deskripsi |
|-------|-----------|
| **Tree / Structure** | Visualisasi folder tree project secara rekursif |
| **Languages** | Deteksi bahasa pemrograman berdasarkan ekstensi file |
| **Dependencies** | Scan file manifest dependencies (requirements.txt, package.json, dll.) |
| **Metrics** | Jumlah baris kode (LOC), distribusi bahasa, jumlah file per ekstensi |
| **Issues** | Deteksi TODO comments, print statements, dan file kompleks |
| **Report** | Agregasi semua engine menjadi satu output plain-text |
| **Analyze** | Jalankan semua engine sekaligus, diakhiri "Full analysis complete" |

## Penginstalan

### Persyaratan

- Python 3.10 atau lebih baru
- PyInstaller (opsional, hanya untuk build binary)

### Opsi 1: Jalankan dari source (rekomendasi untuk developer)

```bash
# Clone project
git clone <repo-url> dwpa
cd dwpa

# Install dalam mode editable
pip install -e .

# Gunakan
python -m dwpa --help
```

### Opsi 2: Build binary standalone (untuk distribusi)

```bash
# Build binary
cd dwpa_cli
pyinstaller --name "dwpa" --onefile __main__.py

# Binary hasil di:
# dwpa_cli/dist/dwpa
```

```bash
# Jalankan binary
./dwpa_cli/dist/dwpa --help
```

## Pemasangan

Untuk menginstal DWPA sebagai command global:

```bash
# Setelah pip install -e ., buat symlink ke PATH
ln -s $(which python -m dwpa) /usr/local/bin/dwpa  # (opsional)

# Atau langsung dari folder dist
cp dwpa_cli/dist/dwpa /usr/local/bin/dwpa

# Verifikasi
dwpa --help
```

## Pemakaian

### Subcommand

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

### Format Report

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

### Konfigurasi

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

### Contoh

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

### Output

Semua command menghasilkan output plain-text terstruktur. Command `analyze`
mengumpulkan semua hasil engine dan mengakhiri dengan pesan **"Full analysis complete"**.

## Arsitektur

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

## Pengembangan

Untuk menambah engine baru:

1. Buat file `dwpa_plugins/your_engine.py`
2. Subclass `BaseEngine` dan implementasi `analyze(path) -> dict`
3. Register dengan decorator `@register("engine_name")`
4. Tambah import di `dwpa_cli/__main__.py` dan entry di `ENGINES` dict
5. Tambah test di `tests/unit/`
6. Jalankan `pytest tests/ -q` untuk verifikasi

## Testing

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

## Lisensi

MIT
