import json
import os
from typing import Optional, Dict

class FIXDictionary:
    def __init__(self, dict_dir: str = "data/fix_dictionaries"):
        self.dictionaries: Dict[str, dict] = {}
        self._load_dictionaries(dict_dir)

    def _load_dictionaries(self, dict_dir: str):
        if not os.path.exists(dict_dir):
            return
            
        for filename in os.listdir(dict_dir):
            if filename.endswith(".json") and not filename.startswith("raw_"):
                filepath = os.path.join(dict_dir, filename)
                try:
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                        version = data.get("version")
                        if version:
                            self.dictionaries[version] = data.get("fields", {})
                except Exception as e:
                    print(f"Failed to load dictionary {filename}: {e}")

    def _get_best_version(self, version: str) -> Optional[str]:
        if not version:
            version = "FIX.4.2"
            
        if version in self.dictionaries:
            return version
        
        # Fallback mechanism
        available_versions = list(self.dictionaries.keys())
        if not available_versions:
            return None
        
        # If FIX.x.y is requested and missing, fallback to 4.2
        if "FIX.4.2" in available_versions:
            return "FIX.4.2"
        return available_versions[0]

    def get_tag_name(self, version: Optional[str], tag: str) -> Optional[str]:
        best_version = self._get_best_version(version)
        if not best_version:
            return None
            
        fields = self.dictionaries.get(best_version, {})
        tag_data = fields.get(str(tag))
        if tag_data:
            return tag_data.get("name")
        return None

    def get_tag_type(self, version: Optional[str], tag: str) -> Optional[str]:
        best_version = self._get_best_version(version)
        if not best_version:
            return None
            
        fields = self.dictionaries.get(best_version, {})
        tag_data = fields.get(str(tag))
        if tag_data:
            return tag_data.get("type")
        return None

    def get_value_description(self, version: Optional[str], tag: str, value: str) -> Optional[str]:
        best_version = self._get_best_version(version)
        if not best_version:
            return None
            
        fields = self.dictionaries.get(best_version, {})
        tag_data = fields.get(str(tag))
        
        # Ensure exact match in enumerations
        if tag_data and "values" in tag_data:
            return tag_data["values"].get(str(value))
        return None

# Singleton instance to be used across the app
fix_dict = FIXDictionary()