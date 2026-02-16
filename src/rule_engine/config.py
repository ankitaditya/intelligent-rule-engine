"""
Configuration loader for rule criteria and system settings.
Handles JSON and YAML parsing with caching for performance.
Author: Ankit Aditya
Date: 2024-11-14
"""

import os
import json
import yaml

from pathlib import Path


class ConfigLoader:
    """
    Loads rule criteria JSON and system settings YAML.
    Provides cached access for performance and centralized configuration handling.
    """

    def __init__(
        self,
        base_dir: str = None,
        criteria_file: str = "src/config/criteria/fctg-5-issue-type-version1.json",
        settings_file: str = "src/config/settings.yml"
    ):
        """
        Initialize config loader with default paths.

        :param base_dir: Project base directory (defaults to repo root).
        :param criteria_file: Path to JSON rule file.
        :param settings_file: Path to YAML settings.
        """

        self.base_dir = (
            Path(base_dir).resolve() if base_dir else Path(__file__).resolve().parents[2]
        )

        self.criteria_path = self.base_dir / criteria_file
        self.settings_path = self.base_dir / settings_file

        # Internal cache
        self._criteria_cache = None
        self._settings_cache = None

    # -------------------------------------------------------------
    # Load Criteria JSON
    # -------------------------------------------------------------
    def load_criteria(self):
        """
        Load and cache rule criteria JSON.

        :return: dict containing parsed rule definitions.
        """
        if self._criteria_cache is not None:
            return self._criteria_cache

        if not self.criteria_path.exists():
            raise FileNotFoundError(f"Criteria JSON not found at: {self.criteria_path}")

        try:
            with open(self.criteria_path, "r", encoding="utf-8") as f:
                self._criteria_cache = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in criteria file: {e}")

        return self._criteria_cache

    # -------------------------------------------------------------
    # Load Settings YAML
    # -------------------------------------------------------------
    def load_settings(self):
        """
        Load and cache system settings YAML.

        :return: dict containing configuration settings.
        """
        if self._settings_cache is not None:
            return self._settings_cache

        if not self.settings_path.exists():
            raise FileNotFoundError(f"Settings YAML not found at: {self.settings_path}")

        try:
            with open(self.settings_path, "r", encoding="utf-8") as f:
                self._settings_cache = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ValueError(f"Invalid YAML in settings file: {e}")

        return self._settings_cache

    # -------------------------------------------------------------
    # Utility Methods
    # -------------------------------------------------------------
    def get_genai_config(self):
        """
        Shortcut to retrieve genAI config block.
        """
        settings = self.load_settings()
        return settings.get("genai", {})

    def get_logging_config(self):
        """
        Retrieve logging configuration from YAML.
        """
        settings = self.load_settings()
        return settings.get("logging", {})

    def reload(self):
        """
        Clear cached configs (useful for tests).
        """
        self._criteria_cache = None
        self._settings_cache = None

    def rename_criteria_in_file(self, old_class_name: str, new_class_name: str) -> tuple:
        """
        Rename a criteria class in the JSON file.

        Args:
            old_class_name: Current class name key
            new_class_name: New class name key

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            criteria = self.load_criteria()

            if old_class_name not in criteria:
                return False, f"Criteria not found: {old_class_name}"

            if new_class_name in criteria:
                return False, f"Criteria with name '{new_class_name}' already exists"

            # Get the criteria entry and update its class_name field
            criteria_entry = criteria.pop(old_class_name)
            criteria_entry["class_name"] = new_class_name

            # Add back with new key
            criteria[new_class_name] = criteria_entry

            # Write back to file
            with open(self.criteria_path, "w", encoding="utf-8") as f:
                json.dump(criteria, f, indent=2, ensure_ascii=False)

            # Clear cache to reflect changes
            self._criteria_cache = None

            return True, f"Criteria renamed in file: {old_class_name} -> {new_class_name}"

        except Exception as e:
            return False, f"Failed to rename criteria in file: {str(e)}"


# if __name__ == "__main__":
#     # Example usage
#     config_loader = ConfigLoader()
#     criteria = config_loader.load_criteria()
#     settings = config_loader.load_settings()
#     print("Loaded Criteria:", criteria)
#     print("Loaded Settings:", settings)