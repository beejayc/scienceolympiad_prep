#!/usr/bin/env python3
"""Extract structured page-by-page text and outline metadata from source PDFs.

Automatically falls back to parallel local OCR (RapidOCR) for scanned/image-only pages
that contain fewer than 20 characters of embedded text.

Usage:
    python tools/extract_pdf.py --input input/biology/ --output output/biology/extracted_pdfs.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pymupdf

OCR_TEXT_THRESHOLD = 20
OCR_DPI = 150

_WORKER_OCR = None
_WORKER_PDF_PATH = None
_WORKER_DOC = None


def _init_ocr_worker(pdf_path_str: str) -> None:
    global _WORKER_OCR, _WORKER_PDF_PATH, _WORKER_DOC
    os.environ["OMP_NUM_THREADS"] = "1"
    from rapidocr_onnxruntime import RapidOCR

    _WORKER_OCR = RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1)
    _WORKER_PDF_PATH = pdf_path_str
    _WORKER_DOC = pymupdf.open(pdf_path_str)


def _ocr_page(page_num_1based: int) -> tuple[int, str]:
    page = _WORKER_DOC[page_num_1based - 1]
    scale = OCR_DPI / 72.0
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csRGB)
    img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, 3)
    result, _ = _WORKER_OCR(img)
    if not result:
        return page_num_1based, ""
    lines = [entry[1].strip() for entry in result if entry and len(entry) >= 2 and entry[1]]
    return page_num_1based, "\n".join(lines)


def extract_single_pdf(pdf_path: Path, enable_ocr: bool = True, workers: int | None = None) -> dict:
    doc = pymupdf.open(pdf_path)
    try:
        toc = [
            {"level": level, "title": title.strip(), "page": page}
            for level, title, page in doc.get_toc()
        ]
        pages: list[dict] = []
        ocr_needed: list[int] = []

        for idx, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            pages.append({"page": idx, "text": text, "ocr_used": False})
            if enable_ocr and len(text) < OCR_TEXT_THRESHOLD:
                ocr_needed.append(idx)

        page_count = len(doc)
    finally:
        doc.close()

    if ocr_needed:
        num_workers = workers or min(6, os.cpu_count() or 4)
        print(
            f"[OCR] {pdf_path.name}: {len(ocr_needed)}/{page_count} page(s) appear scanned; "
            f"running RapidOCR across {num_workers} worker(s)...",
            file=sys.stderr,
        )
        completed = 0
        total_ocr = len(ocr_needed)
        with ProcessPoolExecutor(
            max_workers=num_workers,
            initializer=_init_ocr_worker,
            initargs=(str(pdf_path.resolve()),),
        ) as pool:
            for page_num, ocr_text in pool.map(_ocr_page, ocr_needed):
                pages[page_num - 1]["text"] = ocr_text
                pages[page_num - 1]["ocr_used"] = True
                completed += 1
                if completed % 15 == 0 or completed == total_ocr:
                    print(f"[OCR] Progress: {completed}/{total_ocr} pages", file=sys.stderr, flush=True)

    return {
        "filename": pdf_path.name,
        "path": str(pdf_path.resolve()),
        "page_count": page_count,
        "ocr_pages": len(ocr_needed),
        "toc": toc,
        "pages": pages,
    }


def collect_pdfs(input_path: Path) -> list[Path]:
    if input_path.is_file():
        if input_path.suffix.lower() != ".pdf":
            raise ValueError(f"Expected a PDF file, got: {input_path}")
        return [input_path]
    if input_path.is_dir():
        pdfs = sorted(p for p in input_path.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
        if not pdfs:
            raise FileNotFoundError(f"No PDF files found in directory: {input_path}")
        return pdfs
    raise FileNotFoundError(f"Input path does not exist: {input_path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract text and TOC from one or more PDF files.")
    parser.add_argument("--input", "-i", required=True, help="Path to a PDF file or directory of PDFs.")
    parser.add_argument("--output", "-o", help="Path to write extracted JSON. Defaults to stdout.")
    parser.add_argument("--no-ocr", action="store_true", help="Disable automatic OCR fallback for scanned pages.")
    parser.add_argument("--workers", type=int, default=None, help="Number of parallel OCR workers.")
    args = parser.parse_args()

    pdfs = collect_pdfs(Path(args.input))
    result = {
        "source_pdfs": [p.name for p in pdfs],
        "documents": [
            extract_single_pdf(p, enable_ocr=not args.no_ocr, workers=args.workers)
            for p in pdfs
        ],
    }

    serialized = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(serialized, encoding="utf-8")
        print(f"Extracted {len(pdfs)} PDF(s) -> {out_path}")
    else:
        print(serialized)
    return 0


if __name__ == "__main__":
    sys.exit(main())
