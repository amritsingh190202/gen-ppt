"""LLM Engine — communicates with OpenAI or Anthropic to generate SVG slides."""

import glob
import os
import re
import sys
from typing import Optional

from colorama import Fore, Style, init as colorama_init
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

# ---------------------------------------------------------------------------
# Initialisation
# ---------------------------------------------------------------------------
colorama_init(autoreset=True)
load_dotenv()

# Directory that contains *this* file (used to locate system_instructions.md)
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_system_instructions() -> str:
    """Load the system-instruction prompt from ``system_instructions.md``.

    The file is expected to live in the same directory as this module.

    Returns:
        The full text of the system instructions.

    Raises:
        FileNotFoundError: If ``system_instructions.md`` cannot be found.
    """
    path = os.path.join(_THIS_DIR, "system_instructions.md")
    if not os.path.isfile(path):
        raise FileNotFoundError(
            f"System instructions file not found at: {path}\n"
            "Please create 'system_instructions.md' in the same directory as llm_engine.py."
        )
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def extract_svgs_from_response(response_text: str) -> list[str]:
    """Parse the LLM response and extract individual SVG strings.

    The function tries three strategies in order:

    1. Fenced code blocks tagged ``svg`` (i.e. ````svg … ``` ``).
    2. Raw ``<svg …>…</svg>`` blocks that are **not** inside a code fence.
    3. As a last resort, any substring starting with ``<svg`` and ending with
       ``</svg>`` (handles malformed fences or partial output).

    Args:
        response_text: The raw text returned by the LLM.

    Returns:
        A list of SVG markup strings.  May be empty if nothing is found.
    """
    svgs: list[str] = []

    # --- Strategy 1: fenced ```svg … ``` blocks ---
    fenced_pattern = re.compile(
        r"```svg\s*\n(.*?)```", re.DOTALL | re.IGNORECASE
    )
    fenced_matches = fenced_pattern.findall(response_text)
    if fenced_matches:
        svgs.extend(match.strip() for match in fenced_matches)
        return svgs

    # --- Strategy 2: raw <svg>…</svg> blocks ---
    raw_pattern = re.compile(
        r"(<svg[\s\S]*?</svg>)", re.DOTALL | re.IGNORECASE
    )
    raw_matches = raw_pattern.findall(response_text)
    if raw_matches:
        svgs.extend(match.strip() for match in raw_matches)
        return svgs

    # --- Strategy 3: loose <svg … </svg> fragments ---
    loose_pattern = re.compile(
        r"(<svg\b[\s\S]*?</svg\s*>)", re.DOTALL | re.IGNORECASE
    )
    loose_matches = loose_pattern.findall(response_text)
    if loose_matches:
        svgs.extend(match.strip() for match in loose_matches)

    return svgs


def save_svgs(svgs: list[str], output_dir: str = "./svg_output") -> list[str]:
    """Save a list of SVG strings as numbered slide files.

    Any pre-existing ``.svg`` files in *output_dir* are removed before
    writing so that stale slides from a previous run do not linger.

    Args:
        svgs: List of SVG markup strings to save.
        output_dir: Directory in which to write the files.

    Returns:
        A list of absolute paths to the saved SVG files.
    """
    os.makedirs(output_dir, exist_ok=True)

    # Clear old SVGs
    for old_file in glob.glob(os.path.join(output_dir, "*.svg")):
        try:
            os.remove(old_file)
        except OSError:
            pass

    saved_paths: list[str] = []
    for idx, svg_content in enumerate(svgs, start=1):
        filename = f"slide_{idx}.svg"
        filepath = os.path.join(output_dir, filename)
        with open(filepath, "w", encoding="utf-8") as fh:
            fh.write(svg_content)
        saved_paths.append(os.path.abspath(filepath))
        print(
            f"{Fore.GREEN}  [OK] Saved{Style.RESET_ALL} {Fore.CYAN}{filename}{Style.RESET_ALL}"
        )

    return saved_paths


# ---------------------------------------------------------------------------
# Provider-specific generators
# ---------------------------------------------------------------------------

