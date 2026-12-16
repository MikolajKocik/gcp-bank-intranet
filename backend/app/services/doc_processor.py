"""Document processing service for parsing, cleaning, and summarizing uploaded files."""

from __future__ import annotations

import io

import pandas as pd

from app.models.schemas import KeyMetric, ProcessedDocumentResult


class DocumentService:

    @staticmethod
    def process_document(filename: str, raw: bytes) -> ProcessedDocumentResult:
        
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

        return ProcessedDocumentResult(
            filename=filename,
            file_type="CSV",
            rows_total=rows,
            rows_cleaned=len(df_clean),
            anomalies_found=0,
            gemini_summary="",
            key_metrics=[
                KeyMetric(label="Wiersze ogółem", value=str(rows)),
                KeyMetric(label="Po czyszczeniu", value=str(len(df_clean))),
                KeyMetric(label="Kolumny", value=str(len(columns))),
                KeyMetric(label="Format", value="CSV"),
            ],
            anomalies=[],
            columns=columns,
            preview_rows=preview,
        )
            