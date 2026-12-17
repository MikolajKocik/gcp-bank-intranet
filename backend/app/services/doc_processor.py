"""Document processing service for parsing, cleaning, and summarizing uploaded files."""

from __future__ import annotations

import io
from collections.abc import Iterator
from hashlib import sha256

import pandas as pd
from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.models.schemas import KeyMetric, ProcessedDocumentResult
from app.services.gemini_service import GeminiService


class DocumentService:
    def __init__(self, gemini_service: GeminiService) -> None:
        self._gemini = gemini_service

    def process_document(self, filename: str, raw: bytes) -> ProcessedDocumentResult:
        ext = filename.rsplit(".", 1)[-1].upper() if "." in filename else ""

        if ext not in {"CSV", "PDF"}:
            raise NotImplementedError(
                f"Processing for .{ext.lower() or 'unknown'} files is not implemented yet."
            )

        file_hash = sha256(raw).hexdigest()

        if ext == "CSV":
            return self._process_csv(filename, raw, file_hash)
        return self._process_pdf(filename, raw, file_hash)

    @staticmethod
    def _iter_pdf_pages(raw: bytes) -> Iterator[tuple[int, str]]:
        try:
            reader = PdfReader(io.BytesIO(raw))
        except PdfReadError as exc:
            raise ValueError(f"Pdf cannot be processed due to '{exc}'") from exc

        for page_num, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            yield page_num, text

    def _process_csv(self, filename: str, raw: bytes, file_hash: str) -> ProcessedDocumentResult:
        try:
            df = pd.read_csv(io.BytesIO(raw))
        except (pd.errors.EmptyDataError, 
            pd.errors.ParserError, UnicodeDecodeError) as exc:
            raise ValueError(f"Invalid CSV file: {exc}") from exc

        df_clean = df.dropna(how="all")
        df_clean = df_clean.drop_duplicates()

        if df_clean.empty:
            raise ValueError("CSV file contains no data rows.")
            
        rows = len(df)
        columns = [str(col).strip() for col in df_clean.columns]

        df_clean.columns = columns
        preview = df_clean.head(50).fillna("").to_dict(orient="records")

        summary = self._gemini.summarize_document(
            filename=filename,
            file_type="CSV",
            columns=columns,
            preview_rows=preview,
            anomalies=[],
        )

        return ProcessedDocumentResult(
            filename=filename,
            file_type="CSV",
            rows_total=rows,
            rows_cleaned=len(df_clean),
            anomalies_found=0,
            gemini_summary=summary,
            key_metrics=[
                KeyMetric(label="Wiersze ogółem", value=str(rows)),
                KeyMetric(label="Po czyszczeniu", value=str(len(df_clean))),
                KeyMetric(label="Kolumny", value=str(len(columns))),
                KeyMetric(label="Format", value="CSV"),
            ],
            anomalies=[],
            columns=columns,
            preview_rows=preview,
            hash=file_hash,
        )

    def _process_pdf(self, filename: str, raw: bytes, file_hash: str) -> ProcessedDocumentResult:
        if not raw:
            raise ValueError("Provided content has no data to process.")

        pages_total = 0
        pages_with_text = 0
        anomalies: list[str] = []
        preview: list[dict[str, str | int | float]] = []

        for page_num, text in DocumentService._iter_pdf_pages(raw):
            pages_total += 1
            if not text:
                anomalies.append(f"Page {page_num}: no content.")
            else:
                pages_with_text += 1
            
            if len(preview) < 50:
                preview.append({"Page": page_num, "Chars": len(text), "Piece": text[:300]})
        
        if pages_total == 0:
            raise ValueError("PDF file contains no pages.")

        columns = ["Page", "Chars", "Piece"]
        summary = self._gemini.summarize_document(
            filename=filename,
            file_type="PDF",
            columns=columns,
            preview_rows=preview,
            anomalies=anomalies,
        )

        return ProcessedDocumentResult(
            filename=filename,
            file_type="PDF",
            rows_total=pages_total,
            rows_cleaned=pages_with_text,
            anomalies_found=len(anomalies),
            gemini_summary=summary,
            key_metrics=[
                KeyMetric(label="Strony ogółem", value=str(pages_total)),
                KeyMetric(label="Strony z tekstem", value=str(pages_with_text)),
                KeyMetric(label="Anomalie", value=str(len(anomalies))),
                KeyMetric(label="Format", value="PDF"),
            ],
            anomalies=anomalies,
            columns=columns,
            preview_rows=preview,
            hash=file_hash,
         )
