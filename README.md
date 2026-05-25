# 🎯 gen-ppt — AI-Powered Native PowerPoint Generator

> **Transform documents and text prompts into stunning, natively editable PowerPoint presentations using a two-phase SVG → PPTX pipeline.**

Unlike image-based slide generators, gen-ppt produces **real PowerPoint shapes** (OOXML/DrawingML). Every text box, rectangle, circle, and line in the final `.pptx` is a native, editable object — click it, resize it, restyle it directly in PowerPoint.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🤖 **AI-Designed Slides** | Uses GPT-4o or Claude to design professional slide layouts |
| 📐 **Native Shapes** | All output uses OOXML DrawingML — no flat images |
| 📄 **Multi-Format Input** | Reads PDF, DOCX, TXT, and Markdown files |
| 💬 **Text Prompts** | Generate slides from a text description alone |
| 🎨 **SVG Intermediate** | Uses SVG as a precise layout language for coordinate control |
| 🔧 **Fully Editable** | Click and edit any element directly in PowerPoint |
| ⚡ **CLI Interface** | Simple command-line workflow with colored output |
| 🔌 **Dual LLM Support** | Works with both OpenAI and Anthropic APIs |

---

## 🏗️ Architecture

gen-ppt uses a **two-phase pipeline** that elegantly bypasses the limitation of AI models being unable to generate binary file formats directly:

```
┌─────────────┐      ┌──────────────┐      ┌──────────────┐
│  User Input │ ──── │  AI (Phase 1) │ ──── │  SVG Files   │
│  (PDF/DOCX/ │      │  LLM writes   │      │  slide_1.svg │
│   TXT/MD/   │      │  raw SVG code │      │  slide_2.svg │
│   prompt)   │      │  per slide    │      │  slide_N.svg │
└─────────────┘      └──────────────┘      └──────┬───────┘
                                                    │
                                                    ▼
                                           ┌──────────────┐
                                           │ Python        │
                                           │ (Phase 2)     │
                                           │               │
                                           │ SVG Parser    │
                                           │ ──────────    │
                                           │ <rect> → Rect │
                                           │ <text> → Text │
                                           │ <circle>→Oval │
                                           │ <line> → Line │
                                           └──────┬───────┘
                                                    │
                                                    ▼
                                           ┌──────────────┐
                                           │ presentation │
                                           │    .pptx     │
                                           │              │
                                           │ Native OOXML │
                                           │ shapes only! │
                                           └──────────────┘
```

### Why SVG as an Intermediate?

1. **LLMs excel at writing SVG** — precise coordinates, hex colors, and text positioning come naturally to language models
2. **SVG is text-based** — no binary encoding issues; LLMs can generate it directly
3. **SVG maps cleanly to PPTX** — rectangles, circles, text boxes, and lines have direct equivalents in the PowerPoint shape model
4. **Debuggable** — you can open the intermediate SVGs in any browser to inspect the layout before conversion

---

## 📁 Project Structure

```
gen-ppt/
├── cli.py                    # CLI entry point (Click-based)
│                              ├── generate command (full pipeline)
│                              └── convert command (SVG-only mode)
│
├── svg_to_ppt.py             # Core converter engine
│                              ├── SVG parsing (BeautifulSoup4)
│                              ├── Coordinate mapping (1920×1080 → EMU)
│                              ├── Element converters (rect, text, circle, etc.)
│                              └── PPTX assembly (python-pptx)
│
├── llm_engine.py             # LLM client
│                              ├── OpenAI integration (GPT-4o)
│                              ├── Anthropic integration (Claude)
│                              ├── SVG extraction from responses
│                              └── File saving (slide_N.svg)
│
├── file_reader.py            # Document reader
│                              ├── PDF reader (PyPDF2)
│                              ├── DOCX reader (python-docx)
│                              └── TXT/MD reader (plain text)
│
├── system_instructions.md    # LLM prompt engineering
│                              ├── Canvas specs (1920×1080)
│                              ├── Allowed SVG elements
│                              ├── Attribute rules
│                              └── Design guidelines
│
├── requirements.txt          # Python dependencies
├── .env.example              # API key template
├── svg_output/               # Generated SVG slides (auto-created)
└── exports/                  # Final .pptx output (auto-created)
```

---

## 🚀 Setup & Installation

### Prerequisites

- **Python 3.8+** (3.10+ recommended)
- **API Key**: OpenAI (`gpt-4o`) or Anthropic (`claude-sonnet-4-20250514`)

### Step-by-Step Setup

```bash
# 1. Clone or navigate to the project
cd C:\Users\KIIT\Desktop\NEW\gen-ppt

# 2. Create a virtual environment
python -m venv venv

# 3. Activate the virtual environment
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Windows (CMD):
.\venv\Scripts\activate.bat
# macOS / Linux:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Configure your API key
copy .env.example .env
# Edit .env and add your API key:
#   OPENAI_API_KEY=sk-your-key-here
#   or
#   ANTHROPIC_API_KEY=sk-ant-your-key-here
```

---

## 📖 Usage

### Full Pipeline (AI generates slides → converts to PPTX)

