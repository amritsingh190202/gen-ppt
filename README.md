# gen-ppt

**AI-Powered Native PowerPoint Generator**

Transform documents and text prompts into stunning, natively editable PowerPoint presentations using a two-phase SVG-to-PPTX pipeline.

Unlike image-based slide generators, gen-ppt produces **real PowerPoint shapes** (OOXML/DrawingML). Every text box, rectangle, circle, and line in the final `.pptx` is a native, editable object. Click it, resize it, restyle it — directly in PowerPoint.

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
  - [Full Pipeline (generate)](#full-pipeline-generate)
  - [SVG-Only Mode (convert)](#svg-only-mode-convert)
  - [Standalone Converter](#standalone-converter)
- [How the SVG-to-PPTX Mapping Works](#how-the-svg-to-pptx-mapping-works)
  - [Element Mapping](#element-mapping)
  - [Coordinate System](#coordinate-system)
  - [Color Handling](#color-handling)
  - [Text Handling](#text-handling)
- [Supported Input Formats](#supported-input-formats)
- [Design System](#design-system)
- [Custom Control Implementation](#custom-control-implementation)
  - [CLI Controls](#cli-controls)
  - [Converter Controls](#converter-controls)
  - [LLM Engine Controls](#llm-engine-controls)
- [Testing Without an API Key](#testing-without-an-api-key)
- [Troubleshooting](#troubleshooting)
- [Browser / Environment Compatibility](#browser--environment-compatibility)
- [Dependencies](#dependencies)
- [Future Enhancements](#future-enhancements)
- [License](#license)

---

## Overview

gen-ppt solves a fundamental problem: **LLMs cannot generate binary file formats like `.pptx` directly**. Instead of fighting that limitation, gen-ppt uses a clever two-phase approach:

1. The LLM writes **SVG markup** — a text-based format it handles extremely well — to describe each slide's layout with precise coordinates, colors, and typography.
2. A Python converter then **parses each SVG** and builds a real `.pptx` file by mapping every SVG element (rectangles, text, circles, lines, polygons) to its native PowerPoint equivalent.

The result is a fully editable presentation where every single element is a real shape — not a screenshot, not a flat image, but a genuine OOXML DrawingML object.

---

## Features

| Feature | Description |
|---|---|
| **AI-Designed Slides** | Uses GPT-4o or Claude to design professional slide layouts from any input |
| **Native Shapes Only** | All output uses OOXML DrawingML — zero flat images |
| **Multi-Format Input** | Reads PDF, DOCX, TXT, and Markdown files |
| **Text Prompt Support** | Generate slides from a plain text description alone |
| **SVG Intermediate** | Uses SVG as a precise layout language for pixel-level coordinate control |
| **Fully Editable Output** | Click and edit any element directly in PowerPoint or LibreOffice Impress |
| **CLI Interface** | Simple command-line workflow with colored, step-by-step output |
| **Dual LLM Support** | Works with both OpenAI (GPT-4o) and Anthropic (Claude) APIs |
| **Modular Design** | Each converter function is isolated and independently testable |
| **Error Resilient** | Individual element failures are caught and logged without crashing the build |

---

## Architecture

gen-ppt uses a **two-phase pipeline** that elegantly bypasses the limitation of AI models being unable to generate binary files directly:

```
                          PHASE 1: AI GENERATION
 ┌─────────────────┐      ┌───────────────────┐      ┌───────────────────┐
 │   User Input     │      │   LLM (GPT-4o /   │      │   SVG Files       │
 │                  │─────>│   Claude)          │─────>│                   │
 │  - PDF document  │      │                   │      │  slide_1.svg      │
 │  - DOCX file     │      │  Reads content,   │      │  slide_2.svg      │
 │  - TXT / MD      │      │  writes raw SVG   │      │  slide_3.svg      │
 │  - Text prompt   │      │  code per slide   │      │  ...              │
 └─────────────────┘      └───────────────────┘      └────────┬──────────┘
                                                               │
                          PHASE 2: PYTHON CONVERSION           │
                                                               ▼
                                                    ┌───────────────────┐
                                                    │  svg_to_ppt.py    │
                                                    │                   │
                                                    │  Parses each SVG  │
                                                    │  element-by-      │
                                                    │  element and maps │
                                                    │  to native PPTX:  │
                                                    │                   │
                                                    │  <rect>  -> Rect  │
                                                    │  <text>  -> Text  │
                                                    │  <circle>-> Oval  │
                                                    │  <line>  -> Line  │
                                                    │  <polygon>->Free  │
                                                    └────────┬──────────┘
                                                               │
                                                               ▼
                                                    ┌───────────────────┐
                                                    │  presentation.pptx│
                                                    │                   │
                                                    │  Native OOXML     │
                                                    │  DrawingML shapes │
                                                    │  100% editable    │
                                                    └───────────────────┘
```

### Why SVG as an intermediate format?

| Reason | Explanation |
|---|---|
| **LLMs excel at SVG** | Precise coordinates, hex colors, and text positioning come naturally to language models |
| **Text-based format** | No binary encoding issues — LLMs can generate SVG directly in their output |
| **Clean mapping to PPTX** | Rectangles, circles, text, and lines have direct equivalents in the PowerPoint shape model |
| **Debuggable** | Open intermediate SVGs in any browser to visually inspect layouts before conversion |
| **Deterministic conversion** | The SVG-to-PPTX step is pure parsing — no AI randomness, fully reproducible |

---

## Project Structure

```
gen-ppt/
│
├── cli.py                     Main CLI entry point (Click-based)
│                               - `generate` command: full AI pipeline
│                               - `convert` command: SVG-only conversion
│
├── svg_to_ppt.py              Core SVG-to-PPTX converter engine (~1000 lines)
│                               - SVG parsing via BeautifulSoup4 (XML parser)
│                               - Coordinate mapping: 1920x1080 -> EMU
│                               - Modular element converters for each SVG tag
│                               - PPTX assembly via python-pptx
│
├── llm_engine.py              LLM client for slide generation
│                               - OpenAI Chat Completions (GPT-4o default)
│                               - Anthropic Messages API (Claude default)
│                               - SVG extraction from fenced code blocks
│                               - Automatic file saving (slide_N.svg)
│
├── file_reader.py             Multi-format document reader
│                               - PDF text extraction (PyPDF2)
│                               - DOCX paragraph extraction (python-docx)
│                               - TXT / Markdown plain text reader
│                               - Auto-detection by file extension
│
├── system_instructions.md     LLM prompt engineering (~200 lines)
│                               - Canvas spec: 1920x1080, viewBox mandatory
│                               - Allowed/forbidden SVG elements
│                               - Attribute rules (inline only, no CSS)
│                               - Color, font, and layout guidelines
│                               - Professional design patterns
│
├── requirements.txt           Python package dependencies (10 packages)
├── .env.example               API key configuration template
│
├── svg_output/                Generated SVG slides (auto-created at runtime)
│   ├── slide_1.svg
│   ├── slide_2.svg
│   └── ...
│
└── exports/                   Final PPTX output (auto-created at runtime)
    └── presentation.pptx
```

---

## Prerequisites

- **Python 3.8 or higher** (3.10+ recommended for best compatibility)
- **An API key** from one of:
  - [OpenAI](https://platform.openai.com/api-keys) (for GPT-4o)
  - [Anthropic](https://console.anthropic.com/) (for Claude)
- **PowerPoint** or **LibreOffice Impress** to open the generated `.pptx` files

> **Note:** An API key is only needed for the `generate` command (AI slide creation). The `convert` command works entirely offline with local SVG files.

---

## Installation

### Step 1: Navigate to the project directory

```bash
cd C:\Users\KIIT\Desktop\NEW\gen-ppt
```

### Step 2: Create and activate a virtual environment

```bash
# Create the environment
python -m venv venv

# Activate it
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1

# Windows (CMD):
.\venv\Scripts\activate.bat

# macOS / Linux:
source venv/bin/activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

This installs the following packages:

| Package | Version | Purpose |
|---|---|---|
| `python-pptx` | >= 0.6.21 | PowerPoint file generation (OOXML) |
| `beautifulsoup4` | >= 4.12.0 | SVG/XML parsing |
| `lxml` | >= 4.9.0 | XML parser backend |
| `openai` | >= 1.0.0 | OpenAI API client |
| `anthropic` | >= 0.20.0 | Anthropic API client |
| `click` | >= 8.1.0 | CLI framework |
| `python-dotenv` | >= 1.0.0 | Environment variable management |
| `PyPDF2` | >= 3.0.0 | PDF text extraction |
| `python-docx` | >= 0.8.11 | DOCX text extraction |
| `colorama` | >= 0.4.6 | Colored terminal output |

---

## Configuration

### Step 4: Set up your API key

```bash
# Copy the example env file
copy .env.example .env
```

Open `.env` in any text editor and add your API key:

```env
# For OpenAI (GPT-4o):
OPENAI_API_KEY=sk-your-openai-key-here

# For Anthropic (Claude):
ANTHROPIC_API_KEY=sk-ant-your-anthropic-key-here
```

You only need to set the key for the provider you plan to use. If you set both, use `--provider` to choose at runtime.

---

## Usage

### Full Pipeline (generate)

The `generate` command runs the complete pipeline: reads your input, sends it to the LLM, receives SVG slides, and converts them to a native `.pptx` file.

```bash
# Generate from a document file
python cli.py generate --input report.pdf --provider openai

# Generate from a text prompt
python cli.py generate --prompt "Create a 7-slide pitch deck for an AI startup"

# Combine a document with additional instructions
python cli.py generate --input data.md --prompt "Focus on the financial projections"

# Control the number of slides
python cli.py generate --prompt "Python tutorial" --slides 10

# Use a specific model
python cli.py generate --prompt "Company overview" --model gpt-4o

# Use Anthropic Claude instead of OpenAI
python cli.py generate --input notes.txt --provider anthropic
```

**Generate command options:**

| Option | Short | Default | Description |
|---|---|---|---|
| `--input` | `-i` | — | Path to input document (PDF, DOCX, TXT, MD) |
| `--prompt` | `-p` | — | Direct text prompt for slide generation |
| `--provider` | — | `openai` | LLM provider: `openai` or `anthropic` |
| `--model` | `-m` | auto | Override the default model name |
| `--slides` | `-s` | auto | Number of slides to generate |
| `--svg-dir` | — | `./svg_output` | Directory for intermediate SVG files |
| `--output` | `-o` | `./exports/presentation.pptx` | Output PPTX file path |

### SVG-Only Mode (convert)

The `convert` command skips the AI step entirely and converts existing SVG files directly to a `.pptx`. Use this when you already have SVGs — whether hand-crafted, from a previous AI run, or generated by another tool.

```bash
# Convert SVGs from the default directory
python cli.py convert

# Specify custom paths
python cli.py convert --svg-dir ./my_svgs --output ./my_deck.pptx
```

**Convert command options:**

| Option | Short | Default | Description |
|---|---|---|---|
| `--svg-dir` | — | `./svg_output` | Directory containing SVG slide files |
| `--output` | `-o` | `./exports/presentation.pptx` | Output PPTX file path |

### Standalone Converter

You can also run the converter module directly without the CLI wrapper:

```bash
python svg_to_ppt.py --svg-dir ./svg_output --output ./exports/presentation.pptx
```

---

## How the SVG-to-PPTX Mapping Works

The converter engine (`svg_to_ppt.py`) is the heart of the project. It parses each SVG file using BeautifulSoup4 with the XML parser, then iterates through every element and maps it to its native PowerPoint equivalent using python-pptx.

### Element Mapping

| SVG Element | PPTX Shape | Converter Function | Properties Mapped |
|---|---|---|---|
| `<rect>` | Rectangle | `add_shape_from_rect()` | x, y, width, height, rx/ry (corner radius), fill, stroke, opacity |
| `<rect rx="..">` | Rounded Rectangle | `add_shape_from_rect()` | Same as above, with adjustable corner radius |
| `<text>` | TextBox | `add_text_from_svg()` | x, y, font-size, font-family, fill, text-anchor, font-weight, font-style |
| `<tspan>` | Text Run | `_process_tspans()` | Inherits parent `<text>` styles, can override per-span |
| `<circle>` | Oval (equal w/h) | `add_circle_from_svg()` | cx, cy, r, fill, stroke |
| `<ellipse>` | Oval (variable w/h) | `add_ellipse_from_svg()` | cx, cy, rx, ry, fill, stroke |
| `<line>` | Connector | `add_line_from_svg()` | x1, y1, x2, y2, stroke, stroke-width |
| `<polygon>` | Freeform Shape | `add_polygon_from_svg()` | points (vertex list), fill, stroke |
| `<image>` | Picture | `add_image_from_svg()` | x, y, width, height, href (local files only) |
| `<g>` | Group (recurse) | `process_group()` | transform: translate(x, y) offsets |

### Coordinate System

The SVG canvas is defined as `1920 x 1080` (16:9 aspect ratio). The PPTX slide uses English Metric Units (EMU) at `12,192,000 x 6,858,000`. The converter maps coordinates proportionally:

```
SVG Canvas (1920 x 1080)              PPTX Slide (EMU)
┌────────────────────────┐            ┌────────────────────────┐
│ (0,0)        (1920, 0) │            │ (0,0)    (12192000, 0) │
│                        │  mapping   │                        │
│                        │ ────────>  │                        │
│                        │            │                        │
│ (0,1080)  (1920, 1080) │            │ (0, 6858000)    (...)  │
└────────────────────────┘            └────────────────────────┘

Conversion formulas:
  emu_x = (svg_x / 1920) * 12,192,000
  emu_y = (svg_y / 1080) * 6,858,000
  emu_w = (svg_w / 1920) * 12,192,000
  emu_h = (svg_h / 1080) * 6,858,000
```

### Color Handling

The converter supports multiple color formats:

| Input Format | Example | Handling |
|---|---|---|
| 6-digit hex | `#1A73E8` | Parsed directly to `RGBColor(r, g, b)` |
| 3-digit hex | `#F00` | Expanded to `#FF0000`, then parsed |
| Named colors | `red`, `navy`, `coral` | Mapped via a 140+ entry lookup table |
| `none` / `transparent` | — | Sets `fill.background()` (no fill) |
| 8-digit hex (with alpha) | `#1A73E880` | Alpha channel stripped, RGB used |

### Text Handling

SVG text has several nuances that the converter handles:

| SVG Property | PPTX Equivalent | Notes |
|---|---|---|
| `text-anchor="start"` | `PP_ALIGN.LEFT` | Default alignment |
| `text-anchor="middle"` | `PP_ALIGN.CENTER` | Text centered on x coordinate |
| `text-anchor="end"` | `PP_ALIGN.RIGHT` | Text right-aligned to x coordinate |
| `font-weight="bold"` | `font.bold = True` | Bold text |
| `font-style="italic"` | `font.italic = True` | Italic text |
| `text-decoration="underline"` | `font.underline = True` | Underlined text |
| `y` coordinate | Shifted up by font-size | SVG `y` is the **baseline**; PPTX needs the top edge |

**Multi-line text:** When `<tspan>` elements have both `x` and `dy` attributes, the converter creates new paragraphs. When tspans lack positional attributes, they become separate runs within the same paragraph (enabling mixed bold/normal/colored text on one line).

---

## Supported Input Formats

| Format | Extension | Reader | Details |
|---|---|---|---|
| Plain Text | `.txt` | `read_txt()` | UTF-8 with encoding error replacement |
| Markdown | `.md` | `read_markdown()` | Read as plain text (Markdown syntax preserved for context) |
| PDF | `.pdf` | `read_pdf()` | PyPDF2 extracts text from all pages; handles encrypted PDFs gracefully |
| Word Document | `.docx` | `read_docx()` | python-docx extracts all paragraph text |

The `read_document()` function auto-detects format from the file extension and dispatches to the correct reader.

---

## Design System

The `system_instructions.md` file teaches the LLM to produce professional, visually consistent slides. Key design rules:

### Color Palette (Dark Theme — Default)

| Role | Hex Code | Usage |
|---|---|---|
| Background | `#0D1117` | Full-bleed slide background |
| Card / Section | `#161B22` | Content cards, grouped sections |
| Primary accent | `#1A73E8` | Key highlights, active elements |
| Secondary accent | `#00BFA6` | Secondary highlights, success states |
| Tertiary accent | `#4F46E5` | Additional visual variety |
| Title text | `#FFFFFF` | Slide titles, headings |
| Body text | `#C9D1D9` | Main content text |
| Muted text | `#8B949E` | Subtitles, captions, labels |
| Dividers | `#30363D` | Lines and separators |

### Typography Scale

| Element | Font Size (SVG) | Approximate Pt | Usage |
|---|---|---|---|
| Slide title | 48 - 72 | 26 - 40pt | Main heading per slide |
| Subtitle | 28 - 36 | 15 - 20pt | Secondary heading |
| Body text | 20 - 28 | 11 - 15pt | Main content |
| Captions | 16 - 20 | 9 - 11pt | Labels, small text |
| Footer | 14 - 16 | 8 - 9pt | Page numbers, metadata |

### Layout Zones (1920 x 1080 canvas)

```
┌─────────────────────────────────────────────────────┐
│  MARGIN: 60 units on all sides                       │
│  ┌─────────────────────────────────────────────────┐ │
│  │  TITLE ZONE:     y = 80  to  250                │ │
│  │  SUBTITLE ZONE:  y = 250 to  350                │ │
│  ├─────────────────────────────────────────────────┤ │
│  │                                                 │ │
│  │  CONTENT ZONE:   y = 350 to  900                │ │
│  │  (Body text, shapes, cards, diagrams)            │ │
│  │                                                 │ │
│  ├─────────────────────────────────────────────────┤ │
│  │  FOOTER ZONE:    y = 950 to 1040                │ │
│  └─────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────┘
```

---

## Custom Control Implementation

### CLI Controls

The CLI (`cli.py`) is built with [Click](https://click.palletsprojects.com/) and provides two main commands:

- **`generate`** — Full AI pipeline. Accepts `--input` (file) and/or `--prompt` (text). Orchestrates the three-step flow: read input → call LLM → convert SVGs. Includes step-by-step progress indicators and a colored summary report.

- **`convert`** — SVG-only mode. Scans a directory for `.svg` files, lists them, converts each to a PPTX slide, and prints file size and timing stats.

Both commands print an ASCII art banner, use colored output (via colorama), and display step counters (`[1/4]`, `[2/4]`, etc.) so the user always knows what's happening.

### Converter Controls

The converter (`svg_to_ppt.py`) is organized around modular, per-element functions:

| Function | What it controls |
|---|---|
| `add_shape_from_rect()` | Rectangle creation, fill, stroke, corner radius, opacity |
| `add_text_from_svg()` | Text box creation, font properties, alignment, baseline adjustment |
| `_process_tspans()` | Multi-line and mixed-style text within a single text box |
| `add_circle_from_svg()` | Circle-to-oval conversion (bounding box calculation) |
| `add_ellipse_from_svg()` | Ellipse-to-oval conversion with separate rx/ry |
| `add_line_from_svg()` | Straight line connector with stroke color and width |
| `add_polygon_from_svg()` | Polygon-to-freeform shape via `FreeformBuilder` |
| `add_image_from_svg()` | Local image embedding (validates path exists) |
| `process_group()` | Recursive group processing with `translate()` offset accumulation |
| `convert_svgs_to_pptx()` | Top-level orchestrator: discovers SVGs, creates presentation, saves |

Each converter function is wrapped in `try/except` to catch and log errors for individual elements without crashing the entire conversion. This means a broken `<polygon>` on slide 3 won't prevent the other 200 elements from being converted.

### LLM Engine Controls

The LLM engine (`llm_engine.py`) controls:

| Function | What it controls |
|---|---|
| `load_system_instructions()` | Loads the prompt engineering document from `system_instructions.md` |
| `extract_svgs_from_response()` | Three-strategy SVG extraction (fenced blocks → raw tags → loose fragments) |
| `save_svgs()` | Clears old SVGs, writes numbered files, prints progress |
| `generate_with_openai()` | OpenAI Chat Completions with `temperature=0.7`, `max_tokens=16000` |
| `generate_with_anthropic()` | Anthropic Messages API with the same token budget |
| `generate_slides()` | Main entry point: dispatches to provider, extracts, saves, reports |

---

## Testing Without an API Key

You can test the SVG-to-PPTX conversion pipeline without any API key. The project includes two sample SVG slides in `svg_output/`:

```bash
# Run the converter on the sample SVGs
python cli.py convert

# Or run the converter directly
python svg_to_ppt.py
```

This will produce `exports/presentation.pptx` — open it in PowerPoint or LibreOffice Impress to verify that all shapes are native and editable.

To create your own test SVG, save a file like this as `svg_output/slide_1.svg`:

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">
  <rect x="0" y="0" width="1920" height="1080" fill="#0D1117"/>
  <rect x="0" y="0" width="1920" height="6" fill="#1A73E8"/>
  <text x="960" y="400" font-size="64" font-family="Arial" font-weight="bold"
        fill="#FFFFFF" text-anchor="middle">Hello, gen-ppt!</text>
  <text x="960" y="500" font-size="28" font-family="Arial"
        fill="#8B949E" text-anchor="middle">This text is fully editable in PowerPoint</text>
  <rect x="660" y="600" width="600" height="200" rx="16" fill="#161B22"/>
  <circle cx="960" cy="700" r="40" fill="#1A73E8"/>
</svg>
```

Then run `python cli.py convert` and open the result.

---

## Troubleshooting

| Problem | Cause | Solution |
|---|---|---|
| `OPENAI_API_KEY is not set` | Missing `.env` file or empty key | Copy `.env.example` to `.env` and add your key |
| `ANTHROPIC_API_KEY is not set` | Same as above, for Anthropic | Add `ANTHROPIC_API_KEY=sk-ant-...` to your `.env` |
| `No SVG files found in ...` | Empty `svg_output/` directory | Run `generate` first, or place SVGs manually |
| `ModuleNotFoundError` | Dependencies not installed | Run `pip install -r requirements.txt` |
| Text appears too small or large | Font size scaling mismatch | Adjust the `0.55` factor in `parse_font_size()` in `svg_to_ppt.py` |
| Shapes are misaligned | SVG missing proper viewBox | Ensure every SVG starts with `viewBox="0 0 1920 1080"` |
| PowerPoint can't open the file | Corrupt PPTX or old python-pptx | Update: `pip install --upgrade python-pptx` |
| `<path>` elements are ignored | Not supported by design | The system prompt discourages `<path>`; use `<rect>`, `<polygon>` instead |
| UnicodeEncodeError on Windows | Console encoding mismatch | Already handled — `sys.stdout.reconfigure(encoding='utf-8')` is built in |
| LLM returns no SVGs | Model didn't follow format | Try a different prompt, or check `system_instructions.md` |

---

## Browser / Environment Compatibility

| Environment | Status | Notes |
|---|---|---|
| **Windows 10/11** | Fully tested | PowerShell and CMD both work. Unicode encoding handled. |
| **macOS** | Compatible | Python 3.8+ with pip. No known issues. |
| **Linux** | Compatible | Works on Ubuntu, Debian, Fedora, etc. |
| **Python 3.8 - 3.13** | Supported | Tested on Python 3.13. 3.10+ recommended. |
| **PowerPoint (Windows)** | Best experience | Full native shape editing, animations, themes |
| **PowerPoint (Mac)** | Compatible | Same OOXML format, full editing support |
| **LibreOffice Impress** | Compatible | Opens `.pptx` files; some minor font substitution possible |
| **Google Slides** | Partial | Import `.pptx` via Google Drive; some shapes may render differently |
| **PowerPoint Online** | Compatible | Upload and edit in browser via OneDrive |

---

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| `python-pptx` | >= 0.6.21 | PowerPoint file generation via OOXML/DrawingML |
| `beautifulsoup4` | >= 4.12.0 | SVG/XML parsing with tag-level access |
| `lxml` | >= 4.9.0 | Fast XML parser backend for BeautifulSoup |
| `openai` | >= 1.0.0 | OpenAI Chat Completions API client |
| `anthropic` | >= 0.20.0 | Anthropic Messages API client |
| `click` | >= 8.1.0 | Command-line interface framework |
| `python-dotenv` | >= 1.0.0 | Loads `.env` files into environment variables |
| `PyPDF2` | >= 3.0.0 | PDF text extraction (all pages) |
| `python-docx` | >= 0.8.11 | Word document paragraph extraction |
| `colorama` | >= 0.4.6 | Cross-platform colored terminal output |

---

## Future Enhancements

- **Chart Support** — Map SVG-based bar/pie chart patterns to native PPTX chart objects
- **Gradient Fills** — Parse SVG `<linearGradient>` and `<radialGradient>` into PPTX gradient fills
- **Remote Images** — Download and embed images from URLs referenced in SVG `<image>` tags
- **Template Themes** — Apply PPTX slide master themes, color schemes, and font themes
- **Web UI** — Browser-based interface with drag-and-drop file upload and live preview
- **Data Visualization** — Auto-generate charts and tables from CSV/Excel data
- **Slide Regeneration** — Regenerate individual slides without redoing the full deck
- **Speaker Notes** — Generate speaker notes alongside each slide via a separate LLM prompt
- **Animation Hints** — Map SVG metadata to PPTX entrance/exit animations
- **Batch Processing** — Process multiple input documents into a single combined deck
- **SVG `<path>` Support** — Approximate complex path data to PPTX freeform shapes
- **Export to PDF** — Direct PDF export alongside the PPTX output

---

## License

This project is provided as-is for educational and personal use.

---

<p align="center">
  <strong>Built with Python, python-pptx, and AI</strong><br>
  <em>Every shape is native. Every text is editable. No flat images.</em>
</p>
