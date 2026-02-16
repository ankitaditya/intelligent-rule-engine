"""
PDF Input Handler

Extracts text from PDF files using pdfplumber with support for
multi-page documents, layout preservation, and error handling.

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
from typing import Optional
import os

try:
    import pdfplumber
except ImportError:
    raise ImportError(
        "pdfplumber is required for PDF support. Install with: pip install pdfplumber"
    )

from src.input_handler.base import (
    InputHandler,
    InputValidationError,
    InputExtractionError,
)


logger = logging.getLogger(__name__)


class PDFHandler(InputHandler):
    """Handler for extracting text from PDF files."""

    SUPPORTED_EXTENSIONS = [".pdf"]
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB for PDFs

    def __init__(
        self,
        max_file_size: Optional[int] = None,
        max_pages: int = 500,
        include_metadata: bool = False,
    ):
        """
        Initialize PDF handler.

        Args:
            max_file_size: Max file size in bytes
            max_pages: Max pages to extract (default 500)
            include_metadata: Include document metadata in output
        """
        super().__init__(max_file_size)
        self.max_pages = max_pages
        self.include_metadata = include_metadata

    def extract_text(self, file_path: str) -> str:
        """
        Extract text from PDF file.

        Args:
            file_path: Path to PDF file

        Returns:
            Extracted text content

        Raises:
            InputValidationError: If file validation fails
            InputExtractionError: If extraction fails
        """
        try:
            is_valid, msg = self.validate_file(file_path)
            if not is_valid:
                raise InputValidationError(msg)

            with pdfplumber.open(file_path) as pdf:
                # Check page count
                page_count = len(pdf.pages)
                if page_count > self.max_pages:
                    logger.warning(
                        f"PDF has {page_count} pages, limiting to {self.max_pages}"
                    )
                    page_count = self.max_pages

                # Extract text from each page
                text_parts = []

                if self.include_metadata:
                    metadata = pdf.metadata
                    if metadata:
                        text_parts.append(
                            f"[METADATA]\nTitle: {metadata.get('Title', 'N/A')}\n"
                            f"Author: {metadata.get('Author', 'N/A')}\n"
                            f"Subject: {metadata.get('Subject', 'N/A')}\n\n"
                        )

                for page_num, page in enumerate(pdf.pages[:page_count], 1):
                    try:
                        text_parts.append(f"\n--- Page {page_num} ---\n")
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
                        else:
                            logger.debug(f"No text extracted from page {page_num}")
                    except Exception as e:
                        logger.warning(f"Failed to extract text from page {page_num}: {e}")
                        continue

                extracted_text = "".join(text_parts).strip()

                logger.info(
                    f"Successfully extracted {len(extracted_text)} characters "
                    f"from {page_count} pages of PDF: {file_path}"
                )

                return extracted_text

        except InputValidationError:
            raise
        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            raise InputExtractionError(f"Failed to extract text from PDF: {e}")

    def extract_text_from_bytes(
        self, content: bytes, filename: str = ""
    ) -> str:
        """
        Extract text from PDF bytes.

        Args:
            content: PDF file bytes
            filename: Optional original filename

        Returns:
            Extracted text content

        Raises:
            InputValidationError: If content validation fails
            InputExtractionError: If extraction fails
        """
        try:
            is_valid, msg = self.validate_content(content)
            if not is_valid:
                raise InputValidationError(msg)

            # Create temporary file for pdfplumber
            import tempfile

            with tempfile.NamedTemporaryFile(
                suffix=".pdf", delete=False
            ) as temp_file:
                temp_file.write(content)
                temp_path = temp_file.name

            try:
                # Use extract_text to process the temp file
                extracted_text = self.extract_text(temp_path)
                return extracted_text
            finally:
                # Clean up temp file
                if os.path.exists(temp_path):
                    os.unlink(temp_path)

        except InputValidationError:
            raise
        except Exception as e:
            logger.error(f"PDF extraction from bytes failed: {e}")
            raise InputExtractionError(f"Failed to extract text from PDF bytes: {e}")

    def get_page_count(self, file_path: str) -> int:
        """
        Get total page count from PDF.

        Args:
            file_path: Path to PDF file

        Returns:
            Number of pages
        """
        try:
            with pdfplumber.open(file_path) as pdf:
                return len(pdf.pages)
        except Exception as e:
            logger.error(f"Failed to get page count: {e}")
            return 0

    def get_metadata(self, file_path: str) -> dict:
        """
        Extract PDF metadata.

        Args:
            file_path: Path to PDF file

        Returns:
            Dictionary of metadata (title, author, etc.)
        """
        try:
            with pdfplumber.open(file_path) as pdf:
                return pdf.metadata or {}
        except Exception as e:
            logger.error(f"Failed to extract metadata: {e}")
            return {}

    def extract_tables(self, file_path: str, page_num: int = 0) -> list:
        """
        Extract tables from a specific page.

        Args:
            file_path: Path to PDF file
            page_num: Page number (0-indexed)

        Returns:
            List of extracted tables
        """
        try:
            with pdfplumber.open(file_path) as pdf:
                if page_num >= len(pdf.pages):
                    logger.warning(f"Page {page_num} does not exist")
                    return []

                page = pdf.pages[page_num]
                tables = page.extract_tables()
                return tables or []
        except Exception as e:
            logger.error(f"Failed to extract tables: {e}")
            return []