```bash
# From a document
python cli.py generate --input report.pdf --provider openai

# From a text prompt
python cli.py generate --prompt "Create a 7-slide pitch deck for an AI startup"

# Combine file + prompt
python cli.py generate --input data.md --prompt "Focus on the financial projections"

# Specify number of slides and model
python cli.py generate --prompt "Python tutorial" --slides 10 --model gpt-4o

# Use Anthropic Claude
python cli.py generate --input notes.txt --provider anthropic
```

### SVG-Only Mode (convert existing SVGs)

If you already have SVG files (e.g., hand-crafted or from a previous run):

```bash
# Default directories
python cli.py convert

# Custom paths
python cli.py convert --svg-dir ./my_svgs --output ./my_deck.pptx
```

### Standalone Converter

```bash
# Run the converter directly
python svg_to_ppt.py --svg-dir ./svg_output --output ./exports/presentation.pptx
```

---

## 🔧 How the SVG → PPTX Mapping Works

The converter (`svg_to_ppt.py`) maps each SVG element to its native PowerPoint equivalent:

### Element Mapping Table

| SVG Element | PPTX Shape | Converter Function | Properties Mapped |
|---|---|---|---|
| `<rect>` | Rectangle / Rounded Rectangle | `add_shape_from_rect()` | x, y, width, height, rx, fill, stroke |
| `<text>` | Text Box | `add_text_from_svg()` | x, y, font-size, font-family, fill, text-anchor, font-weight |
| `<tspan>` | Text Run (within Text Box) | `_process_tspans()` | Inherits from `<text>`, overrides per-run |
| `<circle>` | Oval (equal w/h) | `add_circle_from_svg()` | cx, cy, r, fill, stroke |
| `<ellipse>` | Oval (variable w/h) | `add_ellipse_from_svg()` | cx, cy, rx, ry, fill, stroke |
| `<line>` | Connector (straight) | `add_line_from_svg()` | x1, y1, x2, y2, stroke, stroke-width |
| `<polygon>` | Freeform Shape | `add_polygon_from_svg()` | points, fill, stroke |
| `<image>` | Picture | `add_image_from_svg()` | x, y, width, height, href |
| `<g>` | (group — recurse) | `process_group()` | transform (translate) |

### Coordinate System

```
SVG Canvas (1920 × 1080)          PPTX Slide (EMU)
┌──────────────────┐              ┌──────────────────┐
│ (0,0)      (1920,0)│              │ (0,0)  (12192000,0)│
│                    │    ────►    │                    │
│                    │   mapping   │                    │
│ (0,1080) (1920,1080)│              │ (0,6858000) (...)  │
└──────────────────┘              └──────────────────┘

Formula:  emu_x = (svg_x / 1920) × 12,192,000
          emu_y = (svg_y / 1080) × 6,858,000
```

### Color Handling

- **6-digit hex** `#RRGGBB` → `RGBColor(r, g, b)`
- **3-digit hex** `#RGB` → expanded to `#RRGGBB`
- **Named colors** (`red`, `navy`, etc.) → mapped via lookup table
- **`none` / `transparent`** → no fill or `fill.background()`

### Text Handling

- SVG `text-anchor: start` → `PP_ALIGN.LEFT`
- SVG `text-anchor: middle` → `PP_ALIGN.CENTER`
- SVG `text-anchor: end` → `PP_ALIGN.RIGHT`
- SVG `font-weight: bold` → `font.bold = True`
- SVG `font-style: italic` → `font.italic = True`
- SVG `y` coordinate is the **baseline** — the converter shifts up by font-size for proper positioning

---

## 📋 Supported Input Formats

| Format | Extension | Reader |
|---|---|---|
| Plain Text | `.txt` | Direct UTF-8 read |
| Markdown | `.md` | Direct UTF-8 read |
| PDF | `.pdf` | PyPDF2 text extraction |
| Word Document | `.docx` | python-docx paragraph extraction |

---

## 🎨 Design System

The system instructions teach the LLM to generate professional, dark-themed slides with:

- **Dark backgrounds**: `#0D1117`, `#1A1A2E`
- **Accent colors**: `#1A73E8` (blue), `#00BFA6` (teal), `#4F46E5` (indigo)
- **Text hierarchy**: 48–72pt titles, 28–36pt subtitles, 20–28pt body
- **Layout zones**: Title zone (y: 80–250), Content zone (y: 350–900), Footer zone (y: 950–1040)
- **Cards**: Rounded rectangles (`rx=12`) with subtle fill differences
- **Consistent spacing**: 40–60 unit gaps between elements

---

## 🔍 Troubleshooting

| Issue | Solution |
|---|---|
| `OPENAI_API_KEY not set` | Create a `.env` file with your API key |
| `No SVG files found` | Check that `svg_output/` directory contains `.svg` files |
| Text looks too small/large | Adjust the `parse_font_size()` scale factor in `svg_to_ppt.py` |
| Shapes are misaligned | Verify SVG uses `viewBox="0 0 1920 1080"` |
| Import errors | Run `pip install -r requirements.txt` to install all dependencies |
| PowerPoint can't open file | Ensure python-pptx version ≥ 0.6.21 |
| LLM generates `<path>` elements | These are skipped; the system prompt discourages them |

