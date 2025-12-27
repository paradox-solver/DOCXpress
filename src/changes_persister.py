import json
from pathlib import Path
import time
from typing import Dict, Any, Optional, List
from src.utils import logger


class ChangesPersister:
    """Modify content persistence manager - single file version"""

    def __init__(self, data_dir: Path):
        self.changes_file = data_dir / "changes.json"
        self._changes_cache = None  # memory cache
        logger.debug(f"📁 Modify storage file: {self.changes_file}")

    def _ensure_changes_file(self):
        """make surechangesFile exists"""
        if not self.changes_file.exists():
            self._save_to_file({"changes": {}, "last_modified": None})

    def _load_from_file(self) -> Dict[str, Any]:
        """Load all modifications from file"""
        try:
            if not self.changes_file.exists():
                return {"changes": {}, "last_modified": None}

            with open(self.changes_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data

        except json.JSONDecodeError:
            logger.debug(f"❌ JSON Corrupted file，Reset to initial state")
            self._save_to_file({"changes": {}, "last_modified": None})
            return {"changes": {}, "last_modified": None}
        except Exception as e:
            logger.debug(f"❌ Failed to load modified file: {e}")
            return {"changes": {}, "last_modified": None}

    def _save_to_file(self, data: Dict[str, Any]):
        """Save data to file"""
        try:
            with open(self.changes_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.debug(f"❌ Failed to save modified file: {e}")

    def get_all_changes(self) -> Dict[str, str]:
        """Get all stored modifications"""
        if self._changes_cache is None:
            data = self._load_from_file()
            self._changes_cache = data.get("changes", {})

        return self._changes_cache.copy()  # return copy

    def update_changes(self, new_changes: Dict[str, Any]) -> bool:
        """
        Update modification - Support two-tier structure
        Format: {
            "cell_0_2_0": {
                "run_0_0": "G",
                "run_0_1": "new text"
            },
            "para_1": {
                "run_0": "text"
            }
        }
        """
        # 1. Load existing modifications
        data = self._load_from_file()
        current_changes = data.get("changes", {})

        # 2. Verify and clean new modifications
        valid_updates = 0

        for container_id, run_changes in new_changes.items():
            if not container_id or not isinstance(run_changes, dict):
                logger.debug(f"⚠️ Skip invalid container modifications: {container_id}")
                continue

            # Make sure the container hierarchy exists
            if container_id not in current_changes:
                current_changes[container_id] = {}

            # mergerunLevel modification
            for run_id, run_text in run_changes.items():
                if not run_id or run_text is None:
                    continue

                text = str(run_text)
                if not text:
                    continue

                # Only save changes that have changed
                if (
                    run_id not in current_changes[container_id]
                    or current_changes[container_id][run_id] != text
                ):
                    current_changes[container_id][run_id] = text
                    valid_updates += 1

        if valid_updates == 0:
            logger.debug("📭 There are no valid changes to save")
            return False

        # 3. save
        data["changes"] = current_changes
        data["last_modified"] = time.strftime("%Y-%m-%d %H:%M:%S")
        data["changes_count"] = sum(len(runs) for runs in current_changes.values())
        self._save_to_file(data)
        self._changes_cache = current_changes

        logger.debug(
            f"💾 updated {valid_updates} indivualrunModify to persistent storage"
        )
        logger.debug(f"📊 Current total {data['changes_count']} indivualrunRevise")
        logger.debug(f"🕒 last modified time: {data['last_modified']}")

        return True

    def remove_changes(self, keys_to_remove: List[str]) -> bool:
        """Remove specified edits"""
        try:
            data = self._load_from_file()
            current_changes = data.get("changes", {})

            removed_count = 0
            for key in keys_to_remove:
                if key in current_changes:
                    del current_changes[key]
                    removed_count += 1

            if removed_count > 0:
                data["changes"] = current_changes
                data["last_modified"] = time.strftime("%Y-%m-%d %H:%M:%S")
                self._save_to_file(data)
                self._changes_cache = current_changes

            logger.debug(f"🗑️ Removed {removed_count} modifications")
            return True

        except Exception as e:
            logger.debug(f"❌ Unable to remove changes: {e}")
            return False

    def clear_all_changes(self) -> bool:
        """Clear all changes"""
        try:
            data = {"changes": {}, "last_modified": time.strftime("%Y-%m-%d %H:%M:%S")}
            self._save_to_file(data)
            self._changes_cache = {}
            logger.debug("🧹 All edits cleared")
            return True
        except Exception as e:
            logger.debug(f"❌ Failed to clear changes: {e}")
            return False
