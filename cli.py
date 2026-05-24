#!/usr/bin/env python3
"""
gen-ppt CLI — Command-line interface for AI-powered PowerPoint generation.

Usage:
    python cli.py generate --input source.md --provider openai
    python cli.py generate --prompt "Create a pitch deck for a SaaS startup"
    python cli.py convert --svg-dir ./svg_output --output ./exports/presentation.pptx
"""

import os
import sys
import time
import click
from pathlib import Path
from dotenv import load_dotenv

# Fix Windows console encoding (cp1252 can't handle Unicode symbols)
if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

# Load environment variables from .env file
load_dotenv()

# ─── Color Helpers ────────────────────────────────────────────────────────────

try:
    from colorama import init, Fore, Style
    init(autoreset=True)
except ImportError:
    # Fallback if colorama not installed
    class Fore:
        GREEN = RED = YELLOW = CYAN = MAGENTA = WHITE = BLUE = ""
    class Style:
        BRIGHT = DIM = RESET_ALL = ""


def print_banner():
    """Print the gen-ppt ASCII art banner."""
    banner = f"""
{Fore.CYAN}{Style.BRIGHT}
   ┌─────────────────────────────────────────────────┐
   │                                                 │
   │   ██████╗ ███████╗███╗   ██╗      ██████╗ ██████╗ ████████╗  │
   │  ██╔════╝ ██╔════╝████╗  ██║      ██╔══██╗██╔══██╗╚══██╔══╝  │
   │  ██║  ███╗█████╗  ██╔██╗ ██║█████╗██████╔╝██████╔╝   ██║     │
   │  ██║   ██║██╔══╝  ██║╚██╗██║╚════╝██╔═══╝ ██╔═══╝    ██║     │
   │  ╚██████╔╝███████╗██║ ╚████║      ██║     ██║        ██║     │
   │   ╚═════╝ ╚══════╝╚═╝  ╚═══╝      ╚═╝     ╚═╝        ╚═╝     │
   │                                                 │
   │   AI-Powered Native PowerPoint Generator        │
   │   SVG -> PPTX Pipeline                           │
   └─────────────────────────────────────────────────┘
{Style.RESET_ALL}"""
    click.echo(banner)


def print_step(step_num, total, message):
    """Print a formatted step indicator."""
    click.echo(f"\n{Fore.CYAN}{Style.BRIGHT}[{step_num}/{total}]{Style.RESET_ALL} {message}")


def print_success(message):
    """Print a success message."""
    click.echo(f"{Fore.GREEN}{Style.BRIGHT}  [OK] {message}{Style.RESET_ALL}")


def print_warning(message):
    """Print a warning message."""
    click.echo(f"{Fore.YELLOW}  [!] {message}{Style.RESET_ALL}")


def print_error(message):
    """Print an error message."""
    click.echo(f"{Fore.RED}{Style.BRIGHT}  [X] {message}{Style.RESET_ALL}")


def print_info(message):
    """Print an info message."""
    click.echo(f"{Fore.WHITE}{Style.DIM}  -> {message}{Style.RESET_ALL}")


# ─── CLI Group ────────────────────────────────────────────────────────────────

@click.group()
@click.version_option(version="1.0.0", prog_name="gen-ppt")
def cli():
    """
    gen-ppt: AI-Powered Native PowerPoint Generator.

    Generate stunning, natively editable PowerPoint presentations from
    documents or text prompts using a two-phase SVG -> PPTX pipeline.
    """
    pass


# ─── Generate Command ────────────────────────────────────────────────────────