---

## 🧪 Testing the Converter

You can test the converter without an API key by creating a sample SVG:

```bash
# 1. Create the svg_output directory
mkdir svg_output

# 2. Create a sample SVG (save as svg_output/slide_1.svg)
# See the sample SVG in the Testing section below

# 3. Run the converter
python cli.py convert
# or
python svg_to_ppt.py

# 4. Open exports/presentation.pptx in PowerPoint
```

### Sample SVG for Testing

Save this as `svg_output/slide_1.svg`:

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">
  <!-- Dark background -->
  <rect x="0" y="0" width="1920" height="1080" fill="#0D1117"/>

  <!-- Accent bar -->
  <rect x="0" y="0" width="1920" height="6" fill="#1A73E8"/>

  <!-- Title -->
  <text x="960" y="300" font-size="72" font-family="Arial" font-weight="bold"
        fill="#FFFFFF" text-anchor="middle">Welcome to gen-ppt</text>

  <!-- Subtitle -->
  <text x="960" y="400" font-size="32" font-family="Arial"
        fill="#8B949E" text-anchor="middle">AI-Powered Native PowerPoint Generation</text>

  <!-- Feature cards -->
  <rect x="140" y="520" width="480" height="280" rx="16" fill="#161B22"/>
  <circle cx="220" cy="600" r="24" fill="#1A73E8"/>
  <text x="270" y="610" font-size="28" font-family="Arial" font-weight="bold"
        fill="#FFFFFF">Native Shapes</text>
  <text x="180" y="680" font-size="20" font-family="Arial" fill="#8B949E">
    <tspan x="180" dy="0">Every element is editable</tspan>
    <tspan x="180" dy="32">directly in PowerPoint</tspan>
  </text>

  <rect x="720" y="520" width="480" height="280" rx="16" fill="#161B22"/>
  <circle cx="800" cy="600" r="24" fill="#00BFA6"/>
  <text x="850" y="610" font-size="28" font-family="Arial" font-weight="bold"
        fill="#FFFFFF">AI Designed</text>
  <text x="760" y="680" font-size="20" font-family="Arial" fill="#8B949E">
    <tspan x="760" dy="0">GPT-4o or Claude designs</tspan>
    <tspan x="760" dy="32">professional slide layouts</tspan>
  </text>

  <rect x="1300" y="520" width="480" height="280" rx="16" fill="#161B22"/>
  <circle cx="1380" cy="600" r="24" fill="#4F46E5"/>
  <text x="1430" y="610" font-size="28" font-family="Arial" font-weight="bold"
        fill="#FFFFFF">Multi-Format</text>
  <text x="1340" y="680" font-size="20" font-family="Arial" fill="#8B949E">
    <tspan x="1340" dy="0">Reads PDF, DOCX, TXT</tspan>
    <tspan x="1340" dy="32">and Markdown files</tspan>
  </text>

  <!-- Divider line -->
  <line x1="140" y1="920" x2="1780" y2="920" stroke="#30363D" stroke-width="1"/>

  <!-- Footer -->
  <text x="960" y="980" font-size="16" font-family="Arial"
        fill="#484F58" text-anchor="middle">gen-ppt v1.0 | SVG → PPTX Pipeline</text>
</svg>
```

---

## 🛣️ Future Enhancements

- **📊 Chart Support** — Map SVG bar/pie chart patterns to native PPTX charts
- **🎨 Gradient Fills** — Parse SVG `<linearGradient>` / `<radialGradient>` into PPTX gradient fills
- **🖼️ Remote Images** — Download and embed images from URLs
- **📐 Template Themes** — Apply PPTX slide master themes and color schemes
- **🌐 Web UI** — Browser-based interface with drag-and-drop file upload
- **📊 Data Visualization** — Auto-generate charts from CSV/Excel data
- **🔄 Slide Regeneration** — Regenerate individual slides without redoing the full deck
- **📝 Speaker Notes** — Generate speaker notes alongside slides
- **🎭 Animation Hints** — Map SVG animation metadata to PPTX entrance/exit animations
- **📦 Batch Processing** — Process multiple documents into a single deck
- **🧩 Custom Shapes** — Support for SVG `<path>` via approximation to PPTX freeform shapes

---

## 📄 Dependencies

| Package | Purpose |
|---|---|
| `python-pptx` | PowerPoint file generation (OOXML) |
| `beautifulsoup4` | SVG/XML parsing |
| `lxml` | XML parser backend for BeautifulSoup |
| `openai` | OpenAI API client |
| `anthropic` | Anthropic API client |
| `click` | CLI framework |
| `python-dotenv` | Environment variable management |
| `PyPDF2` | PDF text extraction |
| `python-docx` | DOCX text extraction |
| `colorama` | Colored terminal output |

---

## ⚖️ License

This project is provided as-is for educational and personal use.

---

<p align="center">
  <strong>Built with ❤️ using Python, python-pptx, and AI</strong><br>
  <em>Every shape is native. Every text is editable. No flat images.</em>
</p>
#   g e n - p p t 
 
 
