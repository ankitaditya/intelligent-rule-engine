"""
Input Handler Base Classes and Factory

Provides abstract interface for extracting text from various file formats
(text, PDF, images). Uses strategy pattern for pluggable handlers.

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
from abc import ABC, abstractmethod
from enum import Enum
from typing import Optional, Dict, Any, Tuple
import os


logger = logging.getLogger(__name__)


class InputFormat(Enum):
    """Supported input file formats."""
    TEXT = "text"
    PDF = "pdf"
    IMAGE = "image"  # JPG, PNG, BMP, GIF, TIFF


class InputValidationError(Exception):
    """Raised when input validation fails."""
    pass


class InputExtractionError(Exception):
    """Raised when text extraction fails."""
    pass


class InputHandler(ABC):
    """
    Abstract base class for input handlers.
    
    Subclasses must implement extract_text() to convert file content
    to plain text for rule evaluation.
    """

    # File size limits (in bytes)
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB default

    # Supported extensions per handler
    SUPPORTED_EXTENSIONS = []

    def __init__(self, max_file_size: Optional[int] = None):
        """
        Initialize handler.

        Args:
            max_file_size: Optional override for max file size (bytes)
        """
        self.max_file_size = max_file_size or self.MAX_FILE_SIZE

    def validate_file(self, file_path: str) -> Tuple[bool, str]:
        """
        Validate input file before extraction.

        Args:
            file_path: Path to file

        Returns:
            Tuple of (is_valid: bool, message: str)
        """
        # Check file exists
        if not os.path.exists(file_path):
            return False, f"File not found: {file_path}"

        # Check file size
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            return False, "File is empty"

        if file_size > self.max_file_size:
            return False, f"File too large: {file_size} bytes (max: {self.max_file_size})"

        # Check extension (if specified)
        if self.SUPPORTED_EXTENSIONS:
            _, ext = os.path.splitext(file_path)
            ext = ext.lower()
            if ext not in self.SUPPORTED_EXTENSIONS:
                return False, f"Unsupported file extension: {ext}"

        return True, "OK"

    def validate_content(self, content: bytes) -> Tuple[bool, str]:
        """
        Validate file content.

        Args:
            content: Raw file bytes

        Returns:
            Tuple of (is_valid: bool, message: str)
        """
        if not content or len(content) == 0:
            return False, "Content is empty"

        if len(content) > self.max_file_size:
            return False, f"Content too large: {len(content)} bytes"

        return True, "OK"

    @abstractmethod
    def extract_text(self, file_path: str) -> str:
        """
        Extract text from file.

        Args:
            file_path: Path to input file

        Returns:
            Extracted text content

        Raises:
            InputValidationError: If file validation fails
            InputExtractionError: If extraction fails
        """
        pass

    @abstractmethod
    def extract_text_from_bytes(self, content: bytes, filename: str = "") -> str:
        """
        Extract text from file bytes.

        Args:
            content: Raw file bytes
            filename: Original filename (for validation)

        Returns:
            Extracted text content

        Raises:
            InputValidationError: If content validation fails
            InputExtractionError: If extraction fails
        """
        pass


class TextHandler(InputHandler):
    """Handler for plain text input."""

    SUPPORTED_EXTENSIONS = [".txt", ".text"]
    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB for text

    def extract_text(self, file_path: str) -> str:
        """Extract text from .txt file."""
        try:
            is_valid, msg = self.validate_file(file_path)
            if not is_valid:
                raise InputValidationError(msg)

            with open(file_path, "r", encoding="utf-8") as f:
                text = f.read()

            logger.debug(f"Extracted {len(text)} characters from text file: {file_path}")
            return text

        except InputValidationError:
            raise
        except Exception as e:
            logger.error(f"Failed to extract text: {e}")
            raise InputExtractionError(f"Text extraction failed: {e}")

    def extract_text_from_bytes(self, content: bytes, filename: str = "") -> str:
        """Extract text from bytes."""
        try:
            is_valid, msg = self.validate_content(content)
            if not is_valid:
                raise InputValidationError(msg)

            text = content.decode("utf-8")
            logger.debug(f"Extracted {len(text)} characters from text bytes")
            return text

        except InputValidationError:
            raise
        except Exception as e:
            logger.error(f"Failed to extract text from bytes: {e}")
            raise InputExtractionError(f"Text extraction from bytes failed: {e}")


class InputHandlerFactory:
    """Factory for creating appropriate input handlers."""

    _handlers = {
        InputFormat.TEXT: TextHandler,
        # PDF and Image handlers added in separate modules
    }

    @classmethod
    def register_handler(
        cls, format_type: InputFormat, handler_class: type
    ):
        """Register a custom handler."""
        cls._handlers[format_type] = handler_class
        logger.debug(f"Registered handler for {format_type}")

    @classmethod
    def get_handler(cls, format_type: InputFormat) -> InputHandler:
        """
        Get handler instance for format type.

        Args:
            format_type: InputFormat enum value

        Returns:
            Instantiated handler

        Raises:
            ValueError: If format not supported
        """
        if format_type not in cls._handlers:
            raise ValueError(f"Unsupported format: {format_type}")

        handler_class = cls._handlers[format_type]
        return handler_class()

    @classmethod
    def detect_format(cls, file_path: str) -> InputFormat:
        """
        Auto-detect file format from extension.

        Args:
            file_path: Path to file

        Returns:
            Detected InputFormat

        Raises:
            ValueError: If format cannot be detected
        """
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()

        # Map extensions to formats
        ext_map = {
            ".txt": InputFormat.TEXT,
            ".text": InputFormat.TEXT,
            ".pdf": InputFormat.PDF,
            ".jpg": InputFormat.IMAGE,
            ".jpeg": InputFormat.IMAGE,
            ".png": InputFormat.IMAGE,
            ".bmp": InputFormat.IMAGE,
            ".gif": InputFormat.IMAGE,
            ".tiff": InputFormat.IMAGE,
            ".tif": InputFormat.IMAGE,
        }

        if ext not in ext_map:
            raise ValueError(f"Unknown file extension: {ext}")

        return ext_map[ext]

    @classmethod
    def extract_text(
        cls,
        file_path: str,
        format_type: Optional[InputFormat] = None
    ) -> str:
        """
        Extract text from file with auto-detection.

        Args:
            file_path: Path to input file
            format_type: Optional format (auto-detected if not provided)

        Returns:
            Extracted text

        Raises:
            ValueError: If format cannot be determined
            InputValidationError: If file validation fails
            InputExtractionError: If extraction fails
        """
        try:
            if format_type is None:
                format_type = cls.detect_format(file_path)

            handler = cls.get_handler(format_type)
            text = handler.extract_text(file_path)
            logger.info(f"Extracted text from {file_path} ({format_type.value})")
            return text

        except Exception as e:
            logger.error(f"Failed to extract text: {e}")
            raise

    @classmethod
    def extract_text_from_bytes(
        cls,
        content: bytes,
        filename: str = "",
        format_type: Optional[InputFormat] = None
    ) -> str:
        """
        Extract text from file bytes with auto-detection.

        Args:
            content: Raw file bytes
            filename: Filename for auto-detection
            format_type: Optional format (auto-detected if not provided)

        Returns:
            Extracted text

        Raises:
            ValueError: If format cannot be determined
            InputValidationError: If content validation fails
            InputExtractionError: If extraction fails
        """
        try:
            if format_type is None and filename:
                format_type = cls.detect_format(filename)

            if format_type is None:
                # Default to TEXT if cannot detect
                logger.debug("Could not detect format, defaulting to TEXT")
                format_type = InputFormat.TEXT

            handler = cls.get_handler(format_type)
            text = handler.extract_text_from_bytes(content, filename)
            logger.info(f"Extracted text from bytes ({format_type.value})")
            return text

        except Exception as e:
            logger.error(f"Failed to extract text from bytes: {e}")
            raise
