"""
Input Handler Module

Unified interface for extracting text from various file formats
(text, PDF, images) with format auto-detection and error handling.

Supported formats:
- TEXT: Plain text files (.txt)
- PDF: PDF documents (.pdf)
- IMAGE: Images with OCR (.jpg, .png, .bmp, .gif, .tiff)

Usage:
    from src.input_handler import InputHandlerFactory, InputFormat
    
    # Auto-detect format and extract
    text = InputHandlerFactory.extract_text("/path/to/file.pdf")
    
    # Explicit format
    text = InputHandlerFactory.extract_text(
        "/path/to/file.pdf",
        format_type=InputFormat.PDF
    )
    
    # From bytes
    text = InputHandlerFactory.extract_text_from_bytes(
        file_bytes,
        filename="file.pdf"
    )
"""

from src.input_handler.base import (
    InputHandler,
    InputFormat,
    InputValidationError,
    InputExtractionError,
    TextHandler,
    InputHandlerFactory,
)
from src.input_handler.pdf_handler import PDFHandler
from src.input_handler.image_handler import ImageHandler

# Register handlers
InputHandlerFactory.register_handler(InputFormat.PDF, PDFHandler)
InputHandlerFactory.register_handler(InputFormat.IMAGE, ImageHandler)

__all__ = [
    "InputHandler",
    "InputFormat",
    "InputValidationError",
    "InputExtractionError",
    "TextHandler",
    "PDFHandler",
    "ImageHandler",
    "InputHandlerFactory",
]