@cli.command()
@click.option(
    "--input", "-i", "input_path",
    type=click.Path(exists=True),
    help="Path to input document (PDF, DOCX, TXT, MD)."
)
@click.option(
    "--prompt", "-p", "prompt_text",
    type=str,
    help="Direct text prompt for slide generation."
)
@click.option(
    "--provider",
    type=click.Choice(["openai", "anthropic"], case_sensitive=False),
    default="openai",
    show_default=True,
    help="LLM provider to use."
)
@click.option(
    "--model", "-m",
    type=str,
    default=None,
    help="Override the default model name."
)
@click.option(
    "--slides", "-s",
    type=int,
    default=None,
    help="Number of slides to generate (default: auto)."
)
@click.option(
    "--svg-dir",
    type=click.Path(),
    default="./svg_output",
    show_default=True,
    help="Directory to save generated SVG files."
)
@click.option(
    "--output", "-o",
    type=click.Path(),
    default="./exports/presentation.pptx",
    show_default=True,
    help="Output path for the generated PPTX file."
)
def generate(input_path, prompt_text, provider, model, slides, svg_dir, output):
    """
    Full pipeline: Read input -> Generate SVGs via LLM -> Convert to PPTX.

    Provide either --input (file path) or --prompt (text string).

    \b
    Examples:
        python cli.py generate --input report.pdf --provider openai
        python cli.py generate --prompt "5-slide intro to machine learning"
        python cli.py generate -i notes.md -p "Focus on key findings" -s 8
    """
    print_banner()

    # ── Validate input ──────────────────────────────────────────────────
    if not input_path and not prompt_text:
        print_error("You must provide either --input or --prompt.")
        click.echo(f"\n  {Fore.WHITE}Usage examples:{Style.RESET_ALL}")
        click.echo(f"    python cli.py generate --input report.pdf")
        click.echo(f"    python cli.py generate --prompt \"Create a pitch deck\"")
        sys.exit(1)

    total_steps = 4
    start_time = time.time()

    # ── Step 1: Read Input ──────────────────────────────────────────────
    print_step(1, total_steps, "Reading input content...")

    content = ""

    if input_path:
        try:
            from file_reader import read_document
            content = read_document(input_path)
            print_success(f"Read {len(content):,} characters from {os.path.basename(input_path)}")
        except ImportError:
            print_error("file_reader module not found. Make sure file_reader.py is in the project directory.")
            sys.exit(1)
        except Exception as e:
            print_error(f"Failed to read input file: {e}")
            sys.exit(1)

    if prompt_text:
        if content:
            content = f"{content}\n\n---\n\nAdditional instructions: {prompt_text}"
            print_success(f"Added prompt instructions ({len(prompt_text)} chars)")
        else:
            content = prompt_text
            print_success(f"Using text prompt ({len(content)} chars)")

    # ── Step 2: Generate SVGs via LLM ───────────────────────────────────
    print_step(2, total_steps, f"Generating slides with {provider.upper()}...")

    try:
        from llm_engine import generate_slides
        svg_paths = generate_slides(
            content=content,
            provider=provider,
            model=model,
            num_slides=slides,
            output_dir=svg_dir
        )
        print_success(f"Generated {len(svg_paths)} slide(s) as SVG")

        if not svg_paths:
            print_error("No SVG slides were generated. Check the LLM response.")
            sys.exit(1)

    except ImportError:
        print_error("llm_engine module not found. Make sure llm_engine.py is in the project directory.")
        sys.exit(1)
    except ValueError as e:
        print_error(str(e))
        sys.exit(1)
    except Exception as e:
        print_error(f"LLM generation failed: {e}")
        sys.exit(1)

    # ── Step 3: Convert SVGs to PPTX ────────────────────────────────────
    print_step(3, total_steps, "Converting SVGs to native PowerPoint...")

    try:
        from svg_to_ppt import convert_svgs_to_pptx
        result_path = convert_svgs_to_pptx(svg_dir=svg_dir, output_path=output)
        print_success(f"Created PowerPoint presentation")
    except ImportError:
        print_error("svg_to_ppt module not found. Make sure svg_to_ppt.py is in the project directory.")
        sys.exit(1)
    except Exception as e:
        print_error(f"Conversion failed: {e}")
        sys.exit(1)

    # ── Step 4: Summary ─────────────────────────────────────────────────
    elapsed = time.time() - start_time
    print_step(4, total_steps, "Done!")

    click.echo(f"\n{Fore.GREEN}{Style.BRIGHT}{'=' * 55}")
    click.echo(f"  [OK] PRESENTATION GENERATED SUCCESSFULLY")
    click.echo(f"{'=' * 55}{Style.RESET_ALL}")
    click.echo(f"\n  {Fore.WHITE}Output:    {Fore.CYAN}{os.path.abspath(result_path)}{Style.RESET_ALL}")
    click.echo(f"  {Fore.WHITE}Slides:    {Fore.CYAN}{len(svg_paths)}{Style.RESET_ALL}")
    click.echo(f"  {Fore.WHITE}Provider:  {Fore.CYAN}{provider}{Style.RESET_ALL}")
    click.echo(f"  {Fore.WHITE}Time:      {Fore.CYAN}{elapsed:.1f}s{Style.RESET_ALL}")
    click.echo(f"  {Fore.WHITE}SVG Dir:   {Fore.CYAN}{os.path.abspath(svg_dir)}{Style.RESET_ALL}")
    click.echo(f"\n  {Fore.MAGENTA}Open the .pptx file in PowerPoint to edit your slides!{Style.RESET_ALL}\n")


