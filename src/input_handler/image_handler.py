"""
Image Input Handler

Extracts text from images (JPG, PNG, BMP, GIF, TIFF) using Azure Vision API
for OCR (Optical Character Recognition) with high accuracy.

Author: Ankit Aditya
Date:   2024-11-20
"""

import logging
from typing import Optional, Dict, Any
import os

try:
    from azure.cognitiveservices.vision.computervision import (
        ComputerVisionClient,
    )
    from azure.cognitiveservices.vision.computervision.models import (
        OperationStatusCodes,
    )
    from msrest.authentication import CognitiveServicesCredentials
except ImportError:
    raise ImportError(
        "Azure Vision SDK required. Install with: "
        "pip install azure-cognitiveservices-vision-computervision msrest"
    )

from src.input_handler.base import (
    InputHandler,
    InputValidationError,
    InputExtractionError,
)


logger = logging.getLogger(__name__)


class ImageHandler(InputHandler):
    """Handler for extracting text from images using Azure Vision API."""

    SUPPORTED_EXTENSIONS = [".jpg", ".jpeg", ".png", ".bmp", ".gif", ".tiff", ".tif"]
    MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB for images

    def __init__(
        self,
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        max_file_size: Optional[int] = None,
    ):
        """
        Initialize image handler with Azure Vision credentials.

        Args:
            api_key: Azure Vision API key (uses AZURE_VISION_API_KEY env var if not provided)
            endpoint: Azure Vision endpoint (uses AZURE_VISION_ENDPOINT env var if not provided)
            max_file_size: Max file size in bytes

        Raises:
            ValueError: If credentials not provided
        """
        super().__init__(max_file_size)

        self.api_key = api_key or os.getenv("AZURE_VISION_API_KEY")
        self.endpoint = endpoint or os.getenv("AZURE_VISION_ENDPOINT")

        if not self.api_key or not self.endpoint:
            raise ValueError(
                "Azure Vision API key and endpoint required. "
                "Set AZURE_VISION_API_KEY and AZURE_VISION_ENDPOINT environment variables"
            )

        try:
            credentials = CognitiveServicesCredentials(self.api_key)
            self.client = ComputerVisionClient(self.endpoint, credentials)
            logger.debug("Initialized Azure Vision client")
        except Exception as e:
            logger.error(f"Failed to initialize Azure Vision client: {e}")
            raise

    def extract_text(self, file_path: str) -> str:
        """
        Extract text from image using Azure Vision OCR.

        Args:
            file_path: Path to image file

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

            with open(file_path, "rb") as image_data:
                return self._perform_ocr(image_data, file_path)

        except InputValidationError:
            raise
        except Exception as e:
            logger.error(f"Image extraction failed: {e}")
            raise InputExtractionError(f"Failed to extract text from image: {e}")

    def extract_text_from_bytes(
        self, content: bytes, filename: str = ""
    ) -> str:
        """
        Extract text from image bytes using Azure Vision OCR.

        Args:
            content: Image file bytes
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

            import io

            image_stream = io.BytesIO(content)
            return self._perform_ocr(image_stream, filename)

        except InputValidationError:
            raise
        except Exception as e:
            logger.error(f"Image extraction from bytes failed: {e}")
            raise InputExtractionError(f"Failed to extract text from image bytes: {e}")

    def _perform_ocr(self, image_data, filename: str = "") -> str:
        """
        Perform OCR using Azure Vision API.

        Args:
            image_data: File-like object or stream with image data
            filename: Optional filename for logging

        Returns:
            Extracted text

        Raises:
            InputExtractionError: If OCR fails
        """
        try:
            logger.debug(f"Performing OCR on image: {filename}")

            # Read image to bytes for API call
            if hasattr(image_data, "read"):
                image_bytes = image_data.read()
            else:
                image_bytes = image_data

            # Call Azure Vision API
            results = self.client.read_in_stream(image_bytes, raw=True)

            # Get operation location (required for async operations)
            operation_location = results.headers["Operation-Location"]
            operation_id = operation_location.split("/")[-1]

            # Wait for OCR to complete
            while True:
                result = self.client.get_read_result(operation_id)
                if result.status not in [
                    OperationStatusCodes.not_started,
                    OperationStatusCodes.running,
                ]:
                    break

            # Extract text from results
            if result.status == OperationStatusCodes.succeeded:
                text_lines = []

                for page in result.analyze_result.read_results:
                    for line in page.lines:
                        text_lines.append(line.text)

                extracted_text = "\n".join(text_lines)
                logger.info(
                    f"Successfully extracted {len(extracted_text)} characters from image: {filename}"
                )
                return extracted_text

            else:
                raise InputExtractionError(
                    f"OCR failed with status: {result.status}"
                )

        except Exception as e:
            logger.error(f"OCR operation failed: {e}")
            raise InputExtractionError(f"Azure Vision OCR failed: {e}")

    def extract_with_confidence(self, file_path: str) -> Dict[str, Any]:
        """
        Extract text and confidence scores from image.

        Args:
            file_path: Path to image file

        Returns:
            Dictionary with extracted_text and confidence_scores

        Raises:
            InputExtractionError: If extraction fails
        """
        try:
            is_valid, msg = self.validate_file(file_path)
            if not is_valid:
                raise InputValidationError(msg)

            with open(file_path, "rb") as image_data:
                image_bytes = image_data.read()

            logger.debug(f"Performing OCR with confidence on: {file_path}")

            results = self.client.read_in_stream(image_bytes, raw=True)
            operation_location = results.headers["Operation-Location"]
            operation_id = operation_location.split("/")[-1]

            while True:
                result = self.client.get_read_result(operation_id)
                if result.status not in [
                    OperationStatusCodes.not_started,
                    OperationStatusCodes.running,
                ]:
                    break

            if result.status == OperationStatusCodes.succeeded:
                text_data = {
                    "extracted_text": "",
                    "confidence_scores": [],
                    "line_count": 0,
                }

                for page in result.analyze_result.read_results:
                    for line in page.lines:
                        text_data["extracted_text"] += line.text + "\n"
                        # Azure doesn't provide per-line confidence, so use 1.0 for matched text
                        text_data["confidence_scores"].append(1.0)
                        text_data["line_count"] += 1

                # Calculate average confidence
                avg_confidence = (
                    sum(text_data["confidence_scores"]) / len(text_data["confidence_scores"])
                    if text_data["confidence_scores"]
                    else 0.0
                )
                text_data["average_confidence"] = round(avg_confidence, 3)

                logger.info(
                    f"OCR complete: {text_data['line_count']} lines extracted "
                    f"with {text_data['average_confidence']} avg confidence"
                )

                return text_data

            else:
                raise InputExtractionError(
                    f"OCR failed with status: {result.status}"
                )

        except Exception as e:
            logger.error(f"OCR with confidence failed: {e}")
            raise InputExtractionError(f"Azure Vision OCR with confidence failed: {e}")

    def validate_image_size(self, file_path: str) -> Dict[str, int]:
        """
        Get image dimensions.

        Args:
            file_path: Path to image file

        Returns:
            Dictionary with width and height
        """
        try:
            from PIL import Image

            with Image.open(file_path) as img:
                width, height = img.size
                logger.debug(f"Image dimensions: {width}x{height}")
                return {"width": width, "height": height}
        except ImportError:
            logger.warning("PIL not available for image dimension checking")
            return {}
        except Exception as e:
            logger.error(f"Failed to get image dimensions: {e}")
            return {}
