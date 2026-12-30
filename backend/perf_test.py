import argparse
import ctypes
import json
import os
import sqlite3
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import import_data


if os.name == "nt":
    from ctypes import wintypes

    class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _psapi = ctypes.WinDLL("psapi", use_last_error=True)

    _GetCurrentProcess = _kernel32.GetCurrentProcess
    _GetCurrentProcess.restype = wintypes.HANDLE

    _GetProcessMemoryInfo = _psapi.GetProcessMemoryInfo
    _GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
        wintypes.DWORD,
    ]
    _GetProcessMemoryInfo.restype = wintypes.BOOL


class ProcessMemorySampler:
    """Sample current process RSS to compute average and peak memory usage."""

    def __init__(self, interval_seconds: float = 0.02) -> None:
        self.interval_seconds = interval_seconds
        self.samples_mb: List[float] = []
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def _get_rss_mb_windows(self) -> float:
        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        handle = _GetCurrentProcess()
        ok = _GetProcessMemoryInfo(
            handle,
            ctypes.byref(counters),
            counters.cb,
        )
        if not ok:
            return 0.0
        return counters.WorkingSetSize / (1024 * 1024)

    def _get_rss_mb(self) -> float:
        if os.name == "nt":
            return self._get_rss_mb_windows()

        proc_statm = Path("/proc/self/statm")
        if proc_statm.exists():
            try:
                parts = proc_statm.read_text(encoding="utf-8").strip().split()
                rss_pages = int(parts[1])
                page_size = os.sysconf("SC_PAGE_SIZE")
                return (rss_pages * page_size) / (1024 * 1024)
            except (OSError, ValueError, IndexError):
                return 0.0

        return 0.0

    def _run(self) -> None:
        while not self._stop_event.is_set():
            self.samples_mb.append(self._get_rss_mb())
            time.sleep(self.interval_seconds)

    def __enter__(self) -> "ProcessMemorySampler":
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=1.0)
        self.samples_mb.append(self._get_rss_mb())


@contextmanager
def patch_import_db_path(db_path: Path):
    old_db_path = import_data.DB_PATH
    import_data.DB_PATH = str(db_path)
    try:
        yield
    finally:
        import_data.DB_PATH = old_db_path


def prepare_empty_db(db_path: Path) -> None:
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS road_attr (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roadsect_name TEXT,
            roadsect_to TEXT,
            roadsect_id INTEGER UNIQUE,
            road_no INTEGER,
            roadsect_from TEXT,
            dirname TEXT,
            jam_speed REAL,
            sect10 INTEGER,
            type INTEGER,
            sect10_name TEXT,
            roadlength REAL
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS road_speed (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            golen REAL,
            roadsect_id INTEGER,
            period INTEGER,
            gocount INTEGER,
            time TEXT,
            gotime REAL
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roadsect_id INTEGER,
            period INTEGER,
            time TEXT,
            predicted_speed REAL,
            predicted_gocount INTEGER,
            confidence REAL
        )
        """
    )

    conn.commit()
    conn.close()


def run_stage(stage_name: str, func, *args, **kwargs) -> Dict[str, Any]:
    start = time.perf_counter()
    with ProcessMemorySampler(interval_seconds=0.02) as sampler:
        func(*args, **kwargs)
    elapsed = time.perf_counter() - start

    valid_samples = [v for v in sampler.samples_mb if v > 0]
    avg_rss = sum(valid_samples) / len(valid_samples) if valid_samples else 0.0
    max_rss = max(valid_samples) if valid_samples else 0.0

    return {
        "stage": stage_name,
        "wall_clock_s": round(elapsed, 3),
        "avg_rss_mb": round(avg_rss, 2),
        "max_rss_mb": round(max_rss, 2),
    }


def validate_data_files() -> None:
    attr_path = Path(import_data.DATA_DIR) / "road_attr.csv"
    speed_path = Path(import_data.DATA_DIR) / "road_speed.csv"

    missing = [p for p in [attr_path, speed_path] if not p.exists()]
    if missing:
        missing_text = ", ".join(str(p) for p in missing)
        raise FileNotFoundError(f"Missing required data files: {missing_text}")


def print_report(results: List[Dict[str, Any]]) -> None:
    print("\nPerformance Test Report")
    print("-" * 72)
    for idx, row in enumerate(results, start=1):
        print(f"({idx}) {row['stage']}")
        print(f"  Wall-Clock Time (s): {row['wall_clock_s']}")
        print(f"  Avg RSS (MB):        {row['avg_rss_mb']}")
        print(f"  Max RSS (MB):        {row['max_rss_mb']}")
        print()


def save_json(output_file: Path, results: List[Dict[str, Any]], db_file: Path) -> None:
    payload = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "db_file": str(db_file),
        "results": results,
    }
    output_file.parent.mkdir(parents=True, exist_ok=True)
    output_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Benchmark data-processing and prediction stages for thesis performance section."
    )
    parser.add_argument(
        "--db-file",
        default="backend/perf_benchmark.db",
        help="SQLite file used during the benchmark run.",
    )
    parser.add_argument(
        "--output",
        default="docs/perf-test-results.json",
        help="Path to store benchmark result JSON.",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    db_file = (repo_root / args.db_file).resolve()
    output_file = (repo_root / args.output).resolve()

    validate_data_files()
    prepare_empty_db(db_file)

    with patch_import_db_path(db_file):
        stage1 = run_stage("Data Processing Stage", import_data.import_csv_data)
        stage2 = run_stage("Model Prediction Stage", import_data.generate_predictions)

    results = [stage1, stage2]
    print_report(results)
    save_json(output_file, results, db_file)

    print(f"Result JSON saved to: {output_file}")


if __name__ == "__main__":
    main()
