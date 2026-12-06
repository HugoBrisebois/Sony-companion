import json
from pathlib import Path


class configHelper:

    def __init__(self, filename="config.json"):
        # store config in a reliable path (ex: current dirrectory or user home)
        self.filepath = Path(filename)

        # define the app's default settings
        self.defaults = {
            "volume": 45,
            "music_dir": "",
            "library_cache_file": "library.json",
            "theme": "dark",
            "last_station": "",
        }

        self.config = self.load()

    def load(self):
        # loads config from disk falling back on defaults if missing or corrupted
        if self.filepath.exists():
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    saved_data = json.load(f)
                    if not isinstance(saved_data, dict):
                        raise ValueError("config root must be an object")
                    # merge saved data over defaults so new keys are never missing
                    return {**self.defaults, **saved_data}
            except (json.JSONDecodeError, ValueError, IOError):
                print("Warning config file corrupted. resetting to defaults")

        # if file doesn't exist or failed to load, write out defaults
        self.config = self.defaults.copy()
        self.save()
        return self.config

    def save(self):
        # saves the current configuration dictionary
        self.filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=4)

    def get(self, key, default=None):
        # gets a configuration value safely
        return self.config.get(key, self.defaults.get(key, default))

    def set(self, key, value):
        # updates a configuration value and immediately saves to disk
        self.config[key] = value
        self.save()