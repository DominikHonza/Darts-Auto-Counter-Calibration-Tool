import json
from pathlib import Path


CONFIG_SETS = {
    "cameras.json": [
        "calibration1.json",
        "calibration2.json",
        "calibration3.json",
    ],
    "cameras-wide.json": [
        "calibration1-wide.json",
        "calibration2-wide.json",
        "calibration3-wide.json",
    ],
}


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def build_camera_config(source: dict):
    angle = source["angle"]
    return {
        "tl": source["tl"],
        "bl": source["bl"],
        "center": source["center"],
        "angle": angle,
        "score_angle": angle,
    }


def main():
    base_dir = Path(__file__).resolve().parent
    for output_name, input_files in CONFIG_SETS.items():
        merged = {}

        for index, file_name in enumerate(input_files):
            path = base_dir / file_name
            if not path.exists():
                raise FileNotFoundError(f"Missing input file: {path}")

            merged[f"cam{index}"] = build_camera_config(load_json(path))

        output_path = base_dir / output_name
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(merged, f, indent=4)

        print(f"Written: {output_path}")


if __name__ == "__main__":
    main()