# ─── Convert Command ─────────────────────────────────────────────────────────

@cli.command()
@click.option(
    "--svg-dir",
    type=click.Path(exists=True),
    default="./svg_output",
    show_default=True,
    help="Directory containing SVG slide files."
)
@click.option(
    "--output", "-o",
    type=click.Path(),
    default="./exports/presentation.pptx",
    show_default=True,
    help="Output path for the generated PPTX file."
)
def convert(svg_dir, output):
    """
    Convert existing SVG files to a native PowerPoint presentation.

    This skips the LLM generation step and directly converts SVG files
    found in the specified directory.

    \b
    Examples:
        python cli.py convert
        python cli.py convert --svg-dir ./my_svgs --output ./my_deck.pptx
    """
    print_banner()

    start_time = time.time()
    total_steps = 3

    # ── Step 1: Discover SVGs ───────────────────────────────────────────
    print_step(1, total_steps, f"Scanning {svg_dir} for SVG files...")

    svg_files = sorted(
        [f for f in os.listdir(svg_dir) if f.endswith('.svg')],
        key=lambda x: _natural_sort_key(x)
    )

    if not svg_files:
        print_error(f"No SVG files found in {os.path.abspath(svg_dir)}")
        click.echo(f"\n  {Fore.WHITE}Make sure your SVG files are in the directory:{Style.RESET_ALL}")
        click.echo(f"    {Fore.CYAN}{os.path.abspath(svg_dir)}{Style.RESET_ALL}")
        sys.exit(1)

    print_success(f"Found {len(svg_files)} SVG file(s)")
    for f in svg_files:
        print_info(f)

    # ── Step 2: Convert to PPTX ─────────────────────────────────────────
    print_step(2, total_steps, "Converting SVGs to native PowerPoint...")

    try:
        from svg_to_ppt import convert_svgs_to_pptx
        result_path = convert_svgs_to_pptx(svg_dir=svg_dir, output_path=output)
        print_success(f"Conversion complete")
    except ImportError:
        print_error("svg_to_ppt module not found. Make sure svg_to_ppt.py is in the project directory.")
        sys.exit(1)
    except Exception as e:
        print_error(f"Conversion failed: {e}")
        sys.exit(1)

    # ── Step 3: Summary ─────────────────────────────────────────────────
    elapsed = time.time() - start_time
    print_step(3, total_steps, "Done!")

    file_size = os.path.getsize(result_path) if os.path.exists(result_path) else 0
    size_str = _format_file_size(file_size)

    click.echo(f"\n{Fore.GREEN}{Style.BRIGHT}{'=' * 55}")
    click.echo(f"  [OK] CONVERSION COMPLETE")
    click.echo(f"{'=' * 55}{Style.RESET_ALL}")
    click.echo(f"\n  {Fore.WHITE}Output:    {Fore.CYAN}{os.path.abspath(result_path)}{Style.RESET_ALL}")
    click.echo(f"  {Fore.WHITE}Slides:    {Fore.CYAN}{len(svg_files)}{Style.RESET_ALL}")
    click.echo(f"  {Fore.WHITE}File size: {Fore.CYAN}{size_str}{Style.RESET_ALL}")
    click.echo(f"  {Fore.WHITE}Time:      {Fore.CYAN}{elapsed:.1f}s{Style.RESET_ALL}")
    click.echo(f"\n  {Fore.MAGENTA}Open the .pptx file in PowerPoint to edit your slides!{Style.RESET_ALL}\n")


# ─── Utility Functions ────────────────────────────────────────────────────────

def _natural_sort_key(filename):
    """
    Generate a sort key for natural ordering of filenames.
    e.g., slide_1.svg, slide_2.svg, ..., slide_10.svg (not slide_1, slide_10, slide_2)
    """
    import re
    parts = re.split(r'(\d+)', filename)
    return [int(p) if p.isdigit() else p.lower() for p in parts]


def _format_file_size(size_bytes):
    """Format file size in human-readable format."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    else:
        return f"{size_bytes / (1024 * 1024):.1f} MB"


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    cli()
