import io

from fastapi.testclient import TestClient
from pypdf import PdfWriter


def test_process_csv_deduplicates_and_returns_hash(client: TestClient) -> None:
    # Arrange
    csv_bytes = b" id, kwota \n1,100\n1,100\n"

    # Act
    response = client.post(
        "/api/v1/documents/process",
        files={"file": ("raport.csv", csv_bytes, "text/csv")},
    )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["file_type"] == "CSV"
    assert data["rows_total"] == 2
    assert data["rows_cleaned"] == 1
    assert data ["columns"] == ["id", "kwota"]
    assert len(data["hash"]) == 64


def test_process_empty_file_returns_400(client: TestClient) -> None:
    # Arrange
    csv_bytes = b""

    # Act
    response = client.post(
        "/api/v1/documents/process",
        files={"file": ("raport.csv", csv_bytes, "text/csv")},
    )

    # Assert
    assert response.status_code == 400


def test_process_unsupported_extension_returns_501(client: TestClient) -> None:
    # Arrange
    txt_file = b"hello"

    # Act
    response = client.post(
        "/api/v1/documents/process",
        files={"file": ("notes.txt", txt_file, "text/plain")},
    )

    # Assert
    assert response.status_code == 501


def test_process_corrupted_pdf_returns_400(client: TestClient) -> None:
    # Arrange
    pdf_file = b"not-a-pdf"

    # Act
    response = client.post(
        "/api/v1/documents/process",
        files={"file": ("bad.pdf", pdf_file, "application/pdf")},
    )

    # Assert
    assert response.status_code == 400


def test_process_pdf_detects_empty_page_anomaly(client: TestClient) -> None:
    # Arrange
    buffer = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.write(buffer)
    pdf_bytes = buffer.getvalue()

    # Act
    response = client.post(
        "/api/v1/documents/process",
        files={"file": ("manual.pdf", pdf_bytes, "application/pdf")},
    )

    # Assert
    assert response.status_code == 200
    data = response.json()
    assert data["file_type"] == "PDF"
    assert data["anomalies_found"] == 1