def generate_with_openai(
    content: str,
    model: str = "gpt-4o",
    num_slides: Optional[int] = None,
) -> str:
    """Send content to the OpenAI Chat Completions API and return the response.

    Args:
        content: The source document text to turn into slides.
        model: OpenAI model identifier (default ``gpt-4o``).
        num_slides: Optional desired number of slides.

    Returns:
        The raw assistant message text from the API.

    Raises:
        ValueError: If the ``OPENAI_API_KEY`` environment variable is not set.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is not set.\n"
            "Set it in your environment or in a .env file:\n"
            "  export OPENAI_API_KEY='sk-…'"
        )

    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError(
            "The openai package is required. Install it with:  pip install openai"
        )

    client = OpenAI(api_key=api_key)
    system_prompt = load_system_instructions()

    user_message = f"Here is the content to convert into presentation slides:\n\n{content}"
    if num_slides is not None:
        user_message += (
            f"\n\nPlease generate exactly {num_slides} slides for this presentation."
        )

    print(f"{Fore.YELLOW}[...] Calling OpenAI ({model})...{Style.RESET_ALL}")

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=0.7,
            max_tokens=16000,
        )
        return response.choices[0].message.content
    except Exception as exc:
        print(
            f"{Fore.RED}[X] OpenAI API error:{Style.RESET_ALL} {exc}\n"
            "  • Verify your API key is valid and has sufficient quota.\n"
            "  • Check https://status.openai.com for outages."
        )
        raise


def generate_with_anthropic(
    content: str,
    model: str = "claude-sonnet-4-20250514",
    num_slides: Optional[int] = None,
) -> str:
    """Send content to the Anthropic Messages API and return the response.

    Args:
        content: The source document text to turn into slides.
        model: Anthropic model identifier (default ``claude-sonnet-4-20250514``).
        num_slides: Optional desired number of slides.

    Returns:
        The raw assistant message text from the API.

    Raises:
        ValueError: If the ``ANTHROPIC_API_KEY`` environment variable is not set.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError(
            "ANTHROPIC_API_KEY is not set.\n"
            "Set it in your environment or in a .env file:\n"
            "  export ANTHROPIC_API_KEY='sk-ant-…'"
        )

    try:
        from anthropic import Anthropic
    except ImportError:
        raise ImportError(
            "The anthropic package is required. Install it with:  pip install anthropic"
        )

    client = Anthropic(api_key=api_key)
    system_prompt = load_system_instructions()

    user_message = f"Here is the content to convert into presentation slides:\n\n{content}"
    if num_slides is not None:
        user_message += (
            f"\n\nPlease generate exactly {num_slides} slides for this presentation."
        )

    print(f"{Fore.YELLOW}[...] Calling Anthropic ({model})...{Style.RESET_ALL}")

    try:
        response = client.messages.create(
            model=model,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
            max_tokens=16000,
        )
        return response.content[0].text
    except Exception as exc:
        print(
            f"{Fore.RED}[X] Anthropic API error:{Style.RESET_ALL} {exc}\n"
            "  • Verify your API key is valid and has sufficient quota.\n"
            "  • Check https://status.anthropic.com for outages."
        )
        raise


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def generate_slides(
    content: str,
    provider: str = "openai",
    model: Optional[str] = None,
    num_slides: Optional[int] = None,
    output_dir: str = "./svg_output",
) -> list[str]:
    """Generate SVG presentation slides from text content via an LLM.

    This is the **main entry point** for slide generation.  It:

    1. Dispatches to the requested LLM provider.
    2. Extracts SVG blocks from the response.
    3. Saves each SVG as a numbered slide file.

    Args:
        content: The source text to convert into slides.
        provider: ``"openai"`` or ``"anthropic"`` (case-insensitive).
        model: Model identifier override. If *None*, each provider uses its
               default model.
        num_slides: Optional desired number of slides.
        output_dir: Directory to write the SVG files into.

    Returns:
        A list of absolute paths to the saved SVG slide files.

    Raises:
        ValueError: If *provider* is not recognised or the API key is missing.
    """
    provider = provider.strip().lower()

    # --- Dispatch to the correct provider ---
    if provider == "openai":
        kwargs = {"content": content, "num_slides": num_slides}
        if model:
            kwargs["model"] = model
        raw_response = generate_with_openai(**kwargs)

    elif provider == "anthropic":
        kwargs = {"content": content, "num_slides": num_slides}
        if model:
            kwargs["model"] = model
        raw_response = generate_with_anthropic(**kwargs)

    else:
        raise ValueError(
            f"Unknown provider '{provider}'. Use 'openai' or 'anthropic'."
        )

    # --- Extract SVGs ---
    svgs = extract_svgs_from_response(raw_response)

    if not svgs:
        print(
            f"{Fore.RED}[!] No SVG slides found in the LLM response.{Style.RESET_ALL}\n"
            "   The model may not have followed the expected output format.\n"
            "   Try adjusting your system instructions or prompt."
        )
        return []

    # --- Save ---
    saved_paths = save_svgs(svgs, output_dir=output_dir)

    print(
        f"\n{Fore.GREEN}[OK] Generated {len(saved_paths)} slide(s){Style.RESET_ALL} "
        f"-> {Fore.CYAN}{os.path.abspath(output_dir)}{Style.RESET_ALL}"
    )

    return saved_paths
